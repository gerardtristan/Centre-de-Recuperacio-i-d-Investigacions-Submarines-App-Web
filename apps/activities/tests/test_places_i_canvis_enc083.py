"""ENC-083: no baixar les places per sota de les ocupades (L-M02-03), avisar els inscrits quan
canvien les dates, el lloc, el punt de trobada o el programa (RN-M02-18, L-M02-04) i l'enllaç al
butlletí quan no hi ha cap activitat (L-M02-09). Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import enrolment, notifications, services, sessions
from apps.activities.models import Activity, Enrolment
from apps.core.models import Notice, OutgoingEmail, Person, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import newsletter
from conftest import CommittedDataTestCase, run_together

from .helpers import a_member, a_place, an_open_course, an_open_outing, an_outing, entries_of
from .test_admin_activity_form import edit_url
from .test_attendance import a_session, enrolled
from .test_enrolment import _committed_manager, _enrolling

pytestmark = pytest.mark.django_db
S = Enrolment.Status
T = datetime.time
DAY = datetime.timedelta(days=1)
MEETING = {"starts_at": T(8), "ends_at": None, "label": "Trobada", "place": None,
           "responsible_label": ""}  # fmt: skip


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


def with_people(activity):
    """Una inscripció en cada estat, cadascuna amb el seu correu."""
    for status in S:
        row = enrolled(activity, str(status))
        Enrolment.objects.filter(pk=row.pk).update(status=status, cancelled_reason="Inventat.")
        Person.objects.filter(pk=row.person_id).update(contact_email=f"{status}@example.org")
    return activity


# --- L-M02-03: les places i les inscripcions que n'ocupen ----------------------------------------


@pytest.fixture
def busy(manager):
    """Sis places i tres d'ocupades; la llista d'espera i les acabades no n'ocupen cap."""
    return with_people(an_open_outing(manager, max_places=6))


def test_l_m02_03_places_never_go_below_the_taken_ones(manager, busy):
    with pytest.raises(ValidationError) as error:
        services.update_activity(busy, by=manager, max_places=2, title="Un altre títol")
    assert "3 d'ocupades" in error.value.messages[0]
    busy.refresh_from_db()
    assert busy.max_places == 6 and busy.title != "Un altre títol"  # o tot o res
    assert not entries_of(busy, services.ACTIVITY_UPDATED).exists()
    assert services.update_activity(busy, by=manager, max_places=3) == ["max_places"]


def test_l_m02_03_only_a_reduction_is_refused(manager, busy):
    Activity.objects.filter(pk=busy.pk).update(max_places=1)  # ja hi havia més gent que places
    assert services.update_activity(busy, by=manager, title="Títol nou") == ["title"]
    assert services.update_activity(busy, by=manager, max_places=2) == ["max_places"]


def test_l_m02_03_the_form_says_how_many_are_taken(login_as, manager, busy):
    client = login_as(manager, AREA_ADMIN)
    form = client.get(edit_url(busy)).context["form"]
    data = {n: form[n].value() for n in form.fields if form[n].value() not in (None, False, [])}
    data |= {"max_places": "2", "registration_closes_at": "2027-06-10T20:00"}
    data |= {"price_member_cents": "45", "price_non_member_cents": "60"}
    response = client.post(edit_url(busy), data)
    assert response.status_code == 200 and "3 d&#x27;ocupades" in response.content.decode()
    busy.refresh_from_db()
    assert busy.max_places == 6


class TestPlacesAndEnrolmentTogether(CommittedDataTestCase):
    def test_l_m02_03_enrolling_and_lowering_places_at_once(self):
        """Guanyi qui guanyi, mai hi ha més gent que places (mateix bloqueig de l'activitat)."""
        manager = _committed_manager()

        def lower(outing):
            try:
                return services.update_activity(outing, by=manager, max_places=1)
            except ValidationError:
                return "rebutjat"

        for _ in range(4):
            outing = an_open_outing(manager, max_places=2)
            _enrolling(a_member("Primera"), outing)()
            status, lowered = run_together(
                [_enrolling(a_member("Segona"), outing), lambda o=outing: lower(o)]
            )
            outing.refresh_from_db()
            assert enrolment.occupied(outing) <= outing.max_places
            assert (status, lowered) in (
                (S.PENDING_PAYMENT, "rebutjat"),
                (S.WAITLISTED, ["max_places"]),
            )


# --- RN-M02-18 i L-M02-04: els avisos d'un canvi --------------------------------------------------


def changes():
    return OutgoingEmail.objects.filter(template=notifications.CHANGE)


