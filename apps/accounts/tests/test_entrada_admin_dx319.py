"""T-DX-319 (revisió del 18/12/2026): l'entrada d'administració no porta el menú ni el peu de la web
pública, que són de qui visita la web; l'entrada de l'àrea de socis sí, i les adreces del text del
peu són enllaços. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import menus
from apps.website.models import Menu, MenuItem

pytestmark = pytest.mark.django_db

FOOTER = "Segueix-nos: https://www.facebook.com/CRIS1954 · text inventat"


@pytest.fixture
def public_chrome(make_admin):  # noqa: F811
    actor = make_admin(Role.Code.PRESIDENT)
    MenuItem.objects.all().delete()  # la migració en sembra uns quants
    menu, _ = Menu.objects.get_or_create(code=menus.MAIN, defaults={"name": "Menú principal"})
    menus.save_item(
        None, actor=actor, menu=menu, label="Qui som (inventat)", url="/ajuda/", order=1
    )
    menus.save_chrome(actor=actor, header_text="Capçalera inventada", footer_text=FOOTER)


def test_the_admin_entrance_has_no_public_menu_or_footer(client, public_chrome):
    html = client.get(reverse("administration:login")).content.decode()
    assert "Entrada d'administració" in html
    assert "peu-public" not in html and "Qui som (inventat)" not in html
    assert "Capçalera inventada" not in html


def test_the_member_entrance_keeps_the_public_menu_and_links_the_footer_urls(client, public_chrome):
    html = client.get(reverse("accounts:login")).content.decode()
    assert "Qui som (inventat)" in html and "peu-public" in html
    assert '<a href="https://www.facebook.com/CRIS1954"' in html  # l'adreça és un enllaç
