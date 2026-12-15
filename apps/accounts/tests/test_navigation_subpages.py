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
    "administration:activity_environment_photo_reauthorise",  # T-M02-58 (P-845), només POST
    "administration:activity_environment_photo_author_search",  # T-M02-61, fragment del selector
    # P-545: sense entrada fins que DISSENY la pengi de «Resultats ambientals» (navigation.py).
    "administration:research_document_upload",
    "administration:login",
    "administration:login_totp",
    "administration:logout",
    "administration:change_temporary_credential",
    "administration:totp_enrol",
    "administration:private_file",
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
    "administration:certification_import",  # T-M02-31, fins que DISSENY la pengi del menú
    "administration:certification_import_undo",  # T-M02-31, només POST, des de la importació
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
        # T-DX-213 (P-545): la junta hi entra amb AC14 «Cons.»
        ("administration:environment_overview", "board", "administration:environment_overview"),
        # T-DX-214: WP11, d'inici només l'Administrador (decisió 115).
        (
            "administration:website_contact_blocked",
            "administrator",
            "administration:website_contact_blocked",
        ),
    ],
)
def test_the_parent_entry_is_current_on_its_sub_page(login_as, make_admin, page, role, parent):  # noqa: F811
    response = login_as(make_admin(role), AREA_ADMIN).get(reverse(page))
    assert response.status_code == 200
    assert f'<a href="{reverse(parent)}" aria-current="page">' in response.content.decode()


@pytest.mark.django_db
def test_the_blocked_contact_entry_needs_wp11(login_as, make_admin):  # noqa: F811
    """T-DX-214 (decisió 115): sense WP11, l'entrada no surt (i la pantalla és «no trobat»)."""
    url = reverse("administration:website_contact_blocked")
    home = reverse("administration:home")
    assert url in login_as(make_admin("administrator"), AREA_ADMIN).get(home).content.decode()
    assert url not in login_as(make_admin("treasurer"), AREA_ADMIN).get(home).content.decode()
