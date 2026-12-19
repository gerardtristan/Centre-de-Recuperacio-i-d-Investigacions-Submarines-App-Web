"""Resolució d'una sol·licitud d'ajut al navegador (T-M09A-20b; P-M09A-E; AJ5 i AJ12): el tresorer
la marca concedida amb l'import, la data i la resolució (un PDF inventat), veu l'avís si és més
del demanat (CA-M09A-07) i l'enllaç per descarregar-la. Pantalles a 1280, 390 i 320 px. Dades
inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.grants.models import GrantCall

from .conftest import login_admin, make_admin
from .test_accions_sollicitud_ajut import _submitted

pytestmark = pytest.mark.e2e
PDF = b"%PDF-1.7\n%resolucio inventada\n"


def test_the_treasurer_grants_an_application_with_the_resolution(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresorer.prova", "treasurer")
    call = GrantCall.objects.create(
        body="Diputació Inventada", name="Medi marí", edition_label="2027", created_by=treasurer,
        max_resolution_days=90,
    )  # fmt: skip
    application = _submitted(call, treasurer)
    login_admin(page, live_server.url, "tresorer.prova")
    page.goto(live_server.url + reverse("administration:grant_application", args=[application.pk]))
    page.get_by_label("Import concedit").fill("3500")
    page.locator("#concedida-resolved_on").fill("2027-06-01")
    page.locator("#concedida-resolution").set_input_files(
        files=[{"name": "resolucio.pdf", "mimeType": "application/pdf", "buffer": PDF}]
    )
    review("fitxa-sollicitud-resolucio")
    page.get_by_role("button", name="Marca-la concedida").click()
    expect(page.get_by_text("L'import concedit és més alt que el demanat.")).to_be_visible()
    expect(page.get_by_role("link", name="Descarrega la resolució")).to_be_visible()
    review("fitxa-sollicitud-concedida-amb-resolucio")
