"""ENC-114 a i c (MAN-66 i MAN-74; P-M02-A pas 3, CA-M02-03): una sortida conserva el tipus i el
subtipus que ja tenia encara que després es desactivin, i no se'n pot triar cap altre de desactivat.
I la pàgina per anul·lar un reforç marca «Cursos» al menú. Només dades inventades."""

import datetime
import re

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import cancellation, catalogue, duplicate, services, states
from apps.activities.models import Activity, EnvironmentalSubtype, OutingType, RefundProposal
from apps.core.models import Department, Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments.tests.test_refund_screens import decision_url
from apps.treasury.models import CostCentre
from apps.treasury.tests.test_views import client_for

from .helpers import an_outing, cleaning, outing_type
from .test_admin_activity_form import edit_url
from .test_cancellation import provider  # noqa: F401 (autouse)
from .test_environment import manager  # noqa: F401 (fixture)
from .test_reforc_cancellat_enc097 import extra  # noqa: F401 (fixture)
from .test_reinforcement import course  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
OFF = "està desactivat"


def off(*rows):
    for row in rows:
        type(row).objects.filter(pk=row.pk).update(active=False)


@pytest.fixture
def outing(manager):  # noqa: F811
    """Una sortida de medi ambient amb el tipus i el subtipus desactivats després de crear-la."""
    outing = an_outing(
        manager, outing_type=outing_type("Sortida de medi ambient"), subtype=cleaning()
    )
    off(outing.outing_type, outing.subtype)
    return Activity.objects.get(pk=outing.pk)


def form_data(client, outing):
    form = client.get(edit_url(outing)).context["form"]
    data = {n: form[n].value() for n in form.fields if form[n].value() not in (None, False, [])}
    data |= {"registration_closes_at": "2027-06-10T20:00"}
    return data | {"price_member_cents": "45", "price_non_member_cents": "60"}


def test_an_outing_keeps_the_type_and_subtype_it_already_had(login_as, manager, outing):  # noqa: F811
    client = login_as(manager, AREA_ADMIN)
    data = form_data(client, outing) | {"title": "Títol canviat", "max_places": "9"}
    assert client.post(edit_url(outing), data).status_code == 303
    kept = (outing.outing_type, outing.subtype)
    outing.refresh_from_db()
    assert (outing.title, outing.max_places) == ("Títol canviat", 9)
    assert (outing.outing_type, outing.subtype) == kept


def test_the_deactivated_type_does_not_stop_the_changes_of_status(manager, outing):  # noqa: F811
    states.publish(outing, by=manager, now=datetime.datetime(2027, 5, 1, tzinfo=datetime.UTC))
    assert outing.status == "open"
    services.update_activity(outing, by=manager, outing_type=outing.outing_type, max_places=7)
    assert outing.max_places == 7


def test_another_deactivated_one_is_still_rejected(login_as, manager, outing):  # noqa: F811
    other = OutingType.objects.create(
        name="Un altre (inventat)", default_department=outing.department, is_environmental=True,
        active=False,
    )  # fmt: skip
    sub = EnvironmentalSubtype.objects.create(name="Un altre subtipus (inventat)", active=False)
    for change in ({"outing_type": other}, {"subtype": sub}):
        with pytest.raises(ValidationError, match=OFF):
            services.update_activity(outing, by=manager, **change)
    client = login_as(manager, AREA_ADMIN)
    data = form_data(client, outing)
    for change in ({"outing_type": other.pk}, {"subtype": sub.pk}):
        assert client.post(edit_url(outing), data | change).status_code == 200
    before = (outing.outing_type_id, outing.subtype_id)
    outing.refresh_from_db()
    assert (outing.outing_type_id, outing.subtype_id) == before


def test_once_changed_it_cannot_go_back(manager, outing):  # noqa: F811
    old = outing.outing_type
    services.update_activity(outing, by=manager, outing_type=outing_type(), subtype=None)
    with pytest.raises(ValidationError, match=OFF):
        services.update_activity(outing, by=manager, outing_type=old, subtype=cleaning())


