"""ENC-140 (a) (decisió 134, resposta 4): qui no és soci i s'inscriu rep sola la invitació per crear
el compte. El número de cada prova és el del criteri. Només dades inventades."""

import datetime
import html
import re
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from procrastinate.contrib.django.models import ProcrastinateJob

from apps.accounts import invitations, tasks
from apps.accounts.models import Account, AccountInvitation
from apps.accounts.security import AREA_ADMIN
from apps.activities import guests
from apps.activities.models import Enrolment
from apps.core import business_settings, mail
from apps.core.models import LegalText, OutgoingEmail, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.models import Member
from conftest import PASSWORD, CommittedDataTestCase, run_together, send_new_invitations

from .helpers import POLICY_PUBLISHED, a_member, an_open_outing, at_the_desk, desk_url
from .test_enrolment import _committed_manager
from .test_guests import EMAIL, data

BORN = datetime.date(1990, 5, 1)
TEMPLATE = invitations.NON_MEMBER_TEMPLATE


@pytest.fixture
def manager(make_admin):  # noqa: F811
    LegalText.objects.create(
        kind="privacy", version=1, content="Política inventada.", published_at=POLICY_PUBLISHED
    )
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def outing(manager):
    return an_open_outing(manager, open_to_non_members=True)


def a_guest(**fields):
    fields = {
        "first_name": "Nil",
        "last_name": "Inventat",
        "contact_email": EMAIL,
        "birth_date": BORN,
        **fields,
    }
    return Person.objects.create(origin="guest", **fields)


def five_weeks_later():
    past = timezone.now() - datetime.timedelta(weeks=5)
    AccountInvitation.objects.update(created_at=past, expires_at=past + invitations.VALIDITY)


def sent(to=EMAIL):
    send_new_invitations()
    return OutgoingEmail.objects.filter(template=TEMPLATE, to_address=to)


@pytest.mark.django_db
def test_1_two_activities_the_same_day_send_one_invitation(manager, outing):
    row = guests.enrol_guest(outing, data(), by=manager)
    assert sent().count() == 1
    other = an_open_outing(manager, title="Una altra", open_to_non_members=True)
    guests.enrol_existing(other, row.person_id, by=manager)
    third = an_open_outing(manager, title="La tercera", open_to_non_members=True)
    guests.enrol_guest(third, data(), by=manager)  # sense cercar-la: una persona nova (RN-07)

    assert Enrolment.objects.count() == 3
    email = sent().get()
    assert AccountInvitation.objects.count() == 1
    text = f"{email.subject} {email.body_text}"
    assert "/compte/invitacio/" in text and "soci" not in text.lower()
    assert "Mar" not in text and "Convidada" not in text


@pytest.mark.django_db
def test_p_1288_once_the_last_one_has_expired_a_new_enrolment_sends_another(manager, outing):
    """P-1288 B (decisió 137): mai dues de vigents alhora."""
    person = a_guest()
    invitations.create(person)
    guests.enrol_existing(outing, person.pk, by=manager)
    assert not sent().exists()  # la primera encara val
    five_weeks_later()
    other = an_open_outing(manager, title="Una altra", open_to_non_members=True)
    guests.enrol_existing(other, person.pk, by=manager)
    third = an_open_outing(manager, title="La tercera", open_to_non_members=True)
    guests.enrol_existing(third, person.pk, by=manager)
    assert sent().count() == 1
    now = timezone.now()
    live = AccountInvitation.objects.filter(invalidated_at=None, used_at=None, expires_at__gt=now)
    assert live.count() == 1 and AccountInvitation.objects.count() == 2


@pytest.mark.django_db
@pytest.mark.parametrize("field", ["invalidated_at", "used_at"])
def test_p_1288_one_no_longer_good_counts_until_its_date(manager, outing, field):
    person = a_guest()
    invitations.create(person)
    AccountInvitation.objects.update(**{field: timezone.now()})
    guests.enrol_existing(outing, person.pk, by=manager)
    assert not sent().exists()


