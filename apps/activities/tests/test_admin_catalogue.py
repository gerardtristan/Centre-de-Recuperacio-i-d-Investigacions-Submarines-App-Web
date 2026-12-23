"""Catàlegs de cursos i d'especialitats a l'administració (T-M02-05b; AC6; RN-M02-01 i 05;
CA-M02-01 i 26). Els serveis ja tenen les seves proves a `test_catalogue.py`; aquí, les pantalles
i el permís al servidor. Només dades inventades."""

import datetime
import html
import re

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import catalogue
from apps.activities.models import (
    CertificationAgency,
    EnvironmentalProject,
    EnvironmentalSubtype,
    OutingType,
    TrainingCatalogueEntry,
    TrainingCataloguePrice,
)
from apps.core import business_settings
from apps.core.models import AuditEntry, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import a_course, an_entry, general

R = Role.Code
LIST = reverse("administration:catalogue")
ADD = reverse("administration:catalogue_entry_add")


def detail(entry):
    return reverse("administration:catalogue_entry", args=[entry.pk])


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def client_of(login_as):
    return lambda account: login_as(account, AREA_ADMIN)


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.SECRETARY, R.EQUIPMENT_MANAGER, R.BOARD])
def test_without_ac6_everything_is_not_found(client_of, make_admin, manager, role):  # noqa: F811
    entry = an_entry(manager)
    client = client_of(make_admin(role))
    for url in (LIST, ADD, detail(entry)):
        assert client.get(url).status_code == 404, url
    assert client.post(detail(entry), {"activa": "0"}).status_code == 404
    assert TrainingCatalogueEntry.objects.get().active


def test_a_new_entry_with_prices_in_euros(client_of, manager):
    data = {
        "kind": "course", "name": "Curs de pantalla", "default_places": "6",
        "price_member_cents": "45", "price_non_member_cents": "60,50",
        "department": general().pk,
    }  # fmt: skip
    response = client_of(manager).post(ADD, data)
    entry = TrainingCatalogueEntry.objects.get()
    assert response.status_code == 303 and response["Location"] == detail(entry)
    assert (entry.price_member_cents, entry.price_non_member_cents) == (4500, 6050)
    assert AuditEntry.objects.filter(action=catalogue.ENTRY_CREATED).count() == 1


def test_ca_m02_01_and_26_a_new_price_leaves_created_activities(client_of, manager):
    entry = an_entry(manager)
    course = a_course(manager, entry)
    tomorrow = timezone.localdate() + datetime.timedelta(days=1)
    prices = {"nou_preu": "1", "price_member_cents": "50", "price_non_member_cents": "65"}
    client = client_of(manager)
    response = client.post(detail(entry), {**prices, "valid_from": tomorrow.isoformat()})
    assert response.status_code == 200  # sense motiu
    data = {**prices, "valid_from": tomorrow.isoformat(), "note": "Pujada inventada."}
    assert client.post(detail(entry), data).status_code == 303
    version = TrainingCataloguePrice.objects.get(valid_from=tomorrow)
    assert version.price_member_cents == 5000
    course.refresh_from_db()
    assert course.price_member_cents == 4500
    assert AuditEntry.objects.filter(action=catalogue.PRICE_CHANGED).exists()
    page = main_of(client.get(detail(entry)).content.decode())
    assert "Futur" in page and "Pujada inventada." in page


def test_editing_keeps_the_previous_value_and_deactivating_hides_it(client_of, manager):
    entry = an_entry(manager, name="Abans")
    client = client_of(manager)
    form = client.get(detail(entry)).context["entry_form"]
    data = {n: form[n].value() for n in form.fields if form[n].value() not in (None, False)}
    response = client.post(detail(entry), {**data, "desa_fitxa": "1", "name": "Després"})
    assert response.status_code == 303
    entry.refresh_from_db()
    assert entry.name == "Després" and entry.price_member_cents == 4500
    change = AuditEntry.objects.get(action=catalogue.ENTRY_UPDATED, field="name")
    assert change.old_value == "Abans"
    assert client.post(detail(entry), {"activa": "0"}).status_code == 303
    entry.refresh_from_db()
    assert not entry.active
    add_course = client.get(reverse("administration:activity_course_add")).content.decode()
    assert "Després" not in add_course


