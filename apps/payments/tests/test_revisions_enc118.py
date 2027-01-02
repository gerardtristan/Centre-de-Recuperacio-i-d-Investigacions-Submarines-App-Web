# ruff: noqa: F811
"""ENC-118 (decisió 133): un import cobrat que no és el del càrrec (MAN-64), un pagament a mà amb
una transferència només anunciada (P-1266 A) i el correu «Ja pots tornar a pagar» (P-1267 A).
RN-M05b-04. Proveïdor fals, sense xarxa. Només dades inventades."""

import html
from functools import partial
from uuid import uuid4

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.activities.tests.test_deadlines import (  # noqa: F401 (`manager`, fixture)
    a_member,
    an_open_outing,
    enrol,
    manager,
)
from apps.activities.tests.test_enrolment import _committed_manager
from apps.core import audit, charges
from apps.core.models import (
    AccountRole,
    Charge,
    Department,
    Notice,
    OutgoingEmail,
    Payment,
    Role,
    RolePermission,
)
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses import income
from apps.licences.tests.conftest import annual, make_licence  # noqa: F401 (fixtures)
from apps.payments import attempts, checkout, reviews
from apps.payments.models import PaymentAttempt as Attempt
from apps.payments.models import Receipt, ReviewCode
from apps.payments.tests.test_guest_payment import (  # noqa: F401
    EMAIL,
    charge,
    configured,
    guest,
    guest_charge,
    link,
)
from apps.payments.tests.test_paga_ara_enc115 import (  # noqa: F401 (els vuit llocs)
    PLACES,
    change_type,
    enrolled,
    enrolment,
    fee_detail,
    fees,
    guest_page,
    licence,
    main,
    member_fee,
    my_activities,
    supporter,
)
from apps.payments.tests.test_processing import transit  # noqa: F401 (fixture)
from apps.payments.tests.test_review_closed_enc112 import (  # noqa: F401 (fixtures)
    AGAIN,
    NOTE,
    card,
    close,
    treasurer,
    with_address,
)
from apps.payments.tests.test_under_review_enc102 import member, own, review  # noqa: F401
from apps.payments.transfers import TRANSFER
from apps.treasury import reconciliation, services
from apps.treasury.models import Movement, StatementLineState, TreasuryAccount
from apps.treasury.tests.test_reconciliation import lines, ref
from apps.treasury.tests.test_views import client_for
from conftest import CommittedDataTestCase, run_together

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("january_2027")]
S, C = Attempt.Status, Charge.Status
TEXT = (
    "Hem rebut un import diferent del que tocava. El tresorer ho està revisant. No tornis a "
    "pagar: t'avisarem."
)
REASON = "Efectiu a la seu (inventat)."
IN_BANK = "El banc ja porta una transferència d'aquest càrrec"
SYSTEM = audit.system("proves-enc-118")


def fresh(row):
    return type(row).objects.get(pk=row.pk)


# --- MAN-64: s'ha cobrat un altre import ----------------------------------------------------------


def other_amount(payable, method="card"):
    attempt = review(payable, method)
    attempt.review_code = ReviewCode.AMOUNT
    attempt.save(update_fields=["review_code"])
    return attempt


@pytest.mark.parametrize("place", PLACES)
def test_every_screen_says_it_with_the_owners_words(place, request):
    payable, client, url, button = request.getfixturevalue(place)
    other_amount(payable)
    page = main(client, url)
    assert TEXT in page and button not in page


def test_so_do_the_home_page_and_the_payment_screens(member, own, guest, link):
    other_amount(own)
    other_amount(link.charge)
    pages = (
        (member, reverse("core:home")),
        (member, reverse("payments:charge", args=[own.pk])),
        (guest, reverse("payments:guest_charge")),
    )
    for client, url in pages:
        page = main(client, url)
        assert TEXT in page and "els diners no es perden" not in page


def closing(client, attempt):
    url = reverse("administration:payments_review_close", args=[attempt.pk])
    return html.unescape(client.get(url).text), url


def test_the_treasurer_is_told_to_return_or_record_the_money_first(own, treasurer):
    attempt = other_amount(own)
    client = client_for(treasurer)
    page, url = closing(client, attempt)
    first = page.index("Abans de marcar-lo com a fallit, torna o apunta aquests diners")
    assert first < page.index(">Marca com a fallit</button>")
    assert 'value="paid"' not in page
    assert reverse("administration:other_income") in page.split("<main", 1)[1]
    answer = html.unescape(client.post(url, {"outcome": "paid", "note": NOTE}).text)
    assert "Torna o apunta abans aquells diners" in answer and not Payment.objects.exists()

    attempt.review_code = ReviewCode.OTHER
    attempt.save(update_fields=["review_code"])
    page, _url = closing(client, attempt)
    assert "torna o apunta aquests diners" not in page and 'value="paid"' in page


