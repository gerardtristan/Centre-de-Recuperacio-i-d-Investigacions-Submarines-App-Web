"""ENC-170, part (a2) i (a3) (decisió 134): el camp de data amb el calendari del club als formularis
d'activitats i sessions. El teclat i el funcionament sense JavaScript són a la prova al navegador.
Dates i noms d'exemple."""

import datetime
import re
from types import SimpleNamespace

import pytest
from django.contrib.messages import get_messages
from django.contrib.messages.storage.fallback import FallbackStorage
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity, Session
from apps.activities.views.admin_activities import _warn_days
from apps.core import club_calendar, dates
from apps.core.models import ClubDay, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import a_course, a_place, an_open_course, an_open_outing, an_outing, moment
from .test_admin_activity_form import ADD_OUTING, outing_post
from .test_admin_activity_form import a_place as a_place_today
from .test_admin_schedule import detail, session_post

pytestmark = pytest.mark.django_db
R, D = Role.Code, datetime.date
MONTH, DAY = reverse("administration:calendar_month"), reverse("administration:calendar_day")


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def client_of(login_as):
    return lambda account: login_as(account, AREA_ADMIN)


@pytest.fixture
def holiday(make_admin):  # noqa: F811
    club_calendar.add([(D(2027, 6, 14), "Festa inventada")], kind=ClubDay.Kind.HOLIDAY,
                      by=make_admin(R.SECRETARY))  # fmt: skip


def month(client, **query):
    return main_of(client.get(MONTH, {"data": "2027-06-14", **query}).content.decode())


def warnings_of(response):
    return [str(m) for m in get_messages(response.wsgi_request) if "calendari del club" in str(m)]


# --- Criteri 1: un festiu avisa, però no prohibeix ----------------------------------------------


def test_criterion_1_a_holiday_warns_when_saving_and_does_not_forbid(client_of, manager, holiday):
    client = client_of(manager)
    trip = outing_post(
        manager, a_place_today(manager), starts_on="2027-06-13", ends_on="2027-06-15"
    )
    response = client.post(ADD_OUTING, trip)  # el festiu és el dia del mig
    assert response.status_code == 303 and Activity.objects.count() == 1
    assert warnings_of(response) == [
        "El 14/06/2027 és al calendari del club (Festiu: Festa inventada). S'ha desat igualment."
    ]


def test_criterion_1_a_session_warns_only_when_its_date_changes(client_of, manager, holiday):
    course, place = an_open_course(manager), a_place(manager)
    client = client_of(manager)
    response = client.post(detail(course), session_post(place))
    session = Session.objects.get()
    assert response.status_code == 303 and len(warnings_of(response)) == 1
    client.get(detail(course))  # els missatges ja s'han ensenyat
    same = {key.replace("sessio-", f"sessio-{session.pk}-"): value
            for key, value in session_post(place).items() if key != "sessio_nova"}  # fmt: skip
    same |= {"edita_sessio": session.pk, f"sessio-{session.pk}-kind": "sea"}
    response = client.post(detail(course), same)
    session.refresh_from_db()
    assert response.status_code == 303 and session.kind == "sea" and not warnings_of(response)


def test_criterion_1_an_activity_warns_only_when_its_dates_change(client_of, manager, holiday):
    outing = an_outing(manager)  # els dies 14, el festiu, i 15
    url = reverse("administration:activity_edit", args=[outing.pk])
    client = client_of(manager)
    form = client.get(url).context["form"]
    same = {name: form[name].value() for name in form.fields if form[name].value() is not None}
    response = client.post(url, same | {"title": "Un altre títol"})
    outing.refresh_from_db()
    assert response.status_code == 303 and outing.title == "Un altre títol"
    assert not warnings_of(response)


def test_criterion_1_a_course_warns_of_its_first_and_last_day(rf, manager, make_admin):  # noqa: F811
    days = [(D(2027, 6, day), f"Festa {day}") for day in (14, 15, 16)]
    club_calendar.add(days, kind=ClubDay.Kind.HOLIDAY, by=make_admin(R.SECRETARY))
    form = SimpleNamespace(
        fields={"registration_closes_at": SimpleNamespace(widget=dates.DateTimeInput())},
        kind="course", changed_data=["starts_on"],
        cleaned_data={"starts_on": D(2027, 6, 14), "ends_on": D(2027, 6, 16)},
    )  # fmt: skip
    request = rf.get("/")
    request.session = {}
    request._messages = FallbackStorage(request)
    _warn_days(request, form)
    assert [str(m)[3:5] for m in get_messages(request)] == ["14", "16"]


