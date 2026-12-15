"""Missatges de contacte bloquejats i termini de les dades bloquejades (decisió 115; T-M07-48) al
navegador: l'administrador hi entra des de «Dades bloquejades», consulta un missatge escrivint el
motiu només amb el teclat i veu l'apartat d'ajustos de la base comuna. Pantalles a 1280, 390 i
320 px. Dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.core.models import AuditEntry, LegalText
from apps.website import contact
from apps.website.models import ContactMessage, ContactReason

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_administrator_consults_a_blocked_contact_message(
    page, live_server, transactional_db, review
):
    privacy, _ = LegalText.objects.get_or_create(
        kind="privacy", version=1, defaults={"content": "Política inventada"}
    )
    finished = timezone.now() - datetime.timedelta(days=500)
    message = ContactMessage.objects.create(
        reason=ContactReason.objects.get(name="Quotes"), name="Laia Inventada",
        email="visitant.inventat@example.org", body="Quan es paga la quota d'enguany?",
        privacy_text=privacy, status="answered", answer="Al març (resposta inventada).",
        finished_at=finished,
    )  # fmt: skip
    # created_at és auto_now_add: s'endarrereix a part perquè la captura sigui versemblant
    ContactMessage.objects.filter(pk=message.pk).update(
        created_at=finished - datetime.timedelta(days=3)
    )
    admin = make_admin("administracio.prova", "administrator")
    login_admin(page, live_server.url, admin.login)

    page.goto(f"{live_server.url}{reverse('administration:locked_data')}")
    # T-DX-214: el menú també hi porta; aquí, l'enllaç de la pàgina.
    page.get_by_role("main").get_by_role("link", name="Missatges de contacte bloquejats").click()
    expect(page.get_by_role("heading", name="Missatges de contacte bloquejats")).to_be_visible()
    expect(page.get_by_text("Laia Inventada")).to_have_count(0)
    review("llista")

    page.get_by_role("link", name="Consulta: Quotes").click()
    expect(page.get_by_text("Quan es paga")).to_have_count(0)
    review("abans-del-motiu")

    page.get_by_label("Motiu de la consulta").focus()
    page.keyboard.type("Reclamació a l'APDCAT (prova inventada)")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.get_by_text("Consulta registrada.")).to_be_visible()
    expect(page.get_by_text("Laia Inventada")).to_be_visible()
    review("consultat")
    assert AuditEntry.objects.filter(action=contact.ACTION_BLOCKED_VIEWED).count() == 1

    page.goto(f"{live_server.url}{reverse('administration:settings_section', args=['core'])}")
    expect(page.get_by_role("heading", name="Ajustos de la base comuna")).to_be_visible()
    name = "Anys que es conserven les dades bloquejades dels registres econòmics"
    expect(page.get_by_role("rowheader", name=name)).to_be_visible()
    review("ajustos-base-comuna")
