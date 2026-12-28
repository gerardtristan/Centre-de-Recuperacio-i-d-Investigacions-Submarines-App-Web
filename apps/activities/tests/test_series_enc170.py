"""ENC-170, part (b) (decisió 134): sessions que es repeteixen. El teclat i el funcionament sense
JavaScript són a la prova al navegador. Dates i noms d'exemple."""

import datetime
from urllib.parse import urlencode

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import series
from apps.activities.models import Activity, Session
from apps.core import club_calendar
from apps.core.models import AuditEntry, ClubDay, Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_place, an_open_course, an_open_outing, moment

pytestmark = pytest.mark.django_db
R, D = Role.Code, datetime.date
MONDAY, TUESDAY, SUNDAY = 0, 1, 6


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def client_of(login_as):
    return lambda account: login_as(account, AREA_ADMIN)


@pytest.fixture
def holidays(make_admin):  # noqa: F811
    by = make_admin(R.SECRETARY)
    club_calendar.add([(D(2027, 3, 29), "Dilluns de Pasqua")], kind="holiday", by=by)
    club_calendar.add([(D(2027, 4, 5), "Obres")], kind="closed", by=by)
    return by


def url(activity, weekday=MONDAY, first="2027-03-01", count=6, starts="19:00", ends="21:00"):
    query = {"weekday": weekday, "first": first, "count": count, "starts": starts, "ends": ends}
    path = reverse("administration:session_series", args=[activity.pk])
    return f"{path}?{urlencode(query)}"


def post_data(client, address, place, **fields):
    """El que envia el navegador: les dates proposades i la resta del formulari."""
    form = client.get(address).context["form"]
    data = {
        form.add_prefix(name): f"{form[name].value():%Y-%m-%d}"
        for name in form.fields
        if name.startswith("day_")
    }
    data |= {"sessio-kind": "pool", "sessio-place": place.pk}
    return data | {f"sessio-{name}": value for name, value in fields.items()}


def local(field="starts_at"):
    values = Session.objects.order_by("starts_at").values_list(field, flat=True)
    return [f"{timezone.localtime(value):%d/%m %H:%M}" for value in values]


def messages_of(response):
    return [str(message) for message in get_messages(response.wsgi_request)]


# --- La proposta --------------------------------------------------------------------------------


def test_six_mondays_skip_the_holiday_and_the_closed_day_and_say_why(client_of, manager, holidays):
    course = an_open_course(manager)
    response = client_of(manager).get(url(course))
    form, html = response.context["form"], response.content.decode()
    days = [form[f"day_{n}"].value() for n in range(1, 7)]
    assert days == [D(2027, 3, 1), D(2027, 3, 8), D(2027, 3, 15), D(2027, 3, 22),
                    D(2027, 4, 12), D(2027, 4, 19)]  # fmt: skip
    assert "Festiu: Dilluns de Pasqua" in html and "El club tanca: Obres" in html
    assert "Sessió 6, a les 19:00" in html and not Session.objects.exists()


def test_the_first_day_is_the_next_one_of_that_weekday():
    assert series.propose(TUESDAY, D(2027, 3, 3), 1) == ([D(2027, 3, 9)], [])
    assert series.propose(TUESDAY, D(2027, 3, 2), 1) == ([D(2027, 3, 2)], [])


@pytest.mark.parametrize(
    "wrong",
    [{"count": 0}, {"count": 53}, {"count": "x"}, {"weekday": 7}, {"first": "0207-03-01"},
     {"first": "9999-12-31"}, {"first": ""}, {"ends": "19:00"}, {"starts": "25:00"}],
)  # fmt: skip
def test_a_wrong_rule_proposes_and_saves_nothing(client_of, manager, wrong):
    address, client = url(an_open_course(manager), **wrong), client_of(manager)
    for response in (client.get(address), client.post(address, {})):
        assert response.status_code == 200 and 'id="proposta"' not in response.content.decode()
        assert response.context["rule"].errors
    assert not Session.objects.exists()


def test_the_dates_outside_the_activity_are_told(client_of, manager):
    outing = an_open_outing(manager)  # 14 i 15 de juny
    html = client_of(manager).get(url(outing, first="2027-06-14", count=3)).content.decode()
    assert "del 14/06/2027 al 15/06/2027: 2." in html


# --- Desar --------------------------------------------------------------------------------------


