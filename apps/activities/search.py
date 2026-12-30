"""Les activitats i els participants de la cerca global (ENC-153, b; RN-M01-110).

- **Activitats:** amb AC7, totes, com als llistats, i la fitxa. Sense AC7 i amb AC8, com al
  calendari: ni esborranys ni cancel·lades i, amb «les seves sessions», només on fa classe; porten a
  la llista de participants, que és el que el compte pot obrir.
- **Participants:** amb AC8, les mateixes persones i el mateix abast que aquella llista. És com
  l'instructor troba els seus alumnes, i ningú més. Qui té els llistats de socis i de no socis ja hi
  troba tothom: no se li repeteixen.
- **Llocs de sortida (part c):** pel nom, amb AC21, com a la seva pantalla."""

import datetime

from django.db.models import Q
from django.urls import reverse
from django.utils.translation import gettext as _now
from django.utils.translation import gettext_lazy as _

from apps.core import page_titles, search
from apps.core.listing import matches
from apps.core.models import Person
from apps.core.permission_catalog import SCOPE_OWN_SESSIONS
from apps.core.permissions import has_perm
from apps.members.permissions import P4, P24, READ

from . import reports
from .models import Activity, Enrolment, Place
from .permissions import MANAGE, PARTICIPANTS, PLACES_VIEW, taught_by

SEARCHED = ("title", "place__name", "place_text")
DETAIL, LIST = "administration:activity_detail", "administration:activity_participants"
PLACE, PLACES = "administration:place_detail", "administration:places"
HIDDEN = (Activity.Status.DRAFT, Activity.Status.CANCELLED)


def _a_date(word) -> datetime.date | None:
    """«12/05/2026», «12-5-26» o «2026-05-12»."""
    word = word.replace("-", "/")
    for form in ("%d/%m/%Y", "%d/%m/%y", "%Y/%m/%d"):
        try:
            return datetime.datetime.strptime(word, form).date()
        except ValueError:
            continue
    return None


def visible_activities(account, permissions):
    activities = Activity.objects.all()
    if MANAGE in permissions:
        return activities
    if permissions.get(PARTICIPANTS) == SCOPE_OWN_SESSIONS:
        activities = activities.filter(pk__in=taught_by(account))
    return activities.exclude(status__in=HIDDEN)


def _day(activity) -> str:
    return f"{activity.starts_on:%d/%m/%Y}"


def find_activities(account, permissions, words, limit):
    found, rest = Q(), []
    for word in words:
        if day := _a_date(word):
            found &= Q(starts_on__lte=day, ends_on__gte=day)
        else:
            rest.append(word)
    if rest:
        found &= matches(" ".join(rest), *SEARCHED)
    rows = visible_activities(account, permissions).filter(found).select_related("place")
    page = DETAIL if MANAGE in permissions else LIST
    return [
        search.Result(
            activity.title,
            reverse(page, args=[activity.pk]),
            " · ".join(filter(None, [_day(activity), activity.place_name])),
        )
        for activity in rows.order_by("-starts_on", "-pk")[:limit]
    ]


def find_participants(account, permissions, words, limit):
    if P4 in permissions and P24 in permissions:
        return []
    rows = Enrolment.objects.filter(person__status=Person.Status.ACTIVE)
    if permissions[PARTICIPANTS] == SCOPE_OWN_SESSIONS:
        rows = reports.confirmed_with(account, rows)
    else:
        rows = rows.exclude(status__in=Enrolment.ENDED)
    rows = rows.select_related("person", "activity").alias(full_name=search.full_name("person__"))
    exact = rows.filter(matches(words.text, "full_name")).order_by("-activity__starts_on", "-pk")
    return [
        search.Result(
            str(row.person),
            reverse(LIST, args=[row.activity_id]),
            f"{row.activity.title} · {_day(row.activity)}",
        )
        for row in search.with_similar(exact, rows, "person__", words, limit)
    ]


def find_places(account, permissions, words, limit):
    rows = Place.objects.filter(matches(words.text, "name")).order_by("-active", "name")
    return [
        search.Result(
            place.name,
            reverse(PLACE, args=[place.pk]),
            "" if place.active else _now("Desactivat"),
        )
        for place in rows[:limit]
    ]


def _place_title(account, permissions, pk):
    return Place.objects.filter(pk=pk).values_list("name", flat=True).first()


def _title(account, permissions, pk):
    return Activity.objects.filter(pk=pk).values_list("title", flat=True).first()


def _list_title(account, permissions, pk):
    activity = Activity.objects.filter(pk=pk).first()
    if activity and has_perm(account, PARTICIPANTS, activity, permissions=permissions):
        return _("Participants · %(title)s") % {"title": activity.title}
    return None


def register() -> None:
    manage, participants = ((MANAGE, READ),), ((PARTICIPANTS, READ),)
    search.register(
        search.Source(
            key="activities",
            label=_("Activitats i cursos"),
            icon="calendar-days",
            order=20,
            needs=(manage, participants),
            find=find_activities,
        )
    )
    search.register(
        search.Source(
            key="participants",
            label=_("Participants"),
            icon="user",
            order=21,
            needs=(participants,),
            find=find_participants,
        )
    )
    places = (((PLACES_VIEW, READ),),)
    search.register(
        search.Source(
            key="places",
            label=_("Llocs de sortida"),
            icon="map-pin",
            order=43,
            needs=places,
            find=find_places,
            more=PLACES,
        )
    )
    page_titles.register(PLACE, places, _place_title, "map-pin")
    page_titles.register(DETAIL, (manage,), _title, "calendar-days")
    page_titles.register(LIST, (participants,), _list_title, "calendar-days")
