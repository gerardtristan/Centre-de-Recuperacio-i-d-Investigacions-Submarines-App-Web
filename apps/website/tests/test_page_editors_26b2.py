"""«Qui edita aquesta pàgina» (T-M07-26b-2; addenda 106, 059; RN-RP-06): només l'administrador
assigna i treu les pàgines dels comptes amb WP1a o WP1b «per pàgina», amb nota, codi TOTP nou i
registre. Només dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.core.models import AuditEntry, Role, RolePermission
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.core.tests.test_roles_screen import code_for
from apps.website import page_editors, pages
from apps.website.models import PageEditor

pytestmark = pytest.mark.django_db
R = Role.Code
NOTE = "Porta la pàgina de la secció (inventat)"


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def scoped(make_admin):  # noqa: F811
    RolePermission.objects.filter(
        role__code=R.COMMUNICATIONS_MANAGER,
        permission_code__in=["website.pages", "website.publish"],
    ).update(scope=SCOPE_OWN_PAGES)
    return make_admin(R.COMMUNICATIONS_MANAGER, username="comunicacio.inventada")


@pytest.fixture
def page(admin):
    return pages.save_page(None, actor=admin, slug="seccio-inventada", title="Secció")[0]


def url(page) -> str:
    return reverse("administration:website_page_editors", args=[page.pk])


def test_assign_and_remove_with_note_and_record(admin, scoped, page):
    page_editors.assign(page, scoped, by=admin, note=NOTE)
    assert pages.allowed(scoped, pages.PERMISSION, page)
    with pytest.raises(ValidationError):
        page_editors.assign(page, scoped, by=admin, note=NOTE)
    page_editors.remove(page, scoped, by=admin, note=NOTE)
    assert not pages.allowed(scoped, pages.PERMISSION, page)
    actions = AuditEntry.objects.filter(action__startswith="website.page_editor_")
    assert {(e.action, e.reason) for e in actions} == {
        (page_editors.ASSIGNED, NOTE), (page_editors.REMOVED, NOTE),
    }  # fmt: skip


def test_only_the_administrator_and_only_scoped_accounts(make_admin, admin, scoped, page):  # noqa: F811
    with pytest.raises(Http404):
        page_editors.assign(page, scoped, by=make_admin(R.PRESIDENT), note=NOTE)
    with pytest.raises(ValidationError):  # el President té «Sí»: no cal assignar-li res
        page_editors.assign(page, make_admin(R.PRESIDENT), by=admin, note=NOTE)
    with pytest.raises(ValidationError):
        page_editors.assign(page, scoped, by=admin, note="  ")
    assert page_editors.candidates() == [scoped]


def test_the_screen_summary_then_post_with_a_new_code(admin, scoped, page):
    client = admin_client(admin)
    summary = client.get(url(page), {"action": "assign", "account": scoped.pk}).content.decode()
    assert "comunicacio.inventada" in summary and 'name="code"' in summary
    assert "correu" not in summary.split('name="note"')[1].split('name="code"')[0]
    assert not PageEditor.objects.exists()  # el resum no desa res
    data = {"action": "assign", "account": scoped.pk, "note": NOTE, "reviewed": "on"}
    assert client.post(url(page), {**data, "code": "000000"}).status_code == 200
    assert not PageEditor.objects.exists()
    response = client.post(url(page), {**data, "code": code_for(admin)})
    assert response.status_code == 302 and PageEditor.objects.get().account == scoped
    html = client.get(reverse("administration:website_pages")).content.decode()
    assert url(page) in html


def test_other_roles_get_not_found(make_admin, page):  # noqa: F811
    for role in (R.PRESIDENT, R.COMMUNICATIONS_MANAGER):
        client = admin_client(make_admin(role))
        assert client.get(url(page)).status_code == 404
        assert client.post(url(page), {}).status_code == 404
        assert url(page) not in client.get(reverse("administration:website_pages")).content.decode()


def test_the_screen_names_permissions_in_words_and_links_the_matrix(admin, scoped, page):
    """P1-2b (auditoria T-DX-220, fila «/gestio/web/pagines/N/editors/»): cap «WP1a» ni «WP1b», i
    l'enllaç a la matriu de permisos, on es donen."""
    html = admin_client(admin).get(url(page)).content.decode()
    assert "WP1" not in html
    assert reverse("administration:permission_matrix") in html
