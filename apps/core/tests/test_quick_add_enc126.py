"""ENC-126 (decisió 134, lot A): «Afegeix-ne un de nou» als desplegables de catàleg. El focus i el
diàleg, a l'e2e `test_afegeix_de_nou_enc126.py`. Només dades inventades."""

import html
import json

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity, EnvironmentalProject, Place
from apps.activities.tests.helpers import a_person, an_open_outing, general, new_form, outing_type
from apps.activities.tests.test_attendance import enrolled
from apps.activities.views import admin_catalogue, admin_places
from apps.core import quick_add
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import centres, views_centres, views_kinds
from apps.equipment.models import DiveCentre
from apps.licences import views as licence_views

pytestmark = pytest.mark.django_db
R = Role.Code
HTMX = {"HTTP_HX_REQUEST": "true"}
NAME = "Element inventat"

# clau → (catàleg, dades mínimes a part del nom, camp del nom al formulari)
CATALOGUES = {
    "material": (views_kinds.TYPE, {"mida": "none"}, "nom"),
    "centre": (views_centres.CENTRE, {}, "nom"),
    "lloc": (admin_places.PLACE, {}, "name"),
    "tipus-sortida": (admin_catalogue.OUTING_TYPE, {"tipus-default_department": "general"},
                      "tipus-name"),
    "subtipus": (admin_catalogue.SUBTYPE, {}, "subtipus-name"),
    "projecte": (admin_catalogue.PROJECT, {"projecte-objective": "Objectiu inventat",
                 "projecte-department": "general"}, "projecte-name"),
    "nivell": (admin_catalogue.LEVEL, {"nivell-rank": "777"}, "nivell-name"),
    "llicencia": (licence_views.TYPE, {"categoria": "amateur", "durada": "calendar_year"}, "nom"),
    "departament": (quick_add.DEPARTMENT, {}, "name"),
}  # fmt: skip
every_catalogue = pytest.mark.parametrize("key", CATALOGUES)


def request_data(key, name=NAME):
    catalogue, data, name_field = CATALOGUES[key]
    data = {k: str(general().pk) if v == "general" else v for k, v in data.items()}
    return catalogue, reverse(catalogue.add_url), {**data, name_field: name}


@pytest.fixture
def admin(make_admin, login_as):  # noqa: F811
    return login_as(make_admin(R.ADMINISTRATOR), AREA_ADMIN)


def text(response):
    return html.unescape(main_of(response.content.decode()))


@every_catalogue
def test_the_new_item_is_saved_logged_and_sent_back_to_the_dropdown(admin, key):
    """Criteri 3, i l'element que el guió ha de deixar triat."""
    catalogue, url, data = request_data(key)
    page = text(admin.get(url))
    assert str(catalogue.title) in page and "data-dialeg-contingut" in page
    response = admin.post(url, data, **HTMX)
    item = catalogue.model.objects.get(name=NAME)
    assert response.status_code == 204 and not response.content
    assert json.loads(response["HX-Trigger"]) == {
        quick_add.ADDED: {"id": str(item.pk), "nom": NAME, "cataleg": reverse(catalogue.list_url)}
    }
    target = {"target_type": item._meta.label_lower, "target_id": str(item.pk)}
    assert AuditEntry.objects.filter(**target).exists()


@every_catalogue
def test_without_the_permission_the_request_that_saves_is_not_found(make_admin, login_as, key):  # noqa: F811
    """Criteri 1, al servidor: sense el permís d'editar el catàleg, «no trobat» i res desat."""
    catalogue, url, data = request_data(key)
    client = login_as(make_admin(R.ADMINISTRATOR, without=(catalogue.permission,)), AREA_ADMIN)
    assert client.get(url).status_code == 404
    assert client.post(url, data, **HTMX).status_code == 404
    assert not catalogue.model.objects.filter(name=NAME).exists()


