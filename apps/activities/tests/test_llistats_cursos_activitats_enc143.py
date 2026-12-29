# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-143: «Cursos», «Activitats» i «Reforços» són tres llistats. Cada classe surt només al seu,
les adreces d'abans hi porten amb els mateixos filtres, i cada pantalla d'una activitat torna al seu
i el marca al menú. Els permisos no canvien. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import reinforcement
from apps.activities.models import OutingType, TrainingCatalogueEntry
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import a_course, an_entry, an_outing
from .test_attendance import a_session, manager, opened  # noqa: F401 (fixture)
from .test_comptadors_enc029 import propose

pytestmark = pytest.mark.django_db
R = Role.Code
COURSES = reverse("administration:courses")
ACTIVITIES = reverse("administration:activities")
REINFORCEMENTS = reverse("administration:reinforcements")


@pytest.fixture
def desk(login_as, manager):
    return login_as(manager, AREA_ADMIN)


def titles(client, url, data=None):
    response = client.get(url, data)
    assert response.status_code == 200, url
    return [row.title for row in response.context["listing"].page]


def page_of(client, url):
    return main_of(client.get(url).content.decode())


# --- Els dos llistats -----------------------------------------------------------------------------


def test_each_kind_is_only_in_its_own_list(desk, manager):
    a_course(manager, title="Curs inventat d'estiu")
    an_outing(manager, title="Sortida inventada d'estiu")
    assert titles(desk, COURSES) == ["Curs inventat d'estiu"]
    assert titles(desk, ACTIVITIES) == ["Sortida inventada d'estiu"]
    courses, activities = page_of(desk, COURSES), page_of(desk, ACTIVITIES)
    assert "<h1>Cursos</h1>" in courses and "1 curs</p>" in courses
    assert "Curs nou" in courses and "Sortida nova" not in courses
    assert "<h1>Activitats</h1>" in activities and "1 activitat</p>" in activities
    assert "Sortida nova" in activities and "Curs nou" not in activities


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.SECRETARY, R.EQUIPMENT_MANAGER, R.BOARD])
def test_the_new_list_asks_for_the_same_permission(login_as, make_admin, role):
    assert login_as(make_admin(role), AREA_ADMIN).get(COURSES).status_code == 404


def test_activities_have_the_type_as_a_column_a_filter_and_an_order(desk, manager):
    dive = an_outing(manager, title="Immersió inventada")
    other = OutingType.objects.exclude(pk=dive.outing_type_id).order_by("-name").first()
    an_outing(manager, title="Una altra d'inventada", outing_type=other)
    OutingType.objects.filter(pk=other.pk).update(active=False)  # el filtre el conserva
    assert titles(desk, ACTIVITIES, {"tipus": other.pk}) == ["Una altra d'inventada"]
    html = page_of(desk, ACTIVITIES)
    assert f'<td data-etiqueta="Tipus"><span class="xip">{dive.outing_type.name}</span>' in html
    names = sorted((dive.outing_type.name, other.name))
    rows = desk.get(ACTIVITIES, {"ordre": "tipus"}).context["listing"].page
    assert [row.outing_type.name for row in rows] == names


def test_courses_have_the_catalogue_entry_as_their_type(desk, manager):
    first, second = an_entry(manager, name="Àrea A"), an_entry(manager, name="Zona Z")
    a_course(manager, first, title="El primer")
    a_course(manager, second, title="El segon")
    TrainingCatalogueEntry.objects.filter(pk=second.pk).update(active=False)
    assert titles(desk, COURSES, {"tipus": second.pk}) == ["El segon"]
    assert titles(desk, COURSES, {"ordre": "-tipus"}) == ["El segon", "El primer"]
    assert '<td data-etiqueta="Tipus"><span class="xip">Àrea A</span>' in page_of(desk, COURSES)


# --- Les adreces d'abans --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (f"{ACTIVITIES}?classe=course&estat=open&des_de=2027-06-01",
         f"{COURSES}?estat=open&des_de=2027-06-01"),
        (f"{ACTIVITIES}?classe=course", COURSES),
        (f"{COURSES}?classe=outing&estat=totes", f"{ACTIVITIES}?estat=totes"),
        (f"{ACTIVITIES}?estat=reforc&classe=course", REINFORCEMENTS),
    ],
)  # fmt: skip
def test_an_old_address_leads_to_the_right_list_with_its_filters(desk, old, new):
    response = desk.get(old)
    assert (response.status_code, response["Location"]) == (302, new)