@pytest.mark.django_db
def test_p_1288_the_exclusions_are_the_same_after_it_expires(manager, outing):
    born = timezone.localdate() - datetime.timedelta(days=365 * 10)
    child, shared, with_account = (a_guest(first_name=n) for n in ("Ona", "Berta", "Cesc"))
    for person in (child, shared, with_account):
        invitations.create(person)
    five_weeks_later()
    Person.objects.filter(pk=child.pk).update(contact_email="ona@example.org", birth_date=born)
    Person.objects.filter(pk=with_account.pk).update(contact_email="cesc@example.org")
    Account.objects.create_personal(with_account, "cesc@example.org", PASSWORD)
    a_guest(first_name="Un altre")  # el mateix correu que la Berta
    for person in (child, shared, with_account):
        tasks.invite_new(person.pk)
    assert not OutgoingEmail.objects.filter(template=TEMPLATE).exists()


class TestAtTheSameTime(CommittedDataTestCase):
    def test_1_two_requests_at_once_send_one_invitation(self):
        LegalText.objects.create(
            kind="privacy", version=1, content="Política inventada.", published_at=POLICY_PUBLISHED
        )
        manager = _committed_manager()
        outings = [
            an_open_outing(manager, title=f"Sortida {n}", open_to_non_members=True)
            for n in range(2)
        ]
        person = a_guest()
        run_together(
            [
                lambda: guests.enrol_existing(outings[0], person.pk, by=manager),
                lambda: guests.enrol_existing(outings[1], person.pk, by=manager),
            ]
        )
        assert Enrolment.objects.count() == 2
        run_together([lambda: tasks.invite_new(person.pk)] * 4)
        assert sent().count() == 1
        five_weeks_later()  # P-1288 B: caducada, quatre feines alhora n'envien una altra, no quatre
        run_together([lambda: tasks.invite_new(person.pk)] * 4)
        assert sent().count() == 2


@pytest.mark.django_db
def test_2_under_14_or_without_email_nothing_is_sent(manager, outing):
    child = data(
        birth_date=timezone.localdate() - datetime.timedelta(days=365 * 10),
        guardian_name="Tutora Inventada",
        guardian_email="tutora@example.org",
        guardian_phone="600000000",
        guardian_authorised=True,
    )
    row = guests.enrol_guest(outing, child, by=manager)
    nobody = a_guest(contact_email="")
    guests.enrol_existing(outing, nobody.pk, by=manager)
    send_new_invitations()
    assert not AccountInvitation.objects.exists()
    assert not OutgoingEmail.objects.filter(template=TEMPLATE).exists()
    assert "14 anys" in invitations.account_status(row.person).reason
    assert "cap correu" in invitations.account_status(nobody).reason


@pytest.mark.django_db
def test_3_an_email_with_an_account_gets_none_and_the_screen_says_the_same(
    login_as, manager, outing
):
    Account.objects.create_personal(a_guest(contact_email="titular@example.org"), EMAIL, PASSWORD)
    client = login_as(manager, AREA_ADMIN)
    pages = []
    for email in (EMAIL, "lliure@example.org"):
        assert at_the_desk(client, outing, **data(contact_email=email)).status_code == 303
        response = client.get(desk_url(outing))
        pages.append(re.findall(r'role="status">([^<]+)<', response.content.decode()))
    assert pages[0] == pages[1] != []
    assert not sent().exists() and sent("lliure@example.org").count() == 1
    assert Account.objects.filter(kind=Account.Kind.PERSONAL).count() == 1


@pytest.mark.django_db
def test_4_the_new_account_finds_the_enrolment_and_the_pending_payment(client, manager, outing):
    row = guests.enrol_guest(outing, data(), by=manager)
    token = re.search(r"/compte/invitacio/([^/\s]+)/", sent().get().body_text).group(1)
    client.get(reverse("accounts:invitation_link", args=[token]))
    passwords = {"new_password1": PASSWORD, "new_password2": PASSWORD}
    assert client.post(reverse("accounts:invitation"), passwords).context["state"] == "done"
    client.post(reverse("accounts:login"), {"login": EMAIL, "password": PASSWORD})

    pay = reverse("payments:charge", args=[row.charge_id])
    page = html.unescape(client.get(reverse("activities:mine")).content.decode())
    assert outing.title in page and pay in page
    assert client.get(pay).status_code == 200


