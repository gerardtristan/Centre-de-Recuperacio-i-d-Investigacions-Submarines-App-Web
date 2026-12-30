# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-180 (d), decisió 140: un document de recerca lligat a un projecte (P-1332 B), el text dels
comentaris a l'exportació de dades (P-1335 C) i dues persones que desen alhora (P-1346 B). Només
dades inventades."""

import html
import json
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.models import ProtectedError
from django.http import Http404
from django.urls import reverse

from apps.activities import catalogue, comments, custom_fields, environment, research_documents
from apps.activities.models import CustomFieldValue, EnvironmentalResult, ResearchDocument
from apps.core import privacy
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from conftest import CommittedDataTestCase, run_together

from .helpers import a_project, an_outing
from .test_dades_propies_enc164 import a_field
from .test_enrolment import _committed_manager
from .test_environment import env_outing, manager, project  # noqa: F401 (fixtures)
from .test_formulari_per_tipus_enc142b import HTMX
from .test_research_documents_545 import DOCUMENTS, PDF, UPLOAD, department, post  # noqa: F401
from .test_valors_propis_enc164 import CARD, key, record, results, sent

pytestmark = pytest.mark.django_db


def text(response):
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def choices(page):
    """El desplegable del projecte: el número d'un departament pot ser el mateix."""
    return page.split('name="project"')[1].split("</select>")[0]


def page_of(project):
    return reverse("administration:environmental_project", args=[project.pk])


# --- P-1332: un document, lligat a un projecte ----------------------------------------------------


def test_the_project_is_chosen_and_the_document_shows_in_both_places(
    manager, project, department, make_admin
):
    client = admin_client(manager)
    assert f'value="{project.pk}" selected' in choices(text(client.get(page_of(project))))
    assert f'value="{project.pk}" selected' not in choices(text(client.get(DOCUMENTS)))
    assert post(client, department, project=project.pk).status_code == 303
    document = ResearchDocument.objects.get()
    assert (document.project, document.activity) == (project, None)
    entry = AuditEntry.objects.get(action=research_documents.UPLOADED)
    assert entry.details == {"project": project.pk}
    board = admin_client(make_admin(Role.Code.BOARD))  # AC14 «Cons.»: els mateixos permisos
    assert document.title in text(board.get(page_of(project)))
    assert f'href="{page_of(project)}">{project.name}</a>' in text(board.get(DOCUMENTS))
    assert document.title in text(board.post(DOCUMENTS, {"q": project.name}))
    assert document.title not in text(board.get(page_of(a_project())))
    assert post(board, department, project=project.pk).status_code == 404
    treasurer = admin_client(make_admin(Role.Code.TREASURER))
    assert treasurer.get(page_of(project)).status_code == 404


def test_without_a_project_it_is_only_of_the_department(manager, project, department):
    client = admin_client(manager)
    assert post(client, department, project="").status_code == 303
    document = ResearchDocument.objects.get()
    assert document.project is None and document.title in text(client.get(DOCUMENTS))
    assert document.title not in text(client.get(page_of(project)))


def test_a_finished_project_keeps_its_documents_and_takes_no_more(manager, project, department):
    """Com a les activitats: un d'acabat no es tria, i un que té documents no es pot esborrar."""
    client = admin_client(manager)
    post(client, department, project=project.pk)
    catalogue.set_project_finished(project, True, by=manager)
    page = text(client.get(page_of(project)))
    assert ResearchDocument.objects.get().title in page and "ja és acabat" in page
    assert f'value="{project.pk}"' not in choices(page)
    assert post(client, department, project=project.pk).status_code == 200
    project.refresh_from_db()
    with pytest.raises(ValidationError, match="acabat"):
        research_documents.upload(
            SimpleUploadedFile("a.pdf", PDF), title="Un altre", department=department,
            project=project, by=manager,
        )  # fmt: skip
    assert ResearchDocument.objects.count() == 1
    with pytest.raises(ProtectedError):
        project.delete()


# --- P-1373: posar, canviar o treure el projecte d'un que ja hi és --------------------------------


def change_of(document):
    return reverse("administration:research_document_project", args=[document.pk])


@pytest.fixture
def document(manager, department):
    return research_documents.upload(
        SimpleUploadedFile("a.pdf", PDF), title="Estudi d'abans", department=department, by=manager
    )