def test_a_read_only_scope_does_not_add(make_admin, login_as):  # noqa: F811
    client = login_as(make_admin(R.COURSES_MANAGER), AREA_ADMIN)  # MT8 «Cons.»
    catalogue, url, data = request_data("centre")
    assert client.get(reverse(catalogue.list_url)).status_code == 200  # el catàleg, sí que el veu
    assert client.get(url).status_code == 404
    assert client.post(url, data, **HTMX).status_code == 404
    assert not DiveCentre.objects.filter(name=NAME).exists()


def test_a_denied_place_is_logged_like_the_page_of_the_places(make_admin, login_as):  # noqa: F811
    """CA-M02-46: amb AC21 i sense AC22, l'intent de desar queda al registre."""
    account = make_admin(R.ADMINISTRATOR, without=("activities.places.manage",))
    _catalogue, url, data = request_data("lloc")
    assert login_as(account, AREA_ADMIN).post(url, data, **HTMX).status_code == 404
    assert AuditEntry.objects.filter(action=admin_places.EDIT_DENIED).count() == 1


@every_catalogue
def test_a_repeated_name_offers_the_one_that_is_there(admin, key):
    """Criteri 2: el mateix nom amb altres majúscules, accents o espais no en crea cap altre."""
    catalogue, url, data = request_data(key)
    admin.post(url, data, **HTMX)
    item = catalogue.model.objects.get(name=NAME)
    before = catalogue.model.objects.count()
    page = text(admin.post(url, {**data, CATALOGUES[key][2]: "  élement  INVENTAT "}, **HTMX))
    assert catalogue.model.objects.count() == before
    assert page.count(f"Ja n'hi ha un que es diu «{NAME}».") == 1
    assert f'data-id="{item.pk}" data-nom="{NAME}"' in page and f"Tria «{NAME}»" in page
    assert page.count("errorlist") == 1  # un sol error, el del nom, i al camp
    assert 'aria-invalid="true"' in page and "autofocus" in page


def test_a_repeated_name_that_cannot_be_chosen_is_not_offered(admin):
    Place.objects.create(name=NAME, active=False, created_by=None)
    EnvironmentalProject.objects.create(
        name=NAME, objective="Objectiu", department=general(),
        status=EnvironmentalProject.Status.FINISHED,
    )  # fmt: skip
    for key in ("lloc", "projecte"):
        _catalogue, url, data = request_data(key)
        page = text(admin.post(url, data, **HTMX))
        assert "però ara no es pot triar" in page and "data-afegeix-tria" not in page


@pytest.mark.parametrize("inactive", ["CENTRE INVENTAT", "Centre inventat"])
def test_of_two_centres_with_the_same_name_the_active_one_is_offered(admin, inactive):
    """Abans els centres deixaven crear variants del mateix nom: s'ofereix la que es pot triar."""
    for name in ("CENTRE INVENTAT", "Centre inventat"):
        DiveCentre.objects.create(name=name, active=name != inactive)
    _catalogue, url, data = request_data("centre", "centre inventat")
    page = text(admin.post(url, data, **HTMX))
    active = DiveCentre.objects.get(active=True)
    assert f'data-id="{active.pk}"' in page and "ara no es pot triar" not in page


def test_an_error_of_the_service_stays_in_the_dialog(admin):
    _catalogue, url, data = request_data("nivell")
    admin.post(url, data, **HTMX)
    page = text(admin.post(url, {**data, "nivell-name": "Un altre nivell"}, **HTMX))
    assert "Ja hi ha un nivell amb aquest ordre." in page and "Un altre nivell" in page
    page = text(admin.post(url, {"nivell-name": ""}, **HTMX))
    assert "errorlist" in page and "Ja n'hi ha un" not in page


def test_without_htmx_it_goes_to_the_catalogue(admin):
    catalogue, url, data = request_data("lloc")
    response = admin.post(url, data)
    assert response.status_code == 303 and response["Location"] == reverse(catalogue.list_url)
    assert f"«{NAME}» afegit." in text(admin.get(response["Location"]))


