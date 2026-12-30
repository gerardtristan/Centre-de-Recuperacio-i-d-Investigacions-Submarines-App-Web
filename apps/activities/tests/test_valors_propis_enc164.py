"""ENC-164 (decisió 134; RN-M02-71): els valors de les dades pròpies, als resultats de medi ambient
(AC14) i a la fitxa de les activitats (AC7), i què es copia en duplicar. Només dades inventades."""

import datetime
import html
import re
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.db.models import ProtectedError
from django.http import Http404
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import catalogue, custom_fields, duplicate, environment, services
from apps.activities.forms import EnvironmentalResultForm
from apps.activities.models import Activity, CustomField, CustomFieldValue, EnvironmentalSubtype
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from conftest import CommittedDataTestCase, run_together

from .helpers import a_course, an_open_outing, an_outing, cleaning, outing_type
from .test_dades_propies_enc164 import WATER, a_field, change
from .test_enrolment import _committed_manager
from .test_environment import env_outing, manager  # noqa: F401 (fixture)
from .test_formulari_per_tipus_enc142b import ADD, HTMX, meeting_data

pytestmark = pytest.mark.django_db
RECORDED, UPDATED = environment.RESULTS_RECORDED, environment.RESULTS_UPDATED
CARD = {"shown_in": "activity"}


@pytest.fixture
def desk(manager, login_as):  # noqa: F811
    return login_as(manager, AREA_ADMIN)


def one_of_each(by, **data):
    """Un camp de cada tipus de dada, amb el que s'hi escriu, el que es desa i el que es llegeix."""
    two = "Matí\nTarda"
    rows = [
        ("Superfície", {"unit": "m²"}, "number", "1234,5", Decimal("1234.5"), "1.234,5 m²"),
        ("Cost de la barca", {}, "euros", "45,50", 4550, "45,50 €"),
        ("Zona", {}, "text", " Cala inventada ", "Cala inventada", "Cala inventada"),
        ("Descripció del fons", {}, "long_text", "Sorra\ni roca", "Sorra\ni roca", "Sorra"),
        ("Hi havia xarxes", {}, "yes_no", "no", "no", "No"),
        ("Dia del cens", {}, "date", "2027-06-14", "2027-06-14", "14/06/2027"),
        ("Aigua", {"options": "Bona\nDolenta"}, "choice", "Bona", "Bona", "Bona"),
        ("Torns", {"options": two}, "choices", ["Tarda", "Matí"], two, "Matí, Tarda"),
    ]
    return [
        (a_field(by, name=name, kind=kind, **{"unit": "", **more, **data}), typed, kept, read)
        for name, more, kind, typed, kept, read in rows
    ]


def key(field):
    return f"propi_{field.pk}"


def sent(data):
    """El que envia el navegador: el formulari diu, amagat, quins camps ha ensenyat."""
    return data | {"propis": [name for name in data if name.startswith("propi_")]}


def results(activity):
    return reverse("administration:activity_environment", args=[activity.pk])


def fresh(activity):
    """El que porta, amagat, el formulari dels resultats que s'acaba d'obrir (P-1346)."""
    return {"versio": environment.version(activity)}


def text(response):
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def held(activity):
    return {value.field: custom_fields.raw(value) for value in activity.custom_values.all()}


def record(outing, by, values=None, **data):
    values = {field.pk: value for field, value in (values or {}).items()}
    return environment.record_results(outing, by=by, custom=values, **data)


def log(field, action):
    rows = AuditEntry.objects.filter(action=action, field=f"custom_field_{field.pk}")
    return [(row.old_value, row.new_value) for row in rows.order_by("pk")]


# --- Als resultats -------------------------------------------------------------------------------


def test_criterion_1_a_new_field_is_asked_saved_and_read(desk, manager):  # noqa: F811
    outing = env_outing(manager)
    assert "Dades pròpies del club" not in text(desk.get(results(outing)))
    fields = one_of_each(manager)
    page = text(desk.get(results(outing)))
    assert "Dades pròpies del club" in page and "Superfície (m²)" in page
    data = sent({key(field): typed for field, typed, _kept, _read in fields})
    assert desk.post(results(outing), data).status_code == 303
    assert held(outing) == {field: kept for field, _typed, kept, _read in fields}
    page = text(desk.get(results(outing)))
    for field, _typed, _kept, read in fields:
        shown = page.split(f"<dt>{field.name}</dt>", 1)[1].split("</dd>", 1)[0]
        assert read in shown.replace("\xa0", " ")
    # Tornar a desar el que ensenya el formulari no canvia res.
    form = desk.get(results(outing)).context["form"]
    again = sent({field.html_name: field.value() for field in form if field.value() is not None})
    before = AuditEntry.objects.count()
    assert desk.post(results(outing), again | {key(fields[0][0]): "1234,5"}).status_code == 303
    assert AuditEntry.objects.count() == before


