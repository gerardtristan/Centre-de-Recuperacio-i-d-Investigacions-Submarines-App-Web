"""T-M02-56: l'hora d'una sessió es mostra en hora local del club (Europa/Madrid), no en UTC, a
l'hivern i a l'estiu, i el dia d'una sessió poc després de mitjanit és el local. Sense base de
dades: objectes sense desar. Només dades inventades."""

import datetime
from zoneinfo import ZoneInfo

from apps.activities.models import Activity, Session
from apps.equipment.assignments import days_of

MADRID = ZoneInfo("Europe/Madrid")


def a_session(*args):
    starts = datetime.datetime(*args, tzinfo=MADRID).astimezone(datetime.UTC)  # com de la BD
    return Session(activity=Activity(title="Curs inventat"), starts_at=starts)


def test_summer_time():
    assert str(a_session(2027, 6, 14, 9)) == "Curs inventat (14/06/2027 09:00)"


def test_winter_time():
    assert str(a_session(2027, 1, 14, 9)) == "Curs inventat (14/01/2027 09:00)"


def test_just_after_midnight_keeps_the_local_day():
    session = a_session(2027, 6, 15, 0, 30)
    assert str(session) == "Curs inventat (15/06/2027 00:30)"
    day = datetime.date(2027, 6, 15)
    assert days_of(session.activity, session) == (day, day)  # material d'una classe de reforç
