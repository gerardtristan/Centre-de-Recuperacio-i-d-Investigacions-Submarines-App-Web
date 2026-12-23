"""ENC-081 (L-M05b-04): anul·lar una remesa amb motiu. Els intents queden «fallit», les quotes es
poden tornar a pagar o entrar en una remesa nova, i res del que el banc ja ha abonat no es toca.
Només dades inventades."""

import threading
import time
from datetime import timedelta
from unittest import mock

import pytest
from django.db import transaction
from django.http import Http404
from django.urls import reverse

from apps.accounts.models import Account
from apps.core import mail
from apps.core.models import (
    AuditEntry,
    Charge,
    LegalText,
    OutgoingEmail,
    Payment,
    Person,
    Role,
)
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.tests.test_cards import make_member
from apps.payments import checkout, remittances, returns, sepa_xml
from apps.payments.models import DirectDebitItem, DirectDebitRemittance, PaymentAttempt, SepaMandate
from apps.payments.tests.test_remittance_settlement import (  # noqa: F401 (fixtures)
    bank_line,
    club,
    sent,
    treasurer,
)
from apps.payments.tests.test_remittances import (  # noqa: F401 (fixtures)
    collection_date,
    iban,
    new_member,
    signer,
    text,
)
from apps.payments.tests.test_returns import settle
from apps.treasury import reconciliation
from apps.treasury.models import Movement
from apps.treasury.tests.test_reconciliation import lines, ref
from apps.treasury.tests.test_views import client_for
from conftest import PASSWORD, CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db
R = Role.Code
NOTICE = "avis-previ-remesa"


def cancel(remittance, by, reason="Creada per error"):
    return remittances.cancel_remittance(remittance, reason=reason, not_collected=True, by=by)


def included():
    """Quantes quotes entrarien en una remesa nova."""
    return len(remittances.preview(collection_date()).included)


def test_the_attempts_fail_and_the_fees_can_be_paid_again(sent, treasurer):  # noqa: F811
    assert included() == 0  # el problema: les quotes, ocupades

    cancel(sent, treasurer)

    sent.refresh_from_db()
    assert sent.status == "cancelled"
    items = sent.items.select_related("attempt__charge")
    assert {i.status for i in items} == {"excluded"}
    assert {i.attempt.status for i in items} == {PaymentAttempt.Status.FAILED}
    assert {i.attempt.charge.status for i in items} == {Charge.Status.PENDING}
    assert not Payment.objects.exists() and not Movement.objects.exists()
    dates = SepaMandate.objects.values_list("last_collection_on", flat=True)
    assert set(dates) == {None}  # el mandat no compta un cobrament que no s'ha fet
    entry = AuditEntry.objects.get(action="payments.remittance.cancelled")
    assert (entry.reason, entry.old_value, entry.new_value) == (
        "Creada per error",
        "sent_to_bank",
        "cancelled",
    )
    assert entry.details["not_collected_checked"] is True
    member = items[0].mandate.member
    account = Account.objects.create_personal(member.person, "torna@example.org", PASSWORD)
    account.status = Account.Status.ACTIVE
    account.save()
    assert checkout.start_payment(items[0].attempt.charge, "card", account).attempt_id


def test_a_new_remittance_warns_again_with_the_new_date(sent, treasurer):  # noqa: F811
    """Els avisos tornen a sortir amb la data nova, i les remeses anul·lades no gasten els intents
    del rebut (RN-M05b-15: com a molt dos)."""
    cancel(sent, treasurer)
    cancel(remittances.build_remittance("b", collection_date(), treasurer), treasurer)
    old = list(OutgoingEmail.objects.values_list("pk", flat=True))
    later = collection_date() + timedelta(days=3)

    again = remittances.build_remittance("c", later, treasurer)

    assert set(again.items.values_list("attempt_number", "status")) == {(1, "included")}
    notices = OutgoingEmail.objects.filter(template=NOTICE).exclude(pk__in=old)
    assert notices.count() == 2
    assert all(f"{later:%d/%m/%Y}" in notice.body_text for notice in notices)


