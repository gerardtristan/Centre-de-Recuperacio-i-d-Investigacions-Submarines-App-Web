"""Centres i material del conjunt «any» (docs/guies/dades-demo-any.md, 3.4 i 12), amb una
sola càrrega per a tot el fitxer."""

import datetime
from collections import Counter

import pytest
from django.db import transaction
from django.utils import timezone

from apps.activities import demo_year as activities_year
from apps.activities import demo_year_outings as outings_year
from apps.activities.models import OutingType
from apps.activities.tests.test_demo_year import APPS, PASSWORD, SECRET, TODAY
from apps.core import demo_year
from apps.core.models import AuditEntry, Notice
from apps.equipment import demo_year as equipment_year
from apps.equipment import handover, lists, rental_charges
from apps.equipment.costs import activity_material_cost
from apps.equipment.models import (
    CentreRate,
    DiveCentre,
    EquipmentAssignment,
    EquipmentItem,
    EquipmentNeed,
    EquipmentReview,
    EquipmentType,
    RentalList,
    UsagePrice,
    UsageRate,
)
from apps.margins import demo_year as margins_year
from apps.margins.models import MarginSnapshot

pytestmark = pytest.mark.django_db
A = EquipmentAssignment.Status
STATES = {"Disponible": "available", "En revisió": "in_review", "Donada de baixa": "retired"}