def test_a_correction_leaves_the_old_value_and_an_empty_one_has_no_row(manager):  # noqa: F811
    field, outing = a_field(manager), env_outing(manager)
    record(outing, manager, {field: Decimal("12.50")})
    first = outing.environmental_result.recorded_at
    record(outing, manager, {field: Decimal("3")})
    record(outing, manager, {field: None})
    assert log(field, RECORDED) == [(None, "12,5 m²")]
    assert log(field, UPDATED) == [("12,5 m²", "3 m²"), ("3 m²", None)]
    assert not CustomFieldValue.objects.exists()
    outing.environmental_result.refresh_from_db()
    assert outing.environmental_result.recorded_at > first
    record(outing, manager, {field: Decimal("0")})  # zero és un valor
    assert held(outing) == {field: 0}


def test_the_log_is_read_with_the_name_and_the_value(manager, make_admin):  # noqa: F811
    """El nom i el valor que hi havia aquell dia, sense tornar a mirar el camp."""
    field, outing = a_field(manager), env_outing(manager)
    boat = a_field(manager, name="Cost de la barca", kind="euros", unit="")
    nets = a_field(manager, name="Hi havia xarxes", kind="yes_no", unit="")
    record(outing, manager, {field: Decimal("1234.5"), boat: 4550, nets: "yes"})
    change(field, manager, name="Un altre nom")
    client = admin_client(make_admin(Role.Code.ADMINISTRATOR))
    page = text(client.get(reverse("administration:audit_log"))).replace("\xa0", " ")
    for shown in ("Superfície netejada", "1.234,5 m²", "45,50 €", "Hi havia xarxes", ">Sí</td>"):
        assert shown in page
    # «4550» pot sortir als microsegons d'una hora: només compta el número sencer.
    assert "custom_field_" not in page and not re.search(r"(?<!\d)4550(?!\d)", page)


@pytest.mark.parametrize(
    ("kind", "wrong"),
    [
        ("number", [Decimal("NaN"), Decimal("1.2345"), Decimal(10) ** 9, 1.5, "12"]),
        ("euros", [-1, 1.5, True, 10**10]),
        ("text", ["x" * 201]),
        ("yes_no", ["potser"]),
        ("date", ["2027-06-14", datetime.datetime(2027, 6, 14)]),
        ("choice", ["Inventada", ["Bona", "Regular"]]),
        ("choices", [["Bona", "Inventada"]]),
    ],
)
def test_the_service_refuses_what_is_not_of_its_kind(manager, kind, wrong):  # noqa: F811
    options = WATER["options"] if kind in custom_fields.LISTS else ""
    field, outing = a_field(manager, kind=kind, unit="", options=options), env_outing(manager)
    for value in wrong:
        with pytest.raises(ValidationError, match="no val|cèntims"):
            record(outing, manager, {field: value})
    assert not CustomFieldValue.objects.exists() and not hasattr(outing, "environmental_result")


def test_criterion_6_a_required_field_only_stops_the_results(desk, manager):  # noqa: F811
    """No atura la publicació, ni els resultats que ja hi havia fins que es tornen a editar."""
    outing = env_outing(manager)
    record(outing, manager, waste_grams=1000)
    field = a_field(manager, required=True)
    kind, sub = outing_type("Sortida de medi ambient"), cleaning()
    assert an_open_outing(manager, outing_type=kind, subtype=sub).status == "open"  # publicada
    assert "1 kg" in text(desk.get(results(outing)))
    with pytest.raises(ValidationError, match=field.name):
        record(outing, manager, waste_grams=2000)
    response = desk.post(results(outing), {"kilos": "2"})
    assert response.status_code == 200 and response.context["form"].errors.keys() == {key(field)}
    outing.environmental_result.refresh_from_db()
    assert outing.environmental_result.waste_grams == 1000
    data = sent({"kilos": "2", key(field): "0"}) | fresh(outing)
    assert desk.post(results(outing), data).status_code == 303


