# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-135, part de servidor (decisió 134; VC-79; AJ02-31): el filtre «A la federació des de fa més
de N dies» de les homologacions i les rutes cridades fora de pas, també a les tramitacions dels
cursos. Només dades inventades."""

import datetime
import importlib

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import filings
from apps.activities.models import CertificationFiling, DiverCertification, TrainingCatalogueEntry
from apps.activities.views import admin_filings
from apps.core import business_settings
from apps.core.models import Department, PermissionMatrixVersion, Role, RolePermission, Setting
from apps.core.permissions import CATALOG
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import a_member
from .test_filings import DAY, levels, padi_cert, secretary  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
F = CertificationFiling
S = F.Status
LIST = reverse("administration:filings")
KEY = admin_filings.WAITING_KEY


@pytest.fixture
def client(login_as, secretary):
    return login_as(secretary, AREA_ADMIN)


@pytest.fixture
def filed_on(levels, secretary):
    """Una homologació enviada a la federació fa `days` dies, a l'hora del club que es digui."""

    def make(days, at=datetime.time(12)):
        cert = padi_cert(a_member().person, levels[0])
        filing = filings.request_homologation(cert, by=secretary)
        day = timezone.localdate() - datetime.timedelta(days=days)
        moment = timezone.make_aware(datetime.datetime.combine(day, at))
        return filings.mark_filed(filing, by=secretary, now=moment)

    return make


def shown(client, query="?espera=1"):
    return list(client.get(LIST + query).context["rows"])


def test_only_the_ones_at_the_federation_for_more_than_n_days(client, filed_on, levels, secretary):
    long_ago, just_over = filed_on(90), filed_on(31)
    exact, recent = filed_on(30), filed_on(0)
    done, rejected = filed_on(60), filed_on(60)
    filings.mark_done(done, by=secretary, target_level=levels[1], number="F-1", issued_on=DAY)
    filings.reject(rejected, by=secretary, reason="Motiu inventat.")
    requested = filings.request_homologation(
        padi_cert(a_member().person, levels[0]), by=secretary,
        now=timezone.now() - datetime.timedelta(days=90),
    )  # fmt: skip
    context = client.get(LIST + "?espera=1").context
    assert (context["waiting_filter"], context["waiting_days"]) == (True, 30)
    assert set(context["rows"]) == {long_ago, just_over}
    for query in ("", "?espera=", "?espera=0", "?espera=2", "?espera=si", "?espera=1%20"):
        context = client.get(LIST + query).context
        assert (context["waiting_filter"], context["waiting_days"]) == (False, 30), query
        assert set(context["rows"]) == {long_ago, just_over, exact, recent, requested}, query


def test_the_days_are_the_ones_of_the_clubs_clock(client, filed_on):
    """Les 00:15 del club encara són el dia abans en UTC: compta el dia del club."""
    filed_on(30, at=datetime.time(0, 15))
    late = filed_on(31, at=datetime.time(23, 45))
    assert shown(client) == [late]


def test_vc_79_the_administrator_edits_the_days_from_1_to_365(client, filed_on, make_admin):
    perm = CATALOG[business_settings.permission_code(KEY)]
    assert perm.ref == "AJ02-31" and perm.initial == {Role.Code.ADMINISTRATOR: "all"}
    admin = make_admin(Role.Code.ADMINISTRATOR)
    for wrong in (0, 366):
        with pytest.raises(ValidationError):
            business_settings.change(KEY, wrong, admin, "Prova inventada.")
    filed_on(1)
    two, year = filed_on(2), filed_on(365)
    longer = filed_on(366)
    business_settings.change(KEY, 1, admin, "Prova inventada.")
    assert set(shown(client)) == {two, year, longer}
    business_settings.change(KEY, 365, admin, "Prova inventada.")
    assert shown(client) == [longer]


def test_the_list_does_not_ask_for_the_member_of_each_row(filed_on, secretary):
    """`{% persona %}` (ENC-122) mira si la persona té fitxa de soci: cap consulta per fila."""
    for _n in range(3):
        filed_on(40)
    with CaptureQueriesContext(connection) as queries:
        for filing in filings.pending(by=secretary):
            assert filing.person.member
    assert len([q for q in queries if "activities_certificationfiling" in q["sql"]]) == 1
    assert not [q for q in queries if 'FROM "members_member"' in q["sql"]]


