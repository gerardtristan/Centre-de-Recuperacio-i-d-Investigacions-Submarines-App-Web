"""Comprovacions de tancament, avisos de canvi, recordatoris, missatge i informes (T-M02-21,
T-M02-22 i T-M02-24; RN-M02-18, RN-M02-19 i RN-M02-22; CA-M02-20 i CA-M02-23; AC15 i AC20).
Només dades inventades.
"""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.activities import (
    cancellation,
    closing,
    enrolment,
    extensions,
    messaging,
    notifications,
    permissions,
    reinforcement,
    reports,
    services,
    sessions,
    states,
    tasks,
    waitlist,
)
from apps.activities.models import Activity, Enrolment, Session
from apps.core.models import AuditEntry, OutgoingEmail, Setting
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import (
    BEFORE_DEADLINE,
    REASON,
    a_member,
    an_entry,
    an_open_course,
    an_open_outing,
    an_outing,
    at,
    client_for,
    pay,
)

pytestmark = pytest.mark.django_db

S = Enrolment.Status
NOW = BEFORE_DEADLINE


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin("courses_manager")


def enrol(activity, first="Inscrita"):
    account = a_member(first)
    return enrolment.enrol(activity, account.person, channel="account", actor=account, now=NOW)


def confirmed(activity, first="Confirmada"):
    row = enrol(activity, first)
    pay(row.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": row.charge_id})
    row.refresh_from_db()
    return row


def mails(template):
    return OutgoingEmail.objects.filter(template=template).order_by("pk")


def done(activity):
    Activity.objects.filter(pk=activity.pk).update(status=Activity.Status.DONE)
    activity.refresh_from_db()
    return activity


# --- CA-M02-23: comprovacions de tancament -------------------------------------------------------


def test_ca_m02_23_a_pending_enrolment_blocks_the_closing(manager):
    outing = an_open_outing(manager)
    row = enrol(outing)
    done(outing)

    reasons = closing.closing_blockers(outing)
    assert reasons == ["Hi ha 1 inscripció pendent de pagament."]
    with pytest.raises(closing.ClosingBlocked) as error:
        closing.mark_closed(outing, actor=manager)
    assert error.value.reasons == reasons
    outing.refresh_from_db()
    assert outing.status == Activity.Status.DONE

    pay(row.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": row.charge_id})
    assert closing.closing_blockers(outing) == []
    closed = closing.mark_closed(outing, actor=manager)
    assert closed.status == Activity.Status.CLOSED
    change = AuditEntry.objects.filter(action=states.STATUS_CHANGED, target_id=str(outing.pk))
    assert change.latest("id").actor_account == manager


def test_every_kind_of_pending_thing_is_a_reason_without_any_name(manager, make_admin):  # noqa: F811
    teacher = make_admin("instructor")
    entry = an_entry(manager, reinforcement_price_cents=3000)
    course = an_open_course(manager, entry)
    sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=at(2027, 6, 14, 9),
        ends_at=at(2027, 6, 14, 11),
        is_practice=True,
        instructors=[teacher.person],
    )
    student, leaver = confirmed(course, "Alumna"), confirmed(course, "Marxa")
    proposal = reinforcement.propose(student, by=teacher, classes=1, reason=REASON)
    reinforcement.confirm(
        proposal,
        by=manager,
        sessions_data=[
            {
                "kind": "pool",
                "starts_at": at(2027, 6, 21, 18),
                "ends_at": at(2027, 6, 21, 20),
                "instructors": [teacher.person],
            }
        ],
    )
    cancellation.cancel_enrolment(leaver, actor=manager, reason=REASON, now=NOW)
    check = lambda activity: ["Material pendent de tornar (inventat)."]  # noqa: E731
    extensions.register_closing_check(check)
    try:
        reasons = closing.closing_blockers(done(course))
    finally:
        extensions._closing_checks.remove(check)

    assert reasons == [
        "Hi ha 1 càrrec de reforç sense pagar.",
        "Hi ha 1 proposta de devolució sense resoldre.",
        "Material pendent de tornar (inventat).",
    ]
    assert "Alumna" not in str(reasons) and "Marxa" not in str(reasons)


def test_only_a_done_activity_is_closed(manager):
    outing = an_open_outing(manager)
    with pytest.raises(states.InvalidTransition):
        closing.mark_closed(outing, actor=manager)


# --- CA-M02-20: avís de canvi (RN-M02-18) --------------------------------------------------------


def test_ca_m02_20_changing_a_session_time_tells_every_live_enrolled_person(manager):
    course = an_open_course(manager, title="Curs inventat amb canvis", max_places=3)
    session = sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=at(2027, 6, 14, 9),
        ends_at=at(2027, 6, 14, 11),
    )
    paid, pending, gone = confirmed(course), enrol(course, "Pendent"), enrol(course, "Marxa")
    waiting = enrol(course, "Espera")
    assert waiting.status == S.WAITLISTED
    cancellation.cancel_enrolment(gone, actor=manager, reason=REASON, now=NOW)
    waiting.refresh_from_db()
    assert waiting.status == S.OFFERED  # la plaça alliberada: també rep els canvis
    OutgoingEmail.objects.all().delete()

    sessions.update_session(session, by=manager, starts_at=at(2027, 6, 14, 10))

    sent = mails(notifications.ACTIVITY_CHANGED)
    expected = {row.person.accounts.get(kind="personal").login for row in (paid, pending, waiting)}
    assert {mail.to_address for mail in sent} == expected
    assert all("hora o el lloc d'una sessió" in mail.body_text for mail in sent)
    assert all("Curs inventat amb canvis" in mail.subject for mail in sent)
    # Un canvi que no és d'hora ni de lloc (els instructors) no avisa ningú.
    sessions.set_instructors(session, [], by=manager)
    assert mails(notifications.ACTIVITY_CHANGED).count() == 3


