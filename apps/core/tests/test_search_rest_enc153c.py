"""ENC-153 (c; RN-M01-110): les llicències, el material, els llocs, la web i els sinònims de la
cerca global. El número i el nom d'una llicència, amb el seu permís i sense. Només dades
inventades."""

import importlib
from datetime import date

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.db.backends.postgresql.psycopg_any import DateRange
from django.urls import reverse

from apps.core import business_settings, search
from apps.core.models import AuditEntry, PermissionMatrixVersion, Person, RolePermission, Setting
from apps.core.tests.test_search_people_enc153b import C2, P4, P24, search_as  # noqa: F401
from apps.core.tests.test_search_permissions import (  # noqa: F401 (fixtures)
    R,
    admin_client,
    give,
    group_of,
    member,
    recent,
    results,
    world,
)
from apps.equipment.models import EquipmentAssignment
from apps.website.models import Page, PageEditor, Tutorial

pytestmark = pytest.mark.django_db
LC4, C6, P19 = "licences.list", "licences.field.details", "members.licence_record.manage"
MT3, MT8, AC21 = (
    "equipment.inventory.manage", "equipment.centres.manage", "activities.places.view",
)  # fmt: skip
WP1, WP4, AJ00 = "website.pages", "website.help", "settings.section.core"
SYNONYMS = search.SYNONYMS


def scope(code, value):
    RolePermission.objects.filter(role__code=R.SHOP_MANAGER, permission_code=code).update(
        scope=value
    )


# --- Llicències -----------------------------------------------------------------------------------


def test_a_licence_by_the_name_as_in_the_list_and_by_the_number_with_c6(search_as, world):  # noqa: F811
    listed = f"{reverse('administration:licences')}?tipus={world.licence.licence_type_id}"
    for text in ("9001", "FED-9001", "aina", "inventada"):
        assert search_as("licences", text, C6, P4) == [], text  # sense LC4, res
    # només LC4, el nom, com al llistat (P-1377 B); el número, ni s'hi busca ni surt
    for text in ("aina", "INVENTADA, Aina"):
        [(title, detail, url)] = search_as("licences", text, LC4)
        assert (title, url) == ("Aina Inventada", listed) and "FED" not in detail
        assert detail.startswith("Anual inventada · ")
    for text in ("9001", "FED-9001", "aina 9001"):
        assert search_as("licences", text, LC4) == search_as("licences", text, LC4, P4) == [], text
    # amb C6, tots dos
    for text in ("fed-9001", "aina", "aina 9001"):
        [(title, detail, url)] = search_as("licences", text, LC4, C6)
        assert (title, url) == ("Aina Inventada", listed) and "FED-9001" in detail


@pytest.mark.parametrize("role", [R.COURSES_MANAGER, R.PRESIDENT])
def test_who_opens_the_list_of_licences_finds_them_by_the_name(make_admin, world, role):  # noqa: F811
    """Els dos rols que, amb la matriu inicial, tenen LC4 i C6 però no P4."""
    client = admin_client(make_admin(role))
    listed = client.get(reverse("administration:licences")).content.decode()
    assert "Aina" in listed and "FED-9001" in listed
    for text in ("aina", "9001"):
        found = group_of(client, "licences", text)["results"]
        assert [result.title for result in found] == ["Aina Inventada"], text


def test_a_licence_opens_the_file_only_to_who_sees_the_licences_there(
    search_as,  # noqa: F811
    world,  # noqa: F811
):
    member_file = reverse("administration:member_detail", args=[world.member.pk])
    assert search_as("licences", "9001", LC4, C6, P4, P19)[0][2] == member_file
    type(world.licence).objects.filter(pk=world.licence.pk).update(person=world.guest)
    listed = reverse("administration:licences")
    assert search_as("licences", "9001", LC4, C6, P4, P19)[0][2].startswith(listed)
    guest_file = reverse("administration:non_member_detail", args=[world.guest.pk])
    assert search_as("licences", "9001", LC4, C6, P24)[0][2] == guest_file


def test_the_licence_of_an_anonymised_person_is_not_found(search_as, world):  # noqa: F811
    Person.objects.filter(pk=world.member.person_id).update(
        status="anonymised", anonymous_ref="A-0777"
    )
    for text in ("aina", "9001", "a-0777"):
        assert search_as("licences", text, LC4, C6, P4, P19) == [], text
    assert [title for title, _d, _u in search_as("members", "a-0777", P4)] == ["A-0777"]


# --- Material, centres i llocs --------------------------------------------------------------------


