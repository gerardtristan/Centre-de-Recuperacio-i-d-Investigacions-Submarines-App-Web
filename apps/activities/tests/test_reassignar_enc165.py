# ruff: noqa: F811
"""ENC-165 (b) (decisió 134): canviar qui dona les sessions d'un dia. Només dades inventades."""

import datetime
import threading
import time

import pytest
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import notifications, reassign, sessions
from apps.activities.models import Activity, Session
from apps.core.models import AccountRole, AuditEntry, Notice, OutgoingEmail, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences.models import Licence, LicenceType
from conftest import CommittedDataTestCase, run_together

from .helpers import a_course, a_member, a_place
from .test_attendance import enrolled, manager  # noqa: F401 (fixture)
from .test_calendari_enc165 import DAY, MONDAY, course, lesson, page, pool, staff  # noqa: F401
from .test_enrolment import _committed_manager
from .test_instructor_requirements import licence

pytestmark = pytest.mark.django_db
R = Role.Code


def teacher(first, *, technical=True):
    """Instructor amb rol; amb `technical`, també soci amb llicència tècnica (RN-M02-26)."""
    person = a_member(first, account=False)
    account = Account.objects.create_admin(person, f"{first.lower()}.prova")
    AccountRole.objects.create(
        admin_account=account, role=Role.objects.get(code=R.INSTRUCTOR), assigned_at=timezone.now()
    )
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    if technical:
        licence(person, LicenceType.Category.TECHNICAL)
    return person


def address(session, absent=None):
    url = reverse("administration:session_reassign", args=[session.pk])
    return f"{url}?falta={absent.pk}" if absent else url


def data(*pairs):
    out = {"sessio": [session.pk for session, _person in pairs]}
    for session, person in pairs:
        session = Session.objects.get(pk=session.pk)
        out[f"versio-{session.pk}"] = reassign.version(session)
        out[f"instructor-{session.pk}"] = person.pk if person else ""
    return out


def choice(session, *people):
    seen = reassign.version(Session.objects.get(pk=session.pk))
    return {session.pk: (seen, [person.pk for person in people])}


def teachers(session):
    return set(session.instructors.values_list("first_name", flat=True))


@pytest.fixture
def world(manager, pool):
    """En Jordi dona dues sessions el dilluns; la Laia i l'Oriol compleixen els requisits."""
    jordi, laia, oriol = (teacher(name) for name in ("Jordi", "Laia", "Oriol"))
    first = lesson(course(manager, "Curs A"), pool, (10, 11), jordi)
    second = lesson(course(manager, "Curs B"), pool, (12, 13), jordi)
    return jordi, laia, oriol, first, second


def test_only_who_is_free_and_qualifies_is_proposed(staff, manager, pool, world):
    """Criteri 2, amb els requisits de RN-M02-26 encara que l'ajust (VC-46) només avisi."""
    jordi, laia, oriol, first, second = world
    teacher("Berta", technical=False)
    lesson(a_course(manager, title="Un esborrany"), pool, (10, 12), laia)
    lesson(course(manager, "Curs D"), pool, (11, 12), oriol)  # acaba quan l'altra comença
    lesson(course(manager, "Curs E"), pool, (10, 11), oriol, cancelled=True,
           cancellation_reason="Vent")  # fmt: skip
    assert reassign.candidates(first) == [oriol]
    assert reassign.candidates(second) == [laia, oriol]
    html = page(staff, address(first))
    assert "Falta: Jordi Prova" in html and html.count('name="sessio"') == 2
    assert f'<option value="{oriol.pk}" selected>' in html and "Berta" not in html
    assert not AuditEntry.objects.filter(action=sessions.INSTRUCTORS_CHANGED).exists()  # només mira


def test_two_sessions_at_once_do_not_get_the_same_proposal(manager, pool, world):
    jordi, laia, oriol, first, _second = world
    other = lesson(course(manager, "Curs C"), pool, (10, 12), jordi)
    assert [row[2] for row in reassign.propose([first, other])] == [laia, oriol]
    choices = choice(first, laia) | choice(other, laia)
    with pytest.raises(ValidationError, match="ja no és lliure"):
        reassign.confirm(choices, absent=jordi, by=manager)
    assert teachers(first) == teachers(other) == {"Jordi"}  # tot o res


def test_nobody_free_says_why(staff, manager, pool, world):
    _jordi, laia, oriol, first, _second = world
    lesson(course(manager, "Curs C"), pool, (10, 11), laia, oriol)
    html = page(staff, address(first))
    assert "Ningú lliure" in html and "Cap altre instructor" in html
    assert html.count("Confirma els canvis</button>") == 1  # l'altra sessió sí que en té
    lesson(course(manager, "Curs D"), pool, (12, 13), laia, oriol)
    html = page(staff, address(first))
    assert "Confirma els canvis</button>" not in html and "Cancel·la" in html


