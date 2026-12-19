"""Sortida de medi ambient: tres blocs, adjunts privats i pàgina agregada filtrada (R18-15; P-1111,
decisió 126; RN-M02-68, RN-M02-60, RN-M02-23; HU-M02-15; AC14). Només dades inventades."""

import datetime
import html
import re
from unittest import mock

import pytest
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.activities import environment, environment_photos, research_documents
from apps.activities.models import Activity, ResearchDocument
from apps.core.models import AuditEntry, PrivateFile, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .helpers import a_project, an_outing
from .test_card_photos import JPEG
from .test_environment import env_outing, manager  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
S = Activity.Status
PDF = b"%PDF-1.7\n%permis inventat de la sortida\n"
OVERVIEW = reverse("administration:environment_overview")


def results_url(activity):
    return reverse("administration:activity_environment", args=[activity.pk])


def attach_url(activity):
    return reverse("administration:activity_environment_attachment", args=[activity.pk])


def text(response):
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def attach(client, activity, follow=False, **extra):
    data = {"title": "Permís inventat", "document": SimpleUploadedFile("permis.pdf", PDF), **extra}
    return client.post(attach_url(activity), data, follow=follow)


def on(activity, year, month=6, day=14):
    Activity.objects.filter(pk=activity.pk).update(starts_on=datetime.date(year, month, day))


# --- 1. El formulari, en tres blocs --------------------------------------------------------------


def test_the_form_has_three_blocks_each_with_a_title_and_a_help_text(manager):  # noqa: F811
    page = text(admin_client(manager).get(results_url(env_outing(manager))))
    blocks = [
        ("Residus", "Els quilos de residus recollits a la sortida", "kilos"),
        ("Espècies observades", "Les espècies que s'han vist", "species"),
        ("Observacions", "Una nota lliure sobre la sortida", "observations"),
    ]  # fmt: skip
    positions = []
    for title, help_text, field in blocks:
        heading = f"<h3>{title}</h3>"
        assert heading in page and help_text in page
        # el camp és dins del seu bloc: entre el seu títol i el següent
        inside = re.split(r"<h[23][ >]", page.split(heading, 1)[1], maxsplit=1)[0]
        assert f'name="{field}"' in inside and help_text in inside
        positions.append(page.index(heading))
    assert positions == sorted(positions)  # residus, espècies i observacions, per aquest ordre
    assert "Cap dada de salut." in page  # l'avís d'ajuda de l'observació


def test_the_three_blocks_save_as_before(manager):  # noqa: F811
    outing = env_outing(manager)
    data = {"kilos": "12,5", "species": "Nacra\nPop roquer", "observations": "Nota inventada."}
    assert admin_client(manager).post(results_url(outing), data).status_code == 303
    result = environment.results_for(outing)
    assert (result.waste_grams, result.species, result.observations) == (
        12500, "Nacra\nPop roquer", "Nota inventada.",
    )  # fmt: skip


# --- 2. Adjunts privats --------------------------------------------------------------------------


def test_ac14_attaches_a_private_pdf_and_only_ac14_opens_it(manager, make_admin):  # noqa: F811
    outing = env_outing(manager)
    response = attach(admin_client(manager), outing)

    assert response.status_code == 303 and response["Location"] == results_url(outing)
    document = ResearchDocument.objects.get()
    assert document.activity == outing and document.department == outing.department
    file = document.file
    assert file.kind == PrivateFile.Kind.RESEARCH_DOCUMENT  # el mecanisme dels documents de recerca
    assert file.storage_key.startswith("recerca/")
    with storages["private"].open(file.storage_key, "rb") as handle:
        assert PDF not in handle.read()  # xifrat
    entry = AuditEntry.objects.get(action=research_documents.UPLOADED, actor_account=manager)
    assert entry.details == {"activity": outing.pk}

    board_account = make_admin(Role.Code.BOARD)
    board = admin_client(board_account)
    page = text(board.get(results_url(outing)))  # «Cons.»: el veu...
    file_url = reverse("administration:private_file", args=[file.pk])
    assert "Permís inventat" in page and file_url in page
    assert "Desa l'adjunt" not in page  # ...però no el pot pujar
    opened = board.get(file_url)
    assert opened.status_code == 200 and opened.content == PDF
    assert AuditEntry.objects.filter(action="files.opened", actor_account=board_account).exists()
    assert attach(board, outing).status_code == 404
    assert ResearchDocument.objects.count() == 1


