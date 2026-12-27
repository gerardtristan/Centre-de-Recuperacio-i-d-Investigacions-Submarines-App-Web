"""R18-02 (P-1112; decisió 126): «Registra un pagament a mà» a cada càrrec pendent del llistat de
pagaments i del de quotes, només amb M14 (el tresorer). L'enllaç porta a la pantalla de sempre.
Pantalles a 1280, 390 i 320 px. Només dades inventades."""

from datetime import date

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.models import Enrolment
from apps.activities.tests.helpers import an_outing
from apps.core import audit, charges
from apps.core.models import Department, Person
from apps.licences.models import Licence, LicenceType
from apps.members.models import AnnualFee
from apps.members.tests.test_roster import make_member
from apps.payments import attempts, processing
from apps.payments.models import PaymentAttempt

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
SYSTEM = audit.system("proves-e2e")
LINK = "Registra un pagament a mà"


def _data():
    """Un soci amb la quota pendent i un càrrec «a revisar» sense intent d'una persona no sòcia."""
    member = make_member(1954, "Pere", "Prova Inventat")
    fee = charges.create_charge(
        member.person, kind="fee", amount_cents=9000, concept="Quota 2027 (prova)",
        origin="members", by=SYSTEM,
    )  # fmt: skip
    AnnualFee.objects.create(
        member=member, period=2027, kind=AnnualFee.Kind.ANNUAL, charge=fee, due_on=date(2027, 1, 1)
    )
    guest = Person.objects.create(first_name="Núria", last_name="Prova Inventada", origin="guest")
    entry = charges.create_charge(
        guest, kind="fee", amount_cents=4500, concept="Entrada a la sortida (prova)",
        origin="members", by=SYSTEM,
    )  # fmt: skip
    audit.record(processing.TO_REVIEW, actor=SYSTEM, target=entry, reason="Sense cobrar (prova)")
    # Un intent fallit del mateix càrrec: surt a «Tots els intents» i el càrrec continua pendent.
    attempt = attempts.create_attempt(entry, PaymentAttempt.Method.CARD)
    attempts.transition(attempt, PaymentAttempt.Status.IN_PROGRESS, by=SYSTEM)
    attempts.transition(attempt, PaymentAttempt.Status.FAILED, by=SYSTEM)
    return fee, entry


def test_the_treasurer_opens_the_manual_payment_from_both_lists(
    page, live_server, transactional_db, review
):
    fee, entry = _data()
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:payments_list')}")
    link = page.get_by_role("link", name=LINK)
    expect(link).to_have_count(2)  # «A revisar» i «Tots els intents»: el mateix càrrec pendent
    for each in link.all():
        expect(each).to_have_attribute(
            "href", reverse("administration:treasury_manual_payment", args=[entry.pk])
        )
    review("pagaments-enllac")

    page.goto(f"{live_server.url}{reverse('administration:fees')}")
    link = page.get_by_role("link", name=LINK)
    expect(link).to_have_count(1)
    review("quotes-enllac")
    link.click()
    expect(page.get_by_role("heading", name=LINK)).to_be_visible()
    expect(page).to_have_url(
        f"{live_server.url}{reverse('administration:treasury_manual_payment', args=[fee.pk])}"
    )
    expect(page.get_by_text("Quota 2027 (prova)").first).to_be_visible()
    review("pantalla-pagament-a-ma")


def test_without_m14_neither_list_has_the_link(page, live_server, transactional_db, page_checks):
    fee, _entry = _data()
    url = reverse("administration:treasury_manual_payment", args=[fee.pk])
    page_checks.expect(404, url)  # el «no trobat» de sempre, no un 403
    # B6 i P10, sense M14 (tret a l'editor).
    administrator = make_admin(
        "administracio.prova", "administrator", without=["core.charges.record_manual"]
    )
    login_admin(page, live_server.url, administrator.login)
    for name in ("payments_list", "fees"):
        page.goto(f"{live_server.url}{reverse(f'administration:{name}')}")
        expect(page.get_by_role("heading", level=1)).to_be_visible()
        expect(page.get_by_role("link", name=LINK)).to_have_count(0)
    response = page.goto(f"{live_server.url}{url}")
    assert response.status == 404


def test_the_treasurer_opens_it_from_a_participant_and_from_a_licence(
    page, live_server, transactional_db, review
):
    """ENC-027 (MAN-38): la fila d'una inscripció i la d'una llicència amb el càrrec pendent."""
    treasurer = make_admin("tresoreria.prova", "treasurer")
    guest = Person.objects.create(first_name="Núria", last_name="Prova Inventada", origin="guest")

    def pending(kind, origin):
        return charges.create_charge(
            guest, kind=kind, amount_cents=4500, concept=f"Càrrec inventat ({origin})",
            origin=origin, by=SYSTEM,
            department=Department.objects.get(name=Department.GENERAL),
        )  # fmt: skip

    outing = an_outing(treasurer)
    enrolment = Enrolment.objects.create(
        activity=outing, person=guest, status=Enrolment.Status.PENDING_PAYMENT, channel="account",
        price_kind="non_member", price_cents=4500, charge=pending("enrolment", "activities"),
        created_at=timezone.now(),
    )  # fmt: skip
    annual = LicenceType.objects.create(
        name="Anual (inventada)", category="amateur", validity_rule="calendar_year"
    )
    licence = Licence.objects.create(
        person=guest, licence_type=annual, status=Licence.Status.REQUESTED, origin="club",
        validity_rule=annual.validity_rule, price_kind="member", price_cents=4500,
        starts_on=date(2027, 1, 1), expires_on=date(2027, 12, 31),
        charge=pending("licence", "licences"),
    )  # fmt: skip
    login_admin(page, live_server.url, treasurer.login)
    participants = reverse("administration:activity_participants", args=[outing.pk])
    for path, row, name in (
        (participants, enrolment, "participants-enllac"),
        (reverse("administration:licences"), licence, "llicencies-enllac"),
    ):
        page.goto(f"{live_server.url}{path}")
        link = page.get_by_role("link", name=LINK)
        expect(link).to_have_count(1)
        review(name)
        link.click()
        manual = reverse("administration:treasury_manual_payment", args=[row.charge_id])
        expect(page).to_have_url(f"{live_server.url}{manual}")
        expect(page.get_by_role("heading", name=LINK)).to_be_visible()
