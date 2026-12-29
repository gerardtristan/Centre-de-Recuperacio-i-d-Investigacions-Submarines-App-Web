"""ENC-147 (decisió 134; RN-M02-60 i RN-M02-68): les pestanyes de «Medi ambient» (AC14, n'hi ha
prou amb «Cons.»): «Resultats», «Projectes» i «Documents». Només dades inventades."""

import csv
import datetime
import html
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.activities import environment, research_documents
from apps.activities.models import Activity, EnvironmentalSubtype, OutingType, ResearchDocument
from apps.core.models import AuditEntry, Department, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .helpers import a_project
from .test_environment import env_outing, manager  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
S = Activity.Status
RESULTS = reverse("administration:environment_overview")
PROJECTS = reverse("administration:environment_overview", kwargs={"vista": "projectes"})
DOCUMENTS = reverse("administration:environment_overview", kwargs={"vista": "documents"})
UPLOAD = reverse("administration:research_document_upload")
PDF = b"%PDF-1.7\n%inventat\n"


def text(response):
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def titles(response):
    assert response.status_code == 200
    return [row.title for row in response.context["listing"].page]


def rows_of(response):
    """Les files del CSV, sense la capçalera."""
    assert response.status_code == 200 and response["Content-Type"].startswith("text/csv")
    return list(csv.reader(io.StringIO(response.content.decode("utf-8-sig")), delimiter=";"))[1:]


def pdf():
    return SimpleUploadedFile("inventat.pdf", PDF)


@pytest.fixture
def board(make_admin):  # noqa: F811
    return admin_client(make_admin(Role.Code.BOARD))


@pytest.fixture
def outings(manager):  # noqa: F811
    """Quatre activitats fetes de dos projectes i dos subtipus: una sense projecte i una sense
    resultats. I un esborrany i una de cancel·lada, que no hi han de sortir."""
    posidonia, platges = a_project(), a_project()
    cleaning = EnvironmentalSubtype.objects.get(name="Neteja")
    census = EnvironmentalSubtype.objects.create(name="Cens inventat")
    data = [
        ("Neteja A", posidonia, cleaning, (2026, 3, 1), 10000, "Nacra\nPop roquer"),
        ("Neteja B", platges, cleaning, (2026, 9, 1), 2500, "nacra"),
        ("Cens C", platges, census, (2027, 2, 1), 30000, "Gamba"),
        ("Cens D", None, census, (2027, 5, 1), None, ""),
    ]
    for title, project, subtype, day, grams, species in data:
        outing = env_outing(manager, project, title=title)
        day = datetime.date(*day)
        Activity.objects.filter(pk=outing.pk).update(starts_on=day, ends_on=day, subtype=subtype)
        if grams is not None:
            environment.record_results(outing, by=manager, waste_grams=grams, species=species)
    env_outing(manager, posidonia, status=S.DRAFT, title="Esborrany inventat")
    env_outing(manager, posidonia, status=S.CANCELLED, title="Cancel·lada inventada")
    return {"posidonia": posidonia, "platges": platges, "neteja": cleaning, "cens": census}


# --- Resultats ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("filters", "expected", "kilos", "species"),
    [
        ({}, ["Cens D", "Cens C", "Neteja B", "Neteja A"], "42,5 kg", 3),
        ({"projecte": "platges"}, ["Cens C", "Neteja B"], "32,5 kg", 2),
        ({"subtipus": "neteja"}, ["Neteja B", "Neteja A"], "12,5 kg", 2),
        ({"des_de": "2026-09-01", "fins_a": "2027-02-01"}, ["Cens C", "Neteja B"], "32,5 kg", 2),
        ({"projecte": "platges", "subtipus": "cens"}, ["Cens C"], "30 kg", 1),
        ({"ordre": "-residus"}, ["Cens C", "Neteja A", "Neteja B", "Cens D"], "42,5 kg", 3),
        ({"projecte": "9999", "subtipus": "abc", "ordre": "'; drop"},
         ["Cens D", "Cens C", "Neteja B", "Neteja A"], "42,5 kg", 3),
    ],
)  # fmt: skip
def test_the_figures_are_the_sum_of_the_filtered_rows(
    board, outings, filters, expected, kilos, species
):
    filters = {k: outings[v].pk if v in outings else v for k, v in filters.items()}
    response = board.get(RESULTS, filters)
    assert titles(response) == expected
    totals = response.context["totals"]
    results = [row.environmental_result.waste_grams or 0
               for row in response.context["listing"].page
               if hasattr(row, "environmental_result")]  # fmt: skip
    assert totals["grams"] == sum(results) and totals["with_results"] == len(results)
    assert (totals["total"], totals["kilos"], totals["species"]) == (len(expected), kilos, species)
    assert f"<dd>{kilos}</dd>" in text(response)


