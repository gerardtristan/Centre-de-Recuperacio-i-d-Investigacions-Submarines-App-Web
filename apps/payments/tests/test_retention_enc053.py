"""ENC-053 (P-1077 A, decisió 130; L-M05a-05 i L-M05a-06): sis anys després que un mandat deixi de
valer es destrueixen l'IBAN i el nom del titular; la referència i les dates es queden. Només amb
l'interruptor encès. Només dades inventades."""

import datetime
import logging
import time

import pytest
from django.core.management import call_command
from django.db import transaction
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_PERSONAL
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, LegalText, Notice, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.tests.test_cards import make_member
from apps.payments import expiry, mandates, retention, returns, tasks
from apps.payments.models import MandateBankAccount, SepaMandate
from apps.payments.tests import test_mandates
from apps.payments.tests.test_remittance_settlement import club, sent, treasurer  # noqa: F401
from apps.payments.tests.test_remittances import collection_date, signer  # noqa: F401
from apps.payments.tests.test_returns import collected  # noqa: F401 (fixture)
from apps.treasury.tests.test_views import client_for
from conftest import PASSWORD, CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db
member, account, text, sign = (
    test_mandates.member,
    test_mandates.account,
    test_mandates.text,
    test_mandates.sign,
)
S = SepaMandate.Status
HOLDER = "Anna Prova"
DAY = datetime.timedelta(days=1)


@pytest.fixture
def switched_on(settings):
    settings.EXPIRED_MANDATE_DATA_DESTROY_ENABLED = True


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


@pytest.fixture
def revoked(sign, member, account):
    sign()
    return mandates.revoke_mandate(member, by=account)


def keeps_data(mandate) -> bool:
    """Té l'IBAN i el titular; mai només una de les dues coses."""
    mandate = SepaMandate.objects.get(pk=mandate.pk)
    bank = MandateBankAccount.objects.filter(mandate=mandate).exists()
    assert bank is bool(mandate.holder_name)
    return bank


def last_day(ended) -> datetime.date:
    return datetime.date(ended.year + 6, 12, 31)


def test_switched_off_nothing_is_destroyed(revoked):
    assert retention.destroy_expired(last_day(timezone.localdate()) + 900 * DAY) == (0, 0)
    assert keeps_data(revoked)


def test_the_name_and_the_iban_go_and_the_mandate_stays(revoked, switched_on, settings):
    before = SepaMandate.objects.filter(pk=revoked.pk).values().get()
    limit = last_day(timezone.localdate(revoked.revoked_at))

    assert retention.destroy_expired(limit) == (0, 0)  # l'últim dia encara hi són
    assert keeps_data(revoked)
    assert retention.destroy_expired(limit + DAY) == (1, 0)
    assert not keeps_data(revoked)

    after = SepaMandate.objects.filter(pk=revoked.pk).values().get()
    assert after == {**before, "holder_name": ""}  # la referència i les dates, com eren
    entry = AuditEntry.objects.get(action=retention.DESTROYED)
    assert (entry.actor_kind, entry.actor_origin) == ("system", retention.ORIGIN)
    assert (entry.target_id, entry.field, entry.old_value) == (str(revoked.pk), "", None)
    assert entry.details == {"reference": "CRIS001287M01", "retention_years": 6}

    assert retention.destroy_expired(limit + 2 * DAY) == (0, 0)  # repetir-ho no fa res més
    assert AuditEntry.objects.filter(action=retention.DESTROYED).count() == 1
    # El canvi de clau continua funcionant: no queda cap fila mig buida per desxifrar.
    settings.MANDATE_ENCRYPTION_KEYS = [*settings.MANDATE_ENCRYPTION_KEYS, test_mandates.key(9)]
    call_command("rota_clau_mandats")


def test_an_active_mandate_never_and_the_one_it_replaced_does(sign, switched_on):
    old, current = sign(), sign(test_mandates.OTHER_IBAN)
    after = last_day(timezone.localdate()) + 900 * DAY
    assert retention.destroy_expired(after) == (1, 0)
    assert (keeps_data(old), keeps_data(current)) == (False, True)


def test_an_old_signature_that_stopped_being_valid_now_is_recent(revoked, switched_on):
    SepaMandate.objects.update(signed_at=timezone.now() - 3650 * DAY)
    assert retention.destroy_expired() == (0, 0)
    assert keeps_data(revoked)


@pytest.mark.parametrize("how", ["expired", "erased"])
def test_every_way_of_ending_counts(how, sign, member, admin, switched_on):
    mandate = sign()
    if how == "expired":
        assert expiry.expire_mandates(expiry.expires_on(mandate)) == 1
    else:
        core_privacy.anonymise_person(member.person, by=admin)
    limit = last_day(timezone.localdate())
    assert retention.destroy_expired(limit) == (0, 0)
    assert retention.destroy_expired(limit + DAY) == (1, 0)
    assert not keeps_data(mandate)


def test_erasing_the_person_later_does_not_restart_the_term(sign, member, admin):
    mandate, past = sign(), timezone.now() - 1500 * DAY
    AuditEntry.objects.create(
        action="payments.mandate.expired", target_type="payments.sepamandate",
        target_id=str(mandate.pk), actor_kind="system", actor_origin="proves", created_at=past,
    )  # fmt: skip
    core_privacy.anonymise_person(member.person, by=admin)
    assert retention.expires_on(mandate) == last_day(timezone.localdate(past))


def test_a_later_collection_extends_the_term(revoked):
    later = timezone.localdate(revoked.revoked_at) + 366 * DAY
    revoked.last_collection_on = later
    assert retention.expires_on(revoked) == last_day(later)