def test_a_transfer_that_waited_for_the_remittance_can_be_confirmed(sent, treasurer):  # noqa: F811
    """L'ENC-080 fa esperar una transferència d'un càrrec que és en una remesa. Si el banc rebutja
    la remesa, anul·lar-la és l'única sortida: una línia així no la pot aturar."""
    charge = Charge.objects.get(amount_cents=3500)
    (late,) = lines(treasurer, (3500, f"TRANSF {ref(charge)} QUOTA"))
    reconciliation.refresh()
    with pytest.raises(reconciliation.ReconciliationRejected):
        reconciliation.confirm(late, by=treasurer)

    cancel(sent, treasurer, "El banc l'ha rebutjada sencera")
    reconciliation.confirm(late, by=treasurer)

    charge.refresh_from_db()
    assert charge.status == Charge.Status.PAID and included() == 1


def test_what_the_bank_has_paid_is_never_cancelled(sent, treasurer):  # noqa: F811
    with pytest.raises(remittances.CancelRejected, match="motiu"):
        cancel(sent, treasurer, "  ")
    line = bank_line(12500, treasurer)  # potser és l'abonament: primer s'ha de resoldre
    with pytest.raises(remittances.CancelRejected, match="extracte"):
        cancel(sent, treasurer)
    remittances.settle_remittance(sent, line, by=treasurer)
    with pytest.raises(remittances.CancelRejected, match="abonat"):
        cancel(sent, treasurer)
    returns.register_return(sent.items.first(), "AM04", by=treasurer)
    with pytest.raises(remittances.CancelRejected, match="abonat"):
        cancel(sent, treasurer)
    assert DirectDebitRemittance.objects.get().status == "settled"
    assert not AuditEntry.objects.filter(action="payments.remittance.cancelled").exists()


@pytest.mark.parametrize("paid", [12500 - 3500, 12500 - 260])
def test_a_partial_payment_needs_the_check_at_the_bank(sent, treasurer, paid):  # noqa: F811
    """L-M05b-05: l'abonament sense els retornats immediats, o amb la comissió descomptada, no té
    l'import de la remesa. Anul·lar-la faria pagar dues vegades: cal haver-ho mirat al banc."""
    bank_line(paid, treasurer)
    with pytest.raises(remittances.CancelRejected, match="comprovar al banc"):
        remittances.cancel_remittance(sent, reason="Creada per error", by=treasurer)
    assert DirectDebitRemittance.objects.get().status == "sent_to_bank"


def test_without_a_file_there_is_nothing_to_check(signer, text, treasurer):  # noqa: F811
    new_member(1, signer=signer, text=text)
    remittance = remittances.build_remittance("x", collection_date(), treasurer)
    url = reverse("administration:payments_remittance_cancel", args=[remittance.pk])
    html = main_of(client_for(treasurer).get(url).content.decode())
    assert "He comprovat al banc" not in html and "pagarien dues vegades" in html
    remittances.cancel_remittance(remittance, reason="Creada per error", by=treasurer)
    entry = AuditEntry.objects.get(action="payments.remittance.cancelled")
    assert entry.details["not_collected_checked"] is False


def test_a_line_that_is_not_the_payment_no_longer_stops_it(sent, treasurer):  # noqa: F811
    line = bank_line(12500, treasurer)
    reconciliation.exclude(line, reason="Una altra cosa", by=treasurer)
    cancel(sent, treasurer)
    with pytest.raises(remittances.CancelRejected, match="ja està anul·lada"):
        cancel(sent, treasurer)
    assert AuditEntry.objects.filter(action="payments.remittance.cancelled").count() == 1