def test_a_very_long_outing_does_not_fill_the_screen_with_warnings(client_of, manager, make_admin):  # noqa: F811
    club_calendar.add([(D(2027, 6, 14), "Festa inventada")], kind=ClubDay.Kind.HOLIDAY,
                      yearly=True, by=make_admin(R.SECRETARY))  # fmt: skip
    trip = outing_post(manager, a_place_today(manager), ends_on="2072-06-14")
    response = client_of(manager).post(ADD_OUTING, trip)
    told = warnings_of(response)
    assert response.status_code == 303 and len(told) == 6
    assert told[-1] == "I 41 dies més que són al calendari del club."


# --- L'hora que ningú no ha triat ---------------------------------------------------------------


def test_midnight_is_told_on_the_form_and_when_saving(client_of, manager):
    client = client_of(manager)
    unset = {"registration_closes_at_sense_hora": "1"}  # hi ha triat el dia el calendari
    midnight = outing_post(
        manager, a_place_today(manager), registration_closes_at="2027-06-10T00:00", title=""
    )
    wrong = client.post(
        ADD_OUTING, midnight | unset | {"max_places": ""}
    )  # torna pintat pel servidor
    assert "Comprova l&#x27;hora: ara són les 00:00." in wrong.content.decode()

    def hours_of(response):
        return [str(m) for m in get_messages(response.wsgi_request) if "00:00" in str(m)]

    response = client.post(ADD_OUTING, midnight | unset)
    assert response.status_code == 303 and hours_of(response) == [
        "«Data límit d'inscripció» queda a les 00:00. Si no és l'hora que volies, canvia-la."
    ]
    course = an_open_course(manager)
    client.get(detail(course))  # els missatges ja s'han ensenyat
    ends = {"sessio-starts_at": "2027-06-14T00:00", "sessio-ends_at": "2027-06-14T01:00",
            "sessio-starts_at_sense_hora": "1"}  # fmt: skip
    response = client.post(detail(course), session_post(a_place(manager), **ends))
    assert response.status_code == 303 and len(hours_of(response)) == 1
    assert "«Comença»" in hours_of(response)[0]


def test_a_midnight_somebody_wrote_is_not_told(client_of, manager):
    outing = an_outing(manager, registration_closes_at=moment(2027, 6, 10))
    client = client_of(manager)
    edit = client.get(reverse("administration:activity_edit", args=[outing.pk])).content.decode()
    assert "10 de juny de 2027" in edit and "Comprova l&#x27;hora" not in edit
    course = an_open_course(manager)
    night = {"sessio-starts_at": "2027-06-14T22:00", "sessio-ends_at": "2027-06-15T00:00"}
    response = client.post(detail(course), session_post(a_place(manager), **night))
    assert response.status_code == 303
    assert not [m for m in get_messages(response.wsgi_request) if "00:00" in str(m)]


# --- Criteri 2: treure un festiu no mou cap sessió ----------------------------------------------


def test_criterion_2_removing_a_holiday_moves_no_session(client_of, manager, make_admin, holiday):  # noqa: F811
    course = an_open_course(manager)
    client_of(manager).post(detail(course), session_post(a_place(manager)))
    before = Session.objects.values().get()
    club_calendar.remove(ClubDay.objects.get().pk, by=make_admin(R.ADMINISTRATOR))
    assert Session.objects.values().get() == before


# --- Criteri 5: només el que el compte pot veure ------------------------------------------------


