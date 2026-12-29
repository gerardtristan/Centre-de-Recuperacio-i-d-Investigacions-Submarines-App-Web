"""ENC-108 (P-1248 A, decisió 132; M02-6): acabar un projecte de medi ambient i tornar-lo a obrir
des del catàleg. Acabat, no es tria per a cap sortida més; les que ja el tenen no canvien. Només
dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import catalogue, duplicate, environment, services
from apps.activities.models import Activity
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import cleaning, outing_type
from .test_admin_activity_form import ADD_OUTING, a_place, edit_url, outing_post
from .test_environment import env_outing, manager, project  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
LIST = reverse("administration:catalogue")
S = Activity.Status


@pytest.fixture
def finished(manager, project):  # noqa: F811
    catalogue.set_project_finished(project, True, by=manager)
    return project


def status_entries():
    return list(
        AuditEntry.objects.filter(action=catalogue.PROJECT_STATUS_CHANGED)
        .order_by("pk")
        .values_list("actor_account", "field", "old_value", "new_value")
    )


def test_finishing_and_reopening_leave_who_and_the_previous_value(manager, project):  # noqa: F811
    assert catalogue.set_project_finished(project, True, by=manager) is True
    assert catalogue.set_project_finished(project, True, by=manager) is False  # ja ho era
    project.refresh_from_db()
    assert project.status == "finished"
    assert catalogue.set_project_finished(project, False, by=manager) is True
    project.refresh_from_db()
    assert project.status == "active"
    assert status_entries() == [
        (manager.pk, "status", "active", "finished"),
        (manager.pk, "status", "finished", "active"),
    ]


def test_without_ac6_nobody_finishes_a_project(login_as, make_admin, project):  # noqa: F811
    other = make_admin(Role.Code.EQUIPMENT_MANAGER)
    with pytest.raises(Http404):
        catalogue.set_project_finished(project, True, by=other)
    response = login_as(other, AREA_ADMIN).post(LIST, {"id": project.pk, "acabat": "1"})
    assert response.status_code == 404
    project.refresh_from_db()
    assert project.status == "active" and status_entries() == []


def test_the_catalogue_page_finishes_and_reopens(login_as, manager, project):  # noqa: F811
    client = login_as(manager, AREA_ADMIN)
    page = main_of(client.get(LIST).content.decode())
    assert "Dona&#x27;l per acabat" in page or "Dona'l per acabat" in page
    assert client.post(LIST, {"id": project.pk, "acabat": "1"}).status_code == 303
    project.refresh_from_db()
    assert project.status == "finished"
    page = main_of(client.get(LIST).content.decode())
    assert "a obrir" in page and "per acabat" not in page
    assert client.post(LIST, {"id": project.pk, "acabat": "0"}).status_code == 303
    project.refresh_from_db()
    assert project.status == "active"
    assert client.post(LIST, {"id": 0, "acabat": "1"}).status_code == 404


def test_a_finished_project_is_not_chosen_for_another_outing(login_as, manager, finished):  # noqa: F811
    with pytest.raises(ValidationError, match="ja és acabat"):
        env_outing(manager, finished)
    other = env_outing(manager, status=S.DRAFT)
    with pytest.raises(ValidationError, match="ja és acabat"):
        services.update_activity(other, by=manager, project=finished)
    client = login_as(manager, AREA_ADMIN)
    asked = {"camps_de": "", "outing_type": outing_type("Sortida de medi ambient").pk}
    for page in (client.post(ADD_OUTING, asked), client.get(edit_url(other))):
        assert finished not in page.context["form"].fields["project"].queryset
    data = outing_post(
        manager, a_place(manager), outing_type=outing_type("Sortida de medi ambient").pk,
        subtype=cleaning().pk, project=finished.pk,
    )  # fmt: skip
    assert client.post(ADD_OUTING, data).status_code == 200
    assert Activity.objects.count() == 1
    catalogue.set_project_finished(finished, False, by=manager)
    assert client.post(ADD_OUTING, data).status_code == 303
    assert Activity.objects.filter(project=finished).count() == 1


def test_an_outing_keeps_its_finished_project_when_something_else_changes(
    login_as, manager, project  # noqa: F811
):  # fmt: skip
    outing = env_outing(manager, project, status=S.DRAFT)
    catalogue.set_project_finished(project, True, by=manager)
    client = login_as(manager, AREA_ADMIN)
    form = client.get(edit_url(outing)).context["form"]
    data = {n: form[n].value() for n in form.fields if form[n].value() not in (None, False, [])}
    data |= {"title": "Títol canviat", "registration_closes_at": "2027-06-10T20:00"}
    data |= {"price_member_cents": "45", "price_non_member_cents": "60"}
    assert client.post(edit_url(outing), data).status_code == 303
    outing.refresh_from_db()
    assert (outing.title, outing.project) == ("Títol canviat", project)
    services.update_activity(outing, by=manager, project=None)  # treure'l sí que es pot
    outing.refresh_from_db()
    with pytest.raises(ValidationError):
        services.update_activity(outing, by=manager, project=project)


def test_the_results_of_a_finished_project_do_not_change(manager, project):  # noqa: F811
    outing = env_outing(manager, project)
    environment.record_results(outing, by=manager, waste_grams=1000, species="Nacra")
    before = environment.project_summary(project)
    catalogue.set_project_finished(project, True, by=manager)
    environment.record_results(outing, by=manager, waste_grams=1500, species="Nacra")
    after = environment.project_summary(project)
    assert [a.pk for a, _r in after.outings] == [a.pk for a, _r in before.outings]
    assert after.total_grams == 1500


def test_a_copy_of_an_outing_leaves_the_finished_project_out(login_as, manager, project):  # noqa: F811
    outing = env_outing(manager, project)
    start = datetime.date(2028, 6, 13)
    assert duplicate.duplicate(outing, start, by=manager).project == project
    catalogue.set_project_finished(project, True, by=manager)
    detail = reverse("administration:activity_detail", args=[outing.pk])
    client = login_as(manager, AREA_ADMIN)
    page = client.post(detail, {"nou_inici": "2028-06-13", "duplica": "1"}, follow=True)
    copy = Activity.objects.order_by("-pk").first()
    assert (copy.duplicated_from, copy.project, copy.subtype) == (outing, None, outing.subtype)
    assert "la còpia no en té cap" in page.content.decode()
    outing.refresh_from_db()
    assert outing.project == project


@pytest.mark.parametrize("pk", ["abc", ""])
@pytest.mark.parametrize("action", ["acabat", "mode", "actiu"])
def test_a_wrong_id_is_not_found(login_as, manager, action, pk):  # noqa: F811
    client = login_as(manager, AREA_ADMIN)
    assert client.post(LIST, {action: "1", "id": pk}).status_code == 404
