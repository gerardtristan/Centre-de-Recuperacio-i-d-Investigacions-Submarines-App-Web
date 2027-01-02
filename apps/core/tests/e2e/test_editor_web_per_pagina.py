"""Abast «per pàgina» de l'editor de la web (T-M07-26b; addenda 106, CA-M07-29): l'administrador
assigna una pàgina des de «Qui l'edita» amb el resum, la nota, el codi TOTP i la casella; el
compte «per pàgina» només veu la seva a la llista, sense «Pàgina nova», i una altra és «no
trobat». Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import re

import pyotp
import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.core.models import RolePermission, Setting
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.website import pages
from apps.website.models import PageEditor

from .conftest import TOTP_KEY, login_admin, make_admin

pytestmark = pytest.mark.e2e


def _setup():
    admin = make_admin("administracio.prova", "administrator")
    RolePermission.objects.filter(
        role__code="communications_manager",
        permission_code__in=["website.pages", "website.publish"],
    ).update(scope=SCOPE_OWN_PAGES)
    scoped = make_admin("comunicacio.prova", "communications_manager")
    mine = pages.save_page(None, actor=admin, slug="seccio-inventada", title="Secció inventada")[0]
    other = pages.save_page(None, actor=admin, slug="altra-inventada", title="Altra inventada")[0]
    return admin, scoped, mine, other


def test_the_administrator_assigns_a_page(page, live_server, transactional_db, review):
    admin, scoped, mine, _other = _setup()
    login_admin(page, live_server.url, admin.login)
    expect(page.locator("#barra-lateral")).to_be_visible()  # l'entrada ha acabat
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    review("qui-edita-llista")
    page.get_by_role("link", name=re.compile(r"^Qui l'edita\W+Secció inventada$")).click()
    expect(page.get_by_role("heading", name="Qui edita «Secció inventada»")).to_be_visible()
    page.get_by_label("Assigna-la a").select_option(label="comunicacio.prova")
    page.get_by_role("button", name="Mostra el resum").click()
    expect(page.get_by_text("1 compte afectat")).to_be_visible()
    review("qui-edita-resum")

    page.get_by_label("Nota").fill("Porta la secció (inventat)")
    page.get_by_label("El teu codi TOTP").fill(
        pyotp.TOTP(TOTP_KEY).at(timezone.now(), counter_offset=1)
    )
    page.get_by_label("He revisat el resum i el compte afectat").check()
    page.get_by_role("button", name="Assigna la pàgina").click()
    expect(page.get_by_text("Canvi desat.")).to_be_visible()
    expect(page.get_by_role("cell", name="comunicacio.prova")).to_be_visible()
    assert PageEditor.objects.get(page=mine).account == scoped
    review("qui-edita-desat")


def test_the_scoped_account_sees_only_its_page(
    page, live_server, transactional_db, review, page_checks
):
    admin, scoped, mine, other = _setup()
    PageEditor.objects.create(page=mine, account=scoped)
    login_admin(page, live_server.url, scoped.login)
    expect(page.locator("#barra-lateral")).to_be_visible()
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    expect(page.get_by_role("link", name="Secció inventada")).to_be_visible()
    expect(page.get_by_role("link", name="Altra inventada")).to_have_count(0)
    expect(page.get_by_role("heading", name="Pàgina nova")).to_have_count(0)
    review("pagines-per-pagina")
    path = reverse("administration:website_page_editor", args=[other.pk])
    page_checks.expect(404, path)
    assert page.goto(f"{live_server.url}{path}").status == 404


def test_the_pages_sent_to_review_are_marked_and_filtered(
    page, live_server, transactional_db, review
):
    """ENC-029: amb el flux de revisió encès, la marca a la llista i el filtre de les que qui
    publica ha de revisar, que es buida en publicar."""
    admin, _scoped, mine, other = _setup()
    Setting.objects.filter(key=pages.REVIEW_FLOW).update(initial_value=True)
    for item in (mine, other):
        pages.save_draft(
            item, [{"kind": "text", "title": "Títol inventat", "body": "Text."}], admin
        )
    pages.request_review(mine, admin)
    login_admin(page, live_server.url, admin.login)
    expect(page.locator("#barra-lateral")).to_be_visible()
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    expect(page.locator(".estat", has_text="Enviada a revisió")).to_have_count(1)
    review("pagines-revisio-marca")
    page.get_by_role("link", name="Només les enviades a revisió").click()
    expect(page.get_by_role("link", name="Secció inventada", exact=True)).to_be_visible()
    expect(page.get_by_role("link", name="Altra inventada", exact=True)).to_have_count(0)
    review("pagines-per-revisar")
    pages.publish_draft(mine, admin)
    page.reload()
    expect(page.get_by_text("Cap pàgina no espera la teva revisió.")).to_be_visible()