def test_a_mandate_with_an_open_remittance_is_kept_and_counted(
    sent,  # noqa: F811
    treasurer,  # noqa: F811
    switched_on,
    caplog,
):
    """No hauria de passar mai amb sis anys, però el rebut encara és al banc."""
    for item in sent.items.select_related("mandate__member"):
        mandates.revoke_mandate(item.mandate.member, by=treasurer)
    with caplog.at_level(logging.WARNING, logger=retention.__name__):
        assert retention.destroy_expired(last_day(collection_date()) + DAY) == (0, 2)
    assert all(keeps_data(item.mandate) for item in sent.items.all())
    assert "2" in caplog.text and "Titular Prova" not in caplog.text
    # A qui gestiona els mandats, a la safata: sense cap nom i una vegada pels mateixos.
    retention.destroy_expired(last_day(collection_date()) + 2 * DAY)
    notice = Notice.objects.get(account=treasurer, title="Dades antigues que cal mirar")
    assert notice.text.startswith("2 mandats amb el termini de conservació vençut")
    assert "Titular Prova" not in notice.text
    assert notice.url == reverse("administration:payments_mandates")
    told = AuditEntry.objects.get(action="locked_data.kept_notified", target_id=str(treasurer.pk))
    kept = sorted(item.mandate_id for item in sent.items.all())
    assert told.actor_origin == retention.ORIGIN
    assert told.details == {"kind": "payments.sepamandate", "ids": kept}


def test_a_mandate_without_a_known_end_is_kept_and_counted(sign, switched_on):
    mandate = sign()
    SepaMandate.objects.update(status=S.EXPIRED)  # sense cap entrada al registre
    assert retention.destroy_expired(last_day(timezone.localdate()) + 900 * DAY) == (0, 1)
    assert keeps_data(mandate)


def test_a_mandate_that_fails_does_not_stop_the_others(sign, member, admin, switched_on, caplog):
    other = make_member("Pau", 1288, document="00000000T")
    wrong, right = sign(), sign(who=other)
    for who in (member, other):
        mandates.revoke_mandate(who, by=admin)
    # L'any 9999 més el termini no és cap data.
    SepaMandate.objects.filter(pk=wrong.pk).update(last_collection_on=datetime.date(9999, 1, 1))
    assert retention.destroy_expired(last_day(timezone.localdate()) + DAY) == (1, 0)
    assert (keeps_data(wrong), keeps_data(right)) == (True, False)
    assert f"mandat {wrong.pk}" in caplog.text and HOLDER not in caplog.text


def test_the_screens_and_the_export_still_open(
    collected,  # noqa: F811
    treasurer,  # noqa: F811
    make_admin,  # noqa: F811
    login_as,
    switched_on,
    settings,
):
    settings.MANDATE_SIGNING_ENABLED = True
    first, second = collected
    member = first.mandate.member
    returns.register_return(first, "MD01", by=treasurer)  # el banc diu que no hi ha mandat
    mandates.revoke_mandate(second.mandate.member, by=treasurer)
    limit = max(retention.expires_on(item.mandate) for item in collected)
    assert retention.destroy_expired(limit + DAY) == (2, 0)

    both = client_for(make_admin(Role.Code.TREASURER, Role.Code.ADMINISTRATOR))
    detail = reverse("administration:payments_remittance", args=[first.remittance_id])
    html = both.get(detail).content.decode()
    assert first.mandate.reference in html and "ES …" not in html and " … </span>" not in html
    names = ("payments_mandates", "payments_remittances", "payments_returns", "payments_list",
             "treasury_movements", "treasury_reconciliation")  # fmt: skip
    for name in names:
        response = both.get(reverse(f"administration:{name}"))
        assert response.status_code == 200, name
        assert "Titular Prova" not in response.content.decode(), name

    account = Account.objects.create_personal(member.person, "soci1@example.org", PASSWORD)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    account.refresh_from_db()
    browser = login_as(account, AREA_PERSONAL)
    for name in ("mandate", "fee_method"):
        assert browser.get(reverse(f"payments:{name}")).status_code == 200, name

    data = core_privacy.export_person(member.person)["pagaments"]["mandats"][0]
    assert data["referencia"] == first.mandate.reference and data["signat_el"]
    assert (data["titular"], data["compte"]) == (None, None)


def test_the_daily_task_calls_the_service(monkeypatch):
    assert (retention.ORIGIN, "") in tasks.app.periodic_registry.periodic_tasks
    called = []
    monkeypatch.setattr(retention, "destroy_expired", lambda: called.append(True))
    tasks.destroy_expired_mandate_data(timestamp=0)
    assert called == [True]


class TestTwoRunsAtOnce(CommittedDataTestCase):
    @override_settings(EXPIRED_MANDATE_DATA_DESTROY_ENABLED=True)
    def test_a_mandate_is_destroyed_and_recorded_only_once(self):
        member = make_member()
        account = Account.objects.create_personal(member.person, "anna@example.org", PASSWORD)
        text = LegalText.objects.create(kind="sepa_mandate", version=1, content="Prova.")
        mandates.create_mandate(
            member, iban=test_mandates.IBAN, holder_name=HOLDER, holder_is_member=True,
            legal_text=text, account=account, creditor_identifier="ES00ZZZ00000000",
            evidence={"channel": "web", "text_version": 1},
        )  # fmt: skip
        mandates.revoke_mandate(member, by=account)
        after = last_day(timezone.localdate()) + DAY

        def first():
            with transaction.atomic():
                done = retention.destroy_expired(after)
                time.sleep(1)  # el mandat queda bloquejat mentre arriba la segona
                return done

        def second():
            time.sleep(0.3)
            return retention.destroy_expired(after)

        assert run_together([first, second]) == [(1, 0), (0, 0)]
        assert AuditEntry.objects.filter(action=retention.DESTROYED).count() == 1
