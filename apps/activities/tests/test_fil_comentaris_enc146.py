# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-146 (b) (decisió 134; RN-M02-68): el fil de comentaris a la pestanya «Impacte ambiental». El
servei té les seves proves a `test_comentaris_enc146.py`. Només dades inventades."""

import html
import re
import uuid

import pytest
from django.urls import reverse

from apps.activities import comments, environment, research_documents
from apps.activities.models import Activity, ActivityComment, ResearchDocument
from apps.core.models import PrivateFile, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.core.tests.test_office_files_enc146 import EXE

from .helpers import a_project, an_outing
from .test_card_photos import PNG
from .test_comentaris_enc146 import (  # noqa: F401 (fixtures)
    PDF,
    REASON,
    TEXT,
    a_file,
    board,
    comment,
    outing,
    treasurer,
)
from .test_environment import env_outing, manager  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
S = Activity.Status


def tab(activity):
    return reverse("administration:activity_environment", args=[activity.pk])


def text_of(response):
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def send(client, activity, *uploads, text=TEXT, follow=True):
    url = reverse("administration:activity_environment", args=[activity.pk, uuid.uuid4()])
    return client.post(url, {"text": text, "fitxers": uploads}, follow=follow)


def withdraw_url(activity, **item):
    return reverse("administration:activity_environment", kwargs={"pk": activity.pk} | item)


def withdraw(client, activity, comment, reason=REASON):
    url = withdraw_url(activity, comment_id=comment.pk)
    return client.post(url, {"motiu": reason}, follow=True)


def test_a_comment_with_its_files_shows_in_the_thread(manager, outing):
    page = text_of(send(admin_client(manager), outing, a_file(), a_file("cala.png", PNG)))
    assert "Comentari publicat." in page and TEXT in page and str(manager.person) in page
    assert "transsecte.pdf" in page and "cala.png" in page


def test_ca_1_a_rejected_file_says_why_and_the_text_is_not_lost(manager, outing):
    page = text_of(send(admin_client(manager), outing, a_file(), a_file("programa.docx", EXE)))
    assert "«programa.docx»: " in page and "«transsecte.pdf»" not in page
    assert f">{TEXT}</textarea>" in page
    assert not ActivityComment.objects.exists() and not PrivateFile.objects.exists()


def test_the_formats_are_the_ones_of_the_setting(manager, outing):
    client = admin_client(manager)
    assert 'accept=".jpg,.jpeg,.png' in text_of(client.get(tab(outing)))
    Setting.objects.filter(key=comments.TYPES_KEY).update(initial_value=["pdf"])
    page = text_of(client.get(tab(outing)))
    assert 'accept=".pdf"' in page and "com a màxim: pdf." in page
    assert "«a.png»: " in text_of(send(client, outing, a_file("a.png", PNG)))


def test_who_only_manages_the_activity_comments_but_does_not_see_the_results(
    manager, treasurer, outing, comment
):
    Activity.objects.filter(pk=outing.pk).update(status=S.DONE)
    outing.refresh_from_db()
    environment.record_results(outing, by=manager, waste_grams=12500, observations="Nota de prova")
    old = research_documents.upload(a_file(), title="Permís antic", activity=outing, by=manager)
    client = admin_client(treasurer)
    detail = text_of(client.get(reverse("administration:activity_detail", args=[outing.pk])))
    assert (
        f'href="{tab(outing)}">Impacte ambiental' in detail and "Resultats ambientals" not in detail
    )
    page = text_of(client.get(tab(outing)))
    assert TEXT in page and "Pots mirar aquesta pantalla" not in page
    for hidden in ("Residus", "12,5", "Nota de prova", "Permís antic", "Retira el comentari"):
        assert hidden not in page
    assert client.get(reverse("administration:private_file", args=[old.file_id])).status_code == 404
    assert client.post(tab(outing), {"kilos": "1"}).status_code == 404
    assert "Des de tresoreria." in text_of(send(client, outing, text="Des de tresoreria."))
    assert withdraw(client, outing, comment).status_code == 404


def test_the_tab_has_one_main_button(manager, treasurer, outing):
    """D19: amb el formulari dels resultats, el principal és «Desa els resultats»."""
    publish = '<button type="submit" class="boto boto-principal">Publica</button>'
    assert publish in text_of(admin_client(manager).get(tab(outing)))  # encara sense formulari
    Activity.objects.filter(pk=outing.pk).update(status=S.DONE)
    page = text_of(admin_client(manager).get(tab(outing)))
    assert page.count("boto-principal") == 1 and 'boto-principal" type="submit">Desa els' in page
    assert '<button type="submit" class="boto">Publica</button>' in page
    assert publish in text_of(admin_client(treasurer).get(tab(outing)))  # només hi té el fil


def test_the_board_reads_and_opens_but_changes_nothing(board, outing, comment):
    client = admin_client(board)
    page = text_of(client.get(tab(outing)))
    assert TEXT in page and "Residus recollits" in page and "Pots mirar aquesta pantalla" in page
    assert "Publica</button>" not in page and "Retira el comentari" not in page
    assert send(client, outing).status_code == 404
    assert withdraw(client, outing, comment).status_code == 404


def test_without_permission_or_from_another_activity_it_is_not_found(
    make_admin, manager, outing, comment
):
    instructor = admin_client(make_admin(Role.Code.INSTRUCTOR))
    assert instructor.get(tab(outing)).status_code == 404
    assert send(instructor, outing).status_code == 404
    client = admin_client(manager)
    other, immersion = env_outing(manager, title="Una altra"), an_outing(manager)
    assert withdraw(client, other, comment).status_code == 404
    assert TEXT not in text_of(client.get(tab(other)))
    assert send(client, immersion).status_code == 404
    assert client.get(tab(immersion)).status_code == 404


def test_an_anonymous_visitor_goes_to_the_login(client, outing):
    assert send(client, outing, follow=False).status_code == 302
    assert not ActivityComment.objects.exists()


def test_a_cancelled_activity_keeps_the_thread_and_takes_no_more(manager, outing, comment):
    Activity.objects.filter(pk=outing.pk).update(status=S.CANCELLED, cancellation_reason="Mala mar")
    client = admin_client(manager)
    page = text_of(send(client, outing, text="Tard."))
    assert "ja no s'hi pot comentar" in page and "Publica</button>" not in page and TEXT in page
    assert ActivityComment.objects.count() == 1
    assert "Comentari retirat." in text_of(withdraw(client, outing, comment))


def test_ca_3_withdrawing_from_the_thread(manager, outing, comment):
    client = admin_client(manager)
    page = text_of(withdraw(client, outing, comment, "  "))
    assert "Cal el motiu de la retirada" in page and TEXT in page
    page = text_of(withdraw(client, outing, comment))
    assert "Comentari retirat." in page and TEXT not in page and "transsecte.pdf" not in page


@pytest.mark.parametrize("wrong", ["x" * 301, "Cala\x00 inventada"])
def test_a_wrong_reason_is_not_lost_and_the_menu_stays_on_activities(
    manager, outing, comment, wrong
):
    old = research_documents.upload(a_file(), title="Permís antic", activity=outing, by=manager)
    client, current = admin_client(manager), r'aria-current="page">[^<]*'
    for item in ({"comment_id": comment.pk}, {"document_id": old.pk}):
        page = text_of(client.post(withdraw_url(outing, **item), {"motiu": wrong}))
        assert page.count(f">{wrong}</textarea>") == 1 and page.count('?" open>') == 1
        assert 'role="alert"' in page and TEXT in page and "Permís antic" in page
        assert re.findall(current, page) == re.findall(current, text_of(client.get(tab(outing))))


def test_a_text_that_cannot_be_saved_is_not_lost(manager, outing):
    page = text_of(send(admin_client(manager), outing, a_file(), text="Cala\x00 inventada"))
    assert "caràcters nuls" in page and ">Cala\x00 inventada</textarea>" in page


def test_withdrawing_warns_about_personal_data(manager, outing, comment):
    page = text_of(admin_client(manager).get(tab(outing)))
    assert "No hi escriguis dades personals ni de salut." in page


def test_the_project_says_where_the_files_of_an_activity_are(manager, outing):
    project = a_project()
    client = admin_client(manager)
    for url in (
        reverse("administration:environmental_project", args=[project.pk]),
        reverse("administration:environment_overview", kwargs={"vista": "documents"}),
    ):
        page = text_of(client.get(url))
        assert "«Impacte ambiental»" in page
        assert "i sortirà en aquesta" not in page and "i a la del seu projecte" not in page


def test_the_old_documents_are_in_the_thread_in_order(manager, board, outing, comment):
    old = research_documents.upload(a_file(), title="Permís antic", activity=outing, by=manager)
    ResearchDocument.objects.filter(pk=old.pk).update(uploaded_at="2026-01-01T10:00Z")
    client = admin_client(manager)
    page = text_of(client.get(tab(outing)))
    assert page.index("Permís antic") < page.index(TEXT)
    assert "Permís antic" in text_of(admin_client(board).get(tab(outing)))
    url = withdraw_url(outing, document_id=old.pk)
    assert f'action="{url}"' in page
    assert "Vols retirar el document?" in page and page.count("Retira el comentari") == 1
    assert "Permís antic" not in text_of(client.post(url, {"motiu": REASON}, follow=True))


def test_ca_6_the_environment_pages_do_not_show_the_comments(board, outing, comment):
    client = admin_client(board)
    overview = reverse("administration:environment_overview")
    for url in (overview, f"{overview}documents/", f"{overview}projectes/"):
        page = text_of(client.get(url))
        assert TEXT not in page and "transsecte" not in page
    csv = client.post(overview, {"format": "csv"})
    assert csv["Content-Type"].startswith("text/csv")
    assert "Cens inventat" in csv.content.decode() and TEXT not in csv.content.decode()
