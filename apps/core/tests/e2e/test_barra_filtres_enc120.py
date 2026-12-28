"""ENC-120 (retoc): a 1280 px, «Filtra» no queda sol en una línia i cap desplegable de la barra
talla les seves opcions. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import LegalText, Setting
from apps.website import newsletter

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
BUTTON_ALONE_JS = """() => {
  const button = document.querySelector('#llistat-filtra').getBoundingClientRect();
  const fields = '#llistat-form .camp, #llistat-form .casella';
  return ![...document.querySelectorAll(fields)].some(node => {
    const field = node.getBoundingClientRect();
    return field.top < button.bottom && field.bottom > button.top;
  });
}"""
CLIPPED_JS = """() => [...document.querySelectorAll('#llistat-form select')].filter(select => {
  const width = select.offsetWidth;
  select.style.width = 'max-content';
  const needed = select.offsetWidth;
  select.style.width = '';
  return width < needed;
}).map(select => select.name)"""


@pytest.mark.parametrize("route", ["non_members", "website_subscribers"])
def test_the_filter_bar_fits_its_button_and_its_options(
    page, live_server, transactional_db, review, route
):
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)  # els subscriptors
    text = LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")
    newsletter.subscribe("pendent@example.org", legal_text=text)
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse(f'administration:{route}')}")
    expect(page.get_by_role("button", name="Filtra")).to_be_visible()
    assert page.evaluate(BUTTON_ALONE_JS) is False
    assert page.evaluate(CLIPPED_JS) == []
    review("barra")