TOLD = ["confirmed@example.org", "offered@example.org", "pending_payment@example.org"]


def test_l_m02_04_one_email_per_save_to_who_the_rule_says(manager):
    outing = with_people(an_open_outing(manager, max_places=12, meeting_point="Moll 1"))
    cove = a_place(manager)
    services.update_activity(
        outing, by=manager, starts_on=outing.starts_on + DAY, ends_on=outing.ends_on + 2 * DAY,
        place=cove, meeting_point="Moll 3", title="Títol nou",
    )  # fmt: skip
    assert sorted(changes().values_list("to_address", flat=True)) == TOLD
    body = changes().first().body_text
    assert "Dies: del 15/06/2027 al 17/06/2027\n" in body and "Títol nou" in body
    assert f"Lloc: {cove.name}\nPunt de trobada: Moll 3\n" in body
    assert "sessió" not in body


@pytest.mark.parametrize(
    "field", ["starts_on", "ends_on", "place", "meeting_point"]
)  # l'hora és al programa o a la sessió
def test_l_m02_04_each_of_the_fields_is_enough(manager, field):
    outing = with_people(an_open_outing(manager, max_places=12))
    value = {
        "starts_on": outing.starts_on + DAY, "ends_on": outing.ends_on + DAY,
        "place": a_place(manager), "meeting_point": "Moll 3",
    }[field]  # fmt: skip
    services.update_activity(outing, by=manager, **{field: value})
    assert changes().count() == 3
    services.update_activity(outing, by=manager, **{field: value})  # el mateix: cap avís més
    assert changes().count() == 3


def test_l_m02_04_nothing_that_matters_or_a_draft_tells_nobody(manager):
    outing = with_people(an_open_outing(manager, max_places=12))
    services.update_activity(outing, by=manager, title="Títol nou", max_places=14)
    draft = with_people(an_outing(manager))
    services.update_activity(draft, by=manager, meeting_point="Moll 3")
    sessions.set_programme(draft, [MEETING], by=manager)
    assert not changes().exists()


def test_rn_m02_18_the_programme_of_the_day_tells_once_per_save(manager):
    outing = with_people(an_open_outing(manager, max_places=12))
    lunch = {**MEETING, "starts_at": T(13), "label": "Dinar"}
    sessions.set_programme(outing, [MEETING, lunch], by=manager)
    assert sorted(changes().values_list("to_address", flat=True)) == TOLD
    assert "Dia: 14/06/2027 al" not in changes().first().body_text
    sessions.set_programme(outing, [MEETING, lunch], by=manager)
    assert changes().count() == 3


def test_rn_m02_18_a_session_change_goes_to_the_same_people(manager):
    course = with_people(an_open_course(manager))
    session = a_session(manager, course, course.starts_on)
    sessions.update_session(session, by=manager, place=a_place(manager))
    assert sorted(changes().values_list("to_address", flat=True)) == TOLD


def test_rn_m02_18_a_new_session_tells_them_too(manager):
    course = with_people(an_open_course(manager))
    start = timezone.make_aware(datetime.datetime.combine(course.starts_on, T(9)))
    sessions.add_session(
        course, by=manager, kind="pool", place=a_place(manager),
        starts_at=start, ends_at=start + DAY / 12,
    )  # fmt: skip
    assert sorted(changes().values_list("to_address", flat=True)) == TOLD


def test_rn_m02_19_the_notice_goes_with_the_email(manager):
    outing = an_open_outing(manager, max_places=12)
    account = a_member()
    Person.objects.filter(pk=account.person_id).update(contact_email="soci@example.org")
    _enrolling(account, outing)()
    services.update_activity(outing, by=manager, meeting_point="Moll 3")
    notice = Notice.objects.get(account=account, title__startswith="Canvi de programa")
    assert "Moll 3" not in notice.text  # cap detall a la safata


# --- L-M02-09: cap activitat publicada -----------------------------------------------------------


@pytest.mark.parametrize("on", [False, True])
def test_l_m02_09_the_empty_public_list_links_the_newsletter_only_if_it_is_on(client, on):
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=on)
    page = client.get(reverse("activities:public_list")).content.decode()
    assert "Ara no hi ha cap activitat oberta." in page
    assert (f'href="{reverse("website:newsletter")}"' in page) is on


def test_l_m02_09_with_activities_there_is_no_newsletter_link(client, manager):
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    an_open_outing(manager)
    page = client.get(reverse("activities:public_list")).content.decode()
    assert reverse("website:newsletter") not in page