def test_criterion_3_a_deactivated_field_is_read_but_not_asked(desk, manager):  # noqa: F811
    field, outing = a_field(manager, required=True), env_outing(manager)
    record(outing, manager, {field: Decimal("12.5")})
    catalogue.set_active(field, False, by=manager)
    response = desk.get(results(outing))
    assert "12,5 m²" in text(response) and key(field) not in response.context["form"].fields
    data = sent({"kilos": "2", key(field): "99"}) | fresh(outing)
    assert "Resultats desats." in text(desk.post(results(outing), data, follow=True))
    assert held(outing) == {field: Decimal("12.5")}  # ni es perd ni es canvia
    with pytest.raises(ValidationError, match="no es demana"):
        record(outing, manager, {field: Decimal("1")})
    with pytest.raises(ProtectedError):  # ni des del codi es pot esborrar
        field.delete()
    assert field.name not in text(desk.get(results(env_outing(manager))))


def test_a_field_is_asked_only_where_it_belongs(desk, manager):  # noqa: F811
    outing, census = env_outing(manager), EnvironmentalSubtype.objects.create(name="Cens inventat")
    everywhere = a_field(manager, name="Arreu")
    mine = a_field(manager, name="Neteges", subtypes=[cleaning()])
    kind = a_field(manager, name="Del tipus", outing_types=[outing.outing_type])
    both = a_field(manager, name="Tots dos", outing_types=[outing.outing_type],
                   subtypes=[cleaning()])  # fmt: skip
    other = a_field(manager, name="Censos", subtypes=[census])
    card = a_field(manager, name="De la fitxa", **CARD)
    asked = [field.label for field in desk.get(results(outing)).context["form"].custom()]
    assert sorted(asked) == sorted(f"{f.name} (m²)" for f in (everywhere, mine, kind, both))
    for wrong in (other, card):
        desk.post(results(outing), sent({key(wrong): "5"}))  # al formulari, s'ignora
        with pytest.raises(ValidationError, match="no es demana"):
            record(outing, manager, {wrong: Decimal("5")})
    assert not CustomFieldValue.objects.exists()


def test_the_values_follow_the_permission_of_the_results(make_admin, login_as, manager):  # noqa: F811
    """AC14: «Cons.» llegeix i no desa. Qui només té AC7 hi entra pels comentaris i no els veu."""
    field, outing = a_field(manager), env_outing(manager)
    record(outing, manager, {field: Decimal("12.5")})
    board = login_as(make_admin(Role.Code.BOARD), AREA_ADMIN)
    page = text(board.get(results(outing)))
    assert "12,5 m²" in page and key(field) not in page
    assert board.post(results(outing), sent({key(field): "1"})).status_code in (403, 404)
    secretary = login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN)
    response = secretary.get(results(outing))
    assert field.name not in response.content.decode()
    assert held(outing) == {field: Decimal("12.5")}


# --- A la fitxa ----------------------------------------------------------------------------------


def test_the_activity_form_asks_for_the_fields_of_its_type(desk, manager):  # noqa: F811
    meeting, talk = outing_type("Reunió"), outing_type("Conferència")
    room = a_field(manager, name="Sala", kind="text", unit="", **CARD, outing_types=[meeting, talk])
    seats = a_field(manager, name="Cadires", unit="", **CARD, outing_types=[talk])
    assert key(room) not in desk.get(ADD).context["form"].fields  # encara no hi ha tipus
    data = sent(meeting_data(manager, **{key(room): "Sala gran"}))
    form = desk.post(ADD, data | {"outing_type": talk.pk}, **HTMX).context["form"]
    assert form[key(room)].value() == "Sala gran" and key(seats) in form.fields
    assert (
        desk.post(ADD, sent(data | {key(seats): "30"})).status_code == 303
    )  # la cadira no hi toca
    activity = Activity.objects.get()
    assert held(activity) == {room: "Sala gran"}
    assert log(room, services.ACTIVITY_CREATED) == [(None, "Sala gran")]
    detail = reverse("administration:activity_detail", args=[activity.pk])
    assert "<dt>Sala</dt><dd>Sala gran</dd>" in text(desk.get(detail))

    edit = reverse("administration:activity_edit", args=[activity.pk])
    form = desk.get(edit).context["form"]
    assert form[key(room)].value() == "Sala gran"
    data |= {key(room): "Sala petita", "department": activity.department_id, "versio": form.version}
    assert desk.post(edit, data).status_code == 303
    assert held(activity) == {room: "Sala petita"}
    assert log(room, services.ACTIVITY_UPDATED) == [("Sala gran", "Sala petita")]