@pytest.mark.parametrize(
    ("words", "expected"),
    [("gamba cens", ["Cens C"]), ("NACRA", ["Neteja B", "Neteja A"]), ("res de res", [])],
)
def test_the_search_goes_by_post_and_also_looks_at_the_species(board, outings, words, expected):
    response = board.post(RESULTS, {"q": words, "ordre": "-data"})
    assert titles(response) == expected
    assert len(titles(board.get(RESULTS, {"q": words}))) == 4  # a l'adreça, no busca res
    if not expected:
        assert "Cap activitat coincideix amb la cerca i els filtres." in text(response)


@pytest.mark.parametrize("filters", [{}, {"des_de": "2026-09-01"}, {"projecte": "platges"}])
def test_the_totals_by_project_and_by_subtype_add_up_to_the_same(board, outings, filters):
    filters = {k: outings[v].pk if v in outings else v for k, v in filters.items()}
    for shown in ("projecte", "subtipus"):
        response = board.get(RESULTS, {**filters, "mostra": shown})
        groups, totals = response.context["groups"], response.context["totals"]
        assert len(groups) > (1 if shown == "subtipus" else 0)
        for key in ("total", "with_results", "grams"):
            assert sum(group[key] or 0 for group in groups) == totals[key], (shown, key)
        assert totals["kilos"] in text(response).split("<tfoot>", 1)[1]


def test_what_has_no_project_or_subtype_has_its_own_row(board, outings):
    page = text(board.get(RESULTS, {"mostra": "projecte"}))
    assert "Sense projecte" in page and page.index("Sense projecte") > page.index(
        outings["platges"].name
    )
    assert "Sense projecte" not in text(
        board.get(RESULTS, {"mostra": "projecte", "projecte": outings["platges"].pk})
    )


def test_the_file_has_the_same_rows_as_the_filtered_view(board, outings):
    """Criteri 4, amb els filtres, l'ordre i el text buscat."""
    for filters in (
        {},
        {"projecte": outings["platges"].pk, "ordre": "residus"},
        {"des_de": "2027-01-01"},
        {"q": "nacra"},
    ):
        filters = {"ordre": "-data", **filters}
        shown = titles(board.post(RESULTS, filters, headers={"HX-Request": "true"}))
        found = rows_of(board.post(RESULTS, {**filters, "format": "csv"}))
        assert [row[0] for row in found] == shown and shown
    first = rows_of(board.post(RESULTS, {"q": "neteja pop", "format": "csv"}))[0]
    activity = Activity.objects.get(title="Neteja A")
    assert first == [
        "Neteja A", "01/03/2026", activity.place_name, "Neteja", outings["posidonia"].name,
        "Registrats", "10", "Nacra, Pop roquer",
    ]  # fmt: skip


def test_the_file_of_a_grouped_view_has_the_groups(board, outings):
    found = rows_of(board.post(RESULTS, {"mostra": "subtipus", "format": "csv"}))
    assert found == [["Cens inventat", "2", "1", "30"], ["Neteja", "2", "2", "12,5"]]


def test_the_file_has_all_the_pages(board, outings, monkeypatch):
    monkeypatch.setattr("apps.core.listing.PER_PAGE", 1)
    assert len(titles(board.get(RESULTS))) == 1
    assert len(rows_of(board.post(RESULTS, {"format": "csv"}))) == 4


def test_with_a_wrong_date_there_is_no_file(board, outings):
    data = {"des_de": "2027-01-01", "fins_a": "2026-01-01", "format": "csv", "ordre": "-data"}
    assert "La data final és anterior a la inicial." in text(board.post(RESULTS, data))


# --- Projectes ------------------------------------------------------------------------------------


def test_the_projects_have_the_same_figures_as_their_page(board, outings):
    response = board.get(PROJECTS)
    found = {project.pk: project for project in response.context["listing"].page}
    assert set(found) == {outings["posidonia"].pk, outings["platges"].pk}
    for pk, project in found.items():
        url = reverse("administration:environmental_project", args=[pk])
        assert f'href="{url}"' in text(response)
        summary = board.get(url).context["summary"]
        assert (project.activity_count, project.result_count, project.kilos) == (
            len(summary.outings), summary.with_results, summary.total_kilos,
        )  # fmt: skip


def test_the_projects_are_searched(board, outings):
    name = outings["platges"].name
    response = board.post(PROJECTS, {"q": name.upper()})
    assert [project.name for project in response.context["listing"].page] == [name]
    assert "Cap projecte coincideix" in text(board.post(PROJECTS, {"q": "zzz"}))


def test_the_project_page_has_the_documents_of_its_outings_only(board, manager, outings):  # noqa: F811
    mine = Activity.objects.get(title="Neteja A")
    for title, activity in (
        ("Permís inventat", mine),
        ("Retirat inventat", mine),
        ("D'un altre projecte", Activity.objects.get(title="Neteja B")),
    ):
        research_documents.upload(pdf(), title=title, activity=activity, by=manager)
    withdrawn = ResearchDocument.objects.get(title="Retirat inventat")
    research_documents.withdraw(withdrawn, by=manager, reason="Error inventat")
    url = reverse("administration:environmental_project", args=[outings["posidonia"].pk])
    response = board.get(url)
    assert [d.title for d in response.context["documents"]] == ["Permís inventat"]
    assert "Permís inventat" in text(response)
    assert "Desa el document" not in text(response)  # amb «Cons.», cap formulari


