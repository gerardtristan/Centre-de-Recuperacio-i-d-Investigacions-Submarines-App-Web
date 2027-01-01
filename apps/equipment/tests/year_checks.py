"""Centres i material del conjunt «any» (docs/guies/dades-demo-any-material.md, 3.4, 3.8 i 12).
Les executa `apps/core/tests/test_demo_year_full.py`, amb una sola càrrega per a totes les apps."""

import datetime
import re
from collections import Counter

from django.utils import timezone

from apps.activities.demo_year import course_sessions, missed
from apps.activities.models import Session
from apps.core import demo_year
from apps.core.demo_year import cents
from apps.core.models import AuditEntry, ImportBatch, Notice
from apps.equipment import handover, lists, places, rental_charges, typical
from apps.equipment.costs import activity_material_cost
from apps.equipment.demo_year import FROM_FILE, FULL_SET, type_named
from apps.equipment.models import (
    CentrePrice,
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

A = EquipmentAssignment
S = A.Status
I = EquipmentItem.Status  # noqa: E741
STATES = {"Disponible": I.AVAILABLE, "En revisió": I.IN_REVIEW, "Donada de baixa": I.RETIRED}


def _number(person) -> str:
    return person.split()[0]


def _done() -> dict:
    return {row["Codi"]: row for row in demo_year.table("10.1")}


def check_els_centres_i_les_tarifes(year):
    rates, details, prices, usual = demo_year.tables("3.4")
    centres = {centre.name: centre for centre in DiveCentre.objects.all()}
    assert {row["Centre"]: not row["Desactivat"] for row in details} == {
        name: centre.active for name, centre in centres.items()
    }
    written = {
        (r["Centre"], r["Concepte"], cents(r["Cost"]), year.day(r["Vigent des de"])) for r in rates
    }
    found = CentreRate.objects.values_list("centre__name", "label", "cost_cents", "valid_from")
    assert set(found) == written and len(found) == len(rates)
    # Cada versió nova substitueix l'anterior: una de viva per concepte i centre.
    concepts = {(row["Centre"], row["Concepte"]) for row in rates}
    assert CentreRate.objects.filter(superseded_by=None).count() == len(concepts)
    assert CentrePrice.objects.count() == len(prices)
    for row in usual:
        assert places.proposed_centre(year.get("place", row["Lloc"])) == centres[row["Centre"]], row
    # Cinc centres actius o més, tots inventats, amb la immersió i lloguer per a soci i no soci.
    active = [centre for centre in centres.values() if centre.active]
    assert len(active) >= 5 and all(name.endswith("(prova)") for name in centres)
    for centre in active:
        rates = centre.rates.filter(superseded_by=None)
        assert rates.filter(equipment_type=None).exists(), centre
        assert rates.exclude(equipment_type=None).exists(), centre
        assert all(0 < rate.member_price_cents < rate.non_member_price_cents for rate in rates)


def check_el_cost_i_el_preu_d_us(year):
    """Tots els tipus tenen cost, i cap preu no es cobra (P-1269)."""
    rows = demo_year.table("3.8")
    written = Counter((r["Tipus"], cents(r["Cost"]), year.day(r["Vigent des de"])) for r in rows)
    rates = UsageRate.objects.values_list(
        "equipment_type__name", "cost_per_day_cents", "valid_from"
    )
    assert Counter(rates) == written
    assert set(EquipmentType.objects.values_list("name", flat=True)) == {r["Tipus"] for r in rows}
    written = Counter(
        (r["Tipus"], cents(r["Preu soci"]), cents(r["Preu no soci"]), year.day(r["Vigent des de"]))
        for r in rows if r["Preu soci"]
    )  # fmt: skip
    prices = UsagePrice.objects.values_list(
        "equipment_type__name", "member_price_cents", "non_member_price_cents", "valid_from"
    )
    assert Counter(prices) == written
    assert not rental_charges.enabled()
    club = A.objects.filter(origin=A.Origin.CLUB)
    assert not club.filter(cost_cents=0).exists()
    assert not club.exclude(participant_price_cents=0).exists()
    assert not A.objects.exclude(charge=None).exists()


def check_l_inventari_es_el_de_la_taula(year):
    pieces, _new, wrong = demo_year.tables("12.1")
    items = {item.code: item for item in EquipmentItem.objects.select_related("type")}
    assert set(items) == {row["Codi"] for row in pieces}
    for row in pieces:
        item = items[row["Codi"]]
        due = f"{item.next_review_on:%d/%m/%Y}" if item.next_review_on else ""
        assert (item.type, due) == (type_named(row["Tipus"]), row["Propera revisió"][:10]), row
        assert item.status == STATES[row["Estat"].split(":")[0].split(" el ")[0]], row
        assert item.purchase_cost_cents == (cents(row["Cost"]) if row["Cost"] else None), row
        assert item.purchased_on == year.day(row["Compra"]), row
        assert item.litres == (int(row["Litres"]) if row["Litres"] else None), row
        if item.type.sizing == EquipmentType.Sizing.SIZE:
            assert item.size == row["Talla"], row
        elif row["Talla"] not in ("", "única"):  # els quilos d'uns ploms
            assert item.notes == f"{row['Talla'].capitalize()}.", row
        if "«" in row["Estat"] and item.status == I.RETIRED:
            assert item.retired_reason in row["Estat"], row
    batches = ImportBatch.objects.filter(kind=ImportBatch.Kind.EQUIPMENT)
    files = {row["Entra"] for row in pieces if row["Entra"].startswith(FROM_FILE)}
    assert Counter(batches.values_list("status", flat=True)) == {
        ImportBatch.Status.CONFIRMED: len(files), ImportBatch.Status.UNDONE: 1,
    }  # fmt: skip
    assert not {row["Codi"] for row in wrong} & set(items)


def check_les_revisions(year):
    kinds = {kind.label: kind for kind in EquipmentReview.Kind}
    results = {result.label: result for result in EquipmentReview.Result}
    written = Counter()
    for row in demo_year.table("12.2"):
        sent, done = (year.day(row[key]) if row[key] else None for key in ("Enviada", "Feta"))
        cost = cents(row["Cost"]) if row["Cost"] else None
        for code in row["Peces"].split(", "):
            result = results.get(row["Resultat"], "")
            written[code, kinds[row["Mena"]], sent, done, result, cost, row["Nota"]] += 1
    found = Counter(
        (row.item.code, row.kind, row.sent_on, row.done_on, row.result or "", row.cost_cents,
         row.notes)
        for row in EquipmentReview.objects.select_related("item")
    )  # fmt: skip
    assert found == written, f"de més {found - written}, falten {written - found}"
    keeper = year.get("admin", "material-demo")
    unread = Notice.objects.filter(account=keeper, read_at=None)
    assert unread.filter(title="Hi ha material per revisar").count() == 1


def check_els_lots(year):
    """Una assignació per peça i sessió; la de qui falta no es fa servir."""
    done, written = _done(), Counter()
    for row in demo_year.table("12.3"):
        code, count = row["Activitat"], len(row["Peces"].split(", "))
        ends = row["Com queda"]
        if ends.startswith("Preparada"):
            written[S.PLANNED if code not in done else S.CANCELLED] += count
        elif ends.startswith("Lliurada") or ends == "Sense tornar":
            written[S.DELIVERED] += count
        elif code in done:
            note = next(r["Nota"] for r in demo_year.table("10.2") if r["Codi"] == code)
            gone = f"No es presenta el {_number(row['Persona'])}" in note
            written[S.NOT_USED if gone else S.RETURNED] += count
        else:
            for day, _start, _end, kind, _place in course_sessions(code):
                if kind == Session.Kind.THEORY:
                    continue
                gone = missed(code, _number(row["Persona"]), f"{day:%d/%m/%Y}")
                if day > year.today:
                    written[S.PLANNED] += count
                else:
                    written[S.NOT_USED if gone else S.RETURNED] += count
    club = A.objects.filter(origin=A.Origin.CLUB)
    assert Counter(club.values_list("status", flat=True)) == written
    for row in club.filter(status=S.RETURNED):
        assert timezone.localdate(row.delivered_at) == timezone.localdate(row.returned_at), row


def check_el_que_no_ha_tornat(year):
    (row,) = [r for r in demo_year.table("12.3") if r["Com queda"] == "Sense tornar"]
    late = handover.unreturned(year.today)
    assert {found.item.code for found in late} == set(row["Peces"].split(", "))
    assert {found.enrolment.person for found in late} == {
        year.get("person", _number(row["Persona"]))
    }


def check_els_lloguers(year):
    sent = {row.activity_id: row.sent_at for row in RentalList.objects.all()}
    done, rows = _done(), demo_year.table("12.5")
    assert A.objects.filter(origin=A.Origin.RENTED).count() == len(rows)
    ahead = re.search(r"la llista s'envia (\d+) dies abans", demo_year.text("12.5"))[1]
    for row in rows:
        enrolment = year.get("enrolment", f"{row['Activitat']}/{_number(row['Persona'])}")
        found = A.objects.get(
            enrolment=enrolment, origin=A.Origin.RENTED,
            equipment_type=type_named(row["Material"]),
        )  # fmt: skip
        ends = row["Com queda"]
        if "ancel·lat" in ends or "ja no el vol" in ends:
            expected = S.CANCELLED
        elif ends == "No s'ha fet servir":
            expected = S.NOT_USED
        else:
            expected = S.PLANNED if row["Activitat"] not in done else S.RETURNED
        assert found.status == expected, (row, found.status)
        assert found.note.startswith(FULL_SET) == (row["Material"] == FULL_SET), row
        if row["Cost"]:
            assert found.cost_cents == cents(row["Cost"]), row
        if ends == "Sense llista":
            assert enrolment.activity_id not in sent, row
        else:
            waits = ends == "Llista per enviar"
            sent_at = sent[enrolment.activity_id]
            assert (sent_at is None) == waits, row
            if sent_at:
                told = re.match(r"Llista enviada el ([^;]+)", ends)
                before = enrolment.activity.starts_on - datetime.timedelta(days=int(ahead))
                expected = year.day(told[1]) if told else before
                assert timezone.localdate(sent_at) == expected, row


def check_el_cost_de_cada_activitat(year):
    """12.7: el que hi compta al marge. Les que no hi surten, zero."""
    written = {row["Activitat"]: row for row in demo_year.table("12.7")}
    for code in [*_done(), *(row["Codi"] for row in demo_year.table("9"))]:
        row = written.get(code, {"Material del club": "", "Lloguers": ""})
        cost = activity_material_cost(year.get("activity", code))
        assert (cost.club_use_cents, cost.rental_cost_estimated_cents) == (
            cents(row["Material del club"] or "0,00 €"), cents(row["Lloguers"] or "0,00 €"),
        ), (code, cost)  # fmt: skip


def check_les_llistes(year):
    rows, changes = demo_year.tables("12.4")
    for row in rows:
        made = year.get("equipment_list", row["Llista"])
        assert made.active == (not row["Arxivada"]), row
        names = {line.equipment_type.name for line in lists.effective_lines(made)}
        own = filter(None, [*row["Obligatori"].split(", "), *row["Opcional"].split(", ")])
        assert set(own) <= names, row
        for code in filter(None, row["Fitxes"].split(", ")):
            found = lists.default_lines(catalogue_entry=year.get("entry", code))
            assert {line.equipment_type.name for line in found} == names, code
    for row in changes:
        wanted = set()
        if row["Canvi"] != "Cap material":
            made = year.get("equipment_list", row["Canvi"])
            wanted = {line.equipment_type.pk for line in lists.effective_lines(made)}
        for code in row["Activitats"].split(", "):
            lines = typical.activity_lines(year.get("activity", code))
            kinds = {line.equipment_type.pk for line in lines}
            assert wanted <= kinds if wanted else not kinds, code


def check_que_porta_cadascu(year):
    """Qui té un lot o un lloguer l'havia demanat, i la resta porta el seu."""
    needed = EquipmentNeed.objects.filter(brings_own=False)
    for row in demo_year.table("12.6"):
        enrolment = year.get("enrolment", f"{row['Activitat']}/{_number(row['Persona'])}")
        mine = needed.filter(enrolment=enrolment)
        if row["Material"] != "Tot":
            mine = mine.filter(equipment_type__name=row["Material"])
        assert mine.exists(), row
        if size := row["Ara"].partition(", ")[2]:
            assert mine.get().size == size, row
        changed = AuditEntry.objects.filter(
            action="equipment.need_changed", target_id=str(enrolment.pk), field=row["Material"],
            old_value="el porta",
        )  # fmt: skip
        assert changed.exists() == row["Quan"].startswith("D"), row
    assert needed.filter(enough=True).exists()
    assert EquipmentNeed.objects.filter(brings_own=True).count() > needed.count()


def check_el_registre_porta_la_data_dels_fets(year):
    for row in demo_year.table("12.2"):
        if not row["Enviada"]:
            continue
        for code in row["Peces"].split(", "):
            entries = AuditEntry.objects.filter(
                target_type="equipment.equipmentitem", field="status", new_value="in_review",
                target_id=str(year.get("item", code).pk),
            )  # fmt: skip
            # Alguna ja hi era des que la van tornar amb una avaria, uns dies abans.
            waited = [year.day(row["Enviada"]) - timezone.localdate(e.created_at) for e in entries]
            assert any(0 <= days.days <= 7 for days in waited), (code, row)