def test_confirm_changes_only_who_is_absent(staff, world):
    jordi, laia, oriol, first, second = world
    first.instructors.add(oriol)
    response = staff.post(address(first, jordi), data((first, laia), (second, None)))
    assert response["Location"] == DAY
    assert teachers(first) == {"Laia", "Oriol"} and teachers(second) == {"Jordi"}
    entry = AuditEntry.objects.get(action=sessions.INSTRUCTORS_CHANGED)
    assert entry.target_id == str(first.pk)
    assert "ha canviat qui dona 1 sessió" in str(list(get_messages(response.wsgi_request))[0])


def test_the_second_click_changes_nothing(staff, world):
    jordi, laia, _oriol, first, _second = world
    sent = data((first, laia))
    for _click in range(2):
        response = staff.post(address(first, jordi), sent)
        assert response.status_code == 302
    assert "ja hi són" in str(list(get_messages(response.wsgi_request))[-1])
    assert AuditEntry.objects.filter(action=sessions.INSTRUCTORS_CHANGED).count() == 1


@pytest.mark.parametrize("change", ["hour", "teacher", "cancelled", "done"])
def test_a_session_changed_meanwhile_is_not_overwritten(staff, manager, world, change):
    """Criteri 3: avisa i no en desa cap, tampoc les que no ha tocat ningú."""
    jordi, laia, oriol, first, second = world
    sent = data((first, laia), (second, laia))
    if change == "hour":
        sessions.update_session(
            second, by=manager, ends_at=second.ends_at + datetime.timedelta(0, 60)
        )
    elif change == "teacher":
        sessions.set_instructors(second, [oriol], by=manager)
    elif change == "cancelled":
        sessions.cancel_session(second, by=manager, reason="Vent")
    else:
        Activity.objects.filter(pk=second.activity_id).update(status="done")
    before = teachers(second)
    html = main_of(staff.post(address(first, jordi), sent).content.decode())
    assert 'role="alert"' in html and "«Curs B: piscina» mentrestant" in html
    assert teachers(first) == {"Jordi"} and teachers(second) == before
    if change == "hour":  # hi torna a sortir el que s'havia triat, amb la versió nova
        assert html.count(f'<option value="{laia.pk}" selected>') == 2
        assert sent[f"versio-{second.pk}"] not in html


def test_who_is_free_is_checked_again_on_confirming(staff, manager, pool, world):
    """La sessió no ha canviat, però qui s'ha triat ja no pot: ocupat o sense llicència."""
    jordi, laia, oriol, first, second = world
    sent = data((first, laia))
    busy = lesson(course(manager, "Curs C"), pool, (10, 11), laia)
    html = main_of(staff.post(address(first, jordi), sent).content.decode())
    assert "ja no és lliure o no compleix els requisits" in html
    Session.objects.filter(pk=busy.pk).update(cancelled=True, cancellation_reason="Vent")
    Licence.objects.filter(person=laia).update(expires_on=MONDAY - datetime.timedelta(1))
    assert "ja no és lliure" in staff.post(address(first, jordi), sent).content.decode()
    assert teachers(first) == {"Jordi"}


def test_a_forged_or_empty_choice_saves_nothing(staff, manager, make_admin, world):
    jordi, laia, _oriol, first, second = world
    outsider = make_admin(R.SECRETARY).person
    for sent in (
        data((first, outsider)),
        data((first, laia)) | {f"instructor-{first.pk}": "9" * 40},
        data((first, laia)) | {f"versio-{first.pk}": ""},
        data((first, None)),
        {"sessio": ["x", "9" * 40]},
        {},
    ):
        response = staff.post(address(first, jordi), sent)
        assert response.status_code == 200 and 'role="alert"' in response.content.decode()
    # Qui «falta» ha de donar la sessió, i sense dir qui falta no se'n treu ningú.
    assert staff.post(address(first, laia), data((first, _oriol))).status_code == 200
    assert staff.post(address(first), data((first, laia))).status_code == 200
    assert teachers(first) == {"Jordi"}
    assert "Admin" not in page(staff, address(first, outsider))  # ni el nom de qui no dona res


def test_with_two_teachers_one_says_who_is_missing(staff, world):
    jordi, laia, _oriol, first, second = world
    first.instructors.add(laia)
    html = page(staff, address(first))
    assert "Qui falta?" in html and "<select" not in html
    assert address(first, jordi) in html and address(first, laia) in html
    first.instructors.set([])
    first.instructors.set([laia])
    first.instructors.add(jordi)  # sempre per nom, no per l'ordre en què s'hi han posat
    assert "Hi ha: Jordi Prova, Laia Prova" in page(staff, DAY)
    html = page(staff, address(first, laia))
    assert "Falta: Laia Prova" in html and html.count('name="sessio"') == 1


def test_a_session_without_teacher_gets_one(staff, world):
    _jordi, laia, _oriol, first, _second = world
    first.instructors.clear()
    html = page(staff, address(first))
    assert html.count('name="sessio"') == 1 and "Falta:" not in html
    staff.post(address(first), data((first, laia)))
    assert teachers(first) == {"Laia"}