def test_the_subtype_brings_its_fields(desk, manager):  # noqa: F811
    field = a_field(manager, name="Bosses", unit="", **CARD, subtypes=[cleaning()])
    kind = outing_type("Sortida de medi ambient").pk
    data = {"camps_de": kind, "outing_type": kind, "title": "Neteja inventada"}
    response = desk.post(ADD, data, **HTMX)
    assert key(field) not in response.context["form"].fields
    assert "change from:#id_subtype" in response.content.decode()
    form = desk.post(ADD, data | {"subtype": cleaning().pk}, **HTMX).context["form"]
    assert key(field) in form.fields and form["title"].value() == "Neteja inventada"
    assert not Activity.objects.exists()


def test_a_course_has_only_the_fields_for_everything(desk, manager):  # noqa: F811
    everything = a_field(manager, name="Notes de sala", kind="text", unit="", **CARD)
    a_field(manager, name="Només sortides", **CARD, outing_types=[outing_type()])
    course = a_course(manager)
    page = desk.get(reverse("administration:activity_edit", args=[course.pk]))
    asked = [name for name in page.context["form"].fields if name.startswith("propi_")]
    assert asked == [key(everything)]
    services.update_activity(course, by=manager, custom={everything.pk: "Aula 1"})
    assert held(course) == {everything: "Aula 1"}


def test_changing_the_type_keeps_the_value_in_sight(desk, manager):  # noqa: F811
    field = a_field(manager, name="Calat", **CARD, outing_types=[outing_type()])
    dive = an_outing(manager, custom={field.pk: Decimal("20")})
    services.update_activity(dive, by=manager, outing_type=outing_type("Sèniors"))
    page = text(desk.get(reverse("administration:activity_detail", args=[dive.pk])))
    assert "<dt>Calat</dt><dd>20 m²</dd>" in page


def test_ac7_is_needed_to_write_them(make_admin, manager):  # noqa: F811
    field, dive = a_field(manager, **CARD), an_outing(manager)
    with pytest.raises(Http404):
        services.update_activity(
            dive, by=make_admin(Role.Code.INSTRUCTOR), custom={field.pk: Decimal("1")}
        )
    assert not CustomFieldValue.objects.exists()


def test_criterion_7_duplicating_copies_the_card_and_not_the_results(manager):  # noqa: F811
    cards = one_of_each(manager, **CARD)
    gone = a_field(manager, name="Ja no es demana", **CARD)
    result = a_field(manager, name="Dels resultats")
    outing = env_outing(manager)
    values = {field.pk: kept for field, _typed, kept, _read in cards}
    values[cards[5][0].pk] = datetime.date(2027, 6, 14)
    values[cards[7][0].pk] = ["Matí", "Tarda"]
    Activity.objects.filter(pk=outing.pk).update(status="draft")
    services.update_activity(outing, by=manager, custom=values | {gone.pk: Decimal("1")})
    Activity.objects.filter(pk=outing.pk).update(status="done")
    record(outing, manager, {result: Decimal("9")})
    catalogue.set_active(gone, False, by=manager)
    copy = duplicate.duplicate(outing, datetime.date(2028, 6, 14), by=manager)
    assert held(copy) == {field: kept for field, _typed, kept, _read in cards}
    assert held(outing)[result] == 9


def test_the_copy_locks_the_fields_in_the_same_order_as_saving(manager):  # noqa: F811
    outing = an_outing(manager, custom={a_field(manager, **CARD).pk: Decimal("1")})
    with CaptureQueriesContext(connection) as found:
        duplicate.duplicate(outing, datetime.date(2028, 6, 14), by=manager)
    (read,) = [q["sql"] for q in found if 'FROM "activities_customfieldvalue"' in q["sql"]]
    assert read.endswith('ORDER BY "activities_customfieldvalue"."field_id" ASC')


# --- El que s'escriu i el que s'ha ensenyat (revisió de l'ENC-164) -------------------------------


