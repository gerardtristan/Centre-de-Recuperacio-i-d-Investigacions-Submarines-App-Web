"""ENC-005 (a) i (c): des de Participants, «Gestiona» una inscripció. La llista d'espera (AC16:
«Mou» amb motiu i «Ofereix la plaça», amb motiu si se salta l'ordre; RN-M02-09), la plaça oferta
d'un convidat sense compte (AC5: «Accepta la plaça» i «No la vull»; C-28) i «Cancel·la en nom del
participant» (AC5, amb motiu, abans de la data límit; RN-M02-12, C-31). El servidor comprova el
permís: sense, «no trobat». Només dades inventades."""

import html

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import enrolment, states
from apps.activities.models import Activity, Enrolment
from apps.core.models import AuditEntry, Person, Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_member, an_open_outing

pytestmark = pytest.mark.django_db

S = Enrolment.Status
REASON = "Motiu inventat de proves"


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


def full_with_queue(manager, waiting=3):
    outing = an_open_outing(manager, max_places=1)
    accounts = [a_member() for _ in range(waiting + 1)]
    rows = [enrolment.enrol(outing, a.person, channel="account", actor=a) for a in accounts]
    return outing, rows[0], rows[1:]


def manage(row):
    return reverse("administration:activity_participant_manage", args=[row.activity_id, row.pk])


def participants(activity):
    return reverse("administration:activity_participants", args=[activity.pk])


def text(response):
    return html.unescape(response.content.decode())


def positions(outing):
    return list(enrolment.waitlist(outing).values_list("pk", "waitlist_position"))


def free_one_place(outing):
    Activity.objects.filter(pk=outing.pk).update(max_places=2)


# --- (a) La llista d'espera --------------------------------------------------------------------


def test_participants_link_to_manage_each_live_row(login_as, manager):
    outing, taken, queue = full_with_queue(manager)
    page = text(login_as(manager, AREA_ADMIN).get(participants(outing)))
    for row in (taken, *queue):
        assert manage(row) in page


def test_move_keeps_positions_without_gaps_and_records_the_old_one(login_as, manager):
    outing, _, (first, second, third) = full_with_queue(manager)
    client = login_as(manager, AREA_ADMIN)
    response = client.post(manage(third), {"accio": "mou", "posicio": "1", "motiu": REASON})
    assert response.status_code == 303 and response["Location"] == participants(outing)
    assert positions(outing) == [(third.pk, 1), (first.pk, 2), (second.pk, 3)]
    entry = AuditEntry.objects.get(action="activities.waitlist.moved")
    assert (entry.old_value, entry.new_value, entry.reason) == (3, 1, REASON)


@pytest.mark.parametrize(("position", "reason"), [("1", ""), ("9", REASON), ("u", REASON)])
def test_move_needs_a_reason_and_a_valid_position(login_as, manager, position, reason):
    outing, _, (first, second, third) = full_with_queue(manager)
    response = login_as(manager, AREA_ADMIN).post(
        manage(third), {"accio": "mou", "posicio": position, "motiu": reason}
    )
    assert response.status_code == 200 and 'class="avis avis-error"' in text(response)
    assert positions(outing) == [(first.pk, 1), (second.pk, 2), (third.pk, 3)]


def test_offer_skipping_the_order_needs_a_reason(login_as, manager):
    outing, _, (first, second, third) = full_with_queue(manager)
    free_one_place(outing)
    client = login_as(manager, AREA_ADMIN)
    response = client.post(manage(second), {"accio": "ofereix", "motiu": ""})
    assert response.status_code == 200 and "cal un motiu" in text(response)
    assert client.post(manage(second), {"accio": "ofereix", "motiu": REASON}).status_code == 303
    second.refresh_from_db()
    assert second.status == S.OFFERED and second.offer_expires_at is not None
    assert positions(outing) == [(first.pk, 1), (third.pk, 2)]


def test_no_offer_without_a_free_place(login_as, manager):
    _outing, _taken, (first, *_rest) = full_with_queue(manager)
    client = login_as(manager, AREA_ADMIN)
    assert 'value="ofereix"' not in text(client.get(manage(first)))
    response = client.post(manage(first), {"accio": "ofereix", "motiu": ""})
    assert response.status_code == 200 and "cap plaça lliure" in text(response)
    first.refresh_from_db()
    assert first.status == S.WAITLISTED