def test_dates_place_programme_and_cancelled_sessions_also_notify(manager):
    outing = an_open_outing(manager)
    confirmed(outing)
    OutgoingEmail.objects.all().delete()

    services.update_activity(outing, by=manager, title="Un altre títol inventat")
    assert not mails(notifications.ACTIVITY_CHANGED).exists()
    services.update_activity(outing, by=manager, location="Un altre port inventat")
    assert "dates o el lloc" in mails(notifications.ACTIVITY_CHANGED).get().body_text
    sessions.set_programme(
        outing, [{"starts_at": datetime.time(8, 0), "label": "Trobada"}], by=manager
    )
    assert "programa del dia" in mails(notifications.ACTIVITY_CHANGED).last().body_text

    course = an_open_course(manager)
    confirmed(course)
    OutgoingEmail.objects.all().delete()
    session = sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.SEA,
        starts_at=at(2027, 6, 14, 9),
        ends_at=at(2027, 6, 14, 12),
    )
    sessions.cancel_session(session, by=manager, reason=REASON)
    texts = [mail.body_text for mail in mails(notifications.ACTIVITY_CHANGED)]
    assert (
        len(texts) == 2 and "afegit una sessió" in texts[0] and "cancel·lat una sessió" in texts[1]
    )


def test_a_draft_notifies_nobody(manager):
    draft = an_outing(manager)
    services.update_activity(draft, by=manager, location="Un altre lloc inventat")
    sessions.set_programme(
        draft, [{"starts_at": datetime.time(8, 0), "label": "Trobada"}], by=manager
    )
    assert not OutgoingEmail.objects.exists()


# --- Recordatoris (RN-M02-19) --------------------------------------------------------------------


def test_the_reminder_goes_once_two_days_before_to_the_confirmed(manager):
    course = an_open_course(manager, title="Curs inventat amb recordatori")
    session = sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=at(2027, 6, 14, 9),
        ends_at=at(2027, 6, 14, 11),
        location="Piscina inventada",
    )
    paid = confirmed(course)
    enrol(course, "Pendent")
    OutgoingEmail.objects.all().delete()

    assert messaging.reminder_days() == 2
    assert messaging.send_reminders(at(2027, 6, 11, 8)) == 0  # tres dies abans: encara no
    assert messaging.send_reminders(at(2027, 6, 12, 8)) == 1
    assert messaging.send_reminders(at(2027, 6, 12, 9)) == 0  # un de sol

    mail = mails(notifications.REMINDER).get()
    assert mail.to_address == paid.person.accounts.get(kind="personal").login
    assert "14/06/2027 09:00" in mail.body_text and "Piscina inventada" in mail.body_text
    session.refresh_from_db()
    assert session.reminder_sent_at == at(2027, 6, 12, 8)


def test_the_reminder_of_an_outing_and_the_setting(manager):
    outing = an_open_outing(manager, meeting_point="Moll inventat")
    confirmed(outing)
    cancelled = an_open_outing(manager)
    confirmed(cancelled)
    states.cancel(cancelled, by=manager, reason=REASON, now=NOW)
    Setting.objects.create(
        key=services.REMINDER_DAYS_KEY,
        module="activities",
        value_type=Setting.ValueType.INTEGER,
        initial_value=0,
        min_value=0,
        max_value=14,
    )
    OutgoingEmail.objects.all().delete()

    assert messaging.send_reminders(at(2027, 6, 13, 8)) == 0
    assert messaging.send_reminders(at(2027, 6, 14, 7)) == 1  # 0 = el mateix dia

    assert "Moll inventat" in mails(notifications.REMINDER).get().body_text
    outing.refresh_from_db()
    assert outing.reminder_sent_at is not None


