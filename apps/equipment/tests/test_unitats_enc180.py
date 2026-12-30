"""ENC-180 (c), P-1358 B (RN-M03-13): a qui li falten unitats del que necessita, l'activitat no es
pot tancar, tret que algú marqui que no li calen. Graella i tancament fan el mateix càlcul. Val
també amb els càrrecs apagats. Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.closing import closing_blockers
from apps.activities.models import Activity
from apps.activities.tests.helpers import an_open_course
from apps.activities.tests.test_attendance import a_session, enrolled, opened
from apps.core import privacy
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, bulk, detail, grid, handover, kinds, need_changes
from apps.equipment.models import EquipmentNeed

from .test_assignments import JUNE, jacket, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_graella_enc150 import asks, cells, key, page, pieces, says

pytestmark = pytest.mark.django_db
DAY = datetime.timedelta(days=1)
ONE = "Hi ha 1 necessitat de material sense totes les unitats assignades."


def missing(activity):
    """El que diu el tancament, que ha de ser el mateix que diu la graella."""
    said = [text for text in closing_blockers(activity) if "sense totes les unitats" in text]
    assert bool(said) == bool(grid.missing(grid.build(activity, bulk.confirmed(activity))))
    return said


def give(who, keeper, **more):  # noqa: F811
    row = assignments.assign_club(who, jacket(keeper), by=keeper, **more)
    return handover.give_back(handover.deliver(row, by=keeper), by=keeper)


@pytest.fixture
def activity(manager):  # noqa: F811
    """Ja feta, com quan es tanca, i en calen dues unitats."""
    activity = outing(manager)
    asks(activity, "Jaquet", quantity=2)
    return opened(activity, Activity.Status.DONE)


@pytest.fixture
def ana(activity, keeper):  # noqa: F811
    """En necessita dues i en té una."""
    who = enrolled(activity, "Ana")
    says(who, size="M")
    give(who, keeper)
    return who


def test_one_of_two_units_is_pending_until_the_second(activity, ana, keeper):  # noqa: F811
    assert missing(activity) == [ONE]
    give(ana, keeper)
    assert missing(activity) == [] and closing_blockers(activity) == []


def test_someone_says_that_they_are_not_needed(login_as, activity, ana, keeper):  # noqa: F811
    client, url = login_as(keeper, AREA_ADMIN), page(activity, key(ana))
    html = main_of(client.get(url).content.decode())
    assert "En té 1 de 2." in html and "No li cal res més" in html
    response = client.post(url, {"prou": "1"})
    assert response.status_code == 303 and response["Location"].endswith(f"#participant-{ana.pk}")
    assert missing(activity) == [] and pieces(activity)["Ana"]["estat"] == "club"
    assert "No li cal res més" in pieces(activity)["Ana"]["nota"]
    entry = AuditEntry.objects.get(action=need_changes.CHANGED)
    assert (entry.actor_account, entry.target_id) == (keeper, str(ana.pk))
    assert "no li cal res més" in entry.new_value
    # Es pot desfer, i dir-ho dues vegades no apunta res més.
    need_changes.mark_enough(ana, kind("Jaquet"), True, by=keeper)
    assert AuditEntry.objects.filter(action=need_changes.CHANGED).count() == 1
    assert "Torna-ho a comptar" in main_of(client.get(url).content.decode())
    client.post(url, {"prou": "0"})
    assert missing(activity) == [ONE]


def test_with_none_it_can_also_be_marked_and_opened_again(activity, keeper):  # noqa: F811
    who = enrolled(activity, "Biel")
    says(who, size="M")
    assert missing(activity) == [ONE]
    need_changes.mark_enough(who, kind("Jaquet"), True, by=keeper)
    assert missing(activity) == []
    shown = pieces(activity, can_assign=False)["Biel"]
    assert (shown["estat"], shown["nota"]) == ("no_demanat", "No li cal res més") and shown["url"]
    assert bulk.plan(activity, bulk.CLUB).skipped == []  # en bloc tampoc no se n'hi assigna cap
    assert detail.journey_stages([who]) == {}  # «Com va» no n'espera cap
    assert kinds.usage(kind("Jaquet"))["asked"] == 0
    (need,) = privacy.export_person(who.person)["material"]["necessitats"]
    assert need["no_li_cal_res_mes"] is True


def test_only_who_assigns_can_mark_it(login_as, make_admin, activity, ana, keeper):  # noqa: F811
    teacher = make_admin(Role.Code.INSTRUCTOR)  # ni és la seva activitat
    with pytest.raises(Http404):
        need_changes.mark_enough(ana, kind("Jaquet"), True, by=teacher)
    reads = make_admin(Role.Code.EQUIPMENT_MANAGER, without=("equipment.assignments.manage",))
    client, url = login_as(reads, AREA_ADMIN), page(activity, key(ana))
    assert "No li cal res més" not in main_of(client.get(url).content.decode())
    assert client.post(url, {"prou": "1"}).status_code == 404
    assert not EquipmentNeed.objects.filter(enough=True).exists()


def test_not_in_a_closed_activity_nor_for_who_brings_it(activity, ana, keeper):  # noqa: F811
    own = enrolled(activity, "Carla")
    says(own, own=True)
    with pytest.raises(ValidationError):
        need_changes.mark_enough(own, kind("Jaquet"), True, by=keeper)
    opened(activity, Activity.Status.CLOSED)
    with pytest.raises(ValidationError, match="ja s'ha tancat"):
        need_changes.mark_enough(ana, kind("Jaquet"), True, by=keeper)


def test_asking_for_something_else_drops_the_mark(activity, ana, keeper):  # noqa: F811
    need_changes.mark_enough(ana, kind("Jaquet"), True, by=keeper)
    pk = kind("Jaquet").pk

    def save(size):
        seen = need_changes.state({pk: EquipmentNeed.objects.get(enrolment=ana)})
        data = {f"need_{pk}": "need", f"size_{pk}": size}
        return need_changes.change_for(ana, kind("Jaquet"), data, by=keeper, seen=seen)

    assert save("M") == [] and missing(activity) == []  # el mateix: la marca es queda
    assert save("L") == ["Jaquet"] and missing(activity) == [ONE]


def test_optional_own_and_silent(activity, manager, keeper):  # noqa: F811
    """No bloquegen: qui porta el seu, qui no ha respost ni qui no vol un opcional. Un opcional
    demanat, sí."""
    asks(activity, "Aletes", required=False)
    own, _silent, wants = (enrolled(activity, name) for name in ("Ana", "Biel", "Carla"))
    says(own, own=True)
    assert missing(activity) == []
    says(wants, "Aletes", size="40")
    assert missing(activity) == [ONE]
    assignments.assign_own(wants, kind("Aletes"), by=keeper)  # al final porta el seu
    assert missing(activity) == []


def test_a_course_with_a_piece_for_each_class(manager, keeper):  # noqa: F811
    """La mateixa cosa, classe per classe, no se suma: en compten les de la classe que en té més. La
    d'un reforç no compta."""
    course = an_open_course(manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY)
    who = enrolled(course, "Ana")
    says(who, size="M")
    one, two, extra = (a_session(manager, course, JUNE + n * DAY) for n in range(3))
    extra.reinforcement_for = who
    extra.save()
    give(who, keeper, session=extra)
    assert missing(course) == [ONE]
    give(who, keeper, session=one)
    assert missing(course) == []
    cell = cells(course)["Ana", "Jaquet"]
    assert f"classe del {JUNE:%d/%m/%Y}" in " ".join(row.what for row in cell["rows"])
    asks(course, "Jaquet", quantity=2)
    give(who, keeper, session=two)
    assert missing(course) == [ONE]  # una a cada classe, i en calen dues
    assert cells(course)["Ana", "Jaquet"]["have"] == 1
    give(who, keeper, session=two)
    assert missing(course) == []


def test_a_cancelled_activity_misses_nothing(activity, ana):
    opened(activity, Activity.Status.CANCELLED)
    ana.status, ana.cancelled_reason = "cancelled", "Vent (inventat)."
    ana.save()
    assert missing(activity) == []


def test_the_address_of_a_cell_still_needs_the_activity(login_as, activity, ana, keeper):  # noqa: F811
    client = login_as(keeper, AREA_ADMIN)
    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    client.post(url, {"prou": "1"})  # sense casella no fa res
    assert missing(activity) == [ONE]