@pytest.mark.django_db
def test_switched_off_or_a_member_nothing_changes(manager, outing, make_admin):  # noqa: F811
    member = a_member(account=False)
    Person.objects.filter(pk=member.pk).update(contact_email="soci@example.org")
    guests.enrol_existing(outing, member.pk, by=manager)
    business_settings.change(invitations.SWITCH, False, make_admin(Role.Code.ADMINISTRATOR))
    guests.enrol_guest(outing, data(), by=manager)
    send_new_invitations()
    assert not AccountInvitation.objects.exists()


@pytest.mark.django_db
def test_an_enrolment_that_fails_or_is_undone_sends_nothing(manager, outing):
    person = a_guest()
    guests.enrol_existing(outing, person.pk, by=manager)
    ProcrastinateJob.objects.all().delete()
    OutgoingEmail.objects.all().delete()
    AccountInvitation.objects.all().delete()
    with pytest.raises(ValidationError):  # ja hi és
        guests.enrol_existing(outing, person.pk, by=manager)
    with pytest.raises(RuntimeError), transaction.atomic():
        guests.enrol_guest(outing, data(contact_email="x@example.org"), by=manager)
        raise RuntimeError
    send_new_invitations()
    assert not OutgoingEmail.objects.exists() and not AccountInvitation.objects.exists()


# --- Revisió de la PR #1213 -------------------------------------------------------------------


@pytest.mark.django_db
def test_the_email_of_another_active_person_is_never_invited(manager, outing):
    """La Berta, sòcia sense compte, s'apunta al taulell com si fos nova: el seu correu quedaria
    lligat a la persona nova, i perdria la campanya i el mandat."""
    berta = a_member(account=False)
    Person.objects.filter(pk=berta.pk).update(contact_email=EMAIL)
    row = guests.enrol_guest(outing, data(), by=manager)
    assert not sent().exists() and not AccountInvitation.objects.exists()
    reason = invitations.account_status(row.person).reason
    assert reason.startswith("Aquest correu no serveix per crear el compte. Si també")


@pytest.mark.django_db
def test_a_child_under_14_with_the_same_email_does_not_count(manager, outing):
    """No pot tenir compte (RN-M01-87): el correu és del pare o la mare que s'inscriu."""
    born = timezone.localdate() - datetime.timedelta(days=365 * 10)
    a_guest(first_name="Ona", birth_date=born)
    guests.enrol_guest(outing, data(), by=manager)
    assert sent().count() == 1


@pytest.mark.django_db
def test_a_minor_with_the_email_of_the_guardian_gets_none(manager, outing):
    """De 14 a 17 anys cal un correu propi: el representant no rep mai l'enllaç (Q-012)."""
    born = timezone.localdate() - datetime.timedelta(days=365 * 15)
    minor = a_guest(birth_date=born)
    assert not invitations.account_status(minor).reason
    with mock.patch.object(mail, "_recipient", lambda p: p.contact_email or EMAIL):
        guests.enrol_existing(outing, minor.pk, by=manager)
        assert not sent().exists()
        assert "cal un altre" in invitations.account_status(minor).reason


@pytest.mark.django_db
def test_an_administrator_without_personal_account_gets_none(manager, outing, make_admin):  # noqa: F811
    """P-1118: la mateixa exclusió que en tornar-la a enviar."""
    person = make_admin(Role.Code.SECRETARY).person
    Person.objects.filter(pk=person.pk).update(contact_email=EMAIL, birth_date=BORN)
    guests.enrol_existing(outing, person.pk, by=manager)
    assert not sent().exists()


@pytest.mark.django_db
@pytest.mark.parametrize("status", Member.Status.values)
def test_only_a_former_member_gets_it(manager, outing, status):
    person = a_member(account=False)
    Person.objects.filter(pk=person.pk).update(contact_email=EMAIL, birth_date=BORN)
    Member.objects.filter(person=person).update(status=status)
    guests.enrol_existing(outing, person.pk, by=manager)
    assert sent().count() == (status == Member.Status.LEFT)


@pytest.mark.django_db
def test_the_invitation_goes_to_the_email_saved_now(manager):
    old = a_guest()
    Person.objects.filter(pk=old.pk).update(contact_email="nova@example.org")
    assert invitations.send(old, by=manager)
    assert not sent().exists() and sent("nova@example.org").count() == 1
    assert not invitations.link_for(old, to=EMAIL, after="/", by=manager)