def test_a_cancelled_remittance_does_nothing_more(signer, text, treasurer):  # noqa: F811
    new_member(1, signer=signer, text=text)
    new_member(2, signer=signer, text=text, email=False)  # queda un avís per enviar
    remittance = remittances.build_remittance("x", collection_date(), treasurer)
    assert remittances.to_send_count(treasurer) == 1
    cancel(remittance, treasurer)
    assert remittances.to_send_count(treasurer) == 0
    Person.objects.filter(contact_email="").update(contact_email="tard@example.org")
    emails = OutgoingEmail.objects.count()

    with pytest.raises(remittances.WrongStatus):
        remittances.send_prenotifications(remittance)
    with pytest.raises(sepa_xml.RemittanceNotReady):
        sepa_xml.remittance_file(remittance, treasurer)
    with pytest.raises(remittances.WrongStatus):
        remittances.mark_remittance_sent(remittance, file_deleted=True, by=treasurer)
    with pytest.raises(remittances.WrongStatus):
        remittances.settle_remittance(remittance, bank_line(18000, treasurer), by=treasurer)
    client = client_for(treasurer)
    url = reverse("administration:payments_remittance_notices", args=[remittance.pk])
    assert "ja no envia avisos" in client.post(url, follow=True).content.decode()
    assert OutgoingEmail.objects.count() == emails


def test_a_retry_goes_back_to_the_next_remittance(sent, treasurer):  # noqa: F811
    """Un reintent confirmat, en una remesa que s'anul·la, torna a esperar la remesa següent: el
    soci no surt com a candidat a impagat."""
    settle(sent, treasurer)
    item = sent.items.first()
    charge = item.attempt.charge
    returns.register_return(item, "AM04", by=treasurer)
    returns.confirm(item, returns.RETRY, by=treasurer)
    waiting = ({charge.pk}, {charge.pk})
    assert returns.unresolved_returns([charge.pk]) == waiting
    retry = remittances.build_remittance("reintent", collection_date(), treasurer)
    assert returns.unresolved_returns([charge.pk]) == (set(), set())

    cancel(retry, treasurer)

    assert returns.unresolved_returns([charge.pk]) == waiting
    retry = remittances.build_remittance("reintent", collection_date(), treasurer)
    assert retry.items.get().attempt_number == 2


def test_if_one_receipt_fails_nothing_changes(sent, treasurer, monkeypatch):  # noqa: F811
    real, calls = remittances.attempts.transition, []

    def second_fails(*args, **kwargs):
        calls.append(args)
        if len(calls) == 2:
            raise RuntimeError("prova")
        return real(*args, **kwargs)

    monkeypatch.setattr(remittances.attempts, "transition", second_fails)
    with pytest.raises(RuntimeError), transaction.atomic():
        cancel(sent, treasurer)
    assert DirectDebitRemittance.objects.get().status == "sent_to_bank"
    assert set(PaymentAttempt.objects.values_list("status", flat=True)) == {"sent_to_bank"}
    assert set(DirectDebitItem.objects.values_list("status", flat=True)) == {"included"}


def test_only_who_creates_them(sent, make_admin):  # noqa: F811
    with pytest.raises(Http404):
        cancel(sent, make_admin(R.SECRETARY))


class TestScreen:
    def test_the_treasurer_confirms_with_a_reason(self, sent, treasurer):  # noqa: F811
        client = client_for(treasurer)
        detail = reverse("administration:payments_remittance", args=[sent.pk])
        url = reverse("administration:payments_remittance_cancel", args=[sent.pk])
        assert url in main_of(client.get(detail).content.decode())

        # Un avís que encara és a la cua ja no sortirà (ENC-091): no es diu que l'han rebut.
        assert "l'avís del cobrament" not in main_of(client.get(url).content.decode())
        for pk in OutgoingEmail.objects.values_list("pk", flat=True):
            mail.deliver(pk)
        html = main_of(client.get(url).content.decode())
        assert "anul·la'l primer allà" in html and "amb la data nova" in html
        assert "P-" not in html and "ENC-" not in html
        assert "pagarien dues vegades" in html and "He comprovat al banc" in html
        response = client.post(url, {"reason": " ", "not_collected": "on"})
        assert response.status_code == 200
        assert "Cal un motiu" in main_of(response.content.decode())
        response = client.post(url, {"reason": "Per error"})
        assert "Cal comprovar al banc" in main_of(response.content.decode())
        assert DirectDebitRemittance.objects.get().status == "sent_to_bank"

        data = {"reason": "Per error", "not_collected": "on"}
        page = main_of(client.post(url, data, follow=True).content.decode())
        assert "Remesa anul·lada" in page and url not in page
        assert "Casa l'abonament" not in page
        index = client.get(reverse("administration:payments_remittances")).content.decode()
        assert "Anul·lada" in main_of(index)
        again = client.get(url)
        assert "ja està anul·lada" in main_of(again.content.decode())
        assert "<textarea" not in main_of(again.content.decode())

    def test_a_paid_remittance_explains_why_not(self, sent, treasurer):  # noqa: F811
        settle(sent, treasurer)
        client = client_for(treasurer)
        url = reverse("administration:payments_remittance_cancel", args=[sent.pk])
        detail = reverse("administration:payments_remittance", args=[sent.pk])
        assert url not in main_of(client.get(detail).content.decode())
        assert "ja ha abonat" in main_of(client.get(url).content.decode())
        assert "ja ha abonat" in main_of(
            client.post(url, {"reason": "x", "not_collected": "on"}).content.decode()
        )
        assert DirectDebitRemittance.objects.get().status == "settled"

    @pytest.mark.parametrize("role", [R.SECRETARY, R.ADMINISTRATOR])
    def test_without_the_permission_not_found(self, sent, make_admin, role):  # noqa: F811
        client = client_for(make_admin(role))
        url = reverse("administration:payments_remittance_cancel", args=[sent.pk])
        assert client.get(url).status_code == 404
        data = {"reason": "Per error", "not_collected": "on"}
        assert client.post(url, data).status_code == 404
        assert DirectDebitRemittance.objects.get().status == "sent_to_bank"


