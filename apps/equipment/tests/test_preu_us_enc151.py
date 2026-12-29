"""ENC-151 (a): el preu d'ús del material del club per al participant, amb versions (RN-M03-11,
RN-AJ-04). Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Enrolment
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.core.models import AuditEntry, OutgoingEmail, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, usage_rates
from apps.equipment.models import EquipmentType, UsagePrice, UsageRate

from .test_assignments import JUNE, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_usage_rates import treasurer  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
DAY = datetime.timedelta(days=1)
TODAY = JUNE - 30 * DAY
RATES = reverse("administration:equipment_usage_rates")


def price(by, member, general, valid_from=TODAY, note="Preu inventat."):
    return usage_rates.set_price(
        kind("Jaquet"), member_price_cents=member, non_member_price_cents=general,
        valid_from=valid_from, note=note, by=by, today=TODAY,
    )  # fmt: skip


def shown(on):
    row = usage_rates.price_on(kind("Jaquet"), on)
    return row and (row.member_price_cents, row.non_member_price_cents)


# --- Versions ------------------------------------------------------------------------------------


def test_a_version_has_a_date_a_note_a_log_and_a_notice(treasurer):  # noqa: F811
    price(treasurer, 300, 450)
    later = price(treasurer, 350, 500, valid_from=JUNE)
    assert (shown(TODAY - DAY), shown(JUNE - DAY), shown(JUNE)) == (None, (300, 450), (350, 500))
    entries = AuditEntry.objects.filter(action=usage_rates.PRICE_CHANGED, target_id=str(later.pk))
    assert {(e.field, e.old_value, e.new_value, e.reason) for e in entries} == {
        ("member_price_cents", 300, 350, "Preu inventat."),
        ("non_member_price_cents", 450, 500, "Preu inventat."),
    }
    assert {e.details["type"] for e in entries} == {"Jaquet"}
    mail = OutgoingEmail.objects.filter(to_address="tresor@example.org").latest("pk")
    assert "3,00\xa0€ de soci / 4,50\xa0€ de no soci" in mail.body_text
    assert "3,50\xa0€ de soci / 5,00\xa0€ de no soci" in mail.body_text


def test_no_price_is_not_a_price_of_zero(treasurer):  # noqa: F811
    assert shown(TODAY) is None
    price(treasurer, 0, 0)
    assert shown(TODAY) == (0, 0)
    price(treasurer, None, None, valid_from=JUNE)  # se li treu el preu
    assert shown(JUNE - DAY) == (0, 0) and shown(JUNE) is None


def test_taking_away_a_price_there_is_not_saves_nothing(treasurer):  # noqa: F811
    with pytest.raises(ValidationError, match="no té cap preu"):
        price(treasurer, None, None)
    price(treasurer, 300, 450, valid_from=JUNE)
    price(treasurer, None, None, valid_from=JUNE + DAY)
    sent = OutgoingEmail.objects.count()
    with pytest.raises(ValidationError, match="no té cap preu"):  # ja l'hi havien tret
        price(treasurer, None, None, valid_from=JUNE + 2 * DAY)
    assert UsagePrice.objects.count() == 2 and OutgoingEmail.objects.count() == sent


def test_what_is_rejected(treasurer, keeper):  # noqa: F811
    price(treasurer, 300, 450)
    for args, kwargs in (
        ((-1, 100), {"valid_from": JUNE}),
        ((100, None), {"valid_from": JUNE}),
        ((None, 100), {"valid_from": JUNE}),
        ((100, 100), {"valid_from": TODAY - DAY}),
        ((100, 100), {"valid_from": JUNE, "note": " "}),
        ((100, 100), {}),  # aquell dia ja en comença un
    ):
        with pytest.raises(ValidationError):
            price(treasurer, *args, **kwargs)
    with pytest.raises(Http404):
        price(keeper, 100, 100, valid_from=JUNE)
    with pytest.raises(IntegrityError), transaction.atomic():  # també a la base de dades
        UsagePrice.objects.create(
            equipment_type=kind("Jaquet"), member_price_cents=1, valid_from=JUNE
        )
    assert UsagePrice.objects.count() == 1


# --- El preu d'una assignació (criteri 3) --------------------------------------------------------


def test_the_price_is_the_enrolment_one_by_the_days(treasurer, manager):  # noqa: F811
    activity = outing(manager)  # dos dies
    member, other = enrolled(activity), enrolled(activity, "B")
    Enrolment.objects.filter(pk=member.pk).update(price_kind=Enrolment.PriceKind.MEMBER)
    Enrolment.objects.filter(pk=other.pk).update(price_kind=Enrolment.PriceKind.NON_MEMBER)
    member.refresh_from_db()
    other.refresh_from_db()
    assert assignments.club_price(member, kind("Jaquet")) is None
    price(treasurer, 300, 450)
    assert assignments.club_price(member, kind("Jaquet")) == 600
    assert assignments.club_price(other, kind("Jaquet")) == 900
    price(treasurer, 0, 0, valid_from=TODAY + DAY)
    assert assignments.club_price(other, kind("Jaquet")) == 0


def test_the_version_is_the_one_of_the_first_day_of_the_activity(treasurer, manager):  # noqa: F811
    activity = outing(manager)
    enrolment = enrolled(activity)
    price(treasurer, 100, 100, valid_from=activity.starts_on - DAY)
    price(treasurer, 700, 700, valid_from=activity.starts_on + DAY)  # el segon dia
    assert assignments.club_price(enrolment, kind("Jaquet")) == 200
    session = a_session(manager, activity, activity.starts_on + DAY)
    assert assignments.club_price(enrolment, kind("Jaquet"), session) == 100
    price(treasurer, 300, 300, valid_from=activity.starts_on)  # el mateix dia, sí
    assert assignments.club_price(enrolment, kind("Jaquet")) == 600


# --- La pantalla ---------------------------------------------------------------------------------


def sent(client, **data):
    base = {"tipus": kind("Jaquet").pk, "des_de": timezone.localdate(), "nota": "Prova"}
    return main_of(client.post(RATES, base | data, follow=True).content.decode())


def test_the_treasurer_sets_the_cost_and_the_price_at_once(login_as, treasurer):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    html = main_of(client.get(RATES).content.decode())
    assert "Sense preu" in html and "ni els veu cap participant" in html
    assert html.count("boto-principal") == 1
    html = sent(client, cost="1,25", preu_soci="3", preu_general="4,50")
    assert "Canvi desat." in html and "3,00\xa0€" in html and "4,50\xa0€" in html
    assert UsageRate.objects.get().cost_per_day_cents == 125
    tomorrow = timezone.localdate() + DAY
    html = sent(client, preu_soci="0", preu_general="0", des_de=tomorrow)
    assert "Preu: Gratuït de soci i Gratuït de no soci des del" in html
    html = sent(client, sense_preu="on", des_de=tomorrow + DAY)
    assert UsagePrice.objects.count() == 3 and UsageRate.objects.count() == 1


def test_no_cost_is_not_a_cost_of_zero(login_as, treasurer):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    kinds = client.get(RATES).content.decode().count("Sense cost")
    assert kinds == EquipmentType.objects.filter(active=True).count()
    html = sent(client, cost="0")
    assert html.count("Sense cost") == kinds - 1 and "0,00\xa0€" in html


def test_a_half_written_change_saves_nothing(login_as, treasurer):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    assert "Calen els dos preus" in sent(client, cost="1", preu_soci="3")
    assert "Calen els dos preus" in sent(client, preu_general="3")
    assert "Escriu el cost, els preus" in sent(client)
    assert "O li treus el preu" in sent(client, sense_preu="on", preu_soci="3", preu_general="3")
    UsagePrice.objects.create(equipment_type=kind("Jaquet"), valid_from=timezone.localdate())
    html = sent(client, cost="1", preu_soci="3", preu_general="3")
    assert "ja té un preu d&#x27;ús que comença aquell dia" in html
    assert not UsageRate.objects.exists() and UsagePrice.objects.count() == 1


def test_the_keeper_only_reads_the_prices(login_as, keeper):  # noqa: F811
    client = login_as(keeper, AREA_ADMIN)
    assert "Desa el canvi" not in main_of(client.get(RATES).content.decode())
    data = {"tipus": kind("Jaquet").pk, "preu_soci": "3", "preu_general": "3",
            "des_de": timezone.localdate(), "nota": "Prova"}  # fmt: skip
    assert client.post(RATES, data).status_code == 404 and not UsagePrice.objects.exists()
