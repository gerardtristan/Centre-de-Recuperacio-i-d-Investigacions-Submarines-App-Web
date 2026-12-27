"""ENC-123 (decisió 134, lot A): les seccions plegades de la fitxa del soci, al navegador. La
línia plegada diu l'estat i s'obren amb el teclat. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.core import audit
from apps.members import fees
from apps.members.models import LicenceRecord, MemberStatusChange

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


@pytest.fixture
def full_file(member):
    """Set quotes, dues llicències i un historial de dues entrades."""
    by = audit.system("e2e-enc123")
    year = timezone.localdate().year
    for n in range(2, 9):
        fees.issue_annual_fee(member, period=year - n, due_on=datetime.date(year - n, 5, 12), by=by)
    for name, days in (("Aficionat (any natural)", 5), ("Aficionat (antiga)", -360)):
        LicenceRecord.objects.create(
            member=member, licence_type=name, source="manual",
            issued_on=timezone.localdate() - datetime.timedelta(400),
            expires_on=timezone.localdate() + datetime.timedelta(days),
        )  # fmt: skip
    MemberStatusChange.objects.create(
        member=member, from_status="pending", to_status=member.status,
        from_type=member.type, to_type=member.type, effective_on=datetime.date(2025, 9, 1),
    )  # fmt: skip
    return member


def rows(page, key="quotes"):
    return page.locator(f"#{key} tbody th[scope=row]")


def test_folded_sections_open_with_the_keyboard(page, live_server, full_file, review):
    admin = make_admin("fitxa.seccions", "secretary", "treasurer")
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:member_detail', args=[full_file.pk])}")
    expect(page.locator(".seccio-plegable[open]")).to_have_count(0)
    expect(page.locator("#quotes .seccio-resum")).to_contain_text("sense pagar")
    review("fitxa-plegada")
    page.locator("#quotes > summary").focus()
    page.keyboard.press("Enter")
    expect(rows(page).first).to_be_visible()
    page.locator("#llicencia > summary").click()
    page.locator("#historial > summary").click()
    review("fitxa-seccions-obertes")