@pytest.mark.parametrize(
    ("typed", "number"),
    [
        ("1.234", "1234"), ("1.234,5", "1234.5"), ("1.234.567", "1234567"), ("12.5", "12.5"),
        ("-1.234", "-1234"), ("12,5", "12.5"), ("1234", "1234"),
        ("0.500", "0.5"),  # cap nombre no comença amb zero milers
    ],
)  # fmt: skip
def test_a_dot_can_be_for_thousands(manager, typed, number):  # noqa: F811
    field, outing = a_field(manager), env_outing(manager)
    data = sent({key(field): typed, "kilos": typed if len(typed) < 8 else ""})
    form = EnvironmentalResultForm(data, activity=outing)
    assert form.is_valid() or list(form.errors) == ["kilos"]  # els quilos, mai negatius
    assert form.cleaned_data[key(field)] == Decimal(number)
    if form.cleaned_data.get("kilos") is not None:
        assert form.service_data()["waste_grams"] == Decimal(number) * 1000


def as_shown(client, url, **changes):
    """Torna a enviar el formulari tal com es veu a la pantalla, amb aquests canvis."""
    form = client.get(url).context["form"]
    data = {name: form[name].value() for name in form.fields}
    data = {n: v for n, v in data.items() if v not in (None, False, "", [])}
    if closes := data.get("registration_closes_at"):
        data["registration_closes_at"] = closes.strftime("%Y-%m-%dT%H:%M")
    if kind := getattr(form, "chosen_type", None):
        data["camps_de"] = kind.pk
    data["versio"] = form.version
    return data | {"propis": [n for n in form.fields if n.startswith("propi_")]} | changes


def test_a_card_field_nobody_saw_keeps_its_value(desk, manager):  # noqa: F811
    """Sense JavaScript, en tornar a posar el subtipus, el camp no era al formulari enviat."""
    bags = a_field(manager, name="Bosses", kind="text", unit="", **CARD, subtypes=[cleaning()])
    outing = env_outing(manager, custom={bags.pk: "vint"})
    census = EnvironmentalSubtype.objects.create(name="Cens inventat")
    Activity.objects.filter(pk=outing.pk).update(subtype=census, status="draft")
    edit = reverse("administration:activity_edit", args=[outing.pk])
    response = desk.post(edit, as_shown(desk, edit, subtype=cleaning().pk))
    assert response.status_code == 303, response.context["form"].errors
    outing.refresh_from_db()
    assert outing.subtype == cleaning() and held(outing) == {bags: "vint"}
    # Ara ja es veu, i es pot buidar.
    assert desk.post(edit, as_shown(desk, edit, **{key(bags): ""})).status_code == 303
    assert held(outing) == {}


def test_a_result_nobody_saw_keeps_its_value(desk, manager):  # noqa: F811
    field, outing = a_field(manager), env_outing(manager)
    record(outing, manager, {field: Decimal("12.5")})
    strange = {"propis": ["propi_99999999999999999999", "propi_x", "kilos"], "kilos": "2"}
    for data in ({"kilos": "2"}, strange):
        assert desk.post(results(outing), data | fresh(outing)).status_code == 303
        assert held(outing) == {field: Decimal("12.5")}
    # En tornar a pintar un formulari amb un error, tampoc: no hi surt buit.
    response = desk.post(results(outing), {"kilos": "molts"})
    assert response.status_code == 200 and not response.context["form"].custom()
    change(field, manager, required=True)  # obligatori i ja en té: no cal ensenyar-lo
    assert desk.post(results(outing), {"kilos": "3"} | fresh(outing)).status_code == 303


def test_a_required_field_nobody_saw_is_asked(desk, manager):  # noqa: F811
    outing = env_outing(manager)
    field = a_field(manager, required=True)  # creat mentre el formulari era obert
    response = desk.post(results(outing), {"kilos": "2", "species": "Nacra"})
    form = response.context["form"]
    assert response.status_code == 200 and form.errors.keys() == {key(field)}
    assert f'name="propis" value="{key(field)}"' in text(response)
    assert form["species"].value() == "Nacra" and not hasattr(outing, "environmental_result")