def test_t_m02_05c_types_subtypes_and_projects_on_the_catalogue_page(client_of, manager):
    client = client_of(manager)
    data = {
        "nou_tipus": "1",
        "tipus-name": "Tipus inventat",
        "tipus-default_department": general().pk,
    }
    assert client.post(LIST, data).status_code == 303
    new = OutingType.objects.get(name="Tipus inventat")
    assert client.post(LIST, {"id": new.pk, "mode": "block"}).status_code == 303
    assert client.post(LIST, {"classe": "tipus", "id": new.pk, "actiu": "0"}).status_code == 303
    new.refresh_from_db()
    assert (new.default_requirements_mode, new.active) == ("block", False)
    assert (
        "Tipus inventat"
        not in client.get(reverse("administration:activity_outing_add")).content.decode()
    )
    assert (
        client.post(LIST, {"nou_subtipus": "1", "subtipus-name": "Subtipus inventat"}).status_code
        == 303
    )
    assert EnvironmentalSubtype.objects.filter(name="Subtipus inventat").exists()
    project = {
        "nou_projecte": "1",
        "projecte-name": "Projecte inventat",
        "projecte-department": general().pk,
    }
    response = client.post(LIST, project)  # sense objectiu
    assert response.status_code == 200 and not EnvironmentalProject.objects.exists()
    assert (
        client.post(LIST, {**project, "projecte-objective": "Comptar nacres."}).status_code == 303
    )
    assert EnvironmentalProject.objects.get().objective == "Comptar nacres."


def test_enc_049_the_entry_forms_say_the_general_mode_too(client_of, manager):
    """Com als tipus (R18-01b): «El de l'ajust general (Avís)», no «Cap»."""
    client = client_of(manager)
    for url in (ADD, detail(an_entry(manager))):
        page = html.unescape(main_of(client.get(url).content.decode()))
        select = page[page.index('name="default_requirements_mode"') :].split("</select>")[0]
        assert '<option value="" selected>El de l\'ajust general (Avís)</option>' in select, url


def test_enc_048_a_project_is_a_link_only_with_ac14(client_of, make_admin, manager):  # noqa: F811
    project = EnvironmentalProject.objects.create(
        name="Projecte inventat", department=general(), objective="Comptar nacres."
    )
    link = reverse("administration:environmental_project", args=[project.pk])
    treasurer = client_of(make_admin(R.TREASURER))  # AC6, però no AC14
    page = main_of(treasurer.get(LIST).content.decode())
    assert "Projecte inventat" in page and link not in page
    client = client_of(manager)
    assert link in main_of(client.get(LIST).content.decode())
    assert client.get(link).status_code == 200


def test_t_m02_05c_without_ac6_nothing_changes(client_of, make_admin):  # noqa: F811
    outing_type = OutingType.objects.first()
    client = client_of(make_admin(R.EQUIPMENT_MANAGER))
    response = client.post(LIST, {"classe": "tipus", "id": outing_type.pk, "actiu": "0"})
    assert response.status_code == 404
    outing_type.refresh_from_db()
    assert outing_type.active


FIELD = "El preu inclou la primera llicència de l'alumne"


def test_t_m02_50b_ac28_sees_the_field_with_the_proposal_and_saves_it(client_of, manager):
    entry = an_entry(manager)
    client = client_of(manager)
    form = client.get(detail(entry)).context["price_form"]
    assert form.fields["includes_first_licence"].initial is False
    star = catalogue.create_level(
        by=manager, name="Una estrella (inventat)", rank=20, agency=catalogue.target_agency()
    )
    catalogue.update_entry(entry, by=manager, official_level=star)
    form = client.get(detail(entry)).context["price_form"]
    assert form.fields["includes_first_licence"].initial is True
    tomorrow = (timezone.localdate() + datetime.timedelta(days=1)).isoformat()
    data = {
        "nou_preu": "1", "price_member_cents": "45", "price_non_member_cents": "60",
        "valid_from": tomorrow, "note": "Inclou la llicència (inventat).",
        "includes_first_licence": "on",
    }  # fmt: skip
    assert client.post(detail(entry), data).status_code == 303
    assert TrainingCataloguePrice.objects.get(valid_from=tomorrow).includes_first_licence