def changes():
    return AuditEntry.objects.filter(action=research_documents.PROJECT_CHANGED).order_by("pk")


def test_who_uploads_sets_changes_and_removes_the_project(manager, project, document):
    client, other = admin_client(manager), a_project()
    link = f'href="{change_of(document)}"'
    assert link in text(client.get(DOCUMENTS)) and link not in text(client.get(page_of(project)))
    for each in (project, other, None):
        response = client.post(change_of(document), {"project": each.pk if each else ""})
        assert response.status_code == 303 and response["Location"] == DOCUMENTS
        document.refresh_from_db()
        assert document.project == each
    assert link not in text(client.get(page_of(other)))
    assert [(e.old_value, e.new_value) for e in changes()] == [
        (None, project.pk), (project.pk, other.pk), (other.pk, None),
    ]  # fmt: skip
    assert {e.actor_account for e in changes()} == {manager}
    client.post(change_of(document), {"project": ""})  # el mateix: cap entrada
    client.post(change_of(document), {"project": project.pk})
    client.post(change_of(document), {"altre": "x"})  # sense el camp, no es treu
    document.refresh_from_db()
    assert document.project == project and changes().count() == 4
    assert link in text(client.get(page_of(project)))


def test_without_the_permission_to_upload_the_server_refuses(
    manager, project, document, make_admin
):
    board = make_admin(Role.Code.BOARD)  # AC14 «Cons.»
    for account in (board, make_admin(Role.Code.TREASURER)):
        client = admin_client(account)
        assert client.get(change_of(document)).status_code == 404
        assert client.post(change_of(document), {"project": project.pk}).status_code == 404
        with pytest.raises(Http404):
            research_documents.set_project(document, project, by=account)
    assert "Canvia el projecte" not in text(admin_client(board).get(DOCUMENTS))
    document.refresh_from_db()
    assert document.project is None and not changes().exists()


def test_a_finished_project_is_kept_but_not_chosen(manager, project, document):
    client = admin_client(manager)
    finished = a_project()
    research_documents.set_project(document, project, by=manager)
    for each in (project, finished):
        catalogue.set_project_finished(each, True, by=manager)
    page = choices(text(client.get(change_of(document))))
    assert f'value="{project.pk}" selected' in page and f'value="{finished.pk}"' not in page
    assert client.post(change_of(document), {"project": project.pk}).status_code == 303
    assert client.post(change_of(document), {"project": finished.pk}).status_code == 200
    finished.refresh_from_db()
    with pytest.raises(ValidationError, match="acabat"):
        research_documents.set_project(document, finished, by=manager)
    document.refresh_from_db()
    assert document.project == project and changes().count() == 1


def test_the_file_of_an_outing_keeps_the_project_of_the_outing(manager, project):
    attached = research_documents.upload(
        SimpleUploadedFile("a.pdf", PDF), title="Permís", activity=env_outing(manager), by=manager
    )
    assert admin_client(manager).get(change_of(attached)).status_code == 404
    with pytest.raises(ValidationError):
        research_documents.set_project(attached, project, by=manager)


class TestTheMigration(CommittedDataTestCase):
    def test_the_documents_stay_as_they_were_and_it_goes_back(self):
        by = _committed_manager()
        document = research_documents.upload(
            SimpleUploadedFile("a.pdf", PDF), title="Estudi d'abans", by=by,
            department=a_project().department,
        )  # fmt: skip
        fields = ("title", "department_id", "file_id", "uploaded_by_id", "uploaded_at")
        before = ResearchDocument.objects.values(*fields).get()
        try:
            executor = MigrationExecutor(connection)
            executor.migrate([("activities", "0054_remove_material_cost")])
            with connection.cursor() as cursor:
                table = connection.introspection.get_table_description(
                    cursor, ResearchDocument._meta.db_table
                )
            assert "project_id" not in {column.name for column in table}
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
        assert ResearchDocument.objects.values(*fields).get() == before
        document.refresh_from_db()
        assert document.project is None


# --- P-1335: el text dels comentaris a l'exportació ----------------------------------------------

MINE, WITHDRAWN = "Hi vam trobar una nacra inventada.", "Text retirat inventat."
OTHER = "Comentari inventat d'una altra persona."


def exported(file) -> str:
    """El fitxer sencer, tal com es lliura."""
    with storages["private"].open(file.storage_key, "rb") as handle:
        return handle.read().decode()