def test_the_link_is_only_for_who_can_record_other_income(own, make_admin):
    RolePermission.objects.filter(
        role__code=Role.Code.TREASURER, permission_code=income.OTHER_INCOME
    ).delete()
    page, _url = closing(client_for(make_admin(Role.Code.TREASURER)), other_amount(own))
    assert "torna o apunta aquests diners" in page
    assert reverse("administration:other_income") not in page.split("<main", 1)[1]


def test_what_the_screen_asks_can_be_done_with_the_review_open(own, treasurer):
    attempt = other_amount(own)
    income.record_other_income(
        key=uuid4(), kind="other", payer="Anònim", amount_cents=1000,
        account=TreasuryAccount.objects.get(name="Banc principal"),
        value_date=timezone.localdate(), department=Department.objects.first(),
        cost_centre=None, activity=None, document_file=None, by=treasurer,
    )  # fmt: skip
    assert Movement.objects.get().amount_cents == 1000
    assert (fresh(attempt).status, fresh(own).status) == (S.TO_REVIEW, C.PENDING)


def test_then_the_payer_is_told_without_saying_it_was_not_charged(own, treasurer):
    with_address(own.person)
    close(other_amount(own), treasurer)
    notice, mail = Notice.objects.get(), OutgoingEmail.objects.get()
    assert notice.title == AGAIN and mail.template == "torna-a-pagar"
    for text in (notice.text, mail.body_text):
        assert "un import diferent del que tocava" in text and "no s'ha cobrat" not in text


def test_nor_does_the_email_of_the_saved_card(own, treasurer):
    """«No hem pogut cobrar […] amb la teva targeta guardada» no seria cert."""
    with_address(own.person)
    close(other_amount(own, "saved_card"), treasurer)
    mail = OutgoingEmail.objects.get()
    assert mail.template == "torna-a-pagar" and "un import diferent" in mail.body_text


@pytest.mark.parametrize("who", ["member", "guest"])
def test_nor_does_the_payment_screen(who, request, treasurer):
    is_member = who == "member"
    payable = request.getfixturevalue("own" if is_member else "link")
    payable = payable if is_member else payable.charge
    close(other_amount(payable), treasurer)
    client = request.getfixturevalue(who)  # el convidat, amb l'enllaç nou que ha rebut
    args = ("payments:charge", None, [payable.pk]) if is_member else ("payments:guest_charge",)
    page = main(client, reverse(*args))
    assert "un import diferent del que tocava" in page and "Paga amb targeta" in page
    assert "no s'ha cobrat" not in page


def test_the_treasurer_reads_what_follows_only_while_it_is_due(own, treasurer):
    attempt, client = other_amount(own), client_for(treasurer)
    follows = "el càrrec continua pendent per l'import sencer"
    assert follows in closing(client, attempt)[0]
    charges.record_payment(own, method="card", origin="provider", by=SYSTEM)
    page, _url = closing(client, attempt)
    assert "torna o apunta aquests diners" in page and follows not in page


# --- P-1266 (A): un pagament a mà amb una transferència anunciada ---------------------------------


@pytest.fixture
def cash():
    return TreasuryAccount.objects.get(name="Caixa")


@pytest.fixture
def announced(member, own):
    member.post(reverse("payments:pay_transfer", args=[own.pk]))
    attempt = Attempt.objects.get()
    assert (attempt.method, attempt.status) == (TRANSFER, S.IN_PROGRESS)
    return attempt


def by_hand(payable, treasurer, cash):
    return services.record_manual_payment(payable, account=cash, reason=REASON, by=treasurer)


def test_it_is_recorded_and_the_announced_transfer_is_left(announced, own, treasurer, cash):
    by_hand(own, treasurer, cash)
    assert (fresh(own).status, fresh(announced).status) == (C.PAID, S.ABANDONED)
    assert Payment.objects.get().method == "manual"
    assert Receipt.objects.get().attempt.method == "manual"
    assert Movement.objects.get().account == cash