def test_the_reminders_run_every_hour_on_the_queue():
    periodic = tasks.app.periodic_registry.periodic_tasks[("activities.send_reminders", "")]
    assert periodic.cron == "20 * * * *"
    tasks.send_reminders(timestamp=0)


# --- Missatge del responsable (AC15) -------------------------------------------------------------


def test_the_manager_writes_to_everyone_with_a_place(manager):
    outing = an_open_outing(manager, max_places=2)
    confirmed(outing)
    enrol(outing, "Pendent")
    waiting = enrol(outing, "Espera")
    assert waiting.status == S.WAITLISTED
    OutgoingEmail.objects.all().delete()

    with pytest.raises(ValidationError):
        messaging.send_message(outing, by=manager, text="  ")
    with pytest.raises(ValidationError, match="2000"):
        messaging.send_message(outing, by=manager, text="x" * 2001)
    text = "Porteu roba d'abric: farà vent (missatge inventat)."
    assert messaging.send_message(outing, by=manager, text=text) == 2

    sent = mails(notifications.MESSAGE)
    assert sent.count() == 2 and all(text in mail.body_text for mail in sent)
    entry = AuditEntry.objects.get(action=messaging.MESSAGE_SENT)
    assert entry.details == {"recipients": 2, "length": len(text)}
    assert text not in str(entry.details) and entry.actor_account == manager


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        ("courses_manager", True),
        ("treasurer", True),
        ("president", True),
        ("administrator", True),
        ("instructor", False),
        ("secretary", False),
        ("board", False),
    ],
)
def test_ac15_who_can_message_the_enrolled(make_admin, manager, role, allowed):  # noqa: F811
    outing = an_open_outing(manager)
    confirmed(outing)
    OutgoingEmail.objects.all().delete()
    by = make_admin(role)
    if allowed:
        assert messaging.send_message(outing, by=by, text="Missatge inventat.") == 1
    else:
        with pytest.raises(Http404):
            messaging.send_message(outing, by=by, text="Missatge inventat.")
        assert not OutgoingEmail.objects.exists()


def test_no_message_for_a_draft_or_a_cancelled_activity(manager):
    with pytest.raises(ValidationError):
        messaging.send_message(an_outing(manager), by=manager, text="Missatge inventat.")


# --- Informes (AC20) -----------------------------------------------------------------------------


def test_the_participants_report_keeps_the_same_minimisation(manager, make_admin):  # noqa: F811
    teacher = make_admin("instructor")
    course = an_open_course(manager)
    sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=at(2027, 6, 14, 9),
        ends_at=at(2027, 6, 14, 11),
        instructors=[teacher.person],
    )
    confirmed(course, "=CMD()")  # un nom que un full de càlcul llegiria com una fórmula
    enrol(course, "Pendent")

    headers, rows = reports.participants_report(course, viewer=manager)
    assert "Preu" in headers and len(rows) == 2
    assert {row[1] for row in rows} == {"Confirmada", "Pendent de pagament"}

    headers, rows = reports.participants_report(course, viewer=make_admin("equipment_manager"))
    assert "Preu" not in headers and {row[1] for row in rows} == {"Inscrit"}

    headers, rows = reports.participants_report(course, viewer=teacher)
    assert headers == ["Nom", "Titulacions", "Llicència vigent"]
    assert rows == [["=CMD() Prova", "", "No"]]  # només la confirmada, amb els camps de C3
    data = reports.to_csv(headers, rows).decode("utf-8-sig")
    assert "'=CMD() Prova;" in data and data.splitlines()[0] == "Nom;Titulacions;Llicència vigent"

    with pytest.raises(Http404):
        reports.participants_report(course, viewer=make_admin("instructor"))
    with pytest.raises(Http404):
        reports.participants_report(course, viewer=make_admin("secretary"))
    assert AuditEntry.objects.filter(action=permissions.OUT_OF_SCOPE).count() == 1


def test_the_occupancy_report_only_counts(manager, make_admin):  # noqa: F811
    outing = an_open_outing(manager, max_places=4, title="Sortida inventada ocupada")
    confirmed(outing)
    enrol(outing, "Pendent")
    an_outing(manager, title="Esborrany inventat")

    rows = reports.occupancy(viewer=manager)

    assert [row.activity.title for row in rows] == ["Sortida inventada ocupada"]
    row = rows[0]
    assert (row.occupied, row.free, row.waiting, row.percent) == (2, 2, 0, 50)
    text = reports.occupancy_csv(viewer=make_admin("board")).decode("utf-8-sig")
    assert "Sortida inventada ocupada;14/06/2027;Oberta;4;2;2;0;50" in text
    assert "Prova" not in text  # cap nom de persona
    assert reports.occupancy(viewer=make_admin("instructor")) == []  # no fa classe enlloc
    with pytest.raises(Http404):
        reports.occupancy(viewer=make_admin("secretary"))