@pytest.fixture
def author(manager, make_admin):
    author, outing = make_admin(Role.Code.TREASURER), env_outing(manager, title="Cens inventat")
    comments.publish(outing, by=author, text=MINE)
    comments.publish(outing, by=manager, text=OTHER)
    gone = comments.publish(outing, by=author, text=WITHDRAWN)
    comments.withdraw(gone, by=manager, reason="Error inventat")
    return author


def test_without_the_review_no_text_goes_out(author):
    whole = exported(privacy.request_export(author.person, by=author))
    for each in (MINE, WITHDRAWN, OTHER):
        assert each not in whole
    first, second = json.loads(whole)["activitats"]["comentaris_a_les_activitats"]
    assert (first["activitat"], first["fitxers"]) == ("Cens inventat", 0)
    assert "S'ha de revisar" in first["text"] and "Retirat" in second["text"]


def test_with_the_review_only_what_was_let_through_goes_out(author, make_admin, settings):
    handler = make_admin(Role.Code.ADMINISTRATOR)
    with pytest.raises(Exception):  # noqa: B017 (Http404: l'interruptor de les notes, apagat)
        privacy.export_with_notes(author.person, by=handler)
    settings.GDPR_ADMIN_NOTES_EXPORT_ENABLED = True
    (note,) = [n for n in privacy.admin_notes(author.person) if n["text"] == MINE]
    assert "Cens inventat" in note["context"] and "retirat" not in note["context"]
    whole = exported(privacy.export_with_notes(author.person, by=handler))
    assert whole.count(MINE) == whole.count(WITHDRAWN) == 1 and OTHER not in whole
    left_out = privacy.export_with_notes(
        author.person, by=handler, excluded={note["key"]}, reason="Parla d'algú altre"
    )
    assert MINE not in exported(left_out)
    for entry in AuditEntry.objects.filter(action=privacy.NOTES_REVIEWED):
        assert MINE not in str(entry.details)


def test_the_text_of_a_withdrawn_comment_needs_the_review_too(author, make_admin, settings):
    """P-1372 B (decisió 141): entra a la llista per revisar, dient que és retirat, i es pot deixar
    fora. Amb l'interruptor encès i sense revisió, la còpia no el porta."""
    handler = make_admin(Role.Code.ADMINISTRATOR)
    settings.GDPR_ADMIN_NOTES_EXPORT_ENABLED = True
    whole = exported(privacy.request_export(author.person, by=author))
    assert WITHDRAWN not in whole and "no s'inclou" not in whole
    (note,) = [n for n in privacy.admin_notes(author.person) if n["text"] == WITHDRAWN]
    assert "retirat" in note["context"] and "Cens inventat" in note["context"]
    left_out = privacy.export_with_notes(
        author.person, by=handler, excluded={note["key"]}, reason="Parla d'algú altre"
    )
    whole = exported(left_out)
    assert WITHDRAWN not in whole and MINE in whole


# --- P-1346: dues persones alhora ----------------------------------------------------------------


def version(client, url):
    return client.get(url).context["form"].version


def test_who_saves_over_a_change_covers_nothing_and_sees_what_there_is(manager, make_admin):
    outing, field = env_outing(manager), a_field(manager)
    record(outing, manager, {field: Decimal("1")}, waste_grams=1000, species="Nacra")
    client = admin_client(manager)
    seen = version(client, results(outing))
    other = make_admin(Role.Code.PRESIDENT)
    record(outing, other, {field: Decimal("7")}, waste_grams=5000, species="Sípia")
    before = AuditEntry.objects.count()
    mine = sent({"kilos": "2,5", "species": "Pop roquer", key(field): "3", "versio": seen})

    response = client.post(results(outing), mine)
    page = text(response)
    assert "Algú ha canviat els resultats" in page
    assert "<dd>5 kg</dd>" in page and "<dd>Sípia</dd>" in page and "<dd>7 m²</dd>" in page
    assert 'value="2,5"' in page and "Pop roquer</textarea>" in page and 'value="3"' in page
    result = EnvironmentalResult.objects.get()
    assert (result.waste_grams, result.species) == (5000, "Sípia")
    assert CustomFieldValue.objects.get().number == 7
    assert AuditEntry.objects.count() == before
    # Ho ha comparat i ho torna a desar.
    again = mine | {"versio": response.context["form"].version}
    assert client.post(results(outing), again).status_code == 303
    result.refresh_from_db()
    assert (result.waste_grams, result.species) == (2500, "Pop roquer")