def test_unchecking_every_box_empties_the_value(desk, manager):  # noqa: F811
    turns = {"kind": "choices", "unit": "", "options": "Matí\nTarda"}
    result, card = a_field(manager, name="R", **turns), a_field(manager, name="F", **turns, **CARD)
    outing = env_outing(manager, custom={card.pk: ["Matí"]})
    record(outing, manager, {result: ["Tarda"]})
    data = {"propis": key(result)} | fresh(outing)
    assert desk.post(results(outing), data).status_code == 303
    assert held(outing) == {card: "Matí"}
    Activity.objects.filter(pk=outing.pk).update(status="draft")
    edit = reverse("administration:activity_edit", args=[outing.pk])
    data = as_shown(desk, edit)
    del data[key(card)]
    form = desk.post(edit, data, **HTMX).context["form"]  # tampoc en redibuixar-lo
    assert not form[key(card)].value()
    assert desk.post(edit, data).status_code == 303 and held(outing) == {}


def test_a_value_for_a_field_that_was_closed_meanwhile_is_not_lost_in_silence(desk, manager):  # noqa: F811
    day = {"kind": "date", "unit": ""}
    result, other = a_field(manager), a_field(manager, name="Dia del cens", **day)
    card, outing = a_field(manager, name="Bosses", **CARD), env_outing(manager)
    record(outing, manager, {other: datetime.date(2027, 6, 14)})
    data = as_shown(desk, results(outing), **{key(result): "99"})
    for field in (result, other):
        catalogue.set_active(field, False, by=manager)
    page = text(desk.post(results(outing), data, follow=True))
    assert "«Superfície netejada» no s'ha desat" in page
    assert "«Dia del cens» no" not in page  # no s'havia canviat
    assert held(outing) == {other: "2027-06-14"}

    Activity.objects.filter(pk=outing.pk).update(status="draft")
    edit = reverse("administration:activity_edit", args=[outing.pk])
    data = as_shown(desk, edit, **{key(card): "12"})
    catalogue.set_active(card, False, by=manager)
    assert "«Bosses» no s'ha desat" in text(desk.post(edit, data, follow=True))


# --- Interns, i dues persones alhora -------------------------------------------------------------


def test_nothing_reaches_the_public_website(client, manager):  # noqa: F811
    field = a_field(manager, name="Camp intern", kind="text", unit="", **CARD)
    outing = an_open_outing(manager)
    services.update_activity(outing, by=manager, custom={field.pk: "Valor intern"})
    listing = client.get(reverse("activities:public_list"))
    page = client.get(reverse("activities:public_detail", args=[outing.pk]))
    for response in (listing, page):
        assert "Camp intern" not in text(response) and "Valor intern" not in text(response)
        assert outing.title in text(response)


def test_the_queries_of_the_tab_do_not_grow_with_the_fields(desk, manager):  # noqa: F811
    outing = env_outing(manager)

    def queries():
        with CaptureQueriesContext(connection) as found:
            assert desk.get(results(outing)).status_code == 200
        return len(found)

    record(outing, manager, {a_field(manager): Decimal("1")})
    queries()
    before = queries()
    record(outing, manager, {f: typed for f, typed, *_ in one_of_each(manager)[2:3]})
    assert queries() == before


class TestTwoPeopleAtOnce(CommittedDataTestCase):
    def test_both_savings_are_in_the_log(self):
        """Com els altres resultats: es fan l'un darrere l'altre i el registre diu què hi havia."""
        by = _committed_manager()
        field, outing = a_field(by), env_outing(by)
        saving = [lambda n=n: record(outing, by, {field: Decimal(n)}).pk for n in (1, 2)]
        assert len(set(run_together(saving))) == 1
        ((nothing, first),) = log(field, RECORDED)
        ((old, new),) = log(field, UPDATED)
        assert nothing is None and old == first and {first, new} == {"1 m²", "2 m²"}
        assert held(outing) == {field: Decimal(new.split()[0])}

    def test_the_unit_cannot_change_while_the_first_value_is_saved(self):
        by = _committed_manager()
        field, outing = a_field(by), env_outing(by)

        def rename():
            try:
                return change(CustomField.objects.get(pk=field.pk), by, unit="ha")
            except ValidationError:
                return []

        _pk, changed = run_together([lambda: record(outing, by, {field: Decimal(1)}).pk, rename])
        logged = AuditEntry.objects.filter(field="unit").first()
        value = AuditEntry.objects.filter(field=f"custom_field_{field.pk}").get()
        # O es canvia abans de desar el valor, o ja no es pot.
        assert not changed or logged.pk < value.pk
