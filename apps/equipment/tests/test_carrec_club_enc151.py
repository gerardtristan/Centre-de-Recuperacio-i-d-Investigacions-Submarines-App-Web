"""ENC-151 (a): el càrrec del material del club al participant, pel mateix camí que el lloguer i
darrere del mateix interruptor, apagat (RN-M03-11; P-1269). Només dades inventades."""

import datetime
import json
import re
from html import unescape

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import closing as activities_closing
from apps.activities import services
from apps.activities.models import Activity
from apps.activities.tests.test_attendance import enrolled, opened
from apps.core import privacy
from apps.core.models import AuditEntry, Charge, OutgoingEmail, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, bulk, handover, rental_charges
from apps.equipment.models import EquipmentAssignment, UsagePrice

from .test_assignments import JUNE, jacket, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_bloc_enc150 import NAMES, activity, bloc, need, shown, token, with_email  # noqa: F401
from .test_rental_charges import switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
DAY = datetime.timedelta(days=1)
UNPAID = "Hi ha 1 càrrec de material del club sense pagar."


def priced(member=771, general=993, valid_from=JUNE - 30 * DAY):
    """Uns imports que no surten enlloc més: dos dies són 15,42 € i 19,86 €."""
    return UsagePrice.objects.create(
        equipment_type=kind("Jaquet"), member_price_cents=member, non_member_price_cents=general,
        valid_from=valid_from,
    )  # fmt: skip


def lend(activity, keeper, name="Ana"):  # noqa: F811
    (who,) = need(activity, names=(name,))
    with_email(who, account=True)
    return assignments.assign_club(who, jacket(keeper), by=keeper)


# --- Criteri 1: apagat ---------------------------------------------------------------------------


def test_criterion_1_switched_off_no_charge_and_no_price_anywhere(login_as, keeper, activity):  # noqa: F811
    priced()
    assert rental_charges.enabled() is False  # d'inici, i a la demostració
    opened(activity, Activity.Status.OPEN)
    row = lend(activity, keeper)
    assert (row.charge, row.participant_price_cents) == (None, 0)
    assert not Charge.objects.exists() and not OutgoingEmail.objects.exists()
    assert "càrrec" not in " ".join(activities_closing.closing_blockers(activity))
    person = row.enrolment.person
    seen = [json.dumps(privacy.export_person(person), default=str)]
    client = login_as(Account.objects.get(person=person), AREA_PERSONAL)
    for url in (
        reverse("core:home"),
        reverse("activities:mine"),
        reverse("activities:public_detail", args=[activity.pk]),
    ):
        response = client.get(url, follow=True)
        assert response.status_code == 200
        seen.append(response.content.decode())
    assert "Jaquet" in seen[2]  # hi veu el material, sense cap preu
    for text in seen:
        assert not re.search(r"7,71|9,93|15,42|19,86|\b(771|993|1542|1986)\b", text)


def test_the_bulk_confirmation_switched_off_says_nobody_pays(login_as, keeper, activity):  # noqa: F811
    priced()
    need(activity, names=NAMES[:1])
    jacket(keeper)
    text = re.sub(r"\s+", " ", shown(login_as(keeper, AREA_ADMIN), bloc(activity, "club")))
    assert "Cap participant no ha de pagar res ni rep cap correu." in text
    assert "15,42" not in text and "Preu per al participant" not in text


# --- Criteri 2: encès i sense preu ---------------------------------------------------------------


@pytest.mark.parametrize("price", [None, (None, None), (0, 0)])
def test_criterion_2_without_a_price_there_is_no_charge(keeper, activity, switch_on, price):  # noqa: F811
    if price:
        priced(*price)
    row = lend(activity, keeper)
    assert row.charge is None and not Charge.objects.exists() and not OutgoingEmail.objects.exists()


# --- Criteri 3: encès i amb preu -----------------------------------------------------------------


def test_criterion_3_the_charge_has_the_price_of_the_first_day(keeper, activity, switch_on):  # noqa: F811
    priced(100, 100)
    priced(valid_from=JUNE)
    priced(9900, 9900, valid_from=JUNE + DAY)  # el segon dia
    row = lend(activity, keeper)
    charge = row.charge
    assert (charge.amount_cents, row.participant_price_cents) == (1542, 1542)
    assert (charge.kind, charge.status, charge.origin) == ("enrolment", "pending", "equipment")
    assert charge.concept == f"Material del club: Jaquet ({activity.title})"
    assert (charge.person, charge.department) == (row.enrolment.person, activity.department)
    email = OutgoingEmail.objects.get()
    assert "15,42" in email.body_text and "llogat" not in email.body_text
    entry = AuditEntry.objects.get(action=rental_charges.CHARGED)
    assert entry.details == {"charge": charge.pk, "amount_cents": 1542}


def test_it_blocks_closing_and_goes_when_the_piece_is_taken_back(keeper, activity, switch_on):  # noqa: F811
    priced()
    row = lend(activity, keeper)
    assert UNPAID in activities_closing.closing_blockers(activity)
    handover.cancel(row, by=keeper, reason="Ja no el necessita (inventat).")
    row.charge.refresh_from_db()
    assert row.charge.status == "cancelled"
    assert UNPAID not in activities_closing.closing_blockers(activity)


def test_new_dates_keep_the_charge_and_say_so(manager, keeper, activity, switch_on):  # noqa: F811
    priced()
    row = lend(activity, keeper)
    services.update_activity(activity, by=manager, ends_on=activity.ends_on + DAY)
    row.refresh_from_db()
    assert (row.charge.amount_cents, row.participant_price_cents) == (1542, 1542)
    (notice,) = activity.date_notices
    assert "Cal revisar 1 peça del club que es cobra" in notice


