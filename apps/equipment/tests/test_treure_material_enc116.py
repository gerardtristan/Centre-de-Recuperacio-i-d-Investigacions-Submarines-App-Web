"""ENC-116 (decisió 133): «Treu-la», una assignació encara no lliurada, amb motiu (MAN-67;
RN-M03-12 i 20; MT6), i el material propi, que segueix els dies de l'activitat com el llogat
(MAN-72; RN-M03-06). Només dades inventades."""

import html

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import sessions
from apps.activities.tests.helpers import a_course
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, handover, rentals
from apps.equipment.models import EquipmentAssignment, RentalList

from .test_assignment_views import page
from .test_assignments import JUNE, jacket, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_date_change_enc095 import DAY, JULY, days, redate
from .test_rental_charges import centre, rent, switch_on  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
A, R = EquipmentAssignment.Status, Role.Code
WHY = "Era per a una altra persona (inventat)."
TELL, NO_TELL = "Avisa el centre", "No cal avisar el centre"
CHARGE = "Què passa amb el càrrec del lloguer"


def treu(row):
    return reverse("administration:equipment_assignment_cancel", args=[row.activity_id, row.pk])


def read(client, url):
    return html.unescape(main_of(client.get(url).content.decode()))


def cell(row):
    """La casella de la graella, on ara hi ha «Treu-la» (ENC-150)."""
    return f"{page(row.activity)}?casella={row.enrolment_id}-{row.equipment_type_id}"


@pytest.fixture
def row(manager, keeper):  # noqa: F811
    return assignments.assign_club(enrolled(outing(manager), "Ana"), jacket(keeper), by=keeper)


# --- MAN-67: «Treu-la» ----------------------------------------------------------------------------


def test_the_keeper_takes_out_a_wrong_assignment_with_a_reason(login_as, keeper, row):  # noqa: F811
    client = login_as(keeper, AREA_ADMIN)
    assert treu(row) in read(client, cell(row))
    shown = read(client, treu(row))
    assert row.item.code in shown and "Ana" in shown
    for text in (TELL, NO_TELL, CHARGE):  # només d'un lloguer
        assert text not in shown

    answer = html.unescape(client.post(treu(row), {"motiu": "  "}).content.decode())
    assert "Cal el motiu per treure-la." in answer
    row.refresh_from_db()
    assert row.status == A.PLANNED

    response = client.post(treu(row), {"motiu": WHY})
    assert (response.status_code, response["Location"]) == (
        303,
        f"{page(row.activity)}#participant-{row.enrolment_id}",
    )
    row.refresh_from_db()
    assert row.status == A.CANCELLED
    entry = AuditEntry.objects.get(action=handover.STATUS_CHANGED)
    assert (entry.actor_account, entry.old_value, entry.new_value, entry.reason) == (
        keeper, A.PLANNED, A.CANCELLED, WHY,
    )  # fmt: skip
    assert row.item in assignments.available_items(row.activity, row.equipment_type)
    shown = read(client, page(row.activity))
    assert "Ana" in shown and row.item.code not in shown.split("Assigna material")[0]


@pytest.mark.parametrize("status", [A.DELIVERED, A.RETURNED, A.NOT_USED, A.CANCELLED])
def test_only_what_is_not_given_out_yet(login_as, keeper, row, status):  # noqa: F811
    EquipmentAssignment.objects.filter(pk=row.pk).update(status=status)
    client = login_as(keeper, AREA_ADMIN)
    where = page(row.activity) if status == A.CANCELLED else cell(row)
    assert treu(row) not in read(client, where)
    for response in (client.get(treu(row)), client.post(treu(row), {"motiu": WHY})):
        assert response.status_code == 303
        said = [str(message) for message in get_messages(response.wsgi_request)]
        assert "Ja no es pot treure" in said[-1]
    row.refresh_from_db()
    assert row.status == status and not AuditEntry.objects.filter(reason=WHY).exists()


@pytest.mark.parametrize("role", [R.SECRETARY, R.BOARD, R.INSTRUCTOR])
def test_without_mt6_it_is_not_found(login_as, make_admin, row, role):  # noqa: F811
    """L'instructor no fa cap classe d'aquesta activitat."""
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.get(treu(row)).status_code == 404
    assert client.post(treu(row), {"motiu": WHY}).status_code == 404
    row.refresh_from_db()
    assert row.status == A.PLANNED


def test_who_only_looks_sees_no_button(login_as, keeper, row):  # noqa: F811
    RolePermission.objects.filter(
        role__code=R.EQUIPMENT_MANAGER, permission_code=assignments.ASSIGN
    ).delete()
    client = login_as(keeper, AREA_ADMIN)
    assert treu(row) not in read(client, page(row.activity))
    assert client.post(treu(row), {"motiu": WHY}).status_code == 404


def test_the_instructor_only_in_the_activities_where_they_teach(
    login_as,
    make_admin,  # noqa: F811
    manager,  # noqa: F811
    keeper,  # noqa: F811
    row,
):
    teacher, theirs = make_admin(R.INSTRUCTOR), outing(manager)
    a_session(manager, theirs, JUNE, teacher.person)
    own = assignments.assign_club(enrolled(theirs, "Biel"), jacket(keeper), by=keeper)
    client = login_as(teacher, AREA_ADMIN)
    assert client.post(treu(own), {"motiu": WHY}).status_code == 303
    own.refresh_from_db()
    assert own.status == A.CANCELLED
    wrong = reverse("administration:equipment_assignment_cancel", args=[theirs.pk, row.pk])
    assert client.post(wrong, {"motiu": WHY}).status_code == 404  # és d'una altra activitat


