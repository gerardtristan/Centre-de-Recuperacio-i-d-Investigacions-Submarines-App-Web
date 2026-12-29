"""Sortida de medi ambient: tres blocs i adjunts privats (la pàgina agregada, a
`test_medi_ambient_pestanyes_enc147.py`) (R18-15; P-1111,
decisió 126; RN-M02-68, RN-M02-60, RN-M02-23; HU-M02-15; AC14). Només dades inventades."""

import html
import re

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.urls import reverse

from apps.activities import environment, environment_photos, research_documents
from apps.activities.models import Activity, ResearchDocument
from apps.core.models import AuditEntry, PrivateFile, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .helpers import an_outing
from .test_card_photos import JPEG
from .test_environment import env_outing, manager  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
S = Activity.Status
PDF = b"%PDF-1.7\n%permis inventat de la sortida\n"
OVERVIEW = reverse("administration:environment_overview")


def results_url(activity):
    return reverse("administration:activity_environment", args=[activity.pk])


def text(response):
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def attach(by, activity, *, title="Permís inventat", document=None):
    document = document or SimpleUploadedFile("permis.pdf", PDF)
    return research_documents.upload(document, title=title, activity=activity, by=by)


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


# --- 2. Adjunts privats, d'abans dels comentaris (ENC-146) ----------------------------------------


def test_only_ac14_sees_and_opens_an_attachment(manager, make_admin):  # noqa: F811
    outing = env_outing(manager)
    document = attach(manager, outing)
    assert document.activity == outing and document.department == outing.department
    file = document.file
    assert file.kind == PrivateFile.Kind.RESEARCH_DOCUMENT  # el mecanisme dels documents de recerca
    assert file.storage_key.startswith("recerca/")
    with storages["private"].open(file.storage_key, "rb") as handle:
        assert PDF not in handle.read()  # xifrat
    entry = AuditEntry.objects.get(action=research_documents.UPLOADED, actor_account=manager)
    assert entry.details == {"activity": outing.pk}

    file_url = reverse("administration:private_file", args=[file.pk])
    board_account = make_admin(Role.Code.BOARD)
    board = admin_client(board_account)
    page = text(board.get(results_url(outing)))  # «Cons.»
    assert "Permís inventat" in page and file_url in page
    assert board.get(file_url).content == PDF
    assert AuditEntry.objects.filter(action="files.opened", actor_account=board_account).exists()
    with pytest.raises(Http404):
        attach(board_account, outing)
    treasurer = admin_client(make_admin(Role.Code.TREASURER))  # AC7: el fil, sense els documents
    page = text(treasurer.get(results_url(outing)))
    assert "Permís inventat" not in page and file_url not in page
    assert treasurer.get(file_url).status_code == 404


def test_the_attachment_is_only_for_an_environmental_outing_not_cancelled(manager):  # noqa: F811
    immersion = an_outing(manager, title="Immersió inventada")  # no és de medi ambient
    for outing in (env_outing(manager, status=S.CANCELLED), immersion):
        with pytest.raises(ValidationError, match="que no són cancel·lades"):
            attach(manager, outing)
    assert not ResearchDocument.objects.exists() and not PrivateFile.objects.exists()


@pytest.mark.parametrize(
    "extra",
    [{"document": SimpleUploadedFile("foto.jpg", JPEG)}, {"title": "   "}],
    ids=["a-photo-is-not-a-document", "no-title"],
)
def test_a_wrong_attachment_stores_nothing(manager, extra):  # noqa: F811
    with pytest.raises(ValidationError):
        attach(manager, env_outing(manager), **extra)
    assert not ResearchDocument.objects.exists() and not PrivateFile.objects.exists()


def test_attachments_do_not_mix_with_the_department_documents(manager, make_admin):  # noqa: F811
    outing = env_outing(manager)
    attach(manager, outing)
    board = admin_client(make_admin(Role.Code.BOARD))
    documents = board.get(OVERVIEW + "documents/").context["listing"].page
    assert list(documents) == []  # RN-M02-60: només els del departament
    assert [d.title for d in research_documents.for_activity(outing)] == ["Permís inventat"]


def test_photos_for_the_web_stay_behind_their_switch(manager):  # noqa: F811
    outing = env_outing(manager)
    client = admin_client(manager)
    assert not environment_photos.enabled()  # AJ02-26 apagat per defecte
    assert "Fotos de la sortida" not in text(client.get(results_url(outing)))
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=True)
    assert "Fotos de la sortida" in text(client.get(results_url(outing)))