def test_t_m02_50b_without_ac28_no_field_and_the_value_is_kept(client_of, make_admin, manager):  # noqa: F811
    entry = an_entry(manager)
    catalogue.change_prices(
        entry, by=manager, price_member_cents=4500, price_non_member_cents=6000,
        valid_from=timezone.localdate(), note="Inclosa (inventat).", includes_first_licence=True,
    )  # fmt: skip
    RolePermission.objects.filter(
        role__code=R.COURSES_MANAGER, permission_code="activities.first_licence.manage"
    ).delete()
    client = client_of(make_admin(R.COURSES_MANAGER))
    page = main_of(client.get(detail(entry)).content.decode())
    assert FIELD not in page and "Inclou la primera llicència" in page  # AC27: el veu
    tomorrow = (timezone.localdate() + datetime.timedelta(days=1)).isoformat()
    data = {
        "nou_preu": "1", "price_member_cents": "50", "price_non_member_cents": "60",
        "valid_from": tomorrow, "note": "Pujada (inventat).", "includes_first_licence": "",
    }  # fmt: skip
    assert client.post(detail(entry), data).status_code == 303
    assert TrainingCataloguePrice.objects.get(valid_from=tomorrow).includes_first_licence
    RolePermission.objects.filter(
        role__code=R.COURSES_MANAGER, permission_code="activities.first_licence.view"
    ).delete()
    page = main_of(client_of(make_admin(R.COURSES_MANAGER)).get(detail(entry)).content.decode())
    assert "primera llicència" not in page


KEY = "activities.default_requirements_mode"
SETTING_URL = reverse("administration:setting_detail", args=["activities", KEY])


def test_millores_c1_general_mode_is_shown_with_a_link_to_the_setting(client_of, manager):
    """«El de l'ajust general»: la pàgina diu el valor real i enllaça la fitxa de l'ajust."""
    page = main_of(client_of(manager).get(LIST).content.decode())
    assert "L'ajust general ara és: <strong>Avís</strong>" in page
    assert f'href="{SETTING_URL}#valor"' in page and "Canvia'l" in page
    business_settings.change(KEY, "block", manager, "Prova.")
    assert "ara és: <strong>Bloqueig</strong>" in main_of(
        client_of(manager).get(LIST).content.decode()
    )


def test_millores_c1_without_the_settings_permission_there_is_no_link(client_of, manager):
    RolePermission.objects.filter(
        role__code=R.COURSES_MANAGER, permission_code="settings.section.activities"
    ).delete()
    page = main_of(client_of(manager).get(LIST).content.decode())
    assert "ara és: <strong>Avís</strong>" in page  # el valor és de context, no una dada protegida
    assert SETTING_URL not in page and "Canvia'l" not in page


def test_r18_01b_the_empty_mode_option_says_the_value_of_the_general_setting(client_of, manager):
    """A cada tipus i al formulari de crear-ne un: «El de l'ajust general (Avís)», no «Cap»."""

    def shown():
        return html.unescape(main_of(client_of(manager).get(LIST).content.decode()))

    page = shown()
    option = '<option value=""{}>El de l\'ajust general ({})</option>'
    assert page.count(option.format("", "Avís")) == OutingType.objects.count()
    assert page.count(option.format(" selected", "Avís")) == 1  # el formulari de crear un tipus
    # La llista d'agències dels nivells de titulació (R18-07) també té un «Cap» propi: només
    # compta el selector del mode d'un tipus.
    mode_selects = re.findall(
        r'<select[^>]*name="(?:mode|default_requirements_mode)".*?</select>', page, re.S
    )
    assert mode_selects and not any(">Cap<" in select for select in mode_selects)
    business_settings.change(KEY, "block", manager, "Prova.")
    assert shown().count("El de l'ajust general (Bloqueig)") == OutingType.objects.count() + 1


