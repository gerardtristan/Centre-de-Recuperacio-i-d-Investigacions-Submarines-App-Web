"""ENC-180 (c), P-1357 B (RN-M03-11): en assignar en bloc, cada cosa és un càrrec i un convidat
sense compte rep un sol correu amb tots els enllaços. Els càrrecs, encesos només dins de la prova.
Només dades inventades."""

import re

import pytest

from apps.activities import guests
from apps.activities.tests.test_attendance import enrolled
from apps.activities.tests.test_convidats_menors_enc025 import CHILD, GUARDIAN, TO
from apps.core import guest_links
from apps.core.models import AuditEntry, Charge, GuestLink, OutgoingEmail
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import bulk, rental_charges
from apps.equipment.models import EquipmentAssignment

from .test_assignments import jacket, keeper, manager  # noqa: F401 (fixtures)
from .test_bloc_enc150 import activity, centre, with_email  # noqa: F401 (fixtures)
from .test_graella_enc150 import asks, says
from .test_rental_charges import switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db


@pytest.fixture
def guest(activity):  # noqa: F811
    """Necessita dos jaquets de 12,00 €."""
    asks(activity, "Jaquet", quantity=2)
    who = enrolled(activity, "Biel")
    says(who, size="M")
    with_email(who)
    return who


def assign_all(activity, keeper):  # noqa: F811
    now = bulk.plan(activity, bulk.CENTRE)
    return bulk.confirm(activity, bulk.CENTRE, now.token, by=keeper)


def test_one_email_with_a_link_for_each_thing(activity, guest, keeper, centre, switch_on):  # noqa: F811
    assert assign_all(activity, keeper) == 2
    rows = EquipmentAssignment.objects.all()
    assert len({row.charge_id for row in rows}) == 2
    email = OutgoingEmail.objects.get()
    assert (email.template, email.person) == (rental_charges.GUEST_TEMPLATE, guest.person)
    assert "tens material reservat (2 × Jaquet)" in email.body_text and "24,00" in email.body_text
    tokens = re.findall(r"/convidat/([\w-]+)/", email.body_text)
    assert [guest_links.resolve(token).charge_id for token in tokens] == [
        row.charge_id for row in rows.order_by("charge")
    ]
    recorded = str(list(AuditEntry.objects.values()))
    assert not any(token in recorded for token in tokens)


def test_a_child_gets_it_at_the_guardians(
    activity,  # noqa: F811
    guest,
    manager,  # noqa: F811
    keeper,  # noqa: F811
    centre,  # noqa: F811
    switch_on,  # noqa: F811
):
    guest.person.birth_date = CHILD
    guest.person.save(update_fields=["birth_date"])
    guests.record_guardian(guest, GUARDIAN, by=manager)
    before = OutgoingEmail.objects.count()
    assign_all(activity, keeper)
    assert OutgoingEmail.objects.count() == before + 1
    assert OutgoingEmail.objects.latest("pk").to_address == TO


def test_switched_off_no_charge_and_no_email(activity, guest, keeper, centre):  # noqa: F811
    assert rental_charges.enabled() is False
    assert assign_all(activity, keeper) == 2
    for model in (Charge, GuestLink, OutgoingEmail):
        assert not model.objects.exists()
