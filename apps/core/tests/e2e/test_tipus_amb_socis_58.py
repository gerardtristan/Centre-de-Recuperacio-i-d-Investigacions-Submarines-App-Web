"""T-M01-58 (P-375, decisió 115): canviar l'edat mínima d'un tipus amb socis passa pel pas de
confirmació amb el resum dels afectats i una nota. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import AuditEntry
from apps.members import types
from apps.members.models import MembershipType
from apps.members.tests.test_member_requests import make_member

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_a_type_with_members_confirms_the_new_minimum_age(
    page, live_server, transactional_db, review
):
    admin = make_admin("administracio.prova", "administrator")
    make_member("Inventada", type_code="full")
    make_member("Ficticia", type_code="full", status="pending")
    full = MembershipType.objects.get(code="full")
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:membership_type_edit', args=[full.pk])}")
    review("edicio")

    page.get_by_label("Edat mínima").fill("16")
    page.get_by_role("button", name="Desa el tipus").click()
    expect(page.get_by_role("heading", name="Revisa el canvi")).to_be_visible()
    expect(page.get_by_text("14 → 16")).to_be_visible()
    review("confirmacio")

    page.get_by_role("button", name="Desa el canvi").click()  # sense nota: no es desa
    expect(page.get_by_role("heading", name="Revisa el canvi")).to_be_visible()
    page.get_by_label("Nota").fill("Acord inventat de la junta")
    page.get_by_label("He revisat a quants socis afecta el canvi").check()
    page.get_by_role("button", name="Desa el canvi").click()
    expect(page.get_by_text("Tipus desat. El canvi queda al registre.")).to_be_visible()
    entry = AuditEntry.objects.get(action=types.CHANGED)
    assert (entry.old_value, entry.new_value, entry.reason) == (
        14,
        16,
        "Acord inventat de la junta",
    )
