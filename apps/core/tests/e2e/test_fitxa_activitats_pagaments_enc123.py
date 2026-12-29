"""ENC-123 (P-1275 B, decisió 135): «Activitats» i «Pagaments» a la fitxa del soci, al navegador: la
línia plegada, «Carrega'n més», els enllaços i, per a la secretaria, cap de les dues. Només dades
inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import a_place, outing_data
from apps.members.models import LicenceRecord
from apps.payments import attempts
from apps.payments.models import PaymentAttempt
from apps.payments.tests.test_payments_list import SYSTEM, fee, in_progress

from .conftest import login_admin, make_admin
from .test_fitxa_seccions_enc123 import rows

pytestmark = pytest.mark.e2e


@pytest.fixture
def busy(member):
    """Vuit inscripcions (una de cancel·lada i una de caducada, P-1276 B), set intents de pagament
    i una llicència cancel·lada."""
    place = a_place(make_admin("activitats.seccions", "courses_manager"), prices=None)
    titles = ("Medes, dues immersions", "Neteja de fons", "Nocturna", "Apnea", "Cala", "Illes")
    for n, title in enumerate(titles):
        day = datetime.date(2027, 6, 14) - datetime.timedelta(30 * n)
        outing = outing_data(place, title=title, starts_on=day, ends_on=day, status="open")
        Enrolment.objects.create(
            activity=Activity.objects.create(**outing), person=member.person, channel="account",
            status="pending_payment" if n == 1 else "confirmed", price_kind="member",
            price_cents=4500, created_at=timezone.now(),
        )  # fmt: skip
        charge = fee(member.person, f"{title} (prova)", 4500)
        if n == 5:
            failed = in_progress(charge)
            attempts.transition(failed, "failed", by=SYSTEM)
        attempts.transition(in_progress(charge, PaymentAttempt.Method.BIZUM), "paid", by=SYSTEM)
    for status, title in (("cancelled", "Curs deixat"), ("expired", "Curs sense pagar")):
        day = datetime.date(2027, 7, 1)
        outing = outing_data(place, title=title, starts_on=day, ends_on=day, status="open")
        Enrolment.objects.create(
            activity=Activity.objects.create(**outing), person=member.person, channel="account",
            status=status, price_kind="member", price_cents=4500, created_at=timezone.now(),
            cancelled_reason="Motiu privat inventat",
        )  # fmt: skip
    LicenceRecord.objects.create(
        member=member, licence_type="Aficionat (any natural)", source="manual",
        issued_on=datetime.date(2026, 1, 1), expires_on=datetime.date(2099, 12, 31),
        cancelled_on=datetime.date(2026, 2, 1),
    )  # fmt: skip
    return member


def test_activities_and_payments(page, live_server, busy, review):
    login_admin(page, live_server.url, make_admin("tresoreria.seccions", "treasurer").login)
    page.goto(f"{live_server.url}{reverse('administration:member_detail', args=[busy.pk])}")
    line = page.locator("#activitats .seccio-resum")
    expect(line).to_contain_text("Medes, dues immersions")
    expect(line).to_contain_text("7 més")
    expect(page.locator("#pagaments .seccio-resum")).to_contain_text("Bizum")
    review("fitxa-activitats-i-pagaments-plegades")
    for key, total in (("activitats", 8), ("pagaments", 7)):
        page.locator(f"#{key} > summary").focus()
        page.keyboard.press("Enter")
        expect(rows(page, key)).to_have_count(5)
        page.locator(f"#{key}-mes").click()
        expect(rows(page, key)).to_have_count(total)
    expect(page.get_by_role("row", name="Curs deixat")).to_contain_text("Cancel·lada")
    expect(page.get_by_role("row", name="Curs sense pagar")).to_contain_text("Caducada")
    expect(page.get_by_text("Motiu privat inventat")).to_have_count(0)
    review("fitxa-activitats-i-pagaments")
    page.locator("#pagaments").get_by_role("link", name="Medes, dues immersions").click()
    expect(page.get_by_role("heading", level=1)).to_contain_text("Medes, dues immersions")


def test_the_secretary_sees_neither_but_the_cancelled_licence_is_marked(
    page, live_server, busy, secretary, review
):
    login_admin(page, live_server.url, secretary.login)
    detail = reverse("administration:member_detail", args=[busy.pk])
    page.goto(f"{live_server.url}{detail}?obre=llicencia")
    expect(page.locator("#llicencia tbody")).to_contain_text("Cancel·lada el 01/02/2026")
    expect(page.locator("#activitats")).to_have_count(0)
    expect(page.locator("#pagaments")).to_have_count(0)
    review("fitxa-llicencia-cancellada")