def test_all_or_nothing(announced, own, treasurer):
    with pytest.raises(ValidationError):
        by_hand(own, treasurer, None)
    assert (fresh(own).status, fresh(announced).status) == (C.PENDING, S.IN_PROGRESS)


def refused(own, announced, treasurer, cash):
    with pytest.raises(ValidationError, match=IN_BANK):
        by_hand(own, treasurer, cash)
    assert (fresh(own).status, fresh(announced).status) == (C.PENDING, S.IN_PROGRESS)
    assert not Payment.objects.exists() and not Movement.objects.exists()


@pytest.mark.parametrize(
    ("cents", "concept", "status", "reason"),
    [
        (0, "TRANSF {ref}", "proposed", ""),
        (-1000, "TRANSF {ref}", "pending", "amount_mismatch"),
        (+1000, "TRANSF {ref}", "pending", "amount_mismatch"),
        (0, "TRANSF SENSE REFERENCIA", "pending", "amount_only"),  # en cas de dubte, no
    ],
)
def test_not_if_the_statement_brings_it_or_could(
    announced, own, treasurer, cash, cents, concept, status, reason
):
    """L'extracte es posa al dia tot sol: cap línia no té encara cap estat."""
    (line,) = lines(treasurer, (own.amount_cents + cents, concept.format(ref=ref(own))))
    assert not StatementLineState.objects.exists()
    refused(own, announced, treasurer, cash)
    state = StatementLineState.objects.get(statement_line=line)
    assert (state.status, state.review_reason) == (status, reason)


def test_nor_with_the_reference_of_a_paid_charge_and_the_same_amount(
    announced, own, treasurer, cash
):
    """Qui copia la transferència de l'any passat, amb la referència d'aquella quota."""
    old = guest_charge(lambda *args, **kwargs: own.person)
    concept = f"TRANSF {ref(old)}"
    charges.record_payment(old, method="card", origin="provider", by=SYSTEM)
    lines(treasurer, (own.amount_cents, concept))
    with pytest.raises(ValidationError, match=IN_BANK):
        by_hand(own, treasurer, cash)
    assert fresh(announced).status == S.IN_PROGRESS


def test_nor_with_an_undone_reconciliation_of_the_charge(own, member, treasurer, cash):
    """La línia no porta la referència ni té l'import del càrrec: en pagava dos."""
    other = guest_charge(lambda *args, **kwargs: own.person)
    (line,) = lines(treasurer, (own.amount_cents + other.amount_cents, "TRANSF DOS CARRECS"))
    done = reconciliation.match(line, [own.pk, other.pk], reason=REASON, by=treasurer)
    reconciliation.undo(done, reason=REASON, by=treasurer)
    member.post(reverse("payments:pay_transfer", args=[own.pk]))
    with pytest.raises(ValidationError, match=IN_BANK):
        by_hand(own, treasurer, cash)
    assert fresh(own).status == C.PENDING


def test_lines_of_something_else_do_not_stop_it(announced, own, treasurer, cash):
    other = guest_charge(lambda *args, **kwargs: own.person)
    lines(
        treasurer,
        (other.amount_cents, f"TRANSF {ref(other)}"),  # proposada per a un altre càrrec
        (own.amount_cents + 500, "INGRES D'UN ALTRE IMPORT"),
        (-own.amount_cents, "REBUT DEL MATEIX IMPORT"),
    )
    by_hand(own, treasurer, cash)
    assert (fresh(own).status, fresh(announced).status) == (C.PAID, S.ABANDONED)


def test_a_line_the_treasurer_has_already_decided_does_not_stop_it(announced, own, treasurer, cash):
    (line,) = lines(treasurer, (own.amount_cents, f"TRANSF {ref(own)}"))
    refused(own, announced, treasurer, cash)
    reconciliation.exclude(line, reason="Es torna a qui la va fer (inventat).", by=treasurer)
    by_hand(own, treasurer, cash)
    assert fresh(announced).status == S.ABANDONED


def test_a_review_closed_as_paid_uses_the_same_check(card, own, treasurer):
    """Abans només es mirava la línia proposada, no la que porta la referència i un altre import."""
    lines(treasurer, (own.amount_cents - 1000, f"TRANSF {ref(own)}"))
    with pytest.raises(reviews.PaidRefused, match=IN_BANK):
        close(card, treasurer, "paid")
    assert Attempt.objects.get(method=TRANSFER).status == S.IN_PROGRESS
    assert not Payment.objects.exists()


