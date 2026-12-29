"""ENC-039: la pàgina dels tipus de material (T-M03-02; VC-27; MT8). Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity
from apps.activities.tests.helpers import an_open_outing
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import inventory, kinds, needs, reviews, typical
from apps.equipment.models import ActivityTypicalEquipment, EquipmentItem, EquipmentType

from .test_needs import enrol

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:equipment_types")
JUNE = datetime.date(2027, 6, 14)


def kind(name):
    return EquipmentType.objects.get(name=name)


def page(item):
    return reverse("administration:equipment_type", args=[item.pk])


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


@pytest.fixture
def outing(make_admin):  # noqa: F811
    """Sortida oberta amb jaquet i ploms al material típic."""
    activity = an_open_outing(make_admin(R.COURSES_MANAGER))
    for name in ("Jaquet", "Ploms"):
        ActivityTypicalEquipment.objects.create(
            activity=activity, equipment_type=kind(name), quantity_per_participant=1
        )
    return activity


def enrol_needing(outing, name, size=""):
    own = {f"need_{line.equipment_type.pk}": "own" for line in typical.activity_lines(outing)}
    asked = {f"need_{kind(name).pk}": "need", f"size_{kind(name).pk}": size}
    return enrol(outing, own | asked)


@pytest.mark.parametrize("role", [R.EQUIPMENT_MANAGER, R.TREASURER, R.ADMINISTRATOR, R.PRESIDENT])
def test_the_four_roles_of_vc_27_add_a_type(make_admin, login_as, role):  # noqa: F811
    client = login_as(make_admin(role), AREA_ADMIN)
    response = client.post(LIST, {"nom": " Caputxa  inventada ", "mida": "size", "revisio": "on"})
    assert response.status_code == 303
    new = kind("Caputxa inventada")
    assert (new.sizing, new.requires_review, new.active) == ("size", True, True)
    assert AuditEntry.objects.filter(action=kinds.CREATED, target_id=str(new.pk)).count() == 1


def test_the_courses_manager_only_reads_and_the_others_do_not_find_it(make_admin, login_as):  # noqa: F811
    reader, tank = make_admin(R.COURSES_MANAGER), kind("Ampolla")
    client = login_as(reader, AREA_ADMIN)
    html = main_of(client.get(LIST).content.decode())
    assert "Ampolla" in html and "<form" not in html and page(tank) not in html
    assert client.post(LIST, {"nom": "Caputxa", "mida": "size"}).status_code == 404
    assert client.get(page(tank)).status_code == 404
    with pytest.raises(Http404):
        kinds.create_type(by=reader, name="Caputxa", sizing="size")
    with pytest.raises(Http404):
        kinds.update_type(tank, by=reader, name="Botella")
    client = login_as(make_admin(R.SECRETARY), AREA_ADMIN)
    assert client.get(LIST).status_code == client.get(page(tank)).status_code == 404


@pytest.mark.parametrize("name", ["màscara", "MASCARA", " Màscara ", "", "x" * 61])
def test_a_name_is_unique_without_accents_or_case(keeper, name):
    EquipmentType.objects.filter(name="Màscara").update(active=False)  # també si és desactivat
    with pytest.raises(ValidationError):
        kinds.create_type(by=keeper, name=name, sizing="none")
    with pytest.raises(ValidationError):
        kinds.update_type(kind("Tub"), by=keeper, name=name)
    assert EquipmentType.objects.count() == 14


def test_a_type_keeps_its_own_name_with_other_accents(keeper):
    kinds.update_type(kind("Màscara"), by=keeper, name="MÀSCARA")
    [entry] = AuditEntry.objects.filter(action=kinds.CHANGED)
    assert (entry.field, entry.old_value, entry.new_value) == ("name", "Màscara", "MÀSCARA")


def test_the_measure_only_changes_while_nothing_uses_the_type(keeper, outing):
    kinds.update_type(kind("Tub"), by=keeper, sizing="size")
    assert kind("Tub").sizing == "size"
    inventory.create_item(equipment_type=kind("Neoprè"), size="M", by=keeper)
    for name in ("Neoprè", "Jaquet"):  # una peça; el material típic d'una activitat
        with pytest.raises(ValidationError, match="mida"):
            kinds.update_type(kind(name), by=keeper, sizing="none")
        assert kind(name).sizing == "size"


def test_review_is_only_required_when_every_piece_has_its_date(keeper):
    jacket = kind("Jaquet")
    first = inventory.create_item(equipment_type=jacket, size="M", by=keeper)
    old = inventory.create_item(equipment_type=jacket, size="L", by=keeper)
    inventory.change_status(old, EquipmentItem.Status.RETIRED, by=keeper, reason="Trencada")
    with pytest.raises(ValidationError) as error:
        kinds.update_type(jacket, by=keeper, requires_review=True)
    assert first.code in error.value.messages[0] and old.code not in error.value.messages[0]
    inventory.update_item(first, by=keeper, next_review_on=JUNE)
    assert kinds.update_type(jacket, by=keeper, requires_review=True).requires_review


def test_without_periodic_review_the_dates_and_the_notices_stay_and_the_page_says_so(
    keeper, login_as
):
    """Condició del PILOT: cap revisió pendent no desapareix sense dir-ho."""
    tank = inventory.create_item(
        equipment_type=kind("Ampolla"), litres=12, next_review_on=JUNE, by=keeper
    )
    review = reviews.schedule_review(tank, kind="other", due_on=JUNE, by=keeper)
    response = login_as(keeper, AREA_ADMIN).get(page(kind("Ampolla")))
    assert response.context["usage"]["dated"] == 1
    assert "les dates de les peces es queden" in main_of(response.content.decode())
    kinds.update_type(kind("Ampolla"), by=keeper, requires_review=False)
    tank.refresh_from_db()
    review.refresh_from_db()
    assert tank.next_review_on == JUNE and review.done_on is None
    assert tank in reviews.due_items(JUNE)


def test_an_inactive_type_is_not_offered_and_its_pieces_stay(keeper, login_as):
    piece = inventory.create_item(equipment_type=kind("Jaquet"), size="M", by=keeper)
    client = login_as(keeper, AREA_ADMIN)
    form = {"nom": "Jaquet", "mida": "size"}  # sense la casella «actiu»
    assert client.post(page(kind("Jaquet")), form).status_code == 303
    assert not kind("Jaquet").active
    piece.refresh_from_db()
    assert piece.type == kind("Jaquet")
    with pytest.raises(ValidationError, match="desactivat"):
        inventory.create_item(equipment_type=kind("Jaquet"), size="M", by=keeper)
    assert "Desactivat" in main_of(client.get(LIST).content.decode())


def test_an_enrolment_does_not_ask_for_an_inactive_type(keeper, outing):
    """P-1085, opció per defecte: a la inscripció no surt i no es pot demanar."""
    jacket = kind("Jaquet")
    kinds.update_type(jacket, by=keeper, active=False)
    assert set(needs.section_fields(outing)) == {f"need_{kind('Ploms').pk}"}
    with pytest.raises(ValidationError, match="ha canviat"):
        enrol_needing(outing, "Jaquet", "M")
    kinds.update_type(jacket, by=keeper, active=True)
    assert f"need_{jacket.pk}" in needs.section_fields(outing)


def test_the_page_says_who_still_asks_for_the_type(keeper, outing, login_as):
    """Qui ja l'havia demanat no el perd sense que la pàgina ho digui."""
    enrol_needing(outing, "Jaquet", "M")
    client = login_as(keeper, AREA_ADMIN)

    def shown(name):
        response = client.get(page(kind(name)))
        told = "demana aquest material" in main_of(response.content.decode())
        usage = response.context["usage"]
        return told, usage["asked"], usage["activities"]

    assert (shown("Jaquet"), shown("Ploms")) == ((True, 1, 1), (False, 0, 1))
    Activity.objects.filter(pk=outing.pk).update(status="done")
    assert shown("Jaquet") == (False, 0, 0)


def test_the_page_shows_the_errors_and_the_links(keeper, login_as):
    client = login_as(keeper, AREA_ADMIN)
    for name in ("equipment_inventory", "equipment_load"):
        assert LIST in main_of(client.get(reverse(f"administration:{name}")).content.decode())
    repeated = client.post(LIST, {"nom": "ampolla", "mida": "litres"})
    assert repeated.status_code == 200 and "«Ampolla»" in main_of(repeated.content.decode())
    inventory.create_item(equipment_type=kind("Jaquet"), size="M", by=keeper)
    # Amb peces, la mida és bloquejada: encara que s'enviï, no es canvia.
    client.post(page(kind("Jaquet")), {"nom": "Jaquet", "mida": "none", "actiu": "on"})
    assert kind("Jaquet").sizing == "size"
    refused = client.post(
        page(kind("Jaquet")), {"nom": "Jaquet", "mida": "size", "revisio": "on", "actiu": "on"}
    )
    assert refused.status_code == 200 and "MAT-0001" in main_of(refused.content.decode())
