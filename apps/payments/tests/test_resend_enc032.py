"""ENC-032 (c): reenviar l'enllaç de convidat o l'alternativa de pagament (B7; P-244; M05b-4).
Només es torna a enviar el que ja s'havia enviat, d'un càrrec encara pendent i al correu de
sempre. Només dades inventades."""

import datetime
from html import unescape

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.core import guest_links
from apps.core.models import (
    AccountRole,
    AuditEntry,
    Charge,
    GuestLink,
    OutgoingEmail,
    Person,
    Role,
    RolePermission,
)
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments import attempts, checkout, resend, returns
from apps.payments.models import PaymentAttempt
from apps.payments.tests.test_checkout import SITE
from apps.payments.tests.test_guest_payment import EMAIL, SYSTEM, guest_charge
from apps.payments.tests.test_remittance_settlement import (  # noqa: F401 (fixtures)
    club,
    sent,
    sepa_balance,
    treasurer,
)
from apps.payments.tests.test_remittances import collection_date, signer, text  # noqa: F401 (fixtures)
from apps.payments.tests.test_returns import collected  # noqa: F401 (fixture)
from apps.payments.tests.test_saved_card_charge import fee, member, saved  # noqa: F401 (fixtures)
from apps.treasury.tests.test_views import client_for
from conftest import CommittedDataTestCase, run_together

R = Role.Code
URL = reverse("administration:payments_resend")


@pytest.fixture(autouse=True)
def site(settings):
    settings.PUBLIC_SITE_URL = SITE
    settings.SAVED_CARD_AUTO_CHARGE_ENABLED = True


def mails(template):
    return OutgoingEmail.objects.filter(template=template)


@pytest.fixture
def charge(make_person):
    return guest_charge(make_person)


@pytest.fixture
def link(charge):
    return guest_links.create(charge.person, charge, by=SYSTEM)


@pytest.mark.django_db
def test_the_treasurer_resends_the_guest_link_and_the_old_one_stops(link, charge, treasurer):  # noqa: F811
    client = client_for(treasurer)
    html = main_of(client.get(URL).content.decode())
    assert charge.concept in html and "120,00" in html and "Enllaç per a qui no té compte" in html
    assert EMAIL not in html  # l'adreça no surt enlloc ni es pot canviar
    response = client.post(URL, {"carrec": charge.pk, "correu": "altre@example.org"})
    assert (response.status_code, response["Location"]) == (303, URL)
    new = GuestLink.objects.get(charge=charge, replaced_by__isnull=True)
    link.refresh_from_db()
    assert new != link and link.replaced_by == new and not link.is_live()
    assert [m.to_address for m in mails(guest_links.EMAIL_TEMPLATE)] == [EMAIL, EMAIL]
    entry = AuditEntry.objects.get(action=resend.RESENT)
    assert (entry.actor_account, entry.target_id) == (treasurer, str(charge.pk))
    assert entry.details == {"kind": "guest_link"}


@pytest.mark.django_db
def test_two_quick_clicks_send_one_mail(link, charge, treasurer):  # noqa: F811
    client = client_for(treasurer)
    client.post(URL, {"carrec": charge.pk})
    response = client.post(URL, {"carrec": charge.pk}, follow=True)
    assert "Ja s'ha reenviat fa un moment" in unescape(response.content.decode())
    assert mails(guest_links.EMAIL_TEMPLATE).count() == 2  # el primer i un sol reenviament
    assert AuditEntry.objects.filter(action=resend.RESENT).count() == 1


@pytest.mark.django_db
def test_later_it_can_be_sent_again(link, charge, treasurer, monkeypatch):  # noqa: F811
    assert resend.resend(charge, by=treasurer) is True
    monkeypatch.setattr(resend, "QUICK", datetime.timedelta(0))
    assert resend.resend(charge, by=treasurer) is True


@pytest.mark.django_db
def test_an_expired_link_can_be_resent_but_a_revoked_one_cannot(link, charge, treasurer):  # noqa: F811
    GuestLink.objects.filter(pk=link.pk).update(expires_at=timezone.now())
    assert charge in resend.resendable()
    guest_links.revoke(link, by=SYSTEM)
    assert charge not in resend.resendable()
    with pytest.raises(ValidationError):
        resend.resend(charge, by=treasurer)
    assert mails(guest_links.EMAIL_TEMPLATE).count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize("status", ["paid", "returned", "cancelled"])
def test_only_a_charge_still_pending(link, charge, treasurer, status):  # noqa: F811
    reason = "Anul·lat (inventat)" if status == "cancelled" else ""
    Charge.objects.filter(pk=charge.pk).update(status=status, cancel_reason=reason)
    assert charge not in resend.resendable()
    with pytest.raises(ValidationError):
        resend.resend(charge, by=treasurer)
    assert mails(guest_links.EMAIL_TEMPLATE).count() == 1
    assert not AuditEntry.objects.filter(action=resend.RESENT).exists()