@pytest.mark.parametrize(
    "query", ["classe=outing", "classe=activity", "classe=", "classe=inventada"]
)
def test_an_old_address_of_this_same_list_stays(desk, manager, query):
    an_outing(manager, title="La sortida")
    assert titles(desk, f"{ACTIVITIES}?{query}&estat=totes") == ["La sortida"]


# --- Reforços -------------------------------------------------------------------------------------


@pytest.fixture
def proposed(manager, make_admin):
    """Dos cursos amb una proposta oberta: `own` el fa `teacher`; `other`, no."""
    teacher = make_admin(R.INSTRUCTOR)
    own = opened(a_course(manager, title="El meu curs"))
    other = opened(a_course(manager, title="El curs d'un altre"))
    a_session(manager, own, datetime.date(2027, 6, 14), teacher.person)
    propose(own, teacher, "Ada")
    propose(own, teacher, "Bru")
    propose(other, teacher, "Cir")
    propose(opened(a_course(manager, title="Ja resolt")), teacher, "Dol", status="rejected")
    return type("Proposed", (), locals())


def test_who_decides_sees_every_course_with_an_open_proposal(desk, proposed):
    assert set(titles(desk, REINFORCEMENTS)) == {"El meu curs", "El curs d'un altre"}
    assert titles(desk, REINFORCEMENTS, {"ordre": "-propostes"})[0] == "El meu curs"
    html = page_of(desk, REINFORCEMENTS)
    assert '<td data-etiqueta="Propostes per resoldre">2</td>' in html
    assert "Ada" not in html and "flotabilitat" not in html  # ni alumnes ni motius
    detail = reverse("administration:reinforcement_list", args=[proposed.own.pk])
    assert detail in html and f'href="{REINFORCEMENTS}"' in page_of(desk, detail)
    search = desk.post(REINFORCEMENTS, {"q": "d'un altre"}).context["listing"].page
    assert [row.title for row in search] == ["El curs d'un altre"]


def test_the_instructor_sees_only_the_courses_they_can_open(login_as, proposed):
    client = login_as(proposed.teacher, AREA_ADMIN)
    assert titles(client, REINFORCEMENTS) == ["El meu curs"]
    for course, status in ((proposed.own, 200), (proposed.other, 404)):
        url = reverse("administration:reinforcement_list", args=[course.pk])
        assert client.get(url).status_code == status
    assert reinforcement.to_decide_count(proposed.teacher) == 0  # proposa, però no resol
    proposed.own.sessions.update(cancelled=True, cancellation_reason="Vent inventat")
    assert titles(client, REINFORCEMENTS) == []


def test_without_either_permission_the_list_is_not_found(login_as, make_admin, proposed):
    assert (
        login_as(make_admin(R.EQUIPMENT_MANAGER), AREA_ADMIN).get(REINFORCEMENTS).status_code == 404
    )


# --- Cada pantalla, al seu llistat ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("make", "back", "label"),
    [(a_course, COURSES, "Tornar als cursos"),
     (an_outing, ACTIVITIES, "Tornar a les activitats")],
)  # fmt: skip
def test_the_detail_and_the_form_go_back_to_their_list(desk, manager, make, back, label):
    activity = make(manager)
    for name in ("activity_detail", "activity_edit"):
        html = page_of(desk, reverse(f"administration:{name}", args=[activity.pk]))
        assert f'<a href="{back}">{label}</a>' in html, name
    add = "activity_course_add" if make is a_course else "activity_outing_add"
    assert f'href="{back}">Cancel·la</a>' in page_of(desk, reverse(f"administration:{add}"))


@pytest.mark.parametrize(("make", "kind"), [(a_course, "course"), (an_outing, "activity")])
def test_every_screen_of_an_activity_says_its_kind(login_as, make_admin, manager, make, kind):
    """Un sol lloc ho diu, també a les pantalles d'altres mòduls (material i marge)."""
    client, pk = login_as(make_admin("administrator"), AREA_ADMIN), make(manager).pk
    for name in (
        "activity_detail", "activity_edit", "activity_participants", "activity_schedule",
        "activity_message", "activity_margin", "equipment_activity_typical",
    ):  # fmt: skip
        response = client.get(reverse(f"administration:{name}", args=[pk]))
        assert response.status_code == 200, name
        assert response.wsgi_request.nav_kind == kind, name


def test_a_number_that_is_not_an_activity_says_no_kind(desk, manager):
    place = an_outing(manager).place
    response = desk.get(reverse("administration:place_detail", args=[place.pk]))
    assert not hasattr(response.wsgi_request, "nav_kind")
    missing = desk.get(reverse("administration:activity_detail", args=[999999]))
    assert missing.status_code == 404
