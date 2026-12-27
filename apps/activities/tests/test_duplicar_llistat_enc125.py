"""ENC-125 (decisió 134, lot A): duplicar des del llistat d'activitats. «Duplica» obre a la
finestra comuna el formulari de la fitxa: el mateix servei i el mateix permís (AC7). Amb HTMX, un
error es diu al mateix formulari i, si va bé, tota la pàgina va a la còpia. Només dades
inventades."""

import html
from unittest import mock

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.duplicate import COPIED_FIELDS
from apps.activities.models import Activity, TrainingCatalogueEntry
from apps.activities.views import admin_activities
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import an_open_course, an_open_outing

pytestmark = pytest.mark.django_db
LIST = reverse("administration:activities")
HTMX = {"HTTP_HX_REQUEST": "true"}
DATA = {"duplica": "1", "nou_inici": "2027-09-14"}


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


def detail(activity):
    return reverse("administration:activity_detail", args=[activity.pk])


def page(client, url=LIST):
    response = client.get(url)
    assert response.status_code == 200
    return main_of(html.unescape(response.content.decode()))


def test_the_copy_from_the_list_is_the_one_made_from_the_detail(login_as, manager):
    outing = an_open_outing(manager)
    client = login_as(manager, AREA_ADMIN)
    assert client.post(detail(outing), DATA).status_code == 303  # des de la fitxa
    response = client.post(detail(outing), DATA, **HTMX)  # des de la finestra del llistat
    from_detail, from_list = Activity.objects.exclude(pk=outing.pk).order_by("pk")
    assert response.status_code == 204 and not response.content
    assert response["HX-Redirect"] == reverse("administration:activity_edit", args=[from_list.pk])
    for name in (*COPIED_FIELDS, "status", "starts_on", "ends_on", "duplicated_from", "place"):
        assert getattr(from_list, name) == getattr(from_detail, name), name
    assert from_list.sessions.count() == from_detail.sessions.count()


def test_each_row_has_the_link_to_the_form_of_the_detail(login_as, manager):
    outing = an_open_outing(manager, title="Sortida inventada")
    client = login_as(manager, AREA_ADMIN)
    link = f'href="{detail(outing)}?duplica=1#duplica" data-dialeg>Duplica'
    listing = page(client)
    assert link in listing and "enllac-fila" in listing  # la fila continua portant a la fitxa (B14)
    # Sense JavaScript, l'enllaç porta a la fitxa amb el formulari obert; és el tros de la finestra.
    form = page(client, f"{detail(outing)}?duplica=1")
    assert '<details id="duplica" open>' in form and "data-dialeg-contingut" in form
    assert "Còpia de «Sortida inventada»" in form
    assert '<details id="duplica">' in page(client, detail(outing))  # la fitxa, plegat com sempre


def test_without_the_permission_there_is_no_button_and_the_route_is_not_found(
    login_as,
    make_admin,  # noqa: F811
    manager,
):
    outing = an_open_outing(manager)
    secretary = login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN)  # sense AC7
    assert secretary.get(LIST).status_code == 404
    assert secretary.post(detail(outing), DATA, **HTMX).status_code == 404
    assert Activity.objects.count() == 1
    # AC7 només té l'abast «Sí»; si un dia en té un de consulta, el llistat no ensenya el botó.
    real = admin_activities.has_perm

    def read_only(account, code, *args, write=False, **kwargs):
        return not write and real(account, code, *args, **kwargs)

    with mock.patch.object(admin_activities, "has_perm", read_only):
        listing = page(login_as(manager, AREA_ADMIN))
    assert "Duplica" not in listing


def test_a_date_error_is_said_in_the_form_itself(login_as, manager):
    outing = an_open_outing(manager)
    client = login_as(manager, AREA_ADMIN)
    response = client.post(detail(outing), {"duplica": "1", "nou_inici": ""}, **HTMX)
    assert response.status_code == 200 and "HX-Redirect" not in response
    body = html.unescape(response.content.decode())
    form = body[body.index("data-dialeg-contingut") :]
    form = form[: form.index("</form>")]  # el tros que HTMX torna a posar a la finestra
    assert 'role="alert">Escriu la data d\'inici de la còpia.' in form
    assert Activity.objects.count() == 1


def test_a_rule_of_the_service_is_said_in_the_form_too(login_as, manager):
    course = an_open_course(manager)
    TrainingCatalogueEntry.objects.filter(pk=course.catalogue_entry_id).update(active=False)
    response = login_as(manager, AREA_ADMIN).post(detail(course), DATA, **HTMX)
    body = html.unescape(response.content.decode())
    form = body[body.index("data-dialeg-contingut") :]
    assert response.status_code == 200 and "desactivada" in form[: form.index("</form>")]
    assert Activity.objects.count() == 1


def test_the_list_makes_no_query_per_row(login_as, manager):
    an_open_outing(manager)
    client = login_as(manager, AREA_ADMIN)

    def queries():
        with CaptureQueriesContext(connection) as captured:
            assert client.get(LIST).status_code == 200
        return len(captured)

    few = queries()
    for _n in range(4):
        an_open_outing(manager)
    assert queries() == few