def test_the_schedule_has_no_names(manager, make_admin):  # noqa: F811
    teacher = make_admin("instructor")
    course = an_open_course(manager)
    sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=at(2027, 6, 14, 9),
        ends_at=at(2027, 6, 14, 11),
        instructors=[teacher.person],
    )
    data = reports.schedule(course, viewer=teacher)
    assert len(data["sessions"]) == 1 and list(data["blocks"]) == []
    with pytest.raises(Http404):
        reports.schedule(course, viewer=make_admin("secretary"))


# --- Pantalles -----------------------------------------------------------------------------------


def page(response):
    return main_of(response.content.decode())


def test_the_report_screens_and_downloads(manager, make_admin):  # noqa: F811
    outing = an_open_outing(manager, title="Sortida inventada amb informes")
    confirmed(outing)
    sessions.set_programme(
        outing, [{"starts_at": datetime.time(8, 0), "label": "Trobada inventada"}], by=manager
    )
    client = client_for(manager)

    listing = page(client.get(reverse("administration:activity_participants", args=[outing.pk])))
    csv_url = reverse("administration:report_participants", args=[outing.pk])
    assert csv_url in listing
    response = client.get(csv_url)
    assert response["Content-Type"].startswith("text/csv")
    assert "attachment" in response["Content-Disposition"]
    text = response.content.decode("utf-8-sig")
    assert "Confirmada Prova;Confirmada" in text and "45,00" in text

    schedule = page(client.get(reverse("administration:report_schedule", args=[outing.pk])))
    assert "Trobada inventada" in schedule and "data-imprimeix" in schedule
    assert "Confirmada Prova" not in schedule  # cap nom

    occupancy = reverse("administration:report_occupancy")
    assert occupancy in client.get(reverse("administration:home")).content.decode()
    shown = page(client.get(occupancy))
    assert "Sortida inventada amb informes" in shown and "Prova" not in shown
    data = client.get(occupancy + "?format=csv")
    assert data["Content-Type"].startswith("text/csv")

    # La Junta (AC20 de consulta) veu els informes; qui no té AC20, res.
    board = client_for(make_admin("board"))
    assert board.get(occupancy).status_code == 200
    assert board.get(csv_url).status_code == 200
    assert "45,00" not in board.get(csv_url).content.decode("utf-8-sig")
    stranger = client_for(make_admin("secretary"))
    for url in (occupancy, csv_url, reverse("administration:report_schedule", args=[outing.pk])):
        assert stranger.get(url).status_code == 404
    # Un instructor que no hi fa classe: «no trobat» i registre.
    teacher = client_for(make_admin("instructor"))
    assert teacher.get(csv_url).status_code == 404
    assert teacher.post(csv_url).status_code == 404
    assert AuditEntry.objects.filter(action=permissions.OUT_OF_SCOPE).count() == 2


def test_the_message_screen_sends_to_the_enrolled(manager, make_admin):  # noqa: F811
    outing = an_open_outing(manager)
    confirmed(outing)
    OutgoingEmail.objects.all().delete()
    client = client_for(manager)
    url = reverse("administration:activity_message", args=[outing.pk])

    listing = page(client.get(reverse("administration:activity_participants", args=[outing.pk])))
    assert url in listing
    shown = page(client.get(url))
    assert "El rebrà 1 persona" in shown and "Sense dades de salut" in shown
    assert "example.org" not in shown  # cap adreça
    assert client.post(url, {"text": ""}).status_code == 200
    assert not OutgoingEmail.objects.exists()

    response = client.post(url, {"text": "Missatge inventat de proves."}, follow=True)

    assert "Missatge enviat a 1 persona." in response.content.decode()
    assert mails(notifications.MESSAGE).count() == 1
    for role in ("instructor", "secretary", "board"):
        other = client_for(make_admin(role))
        assert other.get(url).status_code == 404
        assert other.post(url, {"text": "Missatge inventat."}).status_code == 404
    assert mails(notifications.MESSAGE).count() == 1


def test_the_sheet_of_a_done_activity_says_what_is_left_to_close(manager):
    outing = an_open_outing(manager)
    enrol(outing)
    url = reverse("administration:activity_detail", args=[outing.pk])
    client = client_for(manager)
    assert "Què falta per tancar" not in page(client.get(url))

    done(outing)

    shown = page(client.get(url))
    assert "Què falta per tancar" in shown and "1 inscripció pendent de pagament" in shown
