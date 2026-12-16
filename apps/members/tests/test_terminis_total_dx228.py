"""El total dels terminis és la quota més el recàrrec (T-DX-228; auditoria de disseny F15; P-991,
opció A). Abans, l'import total era un ajust a part (96 €) que no lligava amb la quota (90 €) ni
amb el recàrrec (0 €), i una quota d'un altre import no es podia pagar a terminis. L'interruptor
dels terminis continua apagat per defecte. Només dades inventades."""

from datetime import date

import pytest

from apps.core import audit
from apps.core.models import Setting
from apps.members import fees, instalments
from apps.members import settings as values
from apps.members.models import Member
from apps.members.tests.test_cards import make_member

pytestmark = pytest.mark.django_db


def set_value(key, value):
    Setting.objects.filter(key=key).update(initial_value=value)


def a_fee(amount_cents=9000):
    fee = fees.issue_annual_fee(
        make_member(status=Member.Status.PENDING),
        period=2027,
        due_on=date(2027, 1, 31),
        by=audit.system("proves"),
    )
    fee.charge.amount_cents = amount_cents
    fee.charge.save(update_fields=["amount_cents"])
    return fee


@pytest.fixture
def on():
    set_value(values.INSTALMENTS_ENABLED, True)
    set_value(values.INSTALMENTS_SURCHARGE, 600)


def test_the_switch_is_still_off_by_default():
    assert Setting.objects.get(key=values.INSTALMENTS_ENABLED).initial_value is False
    assert not instalments.can_choose(a_fee())


def test_the_total_is_the_fee_plus_the_surcharge(on):
    fee = a_fee(9000)
    amounts = [cents for cents, _due in instalments.schedule(fee, today=date(2027, 1, 1))]
    assert amounts == [3200, 3200, 3200] and sum(amounts) == 9000 + 600


def test_the_old_total_setting_no_longer_counts(on):
    set_value(values.INSTALMENTS_TOTAL, 12345)
    fee = a_fee(9000)
    assert instalments.can_choose(fee)
    assert sum(c for c, _d in instalments.schedule(fee, today=date(2027, 1, 1))) == 9600


def test_a_fee_of_another_amount_can_also_be_paid_in_instalments(on):
    fee = a_fee(7500)
    assert instalments.can_choose(fee)
    amounts = [cents for cents, _due in instalments.schedule(fee, today=date(2027, 1, 1))]
    assert amounts == [2700, 2700, 2700]