def test_who_only_asks_abandons_nothing(announced, own):
    """Els terminis de la quota (01) fan servir la comprovació que no canvia res."""
    with pytest.raises(ValidationError):
        attempts.ensure_manual_payment_allowed(own)
    assert fresh(announced).status == S.IN_PROGRESS


def test_the_screen_says_what_will_happen(announced, own, treasurer):
    url = reverse("administration:treasury_manual_payment", args=[own.pk])
    client = client_for(treasurer)
    page = main(client, url)
    assert "Qui paga ha anunciat una transferència" in page
    assert reverse("administration:treasury_reconciliation") in page
    attempts.abandon_waiting_transfer(own, SYSTEM)
    assert "ha anunciat una transferència" not in main(client, url)


class TestTogether(CommittedDataTestCase):
    def test_one_payment_while_the_transfer_arrives_and_is_confirmed(self):
        """El tresorer registra l'efectiu mentre un altre importa l'extracte i en confirma la línia:
        guanya qui sigui, però mai tots dos."""
        treasurer = _committed_manager()
        AccountRole.objects.create(
            admin_account=treasurer, role=Role.objects.get(code=Role.Code.TREASURER)
        )
        cash = TreasuryAccount.objects.get(name="Caixa")

        def pays(own):
            try:
                by_hand(own, treasurer, cash)
            except ValidationError:
                return None
            return "manual"

        def confirms(own):
            (line,) = lines(treasurer, (own.amount_cents, f"TRANSF {ref(own)}"))
            try:
                reconciliation.confirm(line, by=treasurer)
            except reconciliation.ReconciliationRejected:
                return None
            return "transfer"

        for n in range(4):
            own = charges.create_charge(
                a_member(f"Alhora{n}").person, kind=Charge.Kind.ENROLMENT, amount_cents=5000 + n,
                concept="Curs (inventat)", origin="proves", by=SYSTEM,
                department=Department.objects.get(name=Department.GENERAL),
            )  # fmt: skip
            attempt = attempts.create_attempt(own, TRANSFER)
            attempts.transition(attempt, S.IN_PROGRESS, by=SYSTEM)
            ref(own)
            done = run_together([partial(pays, own), partial(confirms, own)])
            assert [m for m in done if m] == [Payment.objects.get(charge=own).method]


# --- P-1267 (A): el correu «Ja pots tornar a pagar» -----------------------------------------------


@pytest.fixture
def reinforcement(enrolled):
    row, _client = enrolled
    return guest_charge(lambda *args, **kwargs: row.person)


@pytest.mark.parametrize("place", ["fees", "licence", "reinforcement"])
def test_a_fee_a_licence_or_a_reinforcement_gets_the_new_one(place, request, treasurer):
    found = request.getfixturevalue(place)
    payable = found if isinstance(found, Charge) else found[0]
    with_address(payable.person)
    OutgoingEmail.objects.all().delete()
    close(review(payable), treasurer)
    mail = OutgoingEmail.objects.get()
    assert (mail.template, mail.to_address, mail.person) == ("torna-a-pagar", EMAIL, payable.person)
    assert mail.subject == f"Ja pots tornar a pagar: {payable.concept}"
    assert "no s'ha cobrat" in mail.body_text
    assert charges.euros(payable.amount_cents) in mail.body_text
    assert reverse("payments:charge", args=[payable.pk]) in mail.body_text
    assert Notice.objects.get(title=AGAIN).account.person == payable.person


@pytest.mark.parametrize("wrong_amount", [False, True])
def test_an_enrolment_and_a_guest_keep_theirs_and_nobody_gets_two(
    wrong_amount, enrolled, link, treasurer
):
    row, _client = enrolled
    with_address(row.person)
    put = other_amount if wrong_amount else review
    for payable, template in ((row.charge, "termini-pagament"), (link.charge, "enllac-convidat")):
        attempt = put(payable)
        OutgoingEmail.objects.all().delete()
        close(attempt, treasurer)
        assert [mail.template for mail in OutgoingEmail.objects.all()] == [template]


def test_without_an_address_only_the_notice(own, treasurer):
    own.person.contact_email = ""
    own.person.save()
    close(review(own), treasurer)
    assert Notice.objects.get().title == AGAIN and not OutgoingEmail.objects.exists()


def test_nothing_while_another_payment_is_open(own, treasurer):
    with_address(own.person)
    first, _second = review(own, "card"), review(own, "bizum")
    close(first, treasurer)
    assert checkout.payment_status(own).state == checkout.CARD_REVIEW
    assert not OutgoingEmail.objects.exists()
