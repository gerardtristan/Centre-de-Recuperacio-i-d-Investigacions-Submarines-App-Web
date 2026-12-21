"""T-DX-343 (ENC-004; design-system §6.36): el menú de l'administració porta «Avisos» entre
«Inici» i el dashboard, amb el número, i el botó «Menú» del mòbil porta el punt. Sense avisos
sense llegir, ni número ni punt ni text amagat; el número és el del compte de la sessió i es
calcula un cop per petició. Només dades inventades."""

import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN
from apps.core import notices
from apps.core.models import Notice, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db

PILL = re.compile(
    r'<span class="baliza-pindola safata-comptador">(\d+)'
    r'<span class="visualment-amagat"> avisos sense llegir</span></span>'
)


def sidebar(html):
    return html[html.index('<aside id="barra-lateral"') : html.index("</aside>")]


def menu_button(html):
    return html[html.index("boto-menu") :].split("</button>")[0]


def page(client, name="administration:settings"):
    return client.get(reverse(name)).content.decode()


def admin_with_notices(make_admin, unread, read=0):  # noqa: F811
    admin = make_admin("administrator")
    for n in range(unread + read):
        notice = notices.create(admin, f"Avís inventat {n}")
        if n >= unread:
            notices.mark_read(admin, notice.pk)
    return admin


def test_avisos_is_a_loose_entry_between_home_and_the_dashboard(login_as, make_admin):  # noqa: F811
    html = sidebar(page(login_as(make_admin("administrator"), AREA_ADMIN)))
    order = [reverse(f"administration:{n}") for n in ("home", "notices", "dashboard")]
    assert [html.index(f'href="{url}"') for url in order] == sorted(
        html.index(f'href="{url}"') for url in order
    )
    assert 'class="lateral-solt"' in html[html.index(f'href="{order[1]}"') :][:200]


def test_unread_notices_show_the_number_and_the_dot(login_as, make_admin):  # noqa: F811
    admin = admin_with_notices(make_admin, unread=2, read=1)  # el llegit no compta
    html = page(login_as(admin, AREA_ADMIN))
    assert PILL.findall(sidebar(html)) == ["2"]
    button = menu_button(html)
    assert 'class="baliza-punt"' in button
    assert "hi ha avisos sense llegir" in button


@pytest.mark.parametrize("unread, read", [(0, 0), (0, 3)])
def test_without_unread_notices_there_is_no_number_no_dot_and_no_hidden_text(
    login_as,
    make_admin,  # noqa: F811
    unread,
    read,
):
    html = page(login_as(admin_with_notices(make_admin, unread, read), AREA_ADMIN))
    for part in (sidebar(html), menu_button(html)):
        assert "baliza-" not in part and "safata-comptador" not in part
        assert "sense llegir" not in part and ">0<" not in part


def test_the_number_is_the_one_of_the_session_account_only(login_as, make_admin, make_person):  # noqa: F811
    """Comptes separats (decisions 015 i 018): els avisos del compte personal de la mateixa persona,
    i els d'un altre administrador, no surten al menú de l'administració."""
    person = make_person()
    admin = make_admin("administrator", person=person)
    personal = Account.objects.create_personal(
        person, "anna@example.org", "contrasenya-de-proves-1954"
    )
    personal.status = Account.Status.ACTIVE
    personal.save()
    other = make_admin("treasurer", username="altre.adm")
    notices.create(personal, "Del compte personal")
    notices.create(other, "D'un altre administrador")
    notices.create(admin, "Del compte de gestió")
    assert PILL.findall(sidebar(page(login_as(admin, AREA_ADMIN)))) == ["1"]


def test_the_count_is_one_query_per_page(login_as, make_admin):  # noqa: F811
    client = login_as(admin_with_notices(make_admin, unread=3), AREA_ADMIN)
    with CaptureQueriesContext(connection) as queries:
        html = page(client)
    counts = [q["sql"] for q in queries if "core_notice" in q["sql"] and "COUNT" in q["sql"]]
    assert len(counts) == 1 and PILL.findall(sidebar(html)) == ["3"]


def test_the_home_has_the_notices_card_but_no_second_button_for_them(login_as, make_admin):  # noqa: F811
    html = page(
        login_as(admin_with_notices(make_admin, unread=1), AREA_ADMIN), "administration:home"
    )
    buttons = html[html.index("inici-admin-solts") :].split("</p>")[0]
    assert reverse("administration:notices") not in buttons
    assert reverse("administration:dashboard") in buttons
    assert "Veure tots els avisos" in html  # la targeta de l'Inici continua


def test_an_account_with_only_the_notices_entry_is_still_told_it_has_no_access(
    login_as,
    make_admin,  # noqa: F811
):
    html = page(login_as(make_admin(Role.Code.SHOP_MANAGER), AREA_ADMIN), "administration:home")
    assert "encara no té accés a cap secció" in html


def test_a_hundred_or_more_shows_99_plus_so_the_pill_does_not_grow(login_as, make_admin):  # noqa: F811
    admin = make_admin("administrator")
    Notice.objects.bulk_create([Notice(account=admin, title=f"Avís {n}") for n in range(100)])
    html = sidebar(page(login_as(admin, AREA_ADMIN)))
    assert 'safata-comptador">99+<span class="visualment-amagat"> avisos sense llegir' in html
    assert ">100<" not in html