def test_criterion_5_only_what_the_account_can_see(client_of, make_admin, manager):  # noqa: F811
    place, instructor = a_place(manager), make_admin(R.INSTRUCTOR)
    mine, other = an_open_course(manager, title="Curs meu"), an_open_course(manager, title="Aliè")
    for course, hour in ((mine, 0), (other, 9)):
        session = Session.objects.create(
            activity=course, kind="pool", place=place,
            starts_at=moment(2027, 6, 16, hour, 30), ends_at=moment(2027, 6, 16, hour + 1),
        )  # fmt: skip
        if course == mine:
            session.instructors.add(instructor.person)
    an_open_outing(manager, title="Sortida publicada")  # 14 i 15 de juny
    an_outing(manager, title="Sortida en esborrany")
    Activity.objects.filter(pk=an_outing(manager, title="Desfeta").pk).update(
        status="cancelled", cancellation_reason="Motiu inventat."
    )

    html = month(client_of(manager))
    for title in ("Curs meu", "Aliè", "Sortida publicada", "Sortida en esborrany"):
        assert title in html, title
    assert "Desfeta" not in html
    # A les 00.30, hora del club, ja és dia 16 (en UTC encara és 15).
    assert re.search(r"<strong>dc\.? 16/06</strong>\s*Aliè · Curs meu", html)

    html = month(client_of(instructor), tria="1")
    assert "Curs meu" in html
    for hidden in ("Aliè", "Sortida", "Desfeta"):
        assert hidden not in html
    # Ni pel nombre: el dia 16 en diu una i el 14, cap.
    assert re.findall(r'class="calendari-quants"[^>]*>(\d+)<', html) == ["1"]

    html = month(client_of(make_admin(R.SECRETARY)), tria="1")  # ni AC7 ni AC8
    assert "Curs" not in html and "Sortida" not in html
    assert not re.findall(r'class="calendari-quants"[^>]*>(\d+)<', html)


def test_criterion_5_no_drafts_without_ac7_and_no_cancelled_sessions(
    client_of,
    make_admin,  # noqa: F811
    manager,
):
    course, place = an_open_course(manager, title="Curs publicat"), a_place(manager)
    draft = a_course(manager, title="Curs en esborrany")
    for day, activity in ((16, course), (17, course), (18, draft)):
        Session.objects.create(
            activity=activity, kind="pool", place=place,
            starts_at=moment(2027, 6, day, 9), ends_at=moment(2027, 6, day, 10),
        )  # fmt: skip
    Session.objects.filter(starts_at__day=17).update(cancelled=True, cancellation_reason="Motiu")
    an_open_outing(manager, title="Sortida publicada")
    an_outing(manager, title="Sortida en esborrany")

    html = month(client_of(make_admin(R.EQUIPMENT_MANAGER)))  # AC8, sense AC7
    assert "Curs publicat" in html and "Sortida publicada" in html
    assert "esborrany" not in html
    for account in (manager, make_admin(R.EQUIPMENT_MANAGER)):
        assert "17/06" not in month(client_of(account))  # la sessió cancel·lada


def test_the_calendar_is_only_for_the_administration(client, personal_account, login_as):
    for url in (MONTH, DAY):
        assert client.get(url).status_code in (302, 404)
    from apps.accounts.security import AREA_PERSONAL

    own = login_as(personal_account, AREA_PERSONAL)
    for url in (MONTH, DAY):
        assert own.get(url).status_code in (302, 404)


# --- El mes, el camp i els terminis -------------------------------------------------------------


def test_the_month_marks_days_and_goes_to_the_next_one(client_of, manager, holiday):
    client = client_of(manager)
    html = month(client, tria="1")
    assert 'aria-label="dilluns 14 de juny de 2027. Festiu: Festa inventada"' in html
    assert html.count("data-dia=") == 30 and html.count('tabindex="0"') == 1
    assert "data=2027-05-14" in html and "data=2027-07-14" in html
    assert "data-dia=" not in month(client)  # sense JavaScript, només per consultar
    assert "data=2027-02-28" in month(client, data="2027-03-31")
    for odd in ("", "res", "0001-01-01", "9999-12-31"):
        assert client.get(MONTH, {"data": odd}).status_code == 200


def test_the_month_costs_the_same_with_more_activities(
    client_of, manager, django_assert_max_num_queries
):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    client = client_of(manager)
    an_open_outing(manager)
    with CaptureQueriesContext(connection) as few:
        month(client)
    for _n in range(4):
        an_open_outing(manager)
    with django_assert_max_num_queries(len(few)):
        month(client)


def test_the_deadline_says_the_exact_date_and_the_days_before(client_of, manager, holiday):
    outing = an_outing(manager)  # comença el 14/06 i tanca el 10/06
    url = reverse("administration:activity_edit", args=[outing.pk])
    html = client_of(manager).get(url).content.decode()
    assert "dijous 10 de juny de 2027, 4 dies abans de l&#x27;inici." in html
    assert 'data-inici="id_starts_on"' in html
    outing.refresh_from_db()
    assert outing.registration_closes_at == moment(2027, 6, 10, 20)  # només s'ensenya


