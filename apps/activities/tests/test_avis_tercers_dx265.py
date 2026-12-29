"""L'avís de l'RGPD, art. 14, al primer correu de la inscripció (T-DX-265; P-944, opció B;
decisió 120): convidat i taulell, sí, i només al primer; el soci que s'inscriu amb el seu compte,
no. Només dades inventades."""

import pytest
from django.conf import settings

from apps.activities import cancellation, enrolment, guests, notifications
from apps.activities.models import Enrolment
from apps.core.models import LegalText, OutgoingEmail, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from conftest import send_new_invitations

from .helpers import BEFORE_DEADLINE, POLICY_PUBLISHED, a_member, an_open_outing
from .test_guests import data

pytestmark = pytest.mark.django_db
NOW = BEFORE_DEADLINE
POLICY_URL = settings.PUBLIC_SITE_URL + "/politica-de-privacitat/"
OPENING = "Protecció de dades: el responsable de les teves dades és el C.R.I.S."


@pytest.fixture
def manager(make_admin):  # noqa: F811
    LegalText.objects.create(
        kind="privacy", version=1, content="Política inventada.", published_at=POLICY_PUBLISHED
    )
    return make_admin(Role.Code.COURSES_MANAGER)


def with_notice():
    return [e.template for e in OutgoingEmail.objects.order_by("pk") if OPENING in e.body_text]


def test_a_web_guest_gets_the_notice_on_the_payment_link(manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    guests.enrol_guest(outing, data(), now=NOW)
    body = OutgoingEmail.objects.get(template="enllac-convidat").body_text
    assert OPENING in body and body.endswith(f"{POLICY_URL}\n")


def test_at_the_desk_only_the_first_email_has_the_notice(manager):
    outing = an_open_outing(
        manager,
        open_to_non_members=True,
        price_member_cents=0,
        price_non_member_cents=0,
        price_override_note="Gratuïta (prova inventada).",
    )
    row = guests.enrol_guest(outing, data(), by=manager, now=NOW)
    assert (row.channel, row.status) == (Enrolment.Channel.DESK, Enrolment.Status.CONFIRMED)
    send_new_invitations()
    cancellation.cancel_enrolment(row, by=manager, reason="No pot venir.", now=NOW)
    sent = list(OutgoingEmail.objects.order_by("pk").values_list("template", flat=True))
    invitation = "invitacio-no-soci"  # ENC-140: també la invitació per crear el compte
    assert sent == [notifications.CONFIRMED, invitation, notifications.CANCELLED]
    assert with_notice() == [notifications.CONFIRMED]


def test_a_member_enrolling_with_the_own_account_gets_no_notice(manager):
    account = a_member()
    Person.objects.filter(pk=account.person_id).update(contact_email="soci@example.org")
    account.person.refresh_from_db()
    outing = an_open_outing(manager)
    enrolment.enrol(
        outing, account.person, channel=Enrolment.Channel.ACCOUNT, actor=account, now=NOW
    )
    assert OutgoingEmail.objects.filter(template=notifications.PAYMENT).exists()
    assert with_notice() == []