def test_enc_045_agencies_are_added_and_deactivated_on_the_catalogue_page(
    client_of,
    manager,
    make_admin,  # noqa: F811
):
    """VC-55: les agències són una llista de negoci, que s'amplia des de l'app amb AC6."""
    data = {"nou_agencia": "1", "agencia-name": "Agència inventada"}
    assert client_of(make_admin(R.SECRETARY)).post(LIST, data).status_code == 404
    assert not CertificationAgency.objects.filter(name="Agència inventada").exists()
    client = client_of(manager)
    assert client.post(LIST, data).status_code == 303
    agency = CertificationAgency.objects.get(name="Agència inventada")
    assert AuditEntry.objects.filter(
        action=catalogue.TYPE_CREATED, target_type="activities.certificationagency"
    ).exists()
    page = html.unescape(main_of(client.get(LIST).content.decode()))
    assert "Agències de titulació" in page and "Agència inventada" in page
    again = client.post(LIST, data)  # repetida: l'error surt al formulari i no es desa res
    assert again.status_code == 200 and "data-errata" in again.content.decode()
    assert CertificationAgency.objects.filter(name="Agència inventada").count() == 1
    off = {"classe": "agencia", "id": agency.pk, "actiu": "0"}
    assert client.post(LIST, off).status_code == 303
    agency.refresh_from_db()
    assert not agency.active
    # La de destinació de les homologacions no es desactiva: surt el motiu, sense cap error 500.
    target = catalogue.target_agency()
    response = client.post(LIST, {**off, "id": target.pk}, follow=True)
    assert "És l'agència de destinació" in html.unescape(response.content.decode())
    target.refresh_from_db()
    assert target.active


def test_enc_047_the_official_level_is_chosen_on_the_entry_forms(client_of, manager, make_admin):  # noqa: F811
    """RN-M02-52: la fitxa nova i la d'edició deixen triar el nivell que es tramita, només entre
    els de l'agència de destinació; sense AC6, res."""
    star = catalogue.create_level(
        by=manager, name="Una estrella (inventat)", rank=10, agency=catalogue.target_agency()
    )
    padi = catalogue.create_level(
        by=manager, name="Open Water (inventat)", rank=20,
        agency=CertificationAgency.objects.get(name="PADI"),
    )  # fmt: skip
    data = {
        "kind": "course", "name": "Curs d'una estrella", "default_places": "6",
        "price_member_cents": "45", "price_non_member_cents": "60",
        "department": general().pk, "official_level": star.pk,
    }  # fmt: skip
    client = client_of(manager)
    page = html.unescape(main_of(client.get(ADD).content.decode()))
    select = re.search(r'<select[^>]*name="official_level".*?</select>', page, re.S).group()
    assert star.name in select and padi.name not in select
    assert "«Titulacions i llicències per tramitar»" in page and "els nivells de FECDAS" in page
    assert client.post(ADD, data).status_code == 303
    entry = TrainingCatalogueEntry.objects.get()
    assert entry.official_level == star

    form = client.get(detail(entry)).context["entry_form"]
    saved = {n: form[n].value() for n in form.fields if form[n].value() not in (None, False)}
    assert saved["official_level"] == star.pk
    edit = {**saved, "desa_fitxa": "1"}
    assert client.post(detail(entry), {**edit, "official_level": padi.pk}).status_code == 200
    other = client_of(make_admin(R.SECRETARY))
    assert other.post(detail(entry), {**edit, "official_level": ""}).status_code == 404
    entry.refresh_from_db()
    assert entry.official_level == star
    client = client_of(manager)
    assert client.post(detail(entry), {**edit, "official_level": ""}).status_code == 303
    entry.refresh_from_db()
    assert entry.official_level is None