@pytest.mark.parametrize("change", ["custom", "main", "first"])
def test_any_change_counts_also_the_first_one(manager, change):
    outing, field = env_outing(manager), a_field(manager)
    if change != "first":
        record(outing, manager, {field: Decimal("1")}, waste_grams=1000)
    client = admin_client(manager)
    seen = version(client, results(outing))
    after = {field: Decimal("2" if change != "main" else "1")}
    record(outing, manager, after, waste_grams=1000 if change == "custom" else 4000)
    mine = sent({"kilos": "9", key(field): "9"})
    for sent_version in ({"versio": seen}, {}):  # sense versió, no se sap què ha vist
        assert "Algú ha canviat" in text(client.post(results(outing), mine | sent_version))
    assert EnvironmentalResult.objects.get().waste_grams == (1000 if change == "custom" else 4000)


def test_another_mistake_does_not_forget_what_was_seen(manager):
    outing = env_outing(manager)
    client = admin_client(manager)
    seen = version(client, results(outing))
    environment.record_results(outing, by=manager, waste_grams=5000)
    response = client.post(results(outing), {"kilos": "-2", "versio": seen})
    assert response.context["form"].version == seen
    again = {"kilos": "2", "versio": response.context["form"].version}
    assert "Algú ha canviat" in text(client.post(results(outing), again))


def test_a_double_click_is_not_a_conflict(manager):
    outing, client = env_outing(manager), admin_client(manager)
    data = {"kilos": "2", "species": "Nacra", "versio": version(client, results(outing))}
    for _click in range(2):
        assert client.post(results(outing), data).status_code == 303
    assert EnvironmentalResult.objects.get().waste_grams == 2000


def test_the_own_data_of_the_card_are_not_covered_either(manager):
    outing = an_outing(manager)
    field, other = (
        a_field(manager, name=name, unit="", kind="text", **CARD) for name in ("Zona", "Barca")
    )
    url, client = reverse("administration:activity_edit", args=[outing.pk]), admin_client(manager)
    form = client.get(url).context["form"]
    data = {f.html_name: f.value() for f in form if f.value() not in (None, [], False)}
    data |= sent({key(field): "La meva", key(other): ""})
    data |= {"camps_de": outing.outing_type_id, "title": "Títol nou", "versio": form.version}
    # Sense res desat, tot com sempre.
    custom_fields.save(
        outing, custom_fields.ACTIVITY, {field.pk: "La d'algú altre"}, by=manager, action="x.y"
    )
    redrawn = client.post(url, data, **HTMX).context["form"]
    assert redrawn.version == form.version  # triar un altre tipus no fa veure el que hi ha ara
    response = client.post(url, data)
    page = text(response)
    assert "Algú ha canviat les dades pròpies" in page and "Ara hi ha «La d'algú altre»." in page
    assert page.count("Ara hi ha") == 1 and 'value="La meva"' in page
    outing.refresh_from_db()
    assert outing.title != "Títol nou"
    assert custom_fields.raw(outing.custom_values.get()) == "La d'algú altre"
    data["versio"] = response.context["form"].version
    assert client.post(url, data).status_code == 303
    outing.refresh_from_db()
    assert outing.title == "Títol nou"
    assert custom_fields.raw(outing.custom_values.get()) == "La meva"


class TestTwoPeopleAtOnce(CommittedDataTestCase):
    def test_only_one_of_two_savings_at_once_goes_in(self):
        by = _committed_manager()
        outing = env_outing(by)
        environment.record_results(outing, by=by, waste_grams=1000)
        seen = environment.version(outing)

        def saving(grams):
            try:
                environment.record_results(outing, by=by, waste_grams=grams, seen=seen)
            except ValidationError as error:
                return error.code
            return grams

        done = run_together([lambda: saving(2000), lambda: saving(3000)])
        assert custom_fields.CHANGED in done
        (kept,) = set(done) - {custom_fields.CHANGED}
        assert EnvironmentalResult.objects.get().waste_grams == kept
        assert AuditEntry.objects.filter(action=environment.RESULTS_UPDATED).count() == 1
