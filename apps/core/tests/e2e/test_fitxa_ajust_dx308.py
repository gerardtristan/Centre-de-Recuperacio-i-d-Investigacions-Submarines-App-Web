"""T-DX-308 (auditoria T-DX-220, CF3e): la fitxa d'un ajust és de la família «Fitxes» (design-system
§0): `cos-compte` sense `cos-ample`, i la capçalera comuna amb l'apartat i el nom del valor. La clau
només surt plegada a «Detalls tècnics» (P1-2a). Dades inventades."""

import re

import pytest
from playwright.sync_api import expect

from apps.core.models import Setting

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e

KEY = "payments.bizum_ui_timeout_minutes"
LABEL = "Minuts que la pantalla espera la confirmació d'un Bizum"


def test_a_setting_is_a_card_with_the_common_header(page, live_server, review):
    Setting.objects.get_or_create(
        key=KEY,
        defaults={"module": "payments", "value_type": "integer", "initial_value": 15,
                  "min_value": 5, "max_value": 30},
    )  # fmt: skip
    login_admin(page, live_server.url, make_admin("admin.prova", "administrator").login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de pagaments").click()
    page.get_by_role("link", name=f"Canvia: {LABEL}").click()
    main = page.locator("main")
    expect(main).to_have_class(re.compile(r"\bcos-compte\b"))
    expect(main).not_to_have_class(re.compile(r"\bcos-ample\b"))
    header = main.locator("header.capcalera-pagina")
    expect(header.get_by_role("heading", level=1)).to_have_text(LABEL)
    expect(header.get_by_role("link", name="Ajustos de pagaments")).to_be_visible()
    expect(main.get_by_text(KEY)).not_to_be_visible()  # plegada a «Detalls tècnics»
    review("fitxa-ajust")
