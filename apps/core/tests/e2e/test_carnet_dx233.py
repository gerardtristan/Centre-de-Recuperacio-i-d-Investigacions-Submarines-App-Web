"""T-DX-233 (P1-4 de l'auditoria T-DX-220, 7.1-c): la pàgina del carnet del soci.

«Les meves quotes» és un enllaç de l'amplada del seu text, no de tota la columna; «Desa com a PDF»
va dins d'una secció amb títol, com «Has perdut el carnet o el mòbil?»; i «Mostra el QR» hi surt
una sola vegada (el botó del carnet). Només dades inventades.
"""

import pytest
from playwright.sync_api import expect

from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


def test_card_page_links_pdf_section_and_one_show_qr(page, live_server, builder, member, review):
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/socis/carnet/")
    review("carnet")
    for width in (1280, 390):
        page.set_viewport_size({"width": width, "height": 900})
        page.reload()
        fees = page.get_by_role("main").get_by_role("link", name="Les meves quotes")
        box = fees.bounding_box()
        column = fees.locator("xpath=..").bounding_box()
        assert box["width"] < column["width"] / 2, (width, box, column)
        assert box["height"] >= 44
        section = page.get_by_role("region", name="Desa'l o imprimeix-lo")
        expect(section.get_by_role("button", name="Desa com a PDF")).to_be_visible()
        expect(page.get_by_text("Mostra el QR", exact=True)).to_have_count(1)
