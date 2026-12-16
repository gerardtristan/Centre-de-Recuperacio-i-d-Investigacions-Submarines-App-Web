"""T-DX-251 (auditoria T-DX-220, P2 «Formularis»): els formularis públics tenen una sola amplada, la
de l'entrada (`cos-estret`, centrat): fer-se soci, contacte i butlletí, com /entrar/ i l'alta."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Setting
from apps.website import contact, newsletter

pytestmark = pytest.mark.e2e

BOX_JS = (
    "m => { const r = m.getBoundingClientRect(); return [r.left, innerWidth - r.right, r.width]; }"
)


@pytest.mark.parametrize(
    "name",
    ["members:join", "website:contact", "website:newsletter", "accounts:login"],
    ids=["fer-se-soci", "contacte", "butlleti", "entrar"],
)
def test_public_forms_share_the_login_width(name, page, live_server, texts, review):
    # el contacte i el butlletí són darrere del seu interruptor, apagat per defecte
    Setting.objects.filter(key__in=[contact.ENABLED, newsletter.ENABLED]).update(initial_value=True)
    page.goto(f"{live_server.url}{reverse(name)}")
    main = page.locator("main#contingut")
    expect(main).to_have_class(re.compile(r"\bcos-estret\b"))
    left, right, width = main.evaluate(BOX_JS)
    assert width <= 28 * 16 + 1, width  # --amplada-estreta, 28rem
    assert abs(left - right) <= 2, (left, right)  # centrat, com /entrar/
    review(name.split(":")[1])