def test_without_ac14_it_is_not_found_everywhere(manager, make_admin):  # noqa: F811
    outing = env_outing(manager)
    attach(admin_client(manager), outing)
    file_url = reverse("administration:private_file", args=[ResearchDocument.objects.get().file_id])
    treasurer = admin_client(make_admin(Role.Code.TREASURER))
    assert treasurer.get(results_url(outing)).status_code == 404
    assert attach(treasurer, outing).status_code == 404
    assert treasurer.get(file_url).status_code == 404
    assert ResearchDocument.objects.count() == 1


def test_an_anonymous_visitor_goes_to_the_login(manager):  # noqa: F811
    from django.test import Client

    outing = env_outing(manager)
    response = Client().post(attach_url(outing), {"title": "x"})
    assert response.status_code == 302 and ResearchDocument.objects.count() == 0


def test_the_attachment_is_only_for_a_done_environmental_outing(manager):  # noqa: F811
    client = admin_client(manager)
    waiting = env_outing(manager, status=S.OPEN)
    assert "quan ja s'ha fet" in text(attach(client, waiting, follow=True))
    immersion = an_outing(manager, title="Immersió inventada")  # no és de medi ambient
    assert attach(client, immersion).status_code == 404
    assert not ResearchDocument.objects.exists() and not PrivateFile.objects.exists()


@pytest.mark.parametrize(
    "extra",
    [{"document": SimpleUploadedFile("foto.jpg", JPEG)}, {"title": "   "}],
    ids=["a-photo-is-not-a-document", "no-title"],
)
def test_a_wrong_attachment_stores_nothing(manager, extra):  # noqa: F811
    outing = env_outing(manager)
    assert attach(admin_client(manager), outing, **extra).status_code == 303
    assert not ResearchDocument.objects.exists() and not PrivateFile.objects.exists()


def test_the_service_refuses_an_outing_that_is_not_done(manager):  # noqa: F811
    from django.core.exceptions import ValidationError

    waiting = env_outing(manager, status=S.OPEN)
    with pytest.raises(ValidationError):
        research_documents.upload(
            SimpleUploadedFile("permis.pdf", PDF), title="Permís", by=manager, activity=waiting
        )
    assert not ResearchDocument.objects.exists()


def test_attachments_do_not_mix_with_the_department_documents(manager, make_admin):  # noqa: F811
    outing = env_outing(manager)
    attach(admin_client(manager), outing)
    board = admin_client(make_admin(Role.Code.BOARD))
    assert board.get(OVERVIEW).context["documents"] == []  # RN-M02-60: només els del departament
    assert [d.title for d in research_documents.for_activity(outing)] == ["Permís inventat"]


def test_photos_stay_behind_their_switch_and_an_attachment_cannot_bypass_it(manager):  # noqa: F811
    outing = env_outing(manager)
    client = admin_client(manager)
    assert not environment_photos.enabled()  # AJ02-26 apagat per defecte
    page = text(client.get(results_url(outing)))
    assert "Fotos de la sortida" not in page.split("Adjunts privats", 1)[0]
    assert "es pugen a part i només quan la junta ho activa" in page
    # una foto (amb persones o no) no entra com a adjunt: només PDF
    attach(client, outing, document=SimpleUploadedFile("foto.png", JPEG))
    assert not ResearchDocument.objects.exists()
    # i amb l'interruptor encès, el mecanisme de les fotos no canvia
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=True)
    page = text(client.get(results_url(outing)))
    assert "Fotos de la sortida" in page and "es pugen a part" not in page


# --- 3. La pàgina agregada: filtre per projecte i any, ordre i totals ---------------------------


@pytest.fixture
def board(make_admin):  # noqa: F811
    return admin_client(make_admin(Role.Code.BOARD))


@pytest.fixture
def outings(manager):  # noqa: F811
    """Tres sortides de medi ambient de dos projectes i dos anys, i una sense resultats."""
    posidonia, platges = a_project(), a_project()
    a = env_outing(manager, posidonia, title="Neteja A")
    b = env_outing(manager, platges, title="Neteja B")
    c = env_outing(manager, platges, title="Neteja C")
    d = env_outing(manager, posidonia, title="Neteja D sense resultats")
    on(a, 2026, 3, 1), on(b, 2026, 9, 1), on(c, 2027, 2, 1), on(d, 2027, 5, 1)
    environment.record_results(a, by=manager, waste_grams=10000, species="Nacra\nPop roquer")
    environment.record_results(b, by=manager, waste_grams=2500, species="Nacra")
    environment.record_results(c, by=manager, waste_grams=30000, species="Gamba")
    return posidonia, platges