def test_a_piece_left_without_days_says_its_charge_too(manager, keeper, activity, switch_on):  # noqa: F811
    priced()
    row, later = lend(activity, keeper), outing(manager, JUNE + 7 * DAY)
    assignments.assign_club(enrolled(later), row.item, by=keeper)
    services.update_activity(activity, by=manager, starts_on=later.starts_on, ends_on=later.ends_on)
    row.refresh_from_db()
    row.charge.refresh_from_db()
    assert row.period.isempty and row.charge.status == "pending"  # cap càrrec no s'anul·la sol
    again, charge = activity.date_notices
    assert "Cal tornar a assignar 1 peça del club" in again
    assert "Cal revisar el càrrec de 1 peça" in charge and "encara es cobra" in charge


def test_the_bulk_confirmation_says_the_charges_and_makes_them(
    login_as,
    keeper,  # noqa: F811
    activity,  # noqa: F811
    switch_on,  # noqa: F811
):
    priced()
    ana, biel = need(activity, names=NAMES[:2])
    with_email(ana, account=True)
    jacket(keeper), jacket(keeper)
    client, url = login_as(keeper, AREA_ADMIN), bloc(activity, "club")
    html = shown(client, url)
    text = re.sub(r"\s+", " ", html)
    assert "Es crearan 2 càrrecs" in text and "excepte qui no té correu: Biel Prova." in text
    assert "15,42" in text
    before = token(html)
    UsagePrice.objects.update(member_price_cents=800)  # mentrestant, un altre preu
    assert "Mentrestant" in client.post(url, {"pla": before}).content.decode()
    assert not Charge.objects.exists()
    assert client.post(url, {"pla": token(shown(client, url))}).status_code == 303
    rows = EquipmentAssignment.objects.all()
    assert {(r.charge.person, r.charge.amount_cents) for r in rows} == {
        (ana.person, 1600), (biel.person, 1600),
    }  # fmt: skip
    assert OutgoingEmail.objects.get().person == ana.person


def test_the_price_of_a_charged_piece_needs_c4(login_as, keeper, activity, switch_on):  # noqa: F811
    priced()
    row = lend(activity, keeper)
    client = login_as(keeper, AREA_ADMIN)
    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    cell = f"{url}?casella={row.enrolment_id}-{row.equipment_type_id}"
    assert "15,42" in shown(client, cell)
    RolePermission.objects.filter(permission_code="equipment.field.participant_price").delete()
    assert "15,42" not in shown(client, cell)


def test_one_assignment_says_its_charge_before_making_it(login_as, keeper, activity, switch_on):  # noqa: F811
    priced()
    (who,) = need(activity, names=("Ana",))  # sense correu
    item, other = jacket(keeper), jacket(keeper)
    client = login_as(keeper, AREA_ADMIN)
    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    cell = f"{url}?casella={who.pk}-{item.type_id}"
    data = {"inscripcio": who.pk, "tipus": item.type_id, "origen": "club", "peca": item.pk}

    def ask(**extra):
        html = client.post(cell, {**data, **extra}).content.decode()
        return unescape(main_of(html))

    html = ask()
    assert "Es crearà un càrrec de 15,42" in html and "No té correu" in html
    assert "Assigna i crea el càrrec" in html
    said = re.search(r'name="carrec" value="(\w+)"', html).group(1)
    assert "15,42" in ask(carrec="un altre")
    assert not EquipmentAssignment.objects.exists() and not Charge.objects.exists()
    priced(900, 900, valid_from=JUNE)  # mentrestant, un altre preu: es torna a dir
    html = ask(carrec=said)
    assert "Es crearà un càrrec de 18,00" in html and not Charge.objects.exists()
    with_email(who)
    RolePermission.objects.filter(permission_code="equipment.field.participant_price").delete()
    html = ask()
    assert "Es crearà un càrrec a nom de" in html and "18,00" not in html
    assert "En rebrà l'avís" in html and "1800" not in html
    said = re.search(r'name="carrec" value="(\w+)"', html).group(1)
    assert client.post(cell, {**data, "carrec": said}).status_code == 303
    assert Charge.objects.get().amount_cents == 1800
    # Sense preu, o amb material propi, res a dir. També a la pàgina, sense obrir cap casella.
    assert client.post(url, {**data, "origen": "own", "peca": ""}).status_code == 303
    UsagePrice.objects.all().delete()
    assert client.post(url, {**data, "peca": other.pk}).status_code == 303
    assert Charge.objects.count() == 1


def test_switched_off_one_assignment_says_nothing(login_as, keeper, activity):  # noqa: F811
    priced()
    (who,) = need(activity, names=("Ana",))
    item = jacket(keeper)
    client = login_as(keeper, AREA_ADMIN)
    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    data = {"inscripcio": who.pk, "tipus": item.type_id, "origen": "club", "peca": item.pk}
    assert client.post(url, data).status_code == 303 and not Charge.objects.exists()


def test_turning_it_on_later_charges_nobody_by_surprise(keeper, activity, monkeypatch):  # noqa: F811
    priced()
    row = lend(activity, keeper)
    monkeypatch.setattr(rental_charges, "enabled", lambda: True)
    handover.deliver(row, by=keeper, now=timezone.now())
    row.refresh_from_db()
    assert row.charge is None and not Charge.objects.exists()
    assert bulk.plan(activity, bulk.CLUB).lines == []
