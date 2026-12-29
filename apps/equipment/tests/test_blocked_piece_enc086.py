"""ENC-086 (CA-M03-12; RN-M03-03): una peça de baixa, en revisió o amb la revisió vençuda abans de
l'últim dia no es lliura, i les seves assignacions que encara no han acabat surten marcades on el
responsable les veu. Només dades inventades."""

import datetime
import html
import threading
import time

import pytest
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Account, TotpDevice
from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity
from apps.activities.tests.test_attendance import enrolled
from apps.core.crypto import encrypt
from apps.core.models import AccountRole, AuditEntry, Person, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, handover, inventory, reviews
from apps.equipment.models import EquipmentAssignment
from conftest import CommittedDataTestCase, run_together

from .test_assignment_views import LIST, page
from .test_assignments import JUNE, jacket, keeper, manager, outing  # noqa: F401 (fixtures)
from .test_reviews import schedule, tank

pytestmark = pytest.mark.django_db
AFTER = JUNE + datetime.timedelta(days=60)
RETIRED, IN_REVIEW = "peça donada de baixa", "peça en revisió"
OVERDUE = "revisió vençuda abans de l'últim dia"
DELIVER = 'name="lliura"'


def _main(response):
    return html.unescape(main_of(response.content.decode()))


def _fail_the_review(item, by):
    review = schedule(item, by)
    reviews.close_review(review, done_on=JUNE, result="failed", by=by)


def _retire(item, by):  # també la peça perduda (L-M03-03)
    inventory.change_status(item, "retired", by=by, reason="Perduda (inventat).")


def _send_to_review(item, by):
    reviews.send_review(schedule(item, by), sent_on=JUNE, by=by)


def _expire(item, by):
    inventory.update_item(item, by=by, next_review_on=JUNE)  # l'activitat acaba l'endemà


CASES = [
    (_fail_the_review, RETIRED),
    (_retire, RETIRED),
    (_send_to_review, IN_REVIEW),
    (_expire, OVERDUE),
]


@pytest.mark.parametrize(("change", "why"), CASES)
def test_ca_m03_12_the_piece_is_marked_and_cannot_be_delivered(
    login_as,
    manager,  # noqa: F811
    keeper,  # noqa: F811
    change,
    why,
):
    activity, item = outing(manager), tank(keeper, AFTER)
    row = assignments.assign_club(enrolled(activity, "Ana"), item, by=keeper)
    mark = why[0].upper() + why[1:]
    client = login_as(keeper, AREA_ADMIN)
    cell = f"{page(activity)}?casella={row.enrolment_id}-{row.equipment_type_id}"  # ENC-150
    assert mark not in _main(client.get(page(activity)))
    assert DELIVER in _main(client.get(cell))
    assert "Material que no es pot lliurar" not in _main(client.get(LIST))

    change(item, keeper)

    assert mark in _main(client.get(page(activity)))
    after = _main(client.get(cell))
    assert mark in after and DELIVER not in after
    assert "No s'ha fet servir" in after  # la manera de tancar-la
    assert "Material que no es pot lliurar" in _main(client.get(LIST))
    # El servidor ho rebutja igual, i no en queda cap rastre com si s'hagués lliurat.
    response = client.post(page(activity), {"lliura": row.pk}, follow=True)
    assert f"No es pot lliurar: {why}." in _main(response)
    row.refresh_from_db()
    assert (row.status, row.delivered_at) == ("planned", None)
    assert not AuditEntry.objects.filter(action=handover.STATUS_CHANGED).exists()


def test_a_piece_back_from_the_review_can_be_delivered(manager, keeper):  # noqa: F811
    item = tank(keeper, AFTER)
    row = assignments.assign_club(enrolled(outing(manager)), item, by=keeper)
    review = schedule(item, keeper)
    reviews.send_review(review, sent_on=JUNE, by=keeper)
    with pytest.raises(ValidationError, match=IN_REVIEW):
        handover.deliver(row, by=keeper)
    reviews.close_review(review, done_on=JUNE, result="ok", next_review_on=AFTER, by=keeper)
    assert handover.deliver(row, by=keeper).status == "delivered"


def test_the_last_day_is_the_one_of_the_activity_now(manager, keeper):  # noqa: F811
    """Compten les dates d'ara de l'activitat, no els dies que té desats l'assignació."""
    activity, item = outing(manager), jacket(keeper)
    row = assignments.assign_club(enrolled(activity), item, by=keeper)
    _retire(item, keeper)
    moved = JUNE + datetime.timedelta(days=30)
    Activity.objects.filter(pk=activity.pk).update(starts_on=moved, ends_on=moved)
    late = datetime.datetime(2027, 7, 1, 10, tzinfo=datetime.UTC)
    with pytest.raises(ValidationError, match=RETIRED):
        handover.deliver(EquipmentAssignment.objects.get(pk=row.pk), by=keeper, now=late)


def test_what_was_delivered_before_can_be_written_down_later(manager, keeper):  # noqa: F811
    """Acabada l'activitat, apuntar un lliurament que ja es va fer no posa ningú en perill."""
    activity, item = outing(manager), jacket(keeper)
    row = assignments.assign_club(enrolled(activity), item, by=keeper)
    _retire(item, keeper)
    after = datetime.datetime(2027, 6, 16, 10, tzinfo=datetime.UTC)
    row = EquipmentAssignment.objects.get(pk=row.pk)
    assert assignments.blocked(row, JUNE + datetime.timedelta(days=1)) == RETIRED
    assert assignments.blocked(row, after.date()) == ""
    assert handover.deliver(row, by=keeper, now=after).status == "delivered"


def _committed_admin(role):
    person = Person.objects.create(first_name=str(role), origin="in_person")
    account = Account.objects.create_admin(person, f"{role}.simultani")
    TotpDevice.objects.create(
        account=account,
        secret_encrypted=encrypt("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"),
        confirmed_at=timezone.now(),
    )
    AccountRole.objects.create(admin_account=account, role=Role.objects.get(code=role))
    return account


class TestSimultaneous(CommittedDataTestCase):
    def test_a_delivery_waits_for_the_retirement_and_is_rejected(self):
        by_keeper = _committed_admin(Role.Code.EQUIPMENT_MANAGER)
        activity = outing(_committed_admin(Role.Code.COURSES_MANAGER))
        item = jacket(by_keeper)
        row = assignments.assign_club(enrolled(activity), item, by=by_keeper)
        retiring = threading.Event()

        def retire():
            with transaction.atomic():
                _retire(item, by_keeper)
                retiring.set()
                time.sleep(1)

        def deliver():
            retiring.wait(20)
            try:
                return handover.deliver(row, by=by_keeper).status
            except ValidationError as error:
                return error.messages[0]

        _, result = run_together([retire, deliver])
        assert RETIRED in result
        row.refresh_from_db()
        assert row.status == "planned"