def test_the_page_makes_the_same_queries_with_more_rows(client, filed_on, levels, secretary):
    """Ni el nivell ni l'especialitat de la titulació d'origen fan una consulta per fila."""
    kind = TrainingCatalogueEntry.objects.create(
        kind="speciality", name="Nitrox inventat", default_places=6, price_member_cents=0,
        price_non_member_cents=0, department=Department.objects.get(name=Department.GENERAL),
    )  # fmt: skip

    def queries_with_two_more():
        filed_on(40)
        special = padi_cert(a_member().person, levels[0])
        DiverCertification.objects.filter(pk=special.pk).update(level=None, speciality=kind)
        special.refresh_from_db()
        filings.request_homologation(special, by=secretary)
        with CaptureQueriesContext(connection) as queries:
            html = client.get(LIST).content.decode()
        return html.count("Nitrox inventat"), len(queries)

    queries_with_two_more()  # la primera visita omple les memòries cau
    (two, before), (three, after) = queries_with_two_more(), queries_with_two_more()
    assert (two, three) == (2, 3) and before == after


# --- Criteris 2 i 4: una ruta cridada fora de pas ------------------------------------------------


@pytest.fixture(params=F.Kind.values)
def filing(request, levels, secretary):
    cert = padi_cert(a_member().person, levels[0])
    filing = filings.request_homologation(cert, by=secretary)
    F.objects.filter(pk=filing.pk).update(kind=request.param)
    return filing


@pytest.mark.parametrize(
    ("status", "action"),
    [
        (S.REQUESTED, "done"), (S.FILED, "filed"), (S.DONE, "filed"), (S.REJECTED, "filed"),
        (S.REJECTED, "done"), (S.DONE, "reject"), (S.REJECTED, "reject"),
    ],
)  # fmt: skip
def test_criteria_2_and_4_a_route_called_out_of_step_changes_nothing(
    client, filing, levels, status, action
):
    before = "Motiu d'abans." if status == S.REJECTED else ""
    F.objects.filter(pk=filing.pk).update(status=status, reason=before)
    data = {"target_level": levels[1].pk, "number": "F-9", "issued_on": "2027-03-01",
            "reason": "Motiu inventat."}  # fmt: skip
    client.post(reverse(f"administration:filing_{action}", args=[filing.pk]), data)
    filing.refresh_from_db()
    assert (filing.status, filing.reason) == (status, before)
    assert filing.result_certification is None
    assert filing.filed_at is None and filing.closed_at is None


def test_done_before_filing_says_what_to_do_first(client, filing, levels):
    """RN-M02-51: demanada → enviada → feta. L'error surt a la fitxa; un cop enviada, ja es pot."""
    url = reverse("administration:filing_done", args=[filing.pk])
    data = {"target_level": levels[1].pk, "number": "F-9", "issued_on": "2027-03-01"}
    response = client.post(url, data)
    assert response.status_code == 200
    html = main_of(response.content.decode())
    assert "Hi ha 1 error" in html and "marca-la com a enviada a la federació" in html
    assert not DiverCertification.objects.filter(source="federation").exists()
    client.post(reverse("administration:filing_filed", args=[filing.pk]))
    assert client.post(url, data).status_code == 303
    filing.refresh_from_db()
    assert filing.status == S.DONE and filing.result_certification.number == "F-9"


def test_the_migrations_can_be_undone_and_done_again():
    setting = importlib.import_module("apps.activities.migrations.0048_filing_waiting_days")
    cell = importlib.import_module("apps.core.migrations.0133_filing_waiting_days_permission")

    def state():
        return (
            Setting.objects.filter(key=KEY).count(),
            RolePermission.objects.filter(permission_code=cell.CODE).count(),
            PermissionMatrixVersion.objects.filter(note=cell.NOTE).count(),
        )

    assert state() == (1, 1, 1)
    for migration in (cell, setting):
        migration.unload(django_apps, None)
    assert state() == (0, 0, 0)
    for migration in (setting, cell):
        migration.load(django_apps, None)
    assert state() == (1, 1, 1)