def test_no_offer_with_registration_closed(login_as, manager):
    outing, _, (first, *_rest) = full_with_queue(manager)
    free_one_place(outing)
    states.close_registration(outing, by=manager)
    client = login_as(manager, AREA_ADMIN)
    assert 'value="ofereix"' not in text(client.get(manage(first)))
    response = client.post(manage(first), {"accio": "ofereix", "motiu": ""})
    assert response.status_code == 200 and "inscripcions tancades" in text(response)
    first.refresh_from_db()
    assert first.status == S.WAITLISTED


def test_without_ac16_the_list_cannot_be_moved(login_as, manager):
    outing, _, (first, second, third) = full_with_queue(manager)
    RolePermission.objects.filter(
        role__code=Role.Code.COURSES_MANAGER, permission_code="activities.waitlist.manage"
    ).delete()
    client = login_as(manager, AREA_ADMIN)
    assert 'value="mou"' not in text(client.get(manage(third)))
    response = client.post(manage(third), {"accio": "mou", "posicio": "1", "motiu": REASON})
    assert response.status_code == 404
    assert positions(outing) == [(first.pk, 1), (second.pk, 2), (third.pk, 3)]


@pytest.mark.parametrize("role", ["secretary", "instructor", "board"])
def test_without_ac5_nor_ac16_not_found(login_as, make_admin, manager, role):  # noqa: F811
    _outing, taken, (first, *_rest) = full_with_queue(manager)
    client = login_as(make_admin(role), AREA_ADMIN)
    for row in (taken, first):
        assert client.get(manage(row)).status_code == 404
    response = client.post(manage(taken), {"accio": "cancella", "motiu": REASON})
    assert response.status_code == 404
    taken.refresh_from_db()
    assert taken.status == S.PENDING_PAYMENT


def test_a_row_of_another_activity_is_not_found(login_as, manager):
    _outing, taken, _queue = full_with_queue(manager)
    other = an_open_outing(manager)
    url = reverse("administration:activity_participant_manage", args=[other.pk, taken.pk])
    assert login_as(manager, AREA_ADMIN).get(url).status_code == 404


# --- (b) La plaça oferta d'un convidat sense compte (AC5) --------------------------------------


def offered_guest(manager):
    outing = an_open_outing(manager, max_places=1, open_to_non_members=True)
    taker = a_member()
    enrolment.enrol(outing, taker.person, channel="account", actor=taker)
    guest = Person.objects.create(
        first_name="Nil", last_name="Convidat Inventat", contact_email="nil.enc005@example.org",
        origin="guest",
    )  # fmt: skip
    row = enrolment.enrol(outing, guest, channel="desk", actor=manager)
    free_one_place(outing)
    from apps.activities import waitlist

    return outing, waitlist.offer_to(row, by=manager)


def test_ac5_accepts_the_offered_place_of_a_guest(login_as, manager):
    _outing, row = offered_guest(manager)
    client = login_as(manager, AREA_ADMIN)
    assert 'value="accepta"' in text(client.get(manage(row)))
    assert client.post(manage(row), {"accio": "accepta"}).status_code == 303
    row.refresh_from_db()
    assert row.status == S.PENDING_PAYMENT and row.charge_id


def test_ac5_declines_the_offered_place_of_a_guest(login_as, manager):
    _outing, row = offered_guest(manager)
    assert login_as(manager, AREA_ADMIN).post(manage(row), {"accio": "rebutja"}).status_code == 303
    row.refresh_from_db()
    assert row.status == S.EXPIRED


def test_the_offer_of_someone_with_an_account_is_answered_by_them(login_as, manager):
    outing, taken, (first, *_rest) = full_with_queue(manager)
    free_one_place(outing)
    from apps.activities import waitlist

    waitlist.offer_to(first, by=manager)
    client = login_as(manager, AREA_ADMIN)
    assert 'value="accepta"' not in text(client.get(manage(first)))
    assert client.post(manage(first), {"accio": "accepta"}).status_code == 404
    first.refresh_from_db()
    assert first.status == S.OFFERED


