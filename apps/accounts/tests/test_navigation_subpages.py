"""Menú de l'administració (T-DX-76, V5 i V19): cada pantalla de l'administració marca l'entrada
d'on s'obre. Les rutes noves han de penjar d'una entrada o ser a `STANDALONE`."""

import pytest
from django.urls import URLPattern, URLResolver, get_resolver, reverse

from apps.accounts.navigation import ENTRIES
from apps.accounts.security import AREA_ADMIN
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

# Pantalles sense menú: entrar, sortir, el doble factor de la primera entrada i els fitxers privats.
STANDALONE = {
    # T-M02-20 (P-41): només POST, des de la pantalla de resultats ambientals.
    "administration:activity_environment_photo",
    "administration:activity_environment_photo_retire",
    "administration:login",
    "administration:login_totp",
    "administration:logout",
    "administration:change_temporary_credential",
    "administration:totp_enrol",
    "administration:private_file",
    # T-M07-21 (WP9): fins que DISSENY hi posi l'entrada «Web pública › Menú» (T-DX-171).
    "administration:website_menu",
    "administration:website_menu_item_add",
    "administration:website_menu_item_edit",
    "administration:website_menu_item_remove",
    # T-M07-06b: la vista prèvia (dins de l'editor) i les accions de l'editor, només POST.
    "administration:website_page_preview",
    "administration:website_page_autosave",
    "administration:website_page_share",
    "administration:website_page_publish",
    "administration:website_page_request_review",  # T-M07-26, POST de l'editor
    "administration:website_page_revert",
    # T-M07-22: les accions de les versions, només POST (la pantalla de versions marca «Pàgines»).
    "administration:website_page_schedule",
    "administration:website_page_schedule_cancel",
    "administration:website_page_retire",
    "administration:website_page_restore",
    # T-M07-20a: patrons i blocs compartits des de l'editor, només POST.
    "administration:website_page_library",
    # T-M07-26b-2: qui edita una pàgina (des de la llista de pàgines; només l'administrador).
    "administration:website_page_editors",
    # T-M07-30: les fotos del selector i de la vista prèvia (una imatge, no una pantalla).
    "administration:website_photo",
    # T-M07-29: el selector de destacades, fins que DISSENY hi posi l'entrada del menú (T-DX-165).
    "administration:website_featured",
    "administration:website_featured_add",
    "administration:website_featured_change",
    # T-RP-02b: «Sense responsable», fins que DISSENY hi posi l'entrada del menú (T-DX-198).
    "administration:orphans",
    # T-M09A-17: el responsable d'una sol·licitud, des de «Sense responsable» (T-DX-199).
    "administration:grant_responsible",
}


def admin_route_names(resolver=None, namespace=""):
    for pattern in (resolver or get_resolver()).url_patterns:
        if isinstance(pattern, URLResolver):
            inner = f"{namespace}{pattern.namespace}:" if pattern.namespace else namespace
            yield from admin_route_names(pattern, inner)
        elif isinstance(pattern, URLPattern) and pattern.name:
            name = f"{namespace}{pattern.name}"
            if name.startswith("administration:"):
                yield name


def test_every_admin_route_belongs_to_an_entry_or_is_standalone():
    in_menu = {route for name, _label, kids in ENTRIES for route in (name, *kids)}
    assert sorted(set(admin_route_names()) - in_menu - STANDALONE) == []
    assert not STANDALONE & in_menu


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("page", "role", "parent"),
    [
        ("administration:payments_returns", "treasurer", "administration:payments_remittances"),
        ("administration:legal_texts", "administrator", "administration:settings"),
    ],
)
def test_the_parent_entry_is_current_on_its_sub_page(login_as, make_admin, page, role, parent):  # noqa: F811
    response = login_as(make_admin(role), AREA_ADMIN).get(reverse(page))
    assert response.status_code == 200
    assert f'<a href="{reverse(parent)}" aria-current="page">' in response.content.decode()