class TestSimultaneous(CommittedDataTestCase):
    """Anul·lar i casar alhora: la que arriba segona espera la primera i es rebutja. L'abonament
    porta una comissió: amb l'import exacte, `cancel_problem` ja l'aturaria sense cap pany."""

    def setUp(self):
        settings = {
            "SEPA_CREDITOR_IDENTIFIER": "ES00ZZZ00000000",
            "CLUB_IBAN_TRANSFERENCIES": iban(999),
        }
        overridden = self.settings(**settings)
        overridden.enable()
        self.addCleanup(overridden.disable)
        # Aquí es prova el bloqueig, no els permisos (la matriu de rols pot no ser-hi).
        for module in ("payments.remittances", "payments.sepa_xml", "treasury.settlements"):
            allowed = mock.patch(f"apps.{module}.has_perm", return_value=True)
            allowed.start()
            self.addCleanup(allowed.stop)
        legal = LegalText.objects.create(kind="sepa_mandate", version=1, content="Prova.")
        holder = make_member(first="Signant", number=9999, document="99999999R")
        account = Account.objects.create_personal(holder.person, "signant@example.org", PASSWORD)
        new_member(1, signer=account, text=legal)
        person = Person.objects.create(first_name="Tresorer", origin="in_person")
        self.by = Account.objects.create_admin(person, "tresoreria.simultania")
        remittance = remittances.build_remittance("2026-12", collection_date(), self.by)
        sepa_xml.remittance_file(remittance, self.by)
        self.sent = remittances.mark_remittance_sent(remittance, file_deleted=True, by=self.by)
        self.line = bank_line(9000 - 60, self.by)

    def settle(self):
        remittances.settle_remittance(self.sent, self.line, fees_cents=60, by=self.by)

    def cancel(self):
        cancel(self.sent, self.by)

    def race(self, first, second):
        started = threading.Event()

        def winner():
            with transaction.atomic():
                first()
                started.set()
                time.sleep(1)  # la remesa queda bloquejada mentre arriba la segona

        def loser():
            started.wait(20)
            try:
                second()
            except (remittances.WrongStatus, remittances.CancelRejected):
                return "refused"

        assert run_together([winner, loser])[1] == "refused"
        attempt = PaymentAttempt.objects.select_related("charge").get()
        return DirectDebitRemittance.objects.get().status, attempt.status, attempt.charge.status

    def test_cancel_first(self):
        assert self.race(self.cancel, self.settle) == ("cancelled", "failed", "pending")
        assert not Payment.objects.exists()

    def test_settle_first(self):
        assert self.race(self.settle, self.cancel) == ("settled", "paid", "paid")
        assert Payment.objects.count() == 1