def test_the_affected_are_told(manager, world):
    jordi, laia, _oriol, first, second = world
    alumna = enrolled(first.activity, "Alumna")
    alumna.person.contact_email = "alumna@example.org"
    alumna.person.save()
    draft = lesson(a_course(manager, title="Esborrany"), first.place, (15, 16), jordi)
    choices = choice(first, laia) | choice(second, laia) | choice(draft, laia)
    reassign.confirm(choices, absent=jordi, by=manager)
    seen = Notice.objects.exclude(account__person=alumna.person)
    told = {(notice.account.person, notice.title) for notice in seen}
    assert told == {
        (who, text % name)
        for who, text in (
            (laia, "Dones una sessió nova: %s"),
            (jordi, "Ja no dones una sessió: %s"),
        )
        for name in ("Curs A", "Curs B")
    }
    notice = Notice.objects.filter(account__person=laia).earliest("pk")
    assert "14/06/2027, de 10:00 a 11:00" in notice.text and notice.url == DAY
    assert "Jordi" not in notice.text
    email = OutgoingEmail.objects.get(template=notifications.CHANGE)
    assert email.to_address == "alumna@example.org"
    assert "Laia" not in email.body_text and "Jordi" not in email.body_text


def test_only_with_edit_permission(login_as, client, make_admin, manager, world):
    jordi, laia, _oriol, first, _second = world
    url, sent = address(first, jordi), data((first, laia))
    assert client.get(url).status_code == 302  # sense sessió, a l'entrada
    for role in (R.INSTRUCTOR, R.SECRETARY, R.BOARD):
        other = login_as(make_admin(role), AREA_ADMIN)
        assert other.get(url).status_code == other.post(url, sent).status_code == 404, role
    own = login_as(Account.objects.get(person=jordi, kind="admin"), AREA_ADMIN)
    assert own.get(url).status_code == 404
    assert "Canvia qui la dona" not in page(own, DAY)
    staff = login_as(manager, AREA_ADMIN)
    assert reverse("administration:session_reassign", args=[first.pk]) in page(staff, DAY)
    RolePermission.objects.filter(permission_code="activities.manage").update(scope="read")
    assert "Canvia qui la dona" not in page(staff, DAY)
    assert staff.post(url, sent).status_code == 404
    assert teachers(first) == {"Jordi"}


def test_what_is_over_is_not_changed(staff, world):
    jordi, laia, _oriol, first, second = world
    sent = data((second, laia))
    start = timezone.now() - datetime.timedelta(hours=1)
    Session.objects.filter(pk=first.pk).update(
        starts_at=start, ends_at=start + datetime.timedelta(hours=2)
    )
    day = f"{DAY.split('=')[0]}={timezone.localdate(start)}"
    assert "Canvia qui la dona" not in page(staff, day)
    assert staff.get(address(first)).status_code == 302
    Activity.objects.filter(pk=second.activity_id).update(status="cancelled",
                                                          cancellation_reason="Vent")  # fmt: skip
    response = staff.post(address(second, jordi), sent)
    assert response.status_code == 302 and teachers(second) == {"Jordi"}


@override_settings(SHOW_UNDER_CONSTRUCTION=True)
@pytest.mark.parametrize("old", ["reassignar/", "calendari-mes/", "moure-activitat/"])
def test_the_old_address_leads_to_the_calendar(login_as, personal_account, manager, old):
    """Criteri 5."""
    response = login_as(personal_account, AREA_PERSONAL).get(reverse("previews:index") + old)
    assert response.status_code == 404
    response = login_as(manager, AREA_ADMIN).get(reverse("administration:previews:index") + old)
    assert response["Location"] == reverse("administration:activity_calendar")


class TestTwoAtOnce(CommittedDataTestCase):
    def test_the_same_teacher_is_not_given_two_sessions_at_the_same_hour(self):
        """Dues sessions diferents: el bloqueig de la sessió no n'hi ha prou."""
        manager, inside = _committed_manager(), threading.Event()
        jordi, marta, laia = (teacher(name) for name in ("Jordi", "Marta", "Laia"))
        place = a_place(manager, prices=None)
        first = lesson(course(manager, "Curs A"), place, (10, 11), jordi)
        second = lesson(course(manager, "Curs B"), place, (10, 11), marta)
        seen = choice(first, laia), choice(second, laia)

        def one():
            with transaction.atomic():
                reassign.confirm(seen[0], absent=jordi, by=manager)
                inside.set()
                time.sleep(0.5)
            return "saved"

        def two():
            assert inside.wait(20)
            try:
                reassign.confirm(seen[1], absent=marta, by=manager)
            except ValidationError:
                return "refused"
            return "saved"

        assert run_together([one, two]) == ["saved", "refused"]
        assert teachers(first) == {"Laia"} and teachers(second) == {"Marta"}