@pytest.mark.parametrize("make", [an_open_course, an_open_outing])
def test_the_series_is_saved_like_any_session(client_of, manager, make_admin, holidays, make):  # noqa: F811
    activity, place = make(manager), a_place(manager)
    teacher, client = make_admin(R.INSTRUCTOR).person, client_of(manager)
    data = post_data(client, url(activity), place, instructors=[teacher.pk], is_practice="on")
    response = client.post(url(activity), data)
    assert response.status_code == 303 and messages_of(response) == ["6 sessions afegides."]
    assert local()[4:] == ["12/04 19:00", "19/04 19:00"] and local("ends_at")[0] == "01/03 21:00"
    for session in activity.sessions.all():
        assert (session.kind, session.place, session.is_practice) == ("pool", place, True)
        assert list(session.instructors.all()) == [teacher]
    added = AuditEntry.objects.filter(action="activities.session.added", actor_account=manager)
    assert added.count() == 6


def test_a_date_can_be_changed_to_a_holiday_or_taken_out(client_of, manager, holidays):
    course, client = an_open_course(manager), client_of(manager)
    data = post_data(
        client, url(course), a_place(manager), day_5="2027-03-29", out_6="on", day_6=""
    )
    response = client.post(url(course), data)
    assert messages_of(response) == [
        "5 sessions afegides.",
        "El 29/03/2027 és al calendari del club (Festiu: Dilluns de Pasqua). S'ha desat igualment.",
    ]
    assert local()[-1] == "29/03 19:00" and len(local()) == 5


def test_criterion_2_removing_a_holiday_moves_no_saved_session(client_of, manager, holidays):
    course, client = an_open_course(manager), client_of(manager)
    client.post(url(course), post_data(client, url(course), a_place(manager)))
    before = local()
    for day in ClubDay.objects.all():
        club_calendar.remove(day.pk, by=holidays)
    assert local() == before and len(before) == 6


def test_all_or_none(client_of, manager):
    course, client, place = an_open_course(manager), client_of(manager), a_place(manager)
    data = post_data(client, url(course), place)
    for wrong, told in (
        ({"sessio-day_3": ""}, "Escriu la data, o treu la sessió."),
        ({"sessio-day_3": "2027-03-01"}, "Aquest dia ja el té una altra sessió."),
        ({"sessio-day_3": "0207-03-01"}, "L&#x27;any 207 no és correcte."),
        ({"sessio-place": ""}, "Aquest camp és obligatori."),
        ({f"sessio-out_{n}": "on" for n in range(1, 7)}, "Deixa-hi almenys una sessió."),
    ):
        response = client.post(url(course), data | wrong)
        assert response.status_code == 200 and told in response.content.decode(), wrong
    # Si el servei en refusa una a mig desar, no en queda cap.
    moments = [(moment(2027, 3, 1, 19), moment(2027, 3, 1, 21)),
               (moment(2027, 3, 8, 21), moment(2027, 3, 8, 19))]  # fmt: skip
    with pytest.raises(series.ValidationError):
        series.add(course, moments, by=manager, kind="pool", place=place)
    with pytest.raises(series.ValidationError, match="d'1 a 52"):
        series.add(course, moments[:1] * 53, by=manager, kind="pool", place=place)
    assert not Session.objects.exists()


def test_two_clicks_save_one_series(client_of, manager):
    course, client, place = an_open_course(manager), client_of(manager), a_place(manager)
    data = post_data(client, url(course), place)
    client.post(url(course), data)
    again = client.post(url(course), data)
    assert again.status_code == 303 and "ja hi són" in messages_of(again)[-1]
    assert Session.objects.count() == 6
    # Una part de la sèrie ja hi és: es diu quins dies i no se'n desa cap.
    longer = url(course, count=7)
    response = client.post(longer, post_data(client, longer, place))
    assert response.status_code == 200
    assert "Ja hi ha una sessió igual aquests dies: 01/03/2027" in response.content.decode()
    assert Session.objects.count() == 6


def test_the_enrolled_get_one_message_for_the_whole_series(client_of, manager, monkeypatch):
    told = []
    monkeypatch.setattr(series.notifications, "notify_activity_change", told.append)
    course, client = an_open_course(manager), client_of(manager)
    client.post(url(course), post_data(client, url(course), a_place(manager)))
    assert told == [course]