def test_of_a_rental_it_says_whether_the_centre_has_the_list(
    login_as,
    manager,  # noqa: F811
    keeper,  # noqa: F811
    centre,  # noqa: F811
):
    activity = outing(manager)
    first = rent(activity, centre, keeper)
    client = login_as(keeper, AREA_ADMIN)
    assert NO_TELL in read(client, treu(first))
    listed = rentals.generate(activity, centre, by=keeper).rental_list
    assert NO_TELL in read(client, treu(first))  # generada, però no enviada
    rentals.mark_sent(listed, by=keeper)
    shown = read(client, treu(first))
    assert TELL in shown and centre.name in shown and NO_TELL not in shown
    assert CHARGE not in shown  # el cobrament del lloguer continua apagat
    later = rent(activity, centre, keeper, "Biel")  # aquella llista encara no el portava
    assert NO_TELL in read(client, treu(later))


LISTING = "administration:equipment_assignments"
OUT = "S'ha tret material que aquest centre ja té a la llista de lloguer"


@pytest.fixture
def listed(manager, keeper, centre):  # noqa: F811
    """Dos lloguers del mateix centre, que ja en té la llista."""
    activity = outing(manager)
    rows = [rent(activity, centre, keeper, name) for name in ("Ana", "Biel")]
    rentals.mark_sent(rentals.generate(activity, centre, by=keeper).rental_list, by=keeper)
    return activity, rows


def test_man_86_the_listing_remembers_the_centre_until_it_gets_a_new_list(login_as, keeper, listed):  # noqa: F811
    activity, (first, second) = listed
    rental_page = reverse("administration:equipment_rental_list", args=[activity.pk])
    client = login_as(keeper, AREA_ADMIN)
    assert TELL not in read(client, reverse(LISTING)) + read(client, rental_page)
    client.post(treu(first), {"motiu": WHY})
    client.post(treu(second), {"motiu": WHY})
    assert TELL in read(client, reverse(LISTING))
    shown = read(client, rental_page)
    assert OUT in shown and first.centre.name in shown

    # Ja no hi queda cap lloguer: la llista nova, buida, també es pot enviar.
    client.post(rental_page, {"genera": first.centre_id})
    assert TELL in read(client, reverse(LISTING))  # generada, però no enviada
    latest = RentalList.objects.order_by("-pk").first()
    client.post(rental_page, {"enviada": latest.pk})
    assert TELL not in read(client, reverse(LISTING)) + read(client, rental_page)


def test_man_86_only_what_the_centre_has_on_its_list(login_as, keeper, centre, listed):  # noqa: F811
    activity, _rows = listed
    later = rent(activity, centre, keeper, "Carla")
    handover.cancel(later, by=keeper, reason=WHY)
    assert rentals.centres_to_warn(activity) == []


def test_man_86_also_when_the_enrolment_is_cancelled(keeper, listed):  # noqa: F811
    activity, (first, _second) = listed
    first.enrolment.status, first.enrolment.cancelled_reason = "cancelled", WHY
    first.enrolment.save()
    assert list(rentals.removed()) == [first]
    assert rentals.centres_to_warn(activity) == [first.centre]


def test_of_a_rental_with_a_charge_it_is_voided(
    login_as,
    manager,  # noqa: F811
    keeper,  # noqa: F811
    centre,  # noqa: F811
    switch_on,  # noqa: F811
):
    """Amb l'interruptor encès només a la prova. El pagat, a `test_lloguer_pagat_enc106.py`."""
    row = rent(outing(manager), centre, keeper)
    client = login_as(keeper, AREA_ADMIN)
    assert CHARGE in read(client, treu(row))
    assert client.post(treu(row), {"motiu": WHY}).status_code == 303
    row.charge.refresh_from_db()
    assert (row.charge.status, row.charge.cancel_reason) == ("cancelled", WHY)


def test_the_reason_leaves_the_log_with_the_person(login_as, make_admin, keeper, row):  # noqa: F811
    login_as(keeper, AREA_ADMIN).post(treu(row), {"motiu": WHY})
    core_privacy.anonymise_person(row.enrolment.person, by=make_admin(R.ADMINISTRATOR))
    assert not AuditEntry.objects.filter(reason=WHY).exists()


# --- MAN-72: el material propi segueix els dies ---------------------------------------------------


def test_the_own_material_follows_only_the_days(manager, keeper):  # noqa: F811
    activity = outing(manager)
    planned, given = (
        assignments.assign_own(enrolled(activity, name), kind("Aletes"), by=keeper)
        for name in ("Ana", "Biel")
    )
    given = handover.deliver(given, by=keeper)
    fields = ("pk", "status", "cost_cents", "participant_price_cents", "charge", "delivered_at")
    before = list(EquipmentAssignment.objects.order_by("pk").values(*fields))
    redate(activity, manager, JULY)
    assert days(planned) == days(given) == (JULY, JULY + DAY)
    assert list(EquipmentAssignment.objects.order_by("pk").values(*fields)) == before
    assert activity.date_notices == []  # no hi ha cap peça ni cap centre per revisar
    entries = AuditEntry.objects.filter(action=assignments.DAYS_CHANGED, field="period")
    assert set(entries.values_list("target_id", flat=True)) == {str(planned.pk), str(given.pk)}
    assert not handover.unreturned(JUNE + 10 * DAY).exists()  # l'avís compta des dels dies nous


def test_the_own_material_of_a_class_follows_the_class(manager, keeper):  # noqa: F811
    course = a_course(manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY)
    session = a_session(manager, course, JUNE + DAY)
    row = assignments.assign_own(enrolled(course), kind("Aletes"), by=keeper, session=session)
    sessions.update_session(
        session, by=manager, starts_at=session.starts_at + DAY, ends_at=session.ends_at + DAY
    )
    assert days(row) == (JUNE + 2 * DAY, JUNE + 2 * DAY) and session.date_notices == []
