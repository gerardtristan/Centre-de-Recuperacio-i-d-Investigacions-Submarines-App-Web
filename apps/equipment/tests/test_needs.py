"""T-M03-07: bloc del formulari d'inscripció i necessitats (P-M03-C; HU-M03-04; MT1). Només dades
inventades."""

import pytest
from django.core.exceptions import ValidationError

from apps.activities import enrolment, extensions
from apps.activities.models import Enrolment, OutingType
from apps.activities.tests.helpers import BEFORE_DEADLINE, a_member, an_open_outing
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import needs, typical
from apps.equipment.models import EquipmentNeed, EquipmentType
from apps.equipment.tests.helpers import default_line

pytestmark = pytest.mark.django_db


def kind(name):
    return EquipmentType.objects.get(name=name)


@pytest.fixture
def outing(make_admin):  # noqa: F811
    """Sortida d'immersió amb jaquet (talla), ampolla (litres) i ploms (sense mida) típics."""
    for name in ("Jaquet", "Ampolla", "Ploms"):
        default_line(name, outing_type=OutingType.objects.get(name="Sortida de busseig"))
    return an_open_outing(make_admin(Role.Code.COURSES_MANAGER))


def answers(outing, **changes):
    """Tot propi, i `changes` amb el nom del tipus: `Jaquet=("need", "M")`."""
    data = {f"need_{line.equipment_type.pk}": "own" for line in typical.activity_lines(outing)}
    for name, (choice, *size) in changes.items():
        data[f"need_{kind(name).pk}"] = choice
        if size:
            data[f"size_{kind(name).pk}"] = size[0]
    return data


def enrol(activity, given, first="Sòcia"):
    account = a_member(first)
    return enrolment.enrol(
        activity, account.person, channel="account", actor=account,
        answers={needs.SECTION_KEY: given}, now=BEFORE_DEADLINE,
    )  # fmt: skip


def test_the_03_registers_its_block_with_one_question_per_typical_type(outing):
    section = next(s for s in extensions.enrolment_sections() if s.key == needs.SECTION_KEY)
    fields = section.fields(outing, None)
    jacket, tank, weights = kind("Jaquet").pk, kind("Ampolla").pk, kind("Ploms").pk
    assert set(fields) == {
        f"need_{jacket}",
        f"size_{jacket}",
        f"need_{tank}",
        f"litres_{tank}",
        f"need_{weights}",
    }


def test_hu_m03_04_needs_are_saved_with_the_enrolment(outing):
    jacket, tank, weights = kind("Jaquet").pk, kind("Ampolla").pk, kind("Ploms").pk
    row = enrol(outing, {
        f"need_{jacket}": "need", f"size_{jacket}": " M ",
        f"need_{tank}": "need", f"litres_{tank}": 12,
        f"need_{weights}": "own",
    })  # fmt: skip
    saved = {
        n.equipment_type.name: (n.brings_own, n.size, n.litres) for n in needs.needs_of(outing)
    }
    assert saved == {
        "Jaquet": (False, "M", None),
        "Ampolla": (False, "", 12),
        "Ploms": (True, "", None),
    }
    assert all(n.enrolment_id == row.pk for n in needs.needs_of(outing))


def test_a_needed_piece_needs_its_size_and_nothing_is_saved_otherwise(outing):
    fins = kind("Aletes").pk
    for wrong in (
        answers(outing, Jaquet=("need",)),
        answers(outing) | {f"need_{fins}": "need", f"size_{fins}": "42"},  # no és de l'activitat
        answers(outing, Jaquet=("potser",)),
    ):
        with pytest.raises(ValidationError):
            enrol(outing, wrong)
    assert not Enrolment.objects.exists() and not EquipmentNeed.objects.exists()
    row = enrol(outing, answers(outing))  # si el porta, la talla no cal
    assert EquipmentNeed.objects.filter(enrolment=row, brings_own=True).count() == 3


def test_a_waitlisted_enrolment_keeps_its_needs(outing):
    outing.max_places = 1
    outing.save(update_fields=["max_places"])
    enrol(outing, answers(outing), "Primera")
    second = enrol(outing, answers(outing, Jaquet=("need", "L")), "Segona")
    assert second.status == Enrolment.Status.WAITLISTED
    assert EquipmentNeed.objects.get(enrolment=second, brings_own=False).size == "L"
