"""ENC-090 (CA-M09A-13): qui obre els ajuts sense permís rep «no trobat» i l'intent queda al
registre d'activitat. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Department, Role
from apps.grants import income, services, views
from apps.grants.models import GrantApplication

pytestmark = pytest.mark.django_db
R = Role.Code


def denied():
    return AuditEntry.objects.filter(action=views.ACCESS_DENIED)


def test_ca_m09a_13_the_equipment_manager_gets_not_found_and_it_is_recorded(
    login_as, make_admin, call
):
    keeper = make_admin(R.EQUIPMENT_MANAGER)
    client = login_as(keeper, AREA_ADMIN)
    urls = [
        reverse("administration:grants"),
        reverse("administration:grants_calendar"),
        reverse("administration:grant_call", args=[call.pk]),
        reverse("administration:grant_call_new"),
    ]
    for url in urls:
        response = client.get(url)
        assert response.status_code == 404 and call.name not in response.content.decode()
    assert [e.details["permission"] for e in denied().order_by("pk")] == [
        views.VIEW, views.VIEW, views.VIEW, services.CALLS,
    ]  # fmt: skip
    assert {e.actor_account for e in denied()} == {keeper}


def test_an_application_of_someone_else_is_recorded_with_its_target(
    login_as, make_admin, call, treasurer
):
    application = services.create_application(
        call, responsible=treasurer.person, department=Department.objects.get(name="General"),
        by=treasurer,
    )  # fmt: skip
    url = reverse("administration:grant_responsible", args=[application.pk])
    assert login_as(make_admin(R.BOARD), AREA_ADMIN).get(url).status_code == 404
    assert denied().get().target_id == str(application.pk)


def test_who_can_see_them_leaves_no_entry(login_as, treasurer):
    client = login_as(treasurer, AREA_ADMIN)
    assert client.get(reverse("administration:grants")).status_code == 200
    assert not denied().exists()


@pytest.mark.parametrize(
    ("action", "code"),
    [
        ("prepare", services.PREPARE),
        ("add_document", services.PREPARE),
        ("income", income.INCOME),
        ("grant", services.RESOLVE),
    ],
)
def test_an_action_without_permission_is_recorded_too(
    login_as, make_admin, call, treasurer, action, code
):
    """ENC-098: la Junta veu la sol·licitud d'un altre, però no la pot moure."""
    application = services.create_application(
        call, responsible=treasurer.person, department=Department.objects.get(name="General"),
        by=treasurer,
    )  # fmt: skip
    board = make_admin(R.BOARD)
    url = reverse("administration:grant_application", args=[application.pk])
    client = login_as(board, AREA_ADMIN)
    assert client.get(url).status_code == 200 and not denied().exists()
    assert client.post(url, {"action": action, "name": "Memòria"}).status_code == 404
    entry = denied().get()
    assert (entry.details["permission"], entry.target_id) == (code, str(application.pk))
    assert GrantApplication.objects.get().status == application.status
    assert not application.documents.filter(name="Memòria").exists()