# --- Documents ------------------------------------------------------------------------------------


def test_the_documents_are_searched_and_filtered_by_date(board, manager):  # noqa: F811
    biology = Department.objects.create(name="Biologia inventada")
    now = timezone.now()
    for title, days in (("Estudi de posidònia", 0), ("Cens de nacres", 40)):
        document = research_documents.upload(pdf(), title=title, department=biology, by=manager)
        ResearchDocument.objects.filter(pk=document.pk).update(
            uploaded_at=now - datetime.timedelta(days=days)
        )
    assert titles(board.get(DOCUMENTS)) == ["Estudi de posidònia", "Cens de nacres"]
    assert titles(board.get(DOCUMENTS, {"ordre": "document"}))[0] == "Cens de nacres"
    since = (now - datetime.timedelta(days=20)).date().isoformat()
    assert titles(board.get(DOCUMENTS, {"des_de": since})) == ["Estudi de posidònia"]
    assert titles(board.get(DOCUMENTS, {"fins_a": since})) == ["Cens de nacres"]
    assert titles(board.post(DOCUMENTS, {"q": "POSIDONIA"})) == ["Estudi de posidònia"]
    assert len(titles(board.post(DOCUMENTS, {"q": "biologia"}))) == 2
    empty = text(board.post(DOCUMENTS, {"q": "zzz"}))
    assert "Cap document coincideix amb la cerca i els filtres." in empty


def test_the_department_is_already_chosen_in_both_forms(manager):  # noqa: F811
    default = Department.objects.create(name="Biologia inventada")
    OutingType.objects.filter(is_environmental=True).update(default_department=default)
    client = admin_client(manager)
    assert f'value="{default.pk}" selected' in text(client.get(DOCUMENTS))
    project = a_project()
    project.department = Department.objects.create(name="Recerca inventada")
    project.save()
    page = text(client.get(reverse("administration:environmental_project", args=[project.pk])))
    assert f'value="{project.department_id}" selected' in page
    for form in (page, text(client.get(DOCUMENTS))):  # què és i qui ho veu
        assert "Un estudi, un informe o un cens del departament" in form
        assert "tothom que té accés a «Medi ambient»" in form


def test_the_old_address_opens_the_tab_and_an_error_keeps_what_was_written(manager):  # noqa: F811
    client = admin_client(manager)
    assert client.get(UPLOAD)["Location"] == f"{DOCUMENTS}#puja"
    page = text(client.post(UPLOAD, {"title": "Estudi inventat"}))
    assert 'value="Estudi inventat"' in page and 'aria-invalid="true"' in page
    assert not ResearchDocument.objects.exists()


# --- Totes tres -----------------------------------------------------------------------------------


@pytest.mark.parametrize("url", [RESULTS, PROJECTS, DOCUMENTS])
def test_ac14_opens_the_tabs_and_nobody_else(board, manager, make_admin, outings, url):  # noqa: F811
    page = text(board.get(url))
    tabs = page.split('aria-label="Apartats de medi ambient"', 1)[1].split("</nav>", 1)[0]
    assert tabs.count("<a ") == 3 and tabs.count('aria-current="page"') == 1
    assert f'href="{url}" aria-current="page"' in tabs
    assert str(manager.person) not in page  # cap persona
    treasurer = admin_client(make_admin(Role.Code.TREASURER))
    for response in (treasurer.get(url), treasurer.post(url, {"format": "csv"})):
        assert response.status_code == 404


def test_looking_writes_nothing_in_the_log(board, outings):
    before = AuditEntry.objects.count()
    for url in (RESULTS, PROJECTS, DOCUMENTS):
        board.get(url)
    board.post(RESULTS, {"format": "csv"})  # com l'ocupació: cap persona al fitxer
    assert AuditEntry.objects.count() == before


@pytest.mark.parametrize("url", [RESULTS, f"{RESULTS}?mostra=projecte", PROJECTS, DOCUMENTS])
def test_the_number_of_queries_does_not_grow(board, manager, outings, url):  # noqa: F811
    def add(name):
        project = a_project()
        outing = env_outing(manager, project, title=f"Neteja {name}")
        environment.record_results(outing, by=manager, waste_grams=1000, species="Sípia")
        research_documents.upload(
            pdf(), title=f"Estudi {name}", department=project.department, by=manager
        )

    def queries():
        with CaptureQueriesContext(connection) as found:
            assert board.get(url).status_code == 200
        return len(found)

    add("primera")
    queries()
    before = queries()
    for name in ("segona", "tercera", "quarta"):
        add(name)
    assert queries() == before