# --- (c) Cancel·lar en nom del participant (AC5) -----------------------------------------------


def test_ac5_cancels_on_behalf_with_a_reason_and_the_place_goes_to_the_list(login_as, manager):
    outing, taken, (first, *_rest) = full_with_queue(manager)
    client = login_as(manager, AREA_ADMIN)
    response = client.post(manage(taken), {"accio": "cancella", "motiu": ""})
    assert response.status_code == 200 and "motiu" in text(response)
    assert client.post(manage(taken), {"accio": "cancella", "motiu": REASON}).status_code == 303
    taken.refresh_from_db()
    first.refresh_from_db()
    assert taken.status == S.CANCELLED and taken.cancelled_reason == REASON
    assert taken.cancelled_by == manager
    assert first.status == S.OFFERED  # la plaça, al primer de la llista
    entry = AuditEntry.objects.filter(action=enrolment.STATUS_CHANGED, target_id=str(taken.pk))
    assert entry.filter(reason=REASON).exists()


def test_no_cancel_on_behalf_after_the_deadline(login_as, manager):
    outing, taken, _queue = full_with_queue(manager)
    Activity.objects.filter(pk=outing.pk).update(
        registration_closes_at=outing.registration_closes_at.replace(year=2020)
    )
    client = login_as(manager, AREA_ADMIN)
    assert client.get(manage(taken)).status_code == 404  # cap acció possible
    response = client.post(manage(taken), {"accio": "cancella", "motiu": REASON})
    assert response.status_code == 404
    taken.refresh_from_db()
    assert taken.status == S.PENDING_PAYMENT


# --- (b) «Les meves activitats»: la persona respon la plaça oferta -----------------------------


def offered_member(manager):
    outing, _taken, (first, *_rest) = full_with_queue(manager)
    free_one_place(outing)
    from apps.activities import waitlist

    return waitlist.offer_to(first, by=manager)


def answer(row):
    return reverse("activities:enrolment_offer", args=[row.pk])


def personal_client(login_as, person):
    from apps.accounts.models import Account
    from apps.accounts.security import AREA_PERSONAL

    account = Account.objects.get(person=person, kind=Account.Kind.PERSONAL)
    return login_as(account, AREA_PERSONAL)


def test_my_activities_shows_the_offer_and_the_member_accepts_it(login_as, manager):
    row = offered_member(manager)
    client = personal_client(login_as, row.person)
    page = text(client.get(reverse("activities:mine")))
    assert answer(row) in page and "Accepta la plaça" in page and "No la vull" in page
    response = client.post(answer(row), {"accio": "accepta"})
    assert response.status_code == 303 and response["Location"] == reverse("activities:mine")
    row.refresh_from_db()
    assert row.status == S.PENDING_PAYMENT and row.charge_id


def test_the_member_declines_and_the_place_goes_to_the_next(login_as, manager):
    row = offered_member(manager)
    following = enrolment.waitlist(row.activity).get(waitlist_position=1)
    client = personal_client(login_as, row.person)
    assert client.post(answer(row), {"accio": "rebutja"}).status_code == 303
    row.refresh_from_db()
    following.refresh_from_db()
    assert row.status == S.EXPIRED and following.status == S.OFFERED


def test_nobody_else_answers_my_offer(login_as, manager):
    row = offered_member(manager)
    other = a_member()
    from apps.accounts.security import AREA_PERSONAL

    client = login_as(other, AREA_PERSONAL)
    assert client.post(answer(row), {"accio": "accepta"}).status_code == 404
    assert "Accepta la plaça" not in text(client.get(reverse("activities:mine")))
    row.refresh_from_db()
    assert row.status == S.OFFERED


def test_an_unknown_answer_changes_nothing(login_as, manager):
    row = offered_member(manager)
    client = personal_client(login_as, row.person)
    assert client.post(answer(row), {"accio": "x"}).status_code == 404
    assert client.get(answer(row)).status_code == 405
    row.refresh_from_db()
    assert row.status == S.OFFERED