# --- Criteris 1 i 5: on surt, només amb el permís, i l'enllaç al catàleg ------------------------

SORTIDA = reverse("administration:activity_outing_add")
# (pantalla, catàleg, quants desplegables)
PAGES = [
    *[(SORTIDA, key, 1) for key in ("lloc", "tipus-sortida", "subtipus", "projecte", "nivell")],
    (SORTIDA, "departament", 1),
    (reverse("administration:catalogue_entry_add"), "nivell", 3),  # també el de l'instructor
    (reverse("administration:catalogue_entry_add"), "departament", 1),
    (reverse("administration:equipment_inventory"), "material", 1),
    (reverse("administration:equipment_types"), "material", 1),
    (reverse("administration:equipment_centre_prices"), "centre", 1),
    (reverse("administration:licences_declare"), "llicencia", 1),
    (reverse("administration:expense_new"), "departament", 1),
    (reverse("administration:other_income"), "departament", 1),
    (reverse("administration:volunteer_hours"), "departament", 1),
]


def links(client, page, key) -> int:
    """Quants desplegables de la pantalla ofereixen el catàleg; sense poder-la obrir, cap."""
    to_list, to_add = reverse(CATALOGUES[key][0].list_url), reverse(CATALOGUES[key][0].add_url)
    link = f'<a href="{to_list}" data-afegeix="{to_add}">Afegeix-ne un de nou</a>'
    if page == SORTIDA:  # ENC-142 (b): els camps surten quan s'ha triat el tipus
        return main_of(new_form(client, "Sortida de medi ambient")).count(link)
    response = client.get(page)
    return main_of(response.content.decode()).count(link) if response.status_code == 200 else 0


@pytest.fixture
def one_thing_pages(make_admin):  # noqa: F811
    manager = make_admin(R.ADMINISTRATOR)
    outing = an_open_outing(manager)
    enrolled(outing)  # el formulari d'assignar material demana algú de confirmat
    centre = centres.create_centre(by=manager, name="Centre inventat")
    return [
        (reverse(f"administration:{name}", args=[pk]), key, times)
        for name, pk, key, times in (
            ("activity_edit", outing.pk, "lloc", 1),
            ("activity_detail", outing.pk, "lloc", 2),  # la sessió nova i el programa del dia
            ("equipment_centre", centre.pk, "material", 1),
            ("equipment_activity_assignments", outing.pk, "material", 1),
            ("equipment_activity_assignments", outing.pk, "centre", 1),
            ("person_certifications", a_person().pk, "nivell", 1),
        )
    ]


def test_offered_where_the_catalogue_is_chosen(admin, one_thing_pages):
    for page, key, times in [*PAGES, *one_thing_pages]:
        assert links(admin, page, key) == times, (page, key)


@every_catalogue
def test_not_offered_without_the_permission(make_admin, login_as, one_thing_pages, key):  # noqa: F811
    permission = CATALOGUES[key][0].permission
    client = login_as(make_admin(R.ADMINISTRATOR, without=(permission,)), AREA_ADMIN)
    pages = [page for page, catalogue, _times in [*PAGES, *one_thing_pages] if catalogue == key]
    assert pages and not any(links(client, page, key) for page in pages)
    assert client.get(pages[0]).status_code == 200  # la pantalla hi és, sense l'opció


def test_the_new_place_is_valid_in_the_form_that_asked_for_it(admin):
    """El desplegable continua sent del formulari: el que s'ha afegit s'hi pot desar."""
    _catalogue, url, data = request_data("lloc")
    new = json.loads(admin.post(url, data, **HTMX)["HX-Trigger"])[quick_add.ADDED]["id"]
    page = text(admin.post(SORTIDA, {"outing_type": outing_type().pk, "place": new}))
    assert f'<option value="{new}" selected>{NAME}</option>' in page
    assert not Activity.objects.exists()
