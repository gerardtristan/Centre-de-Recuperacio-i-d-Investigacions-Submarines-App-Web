# ruff: noqa: F811
"""ENC-172: «Com va» a la fitxa pública de l'activitat, només per a qui hi té plaça, i l'avís d'un
pagament anul·lat (P-1087), només a qui porta aquella activitat. Només dades inventades."""

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.test import Client
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities import notifications
from apps.activities.models import EnrolmentGuardian
from apps.activities.permissions import AC5
from apps.core.models import Charge, Notice, OutgoingEmail, Role, RolePermission
from apps.core.permission_catalog import SCOPE_OWN_ACTIVITIES
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.tests.test_admissions import admin_client

from .helpers import a_member, a_personal_account, an_open_outing, an_outing, outing_type
from .helpers import opened as published
from .test_charge_paid import SYSTEM, enrolment, manager  # noqa: F401 (fixture)
from .test_com_va_enc172 import WAITING, opened, pay

pytestmark = pytest.mark.django_db
ENROL = "Inscriu-te com a soci"


def response_of(client, activity):
    response = client.get(reverse("activities:public_detail", args=[activity.pk]))
    assert response.status_code == 200
    return response


def page(client, activity):
    """El contingut, sense el que canvia a cada petició."""
    html = " ".join(main_of(response_of(client, activity).content.decode()).split())
    return re.sub(r'name="csrfmiddlewaretoken" value="\w+"', "", html)


@pytest.fixture
def row(manager):
    return opened(enrolment(manager))


def as_person(login_as, person):
    return login_as(a_personal_account(person), AREA_PERSONAL)


def test_who_has_a_place_sees_their_journey_and_not_the_enrol_button(row, login_as):
    client = as_person(login_as, row.person)
    html = page(client, row.activity)
    assert "Com va</h2>" in html and "Etapa 2 de 4, ara" in html
    assert WAITING in html and "Paga la inscripció" in html and ENROL not in html
    assert html.count("boto-principal") == 1  # D19
    pay(row)
    html = page(client, row.activity)
    assert "Com va</h2>" in html and WAITING not in html and ENROL not in html


def test_a_visitor_and_who_has_no_place_see_the_page_without_it(row, login_as, manager):
    other = an_open_outing(manager, title="Una altra sortida")
    for html in (
        page(Client(), row.activity),
        page(login_as(a_member(), AREA_PERSONAL), row.activity),
        page(as_person(login_as, row.person), other),  # la seva inscripció és d'una altra
    ):
        assert "recorregut" not in html and ENROL in html


def test_two_sessions_each_see_only_theirs(row, login_as, manager):
    other = enrolment(manager)
    other.activity = row.activity
    other.save()
    pay(other)
    mine, theirs = [page(as_person(login_as, r.person), row.activity) for r in (row, other)]
    ids = [f"recorregut-inscripcio-{r.pk}-" for r in (row, other)]
    assert ids[0] in mine and ids[1] not in mine and WAITING in mine
    assert ids[1] in theirs and ids[0] not in theirs and WAITING not in theirs


def test_the_guardian_and_an_admin_account_do_not_see_it(row, login_as, manager):
    """Com a l'inici: el recorregut és de la persona del compte personal."""
    parent = a_member("Mare")
    EnrolmentGuardian.objects.create(
        enrolment=row, name="Mare Prova", email="mare@example.org", recorded_by=manager
    )
    assert "recorregut" not in page(login_as(parent, AREA_PERSONAL), row.activity)
    row.person = manager.person
    row.save()
    assert "recorregut" not in page(admin_client(manager), row.activity)


@pytest.mark.parametrize("kind", ["Fira", "Conferència"])
def test_a_type_without_enrolment_or_price_has_no_stage_of_them(manager, login_as, kind):
    account = a_member()
    activity = an_outing(
        manager, outing_type=outing_type(kind), place=None, place_text="Local inventat",
        max_places=40 if kind == "Conferència" else 0,
    )  # fmt: skip
    published(manager, activity)
    client = login_as(account, AREA_PERSONAL)
    assert "recorregut" not in page(client, activity)
    if kind == "Conferència":
        client.post(reverse("activities:member_enrol", args=[activity.pk]))
        html = page(client, activity)
        assert "Com va</h2>" in html and "<strong>El dia</strong>" in html
        assert "<strong>Pagament</strong>" not in html and "<strong>Material</strong>" not in html


def test_with_a_session_the_page_is_never_stored(row, login_as):
    private = response_of(as_person(login_as, row.person), row.activity)["Cache-Control"]
    assert "no-store" in private and "private" in private
    visitor = response_of(Client(), row.activity)
    assert "Cache-Control" not in visitor  # com sempre
    assert "Cookie" in visitor["Vary"]  # cap memòria comuna no la barreja amb la d'una sessió
    # La web instal·lable només desa el carnet i els estils: cap altra pàgina.
    worker = Path(settings.BASE_DIR, "static/js/service-worker.js").read_text(encoding="utf-8")
    assert re.findall(r"\.(?:put|add|addAll)\((\w+)", worker) == ["ESTILS", "CARNET"]


# --- L'avís d'un pagament anul·lat ---------------------------------------------------------------


def test_the_reverted_payment_only_tells_who_runs_that_activity(row, manager, make_admin):
    """Amb AC5 «les seves activitats», només la persona responsable d'aquella."""
    RolePermission.objects.update_or_create(
        role=Role.objects.get(code=Role.Code.INSTRUCTOR), permission_code=AC5,
        defaults={"scope": SCOPE_OWN_ACTIVITIES},
    )  # fmt: skip
    runs, other = [make_admin(Role.Code.INSTRUCTOR) for _i in range(2)]
    for n, account in enumerate((manager, runs, other)):
        account.notification_email = f"compte{n}@example.org"
        account.save()
    row.activity.responsible = runs.person
    row.activity.save()
    charge = Charge.objects.get(pk=row.charge_id)
    notifications.notify_payment_reverted(charge)
    told = set(Notice.objects.values_list("account", flat=True))
    assert {manager.pk, runs.pk} <= told and other.pk not in told
    assert not OutgoingEmail.objects.filter(to_address="compte2@example.org").exists()