@pytest.mark.parametrize(
    ("query", "text"),
    [
        ({"data": "2027-03-09"}, "dimarts 9 de març de 2027."),
        ({"data": "2027-06-13T20:00", "inici": "2027-06-14"},
         "diumenge 13 de juny de 2027, 1 dia abans de l&#x27;inici."),
        ({"data": "2027-06-14T09:00", "inici": "2027-06-14"},
         "dilluns 14 de juny de 2027, el mateix dia que comença. Festiu: Festa inventada."),
        ({"data": "2027-06-15", "inici": "2027-06-14"}, "dimarts 15 de juny de 2027."),
        ({"data": "2027-06-16T00:00"}, "dimecres 16 de juny de 2027."),
        ({"data": "2027-06-16T00:00", "sense_hora": "1"},
         "dimecres 16 de juny de 2027. Comprova l&#x27;hora: ara són les 00:00."),
        ({"data": "<b>"}, ""),
        ({}, ""),
    ],
)  # fmt: skip
def test_the_text_under_the_field(client_of, manager, holiday, query, text):
    assert client_of(manager).get(DAY, query).content.decode() == text


def test_the_date_can_still_be_written_by_hand(client_of, manager):
    data = outing_post(manager, a_place_today(manager), starts_on="15/11/2027",
                       ends_on="15/11/2027", registration_closes_at="10/11/2027 20:00")  # fmt: skip
    assert client_of(manager).post(ADD_OUTING, data).status_code == 303
    activity = Activity.objects.get()
    assert activity.starts_on == D(2027, 11, 15)
    assert activity.registration_closes_at == moment(2027, 11, 10, 20)


def test_in_words_and_parse():
    assert dates.in_words(D(2027, 4, 5)) == "dilluns 5 d'abril de 2027"
    assert dates.parse("2027-04-05T10:00") == D(2027, 4, 5)
    assert dates.parse(None) is None and dates.parse("05/04/2027") is None


# --- Els altres llocs on es programa un dia -----------------------------------------------------


def test_copying_an_activity_shows_the_calendar_and_warns(client_of, manager, holiday):
    outing = an_outing(manager)
    client, url = client_of(manager), detail(outing)
    page = main_of(client.get(url).content.decode())
    assert 'id="nou-inici"' in page and 'data-calendari="nou-inici"' in page
    warned = client.post(url, {"duplica": "1", "nou_inici": "2027-06-13"})  # dura dos dies
    assert Activity.objects.count() == 2 and len(warnings_of(warned)) == 1
    wrong = client.post(url, {"duplica": "1", "nou_inici": '"><b>'}, headers={"HX-Request": "true"})
    again = main_of(wrong.content.decode())
    assert '"><b>' not in again and 'aria-invalid="true"' in again


def test_copying_a_course_warns_of_its_sessions_too(client_of, manager, holiday):
    course = an_open_course(manager)
    Activity.objects.filter(pk=course.pk).update(starts_on=D(2027, 6, 7), ends_on=D(2027, 6, 28))
    Session.objects.create(
        activity=course, kind="pool", place=a_place(manager),
        starts_at=moment(2027, 6, 13, 10), ends_at=moment(2027, 6, 13, 11),
    )  # fmt: skip
    told = client_of(manager).post(detail(course), {"duplica": "1", "nou_inici": "2027-06-08"})
    assert Activity.objects.count() == 2 and len(warnings_of(told)) == 1


def test_reopening_has_the_common_field(client_of, manager):
    outing = an_open_outing(manager)
    client, url = client_of(manager), detail(outing)
    client.post(url, {"accio": "tanca"})
    assert 'data-calendari="id_closes_at"' in main_of(client.get(url).content.decode())
    told = client.post(
        url, {"accio": "reobre", "closes_at": "2027-06-13T00:00", "closes_at_sense_hora": "1"}
    )
    assert any("queda a les 00:00" in str(m) for m in get_messages(told.wsgi_request))
    outing.refresh_from_db()
    assert outing.status == Activity.Status.OPEN
    assert outing.registration_closes_at == moment(2027, 6, 13, 0)