def test_creating_and_duplicating_do_not_change(manager, outing):  # noqa: F811
    with pytest.raises(ValidationError, match=OFF):
        an_outing(manager, outing_type=outing.outing_type, subtype=outing.subtype)
    with pytest.raises(ValidationError, match=OFF):
        duplicate.duplicate(outing, datetime.date(2028, 6, 13), by=manager)
    with pytest.raises(ValidationError, match=OFF):
        catalogue.check_outing_classification(outing.outing_type, outing.subtype)


# --- MAN-85 (decisió 137): el departament i el centre de cost, com el tipus -----------------------


@pytest.fixture
def paid_by(manager):  # noqa: F811
    """Una sortida amb el departament i el centre de cost desactivats després de crear-la."""
    outing = an_outing(manager)
    centre = CostCentre.objects.create(department=outing.department, name="Centre de cost inventat")
    services.update_activity(outing, by=manager, cost_centre=centre)
    off(outing.department, centre)
    return Activity.objects.get(pk=outing.pk)


def test_it_keeps_the_department_and_cost_centre_it_had(login_as, manager, paid_by):  # noqa: F811
    client = login_as(manager, AREA_ADMIN)
    data = form_data(client, paid_by) | {"title": "Títol canviat"}
    assert data["department"] == paid_by.department_id
    assert client.post(edit_url(paid_by), data).status_code == 303
    kept = (paid_by.department, paid_by.cost_centre)
    paid_by.refresh_from_db()
    assert paid_by.title == "Títol canviat"
    assert (paid_by.department, paid_by.cost_centre) == kept
    services.update_activity(
        paid_by, by=manager, department=paid_by.department, cost_centre=paid_by.cost_centre
    )


def test_no_other_deactivated_department_or_cost_centre(login_as, manager, paid_by):  # noqa: F811
    other = Department.objects.create(name="Un altre departament (inventat)", active=False)
    centre = CostCentre.objects.create(
        department=paid_by.department, name="Un altre centre (inventat)", active=False,
    )  # fmt: skip
    for change in ({"department": other}, {"cost_centre": centre}):
        with pytest.raises(ValidationError, match="actiu"):
            services.update_activity(paid_by, by=manager, **change)
    client = login_as(manager, AREA_ADMIN)
    data = form_data(client, paid_by) | {"department": other.pk}
    assert client.post(edit_url(paid_by), data).status_code == 200
    with pytest.raises(ValidationError, match="actiu"):  # una de nova, tampoc
        an_outing(manager, department=paid_by.department)


# --- MAN-74: el menú de la pàgina per anul·lar un reforç ---------------------------------------


def current(page):
    return re.findall(r'<a href="([^"]+)" aria-current="page"', page)


def test_the_void_page_marks_the_courses_entry(extra, make_admin):  # noqa: F811
    treasurer = make_admin(Role.Code.TREASURER)
    page = client_for(treasurer).get(decision_url("reforc", extra)).text
    assert current(page) == [reverse("administration:courses")]  # ENC-143: un reforç és d'un curs


def test_who_has_no_activities_entry_sees_the_page_without_it(extra, make_admin):  # noqa: F811
    treasurer = make_admin(Role.Code.TREASURER)
    RolePermission.objects.filter(
        role__code=Role.Code.TREASURER, permission_code="activities.manage"
    ).delete()
    response = client_for(treasurer).get(decision_url("reforc", extra))
    assert response.status_code == 200
    assert f'href="{reverse("administration:courses")}"' not in response.text
    assert current(response.text) == []


def test_the_refunds_of_the_list_still_mark_devolucions(course, extra, make_admin):  # noqa: F811
    cancellation.cancel_activity(course.activity, by=course.manager, reason="Vent (inventat).")
    proposal = RefundProposal.objects.get()
    page = client_for(make_admin(Role.Code.TREASURER)).get(decision_url("inscripcio", proposal))
    assert current(page.text) == [reverse("administration:payments_refunds")]