def test_the_material_each_with_the_permission_of_its_screen(search_as, world):  # noqa: F811
    item, centre = world.item, world.dive_centre
    row = (
        "PROVA-7 · Neoprè",
        "Disponible",
        reverse("administration:equipment_item", args=[item.pk]),
    )
    for text in ("prova-7", "neopre", "NEOPRÈ prova"):
        assert search_as("equipment_items", text, MT3) == [row], text
        assert search_as("equipment_items", text, MT8, AC21) == [], text
    kind = reverse("administration:equipment_type", args=[item.type_id])
    assert search_as("equipment_types", "neopre", MT8) == [("Neoprè", "", kind)]
    types = reverse("administration:equipment_types")
    assert search_as("equipment_types", "neopre", "settings.section.equipment")[0][2] == types
    assert search_as("equipment_types", "neopre", MT3) == []
    where = reverse("administration:equipment_centre", args=[centre.pk])
    assert search_as("dive_centres", "inventat", MT8) == [("Centre Inventat", "", where)]
    assert search_as("dive_centres", "inventat", MT3, "settings.section.equipment") == []
    place = reverse("administration:place_detail", args=[world.outing.place_id])
    assert search_as("places", "medes", AC21) == [("Illes Medes", "", place)]
    assert search_as("places", "medes", MT3, MT8) == []


def test_who_only_consults_the_types_goes_to_the_list(make_admin, world):  # noqa: F811
    client = admin_client(make_admin(R.SHOP_MANAGER))
    give(R.SHOP_MANAGER, MT8)
    scope(MT8, "read")
    kind = reverse("administration:equipment_type", args=[world.item.type_id])
    listed = reverse("administration:equipment_types")
    assert [r.url for r in results(client, "neopre") if r.title == "Neoprè"] == [listed]
    assert client.get(kind).status_code == 404 and recent(client, kind) == []


def test_a_delivered_piece_is_in_use_as_in_the_list(search_as, world, make_admin):  # noqa: F811
    EquipmentAssignment.objects.create(
        activity=world.outing, enrolment=world.enrolment, equipment_type=world.item.type,
        origin="club", item=world.item, status="delivered", cost_cents=0,
        period=DateRange(date(2027, 6, 14), date(2027, 6, 14), "[]"),
        participant_price_cents=0, created_by=make_admin(R.EQUIPMENT_MANAGER),
    )  # fmt: skip
    assert search_as("equipment_items", "prova-7", MT3)[0][1] == "En ús"


# --- Web i ajuda ----------------------------------------------------------------------------------


def test_who_edits_some_pages_only_finds_those(make_admin, world):  # noqa: F811
    account = make_admin(R.SHOP_MANAGER)
    client = admin_client(account)
    other = Page.objects.create(title="Una altra inventada", slug="una-altra-inventada")
    give(R.SHOP_MANAGER, WP1)
    titles = {result.title for result in results(client, "inventada")}
    assert titles == {"Pàgina inventada", "Una altra inventada"}
    scope(WP1, "own_pages")
    assert results(client, "inventada") == []
    PageEditor.objects.create(account=account, page=other)
    assert [r.title for r in results(client, "inventada")] == ["Una altra inventada"]
    own, hidden = (
        reverse("administration:website_page_editor", args=[page.pk])
        for page in (other, world.page)
    )
    assert recent(client, own, hidden) == [("Una altra inventada", own)]


def test_the_help_finds_the_questions_and_the_tutorials(search_as, world):  # noqa: F811
    tutorial = Tutorial.objects.create(
        title="Tutorial inventat", slug="t", steps="Un", published=True
    )
    question = reverse("administration:website_help_edit", args=[world.question.pk])
    row = ("Pregunta inventada?", "Pregunta · Sense publicar", question)
    assert search_as("website_help", "pregunta", WP4) == [row]
    edit = reverse("administration:website_tutorial_edit", args=[tutorial.pk])
    assert search_as("website_help", "invent", WP4) == [
        row,
        ("Tutorial inventat", "Tutorial", edit),
    ]
    assert search_as("website_help", "invent", WP1) == []