@pytest.mark.django_db
def test_a_charge_nobody_was_written_about_is_not_offered(charge, treasurer):  # noqa: F811
    client = client_for(treasurer)
    assert charge.concept not in main_of(client.get(URL).content.decode())
    client.post(URL, {"carrec": charge.pk})
    assert not OutgoingEmail.objects.exists()


@pytest.mark.django_db
def test_without_an_address_it_says_so_and_nothing_changes(link, charge, treasurer):  # noqa: F811
    charge.person.contact_email = ""
    charge.person.save()
    response = client_for(treasurer).post(URL, {"carrec": charge.pk}, follow=True)
    assert "no té cap correu" in response.content.decode()
    link.refresh_from_db()
    assert link.is_live() and not AuditEntry.objects.filter(action=resend.RESENT).exists()


@pytest.mark.django_db
def test_the_alternative_of_a_returned_receipt(collected, treasurer):  # noqa: F811
    first, second = collected
    returns.register_return(first, "AM04", by=treasurer)  # encara cal decidir: no és pendent
    returns.register_return(second, "AC04", by=treasurer)  # compte tancat: alternativa i mandat
    assert [c.pk for c in resend.resendable()] == [second.attempt.charge_id]
    before = mails(returns.ALTERNATIVE_TEMPLATE).get()
    assert resend.resend(second.attempt.charge, by=treasurer) is True
    again = mails(returns.ALTERNATIVE_TEMPLATE).latest("pk")
    assert (again.to_address, again.body_text) == (before.to_address, before.body_text)
    assert "/socis/pagaments/mandat/" in again.body_text  # també el mandat nou
    details = AuditEntry.objects.get(action=resend.RESENT).details
    assert details == {"kind": "alternative"}

    returns.confirm(first, returns.RETRY, by=treasurer)  # torna a la remesa: res a reenviar
    assert first.attempt.charge not in resend.resendable()


@pytest.mark.django_db
def test_the_alternative_of_a_saved_card_unless_a_payment_is_under_way(saved, fee, treasurer):  # noqa: F811
    saved.expiry_month, saved.expiry_year = 12, 2025  # inventada i caducada
    saved.save()
    checkout.charge_due_saved_cards()
    before = mails(returns.ALTERNATIVE_TEMPLATE).get()
    assert resend.resend(fee.charge, by=treasurer) is True
    again = mails(returns.ALTERNATIVE_TEMPLATE).latest("pk")
    assert (again.to_address, again.body_text) == (before.to_address, before.body_text)
    # Una transferència en espera: ja està pagant, no se li torna a demanar.
    attempt = attempts.create_attempt(fee.charge, PaymentAttempt.Method.TRANSFER)
    attempts.transition(attempt, PaymentAttempt.Status.IN_PROGRESS, by=SYSTEM)
    assert fee.charge not in resend.resendable()


@pytest.mark.django_db
def test_the_name_only_with_p4(link, charge, make_admin, monkeypatch):  # noqa: F811
    account = make_admin(R.TREASURER)
    assert "Mar Convidada" in main_of(client_for(account).get(URL).content.decode())
    RolePermission.objects.filter(role__code=R.TREASURER, permission_code="members.list").delete()
    html = main_of(client_for(account).get(URL).content.decode())
    assert charge.concept in html and "Convidada" not in html


@pytest.mark.django_db
@pytest.mark.parametrize("role", [R.SECRETARY, R.BOARD, R.PRESIDENT, R.INSTRUCTOR])
def test_without_b7_not_found(link, charge, make_admin, role):  # noqa: F811
    client = client_for(make_admin(role))
    assert client.get(URL).status_code == 404
    assert client.post(URL, {"carrec": charge.pk}).status_code == 404
    with pytest.raises(Http404):
        resend.resend(charge, by=make_admin(role))
    assert mails(guest_links.EMAIL_TEMPLATE).count() == 1


@pytest.mark.django_db
def test_the_payments_list_links_to_it_only_with_b7(make_admin):  # noqa: F811
    listing = reverse("administration:payments_list")
    assert URL in main_of(client_for(make_admin(R.TREASURER)).get(listing).content.decode())
    RolePermission.objects.filter(permission_code=resend.RESEND).delete()
    assert URL not in main_of(client_for(make_admin(R.TREASURER)).get(listing).content.decode())


class TestTwoAtOnce(CommittedDataTestCase):
    def test_two_simultaneous_resends_send_one_mail(self):
        person = Person.objects.create(
            first_name="Mar", last_name="Convidada", contact_email=EMAIL, origin="web"
        )
        charge = guest_charge(lambda *names, **data: person)
        guest_links.create(person, charge, by=SYSTEM)
        admin = Person.objects.create(first_name="Ona", last_name="Tresorera", origin="in_person")
        account = Account.objects.create_admin(admin, "tresoreria.alhora")
        AccountRole.objects.create(admin_account=account, role=Role.objects.get(code=R.TREASURER))
        results = run_together([lambda: resend.resend(charge, by=account)] * 2)
        assert sorted(results) == [False, True]
        assert mails(guest_links.EMAIL_TEMPLATE).count() == 2  # el primer i un sol reenviament
        assert GuestLink.objects.filter(charge=charge, replaced_by__isnull=True).count() == 1
