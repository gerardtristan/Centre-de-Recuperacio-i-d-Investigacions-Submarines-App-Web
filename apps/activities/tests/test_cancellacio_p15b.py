"""P1-5b de l'auditoria de disseny (P-988 A): la fitxa pública d'una activitat diu la política de
cancel·lació del seu tipus, un ajust per tipus (`activities.cancellation_text.<tipus>`). Buit,
no en diu res. Només dades inventades."""

import html

import pytest
from django.urls import reverse

from apps.activities.apps import CANCELLATION_TEXT
from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import an_open_course, an_open_outing

pytestmark = pytest.mark.django_db


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


def setting(kind, value):
    Setting.objects.filter(key=f"{CANCELLATION_TEXT}.{kind}").update(initial_value=value)


def page(client, activity):
    response = client.get(reverse("activities:public_detail", args=[activity.pk]))
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def test_empty_the_detail_says_nothing_about_cancelling(client, manager):
    assert "Cancel·lació" not in page(client, an_open_outing(manager))


def test_each_kind_shows_its_own_text(client, manager):
    setting("outing", "Text inventat de sortides")
    outing_page = page(client, an_open_outing(manager))
    assert "<dt>Cancel·lació</dt><dd>Text inventat de sortides</dd>" in outing_page
    assert "Cancel·lació" not in page(client, an_open_course(manager))


def test_a_kind_without_setting_shows_nothing(client, manager):
    Setting.objects.filter(key=f"{CANCELLATION_TEXT}.outing").delete()
    assert "Cancel·lació" not in page(client, an_open_outing(manager))


def test_the_list_never_reads_the_texts(client, manager):
    setting("outing", "Text inventat")
    an_open_outing(manager)
    assert "Text inventat" not in client.get(reverse("activities:public_list")).content.decode()