def test_the_titles_of_the_files_need_the_permission_of_the_screen(make_admin, world):  # noqa: F811
    client = admin_client(make_admin(R.SHOP_MANAGER))
    tutorial = Tutorial.objects.create(title="Tutorial inventat", slug="t", steps="Un")
    pages = [
        ("equipment_item", world.item.pk, "PROVA-7 · Neoprè", MT3),
        ("equipment_type", world.item.type_id, "Neoprè", MT8),
        ("equipment_centre", world.dive_centre.pk, "Centre Inventat", MT8),
        ("place_detail", world.outing.place_id, "Illes Medes", AC21),
        ("website_page_editor", world.page.pk, "Pàgina inventada", WP1),
        ("website_help_edit", world.question.pk, "Pregunta inventada?", WP4),
        ("website_tutorial_edit", tutorial.pk, "Tutorial inventat", WP4),
    ]
    for name, pk, title, code in pages:
        url, gone = (reverse(f"administration:{name}", args=[key]) for key in (pk, 10**9))
        give(R.SHOP_MANAGER, code)
        assert recent(client, url, gone) == [(title, url)], name
        assert client.get(url).status_code == 200, name
        give(R.SHOP_MANAGER, C2)
        assert recent(client, url) == [], name
        assert client.get(url).status_code == 404, name


# --- Sinònims (VC-91, AJ00-6) ---------------------------------------------------------------------


def test_a_synonym_finds_the_screen_and_opens_nothing(search_as):  # noqa: F811
    payments = reverse("administration:payments_list")
    assert ("Pagaments", payments) in [
        (title, url) for title, _d, url in search_as("screens", "cobrar", "payments.view")
    ]
    inventory = reverse("administration:equipment_inventory")
    assert [url for _t, _d, url in search_as("screens", "neopre", MT3)] == [inventory]
    for text in ("cobrar", "neopre"):  # la pantalla continua demanant el seu permís
        assert search_as("screens", text, "treasury.view") == [], text


def test_the_synonyms_change_without_touching_code(search_as, make_admin):  # noqa: F811
    admin = make_admin(R.ADMINISTRATOR)
    business_settings.change(SYNONYMS, "calaix = moviments\r\n\r\n", admin)
    assert len(search_as("screens", "calaix", "treasury.view")) == 1
    assert search_as("screens", "cobrar", "payments.view") == []
    business_settings.change(SYNONYMS, "", admin)
    assert search_as("screens", "calaix", "treasury.view") == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("cobrar = ", "Línia 1: escriu una paraula, un igual"),
        ("c = Pagaments", "Línia 1: escriu una paraula, un igual"),
        ("vull cobrar = Pagaments", "Línia 1: escriu una paraula, un igual"),
        ("cobrar = Pagaments\n\nCOBRAR = Moviments", "Línia 3: «COBRAR» ja hi és."),
        ("cobrar = No existeix", "Línia 1: cap pantalla del menú no es diu «No existeix»."),
    ],
)
def test_a_wrong_line_is_refused_and_nothing_is_saved(make_admin, text, message):
    admin = make_admin(R.ADMINISTRATOR)
    url = reverse("administration:setting_detail", args=["core", SYNONYMS])
    response = admin_client(admin).post(url, {"value": text})
    assert message in "".join(response.context["form"].non_field_errors())
    assert Setting.objects.get(key=SYNONYMS).versions.count() == 0


def test_only_who_has_the_permission_edits_the_synonyms(make_admin, member):  # noqa: F811
    client = admin_client(make_admin(R.SHOP_MANAGER))
    url = reverse("administration:setting_detail", args=["core", SYNONYMS])
    give(R.SHOP_MANAGER, AJ00)
    scope(AJ00, "read")
    assert b"cobrar = Pagaments<br>" in client.get(url).content
    assert client.post(url, {"value": "caixa = Moviments"}).status_code == 404
    give(R.SHOP_MANAGER, AJ00, f"settings.edit.{SYNONYMS}")
    scope(AJ00, "read")
    assert client.post(url, {"value": "caixa = Moviments"}).status_code == 302
    assert business_settings.get(SYNONYMS) == "caixa = Moviments"
    assert AuditEntry.objects.filter(field=SYNONYMS, action="settings.changed").count() == 1


def test_the_initial_synonyms_are_valid_and_the_migration_can_be_undone():
    migration = importlib.import_module("apps.core.migrations.0150_search_synonyms")
    setting = Setting.objects.get(key=SYNONYMS)
    business_settings.validate_value(setting, setting.initial_value)
    with pytest.raises(ValidationError):
        business_settings.validate_value(setting, "x" * 2001)

    def state():
        return (
            Setting.objects.filter(key=SYNONYMS).count(),
            RolePermission.objects.filter(permission_code=migration.CODE).count(),
            PermissionMatrixVersion.objects.filter(note=migration.NOTE).count(),
        )

    assert state() == (1, 1, 1)
    migration.unload(django_apps, None)
    assert state() == (0, 0, 0)
    migration.load(django_apps, None)
    assert state() == (1, 1, 1)