# --- Criteri 3: el canvi d'hora -----------------------------------------------------------------


@pytest.mark.parametrize("first", ["2027-03-14", "2027-10-17"])
def test_criterion_3_seven_pm_is_seven_pm_across_the_clock_change(client_of, manager, first):
    course, client = an_open_course(manager), client_of(manager)
    address = url(course, weekday=SUNDAY, first=first, count=4)
    client.post(address, post_data(client, address, a_place(manager)))
    assert [text[-5:] for text in local()] == ["19:00"] * 4
    assert [text[-5:] for text in local("ends_at")] == ["21:00"] * 4
    offsets = {timezone.localtime(s.starts_at).utcoffset() for s in Session.objects.all()}
    assert (
        len(offsets) == 2
    )  # la sèrie travessa el canvi: abans i després no és la mateixa hora UTC
    assert {"28/03 19:00", "31/10 19:00"} & set(local())


@pytest.mark.parametrize("day", ["2027-03-28", "2027-10-31"])
def test_criterion_3_an_hour_the_change_takes_or_repeats_is_told(client_of, manager, day):
    course, client = an_open_course(manager), client_of(manager)
    address = url(course, weekday=SUNDAY, first=day, count=2, starts="02:30", ends="04:00")
    data = post_data(client, address, a_place(manager))
    response = client.post(address, data)
    assert response.status_code == 200 and not Session.objects.exists()
    assert list(response.context["form"].errors) == ["day_1"]
    assert "hi ha el canvi d&#x27;hora, i les 02:30" in response.content.decode()
    client.post(address, data | {"sessio-out_1": "on"})
    assert Session.objects.count() == 1


# --- Permisos -----------------------------------------------------------------------------------


def test_only_who_manages_activities_gets_in(client_of, manager, make_admin):  # noqa: F811
    course, place = an_open_course(manager), a_place(manager)
    data = post_data(client_of(manager), url(course), place)
    allowed = {R.COURSES_MANAGER, R.TREASURER, R.PRESIDENT, R.ADMINISTRATOR}
    for role in R.values:
        if role in ("member", "visitor", "guest"):
            continue
        client, before = client_of(make_admin(role)), Session.objects.count()
        got, posted = client.get(url(course)), client.post(url(course), data)
        if role in allowed:
            assert (got.status_code, posted.status_code) == (200, 303), role
            course.sessions.all().delete()
        else:
            assert (got.status_code, posted.status_code) == (404, 404), role
            assert Session.objects.count() == before, role


def test_an_instructor_or_who_only_sees_activities_cannot(client_of, manager, make_admin):  # noqa: F811
    course, place = an_open_course(manager), a_place(manager)
    data = post_data(client_of(manager), url(course), place)
    teacher = make_admin(R.INSTRUCTOR)
    morning = {"starts_at": moment(2027, 6, 14, 9), "ends_at": moment(2027, 6, 14, 10)}
    mine = Session.objects.create(activity=course, kind="pool", place=place, **morning)
    mine.instructors.add(teacher.person)  # ni al curs on fa classe: no té AC7
    reader = make_admin(R.BOARD)
    RolePermission.objects.create(role=Role.objects.get(code=R.BOARD),
                                  permission_code="activities.manage", scope="read")  # fmt: skip
    for account in (teacher, reader):
        client = client_of(account)
        assert client.get(url(course)).status_code == 404
        assert client.post(url(course), data).status_code == 404
    link = reverse("administration:session_series", args=[course.pk])
    detail = reverse("administration:activity_detail", args=[course.pk])
    assert link not in client_of(reader).get(detail).content.decode()
    assert link in client_of(manager).get(detail).content.decode()
    with pytest.raises(series.permissions.Http404):
        series.add(course, [(mine.starts_at, mine.ends_at)], by=teacher, kind="sea", place=place)
    assert Session.objects.count() == 1


def test_a_done_activity_takes_no_series(client_of, manager):
    course, client = an_open_course(manager), client_of(manager)
    data = post_data(client, url(course), a_place(manager))
    Activity.objects.filter(pk=course.pk).update(status=Activity.Status.DONE)
    for response in (client.get(url(course)), client.post(url(course), data)):
        assert response.status_code == 303
        assert messages_of(response)[-1] == "Aquesta activitat ja no es pot editar."
    assert not Session.objects.exists()