def titles(response):
    return [row["titol"] for row in response.context["activitats"]]


def test_the_default_view_is_everything_newest_first_with_totals(board, outings):
    response = board.get(OVERVIEW)
    assert titles(response) == ["Neteja D sense resultats", "Neteja C", "Neteja B", "Neteja A"]
    assert response.context["resum"] == {
        "kilos": "42,5 kg", "amb_resultats": 3, "total": 4, "especies": 3,
    }  # fmt: skip
    assert response.context["filtres"]["actius"] is False
    assert response.context["filtres"]["anys"] == [2027, 2026]
    page = text(response)
    footer = page.split("<tfoot>", 1)[1].split("</tfoot>", 1)[0]
    assert "Total" in footer and "42,5 kg" in footer and "3 diferents" in footer
    assert "Registrats: 3 de 4" in footer


def test_filter_by_project(board, outings):
    posidonia, platges = outings
    response = board.get(OVERVIEW, {"projecte": platges.pk})
    assert titles(response) == ["Neteja C", "Neteja B"]
    assert response.context["resum"]["kilos"] == "32,5 kg"
    assert response.context["filtres"]["actius"] is True
    page = text(response)
    assert "Total de les sortides filtrades" in page and "Treu els filtres" in page
    assert f'<option value="{platges.pk}" selected>' in page


def test_filter_by_year_and_both(board, outings):
    posidonia, platges = outings
    assert titles(board.get(OVERVIEW, {"any": 2026})) == ["Neteja B", "Neteja A"]
    both = board.get(OVERVIEW, {"any": 2027, "projecte": platges.pk})
    assert titles(both) == ["Neteja C"] and both.context["resum"]["kilos"] == "30 kg"
    assert '<option value="2027" selected>' in text(both)


def test_order_by_waste_or_by_project(board, outings):
    by_waste = board.get(OVERVIEW, {"ordre": "residus"})
    assert titles(by_waste) == ["Neteja C", "Neteja A", "Neteja B", "Neteja D sense resultats"]
    by_project = board.get(OVERVIEW, {"ordre": "projecte"})
    names = [row["projecte"] for row in by_project.context["activitats"]]
    assert names == sorted(names, key=str.casefold)


def test_the_filters_ignore_what_is_not_on_their_lists(board, outings):
    junk = board.get(OVERVIEW, {"projecte": "9999", "any": "abc", "ordre": "'; drop table"})
    assert junk.status_code == 200 and len(titles(junk)) == 4
    assert junk.context["filtres"]["actius"] is False
    assert len(titles(board.get(OVERVIEW, {"any": "1999"}))) == 4  # un any sense sortides


def test_a_filter_with_no_outings_says_so(board, outings):
    posidonia, _platges = outings
    Activity.objects.filter(project=posidonia).update(status=S.CANCELLED, cancellation_reason="x")
    page = text(board.get(OVERVIEW, {"projecte": posidonia.pk}))
    assert "Cap activitat ni sortida amb aquests filtres." in page
    assert "<tfoot>" not in page


def test_the_filtered_page_still_shows_no_person_and_no_edit_form(board, outings, manager):  # noqa: F811
    page = text(board.get(OVERVIEW, {"any": 2026}))
    main = page.split("<main", 1)[-1]
    assert str(manager.person) not in page
    assert 'method="post"' not in main.lower()  # l'únic formulari és el de filtres, per GET
    assert 'method="get"' in main.lower()


def test_the_overview_still_needs_ac14(make_admin, outings):  # noqa: F811
    assert admin_client(make_admin(Role.Code.TREASURER)).get(OVERVIEW).status_code == 404


def test_the_service_filters_and_orders(outings):
    posidonia, platges = outings
    assert len(environment.overview().outings) == 4
    assert len(environment.overview(project=posidonia.pk).outings) == 2
    assert len(environment.overview(year=2027).outings) == 2
    assert environment.overview(year=2026, project=platges.pk).total_grams == 2500
    assert environment.overview_years() == [2027, 2026]
    with pytest.raises(KeyError):
        environment.overview(order="desconegut")


def test_if_the_projects_fail_the_page_still_shows(board):
    from django.db import DatabaseError

    with mock.patch.object(environment, "overview_years", side_effect=DatabaseError):
        response = board.get(OVERVIEW)
    assert response.status_code == 200 and response.context["activitats_error"] is True