@pytest.fixture(scope="module")
def year(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock(), transaction.atomic():
        year = demo_year.Year(password=PASSWORD, totp_secret=SECRET, today=TODAY)
        for app in (*APPS, outings_year, equipment_year):
            app.plan(year)
        margins_year.plan_closings(year, activities_year, outings_year)
        year.run()
        yield year
        transaction.set_rollback(True)


def test_els_centres_i_les_tarifes_amb_data_de_vigencia(year):
    assert DiveCentre.objects.count() == 2
    boat = CentreRate.objects.filter(
        centre=year.get("centre", "Centre de busseig de Palamós (prova)"),
        label="Immersió amb vaixell i ampolla",
    ).order_by("valid_from")
    assert [(r.valid_from.year, r.valid_from.month, r.cost_cents) for r in boat] == [
        (2025, 1, 2800), (2025, 9, 3000),
    ]  # fmt: skip
    assert boat[0].superseded_by == boat[1]
    assert CentreRate.objects.count() == 7


def test_les_77_peces_com_a_la_taula(year):
    items = {item.code: item for item in EquipmentItem.objects.select_related("type")}
    rows = demo_year.table("12.1")
    assert len(items) == len(rows) == 77
    for row in rows:
        item = items[row["Codi"]]
        due = item.next_review_on.strftime("%d/%m/%Y") if item.next_review_on else ""
        assert (item.type.name, due) == (row["Tipus"], row["Propera revisió"][:10]), item.code
        assert item.status == STATES[row["Estat"].split(":")[0]], item.code
        assert item.purchase_cost_cents == demo_year.cents(row["Cost"])
    assert items["PLO-06"].retired_reason == "Cinturó trencat"
    assert (items["PLO-01"].notes, items["NEO-08"].size, items["AMQ-01"].litres) == (
        "Joc 6 kg.", "XL", 15,
    )  # fmt: skip


def test_les_revisions(year):
    done = EquipmentReview.objects.filter(result="ok")
    assert Counter(done.values_list("kind", "done_on")) == {
        ("visual_inspection", datetime.date(2025, 9, 9)): 6,
        ("regulator_service", datetime.date(2025, 11, 20)): 6,
        ("regulator_service", datetime.date(2026, 11, 18)): 4,
    }
    assert sum(row.cost_cents or 0 for row in done) == 6 * 4500
    away = EquipmentReview.objects.filter(done_on=None).order_by("sent_on")
    assert [(row.item.code, row.sent_on.day, row.notes) for row in away] == [
        ("REG-06", 18, "Pèrdua a la segona etapa"), ("AMP-04", 1, ""),
    ]  # fmt: skip
    keeper = year.get("admin", "material-demo")
    assert Notice.objects.filter(account=keeper, read_at=None).count() == 1


def test_els_lots_tornen_el_mateix_dia_i_la_132_no_ha_tornat_dues_peces(year):
    club = EquipmentAssignment.objects.filter(origin="club")
    # Nou sessions de pràctica a cada curs, cinc lots de quatre peces, i vuit lots a les sortides.
    assert club.count() == 2 * 9 * 5 * 4 + 8 * 4 + 2
    # Els dies de pràctica que falten: el 143, un; el 151, dos.
    assert Counter(club.values_list("status", flat=True)) == {
        A.RETURNED: 392 - 3 * 4, A.NOT_USED: 3 * 4, A.DELIVERED: 2,
    }  # fmt: skip
    for row in club.filter(status=A.RETURNED):
        assert timezone.localdate(row.delivered_at) == timezone.localdate(row.returned_at)
    late = handover.unreturned(TODAY)
    assert {row.item.code for row in late} == {"NEO-06", "ORD-02"}
    assert {row.enrolment.person for row in late} == {year.get("person", "132")}


def test_el_lloguer_al_centre_i_l_equip_propi(year):
    rented = EquipmentAssignment.objects.filter(origin="rented")
    assert [(r.cost_cents, r.participant_price_cents, r.status, r.charge) for r in rented] == [
        (2200, 2500, A.RETURNED, None)
    ] * 4
    sent = {row.activity: timezone.localdate(row.sent_at) for row in RentalList.objects.all()}
    assert sent == {
        year.get("activity", "S12"): datetime.date(2026, 4, 29),
        year.get("activity", "S21"): datetime.date(2026, 8, 19),
    }
    # Encara sense les despeses de l'apartat 13.2: 304 € cobrats menys els dos lloguers.
    margin = MarginSnapshot.objects.get(activity=year.get("activity", "S12"))
    assert margin.margin_cents == 30400 - 2 * 2200
    own = EquipmentNeed.objects.filter(brings_own=True)
    dive = own.filter(enrolment__activity=year.get("activity", "S11"))
    assert dive.values("enrolment").distinct().count() == 8 - 2
    assert not EquipmentNeed.objects.filter(brings_own=False).exists()


def test_el_cost_i_el_preu_d_us_i_cap_carrec(year):
    """3.8: tots els tipus tenen cost, i els preus no es cobren (P-1269)."""
    assert UsageRate.objects.count() == EquipmentType.objects.count() == 14
    assert UsagePrice.objects.count() == 11 and not rental_charges.enabled()
    club = EquipmentAssignment.objects.filter(origin="club")
    assert not club.filter(cost_cents=0).exists()
    used = {
        code: activity_material_cost(year.get("activity", code)).club_use_cents
        for code in ("C01", "C04", "S11", "S20", "S24", "S28", "S29")
    }
    assert used == {
        "C01": 37400, "C04": 36550, "S11": 1700, "S20": 1700, "S24": 1700, "S28": 1700, "S29": 500,
    }  # fmt: skip
    assert not club.exclude(charge=None, participant_price_cents=0).exists()


def test_el_material_tipic(year):
    pool = lists.default_lines(catalogue_entry=year.get("entry", "BATEIG"))
    sea = lists.default_lines(outing_type=OutingType.objects.get(name="Sortida de busseig"))
    assert (len(pool), len(sea)) == (8, 9)


def test_el_registre_porta_la_data_dels_fets(year):
    regulator = year.get("item", "REG-06")
    entries = AuditEntry.objects.filter(
        target_type="equipment.equipmentitem", target_id=str(regulator.pk), field="status"
    )
    assert [(timezone.localdate(e.created_at), e.new_value) for e in entries] == [
        (datetime.date(2026, 11, 18), "in_review")
    ]
