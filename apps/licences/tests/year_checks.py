"""Llicències del conjunt «any» (docs/guies/dades-demo-any-llicencies.md, 3.7, 8.2 i 8.4 a
8.7). Les executa `apps/core/tests/test_demo_year_full.py`, amb una sola càrrega per a totes les
apps."""

import datetime
import re
from collections import Counter

from django.utils import timezone

from apps.core import business_settings, demo_year
from apps.core.models import Charge, ImportBatch, Payment
from apps.licences import services
from apps.licences.models import Licence, LicencePrice, LicenceReminder, LicenceType
from apps.members.demo_year import LAST_IMPORTED

S = Licence.Status
# El començament de «Estat o nota» i l'estat que queda desat.
STATES = {
    "Activa": S.ACTIVE, "DECLARADA": S.ACTIVE, "Demanada, pendent de pagar": S.REQUESTED,
    "Pagada, per tramitar": S.PAID, "Tramitada, esperant el número": S.FILED,
    "Demanada i anul·lada": S.CANCELLED,
}  # fmt: skip


def _own_rows():
    """Les de la taula 8.2, tret de les que dona l'app en tancar un curs."""
    return [r for r in demo_year.table("8.2") if not r["Estat o nota"].startswith("Inclosa")]


def _state(note) -> str:
    return next(state for start, state in STATES.items() if note.startswith(start))


def check_els_preus_de_llicencia(year):
    written = Counter(
        (row["Tipus"], demo_year.cents(row["Cost federació"]),
         demo_year.cents(row["Recàrrec no soci"]), year.day(row["Vigent des de"]))
        for row in demo_year.table("3.7")
    )  # fmt: skip
    assert written == Counter(
        LicencePrice.objects.values_list(
            "licence_type__name", "federation_cost_cents", "non_member_surcharge_cents",
            "valid_from",
        )
    )  # fmt: skip
    assert business_settings.get("licences.first_licence_type") == "Aficionat (any natural)"


def check_les_llicencies_queden_com_a_la_taula(year):
    for row in _own_rows():
        until = year.day(row["Fins al"])
        if "365" in row["Tipus"]:
            until -= datetime.timedelta(days=1)  # l'app compta 365 dies amb el primer inclòs
        licence = Licence.objects.exclude(refund_proposal__isnull=False).get(
            person=year.get("person", row["Núm."]), licence_type__name=row["Tipus"],
            expires_on=until,
        )  # fmt: skip
        assert (licence.status, licence.licence_type.name) == (
            _state(row["Estat o nota"]), row["Tipus"],
        ), row  # fmt: skip


def check_les_del_2024_son_declarades(year):
    first = Licence.objects.filter(
        expires_on=datetime.date(2024, 12, 31), person__member__member_number__lte=LAST_IMPORTED,
        origin=Licence.Origin.EXTERNAL,
    )  # fmt: skip
    assert set(first.values_list("status", flat=True)) == {"active"}
    levels = {r["Núm."] for r in demo_year.table("8.1") if int(r["Núm."]) <= LAST_IMPORTED}
    assert first.count() == len(levels)


def check_les_incloses_als_cursos(year):
    for row in demo_year.table("8.2"):
        if course := re.fullmatch(r"Inclosa al curs (\w\d\d)", row["Estat o nota"]):
            licence = Licence.objects.get(
                person=year.get("person", row["Núm."]), price_cents=0, charge=None,
                expires_on=year.day(row["Fins al"]), origin=Licence.Origin.CLUB,
            )  # fmt: skip
            assert licence.status == S.ACTIVE, (row, course)


def check_les_llicencies_cobrades_mes_a_mes(year):
    """El que es cobra cada mes és el preu de les que no queden per pagar."""
    written = Counter()
    for row in _own_rows():
        if row["Preu"] and _state(row["Estat o nota"]) not in (S.REQUESTED, S.CANCELLED):
            written[f"{year.day(row['Demanada']):%m/%Y}"] += demo_year.cents(row["Preu"])
    for row in demo_year.table("8.4") + demo_year.table("8.5"):
        if not row.get("Com queda", "").startswith("Demanada"):
            written[f"{year.day(row['Demanada']):%m/%Y}"] += demo_year.cents(row["Preu"])
    collected = Counter()
    for payment in Payment.objects.filter(charge__kind=Charge.Kind.LICENCE):
        collected[f"{timezone.localdate(payment.created_at):%m/%Y}"] += payment.amount_cents
    assert collected == written
    months = {row["Mes"]: demo_year.cents(row["Llicències"])
              for row in demo_year.table("16.2") if "/" in row["Mes"]}  # fmt: skip
    assert collected == {month: cents for month, cents in months.items() if cents}


def check_els_tipus_i_els_interruptors(year):
    for key in (services.NON_MEMBERS_ENABLED, services.DAY_ENABLED):
        assert business_settings.get(key) is True
    for row in demo_year.tables("3.7")[1]:
        kind = LicenceType.objects.get(name=row["Tipus"])
        assert kind.active == (row["Queda"] == "Actiu"), row


def check_les_dels_no_socis_i_les_d_un_dia(year):
    states = {
        "Activa": S.ACTIVE, "No tramitada": S.LAPSED, "Pagada": S.PAID, "Tramitada": S.FILED,
        "Demanada": S.REQUESTED,
    }  # fmt: skip
    for row in demo_year.table("8.4"):
        licence = year.get("licence", f"{row['Ref.']}/{row['Demanada']}")
        ends = row["Com queda"]
        expected = next(state for start, state in states.items() if ends.startswith(start))
        assert (licence.status, licence.price_cents, licence.price_kind) == (
            expected, demo_year.cents(row["Preu"]), "non_member",
        ), row  # fmt: skip
        if row["Per al dia"]:
            assert licence.starts_on == licence.expires_on == year.day(row["Per al dia"])
        assert f"{licence.person.first_name} {licence.person.last_name}" == row["Nom i cognoms"]
        if "devolució" in ends:
            status = "done" if "devolució feta" in ends else "proposed"
            assert licence.refund_proposal.status == status, row


def check_les_cancel_lades_i_la_devolucio(year):
    states = {"Feta": "done", "No feta": "rejected", "Per decidir": "proposed"}
    for row in demo_year.table("8.5"):
        licence = year.get("licence", f"{row['Núm.']}/{row['Demanada']}")
        assert (licence.status, licence.cancellation_reason) == (S.CANCELLED, row["Motiu"])
        proposal = licence.refund_proposal
        assert proposal.status == states[row["Devolució"].split(" el ")[0]], row


def check_les_que_venien_de_la_fitxa(year):
    """Passen al mòdul les del catàleg; en queda una sense data, una amb la data del soci, un
    registre d'un tipus desconegut i un d'afegit després de l'últim pas."""
    rows, steps = demo_year.tables("8.6")
    last = max(year.day(step["Dia"]) for step in steps)
    types = set(LicenceType.objects.values_list("name", flat=True))
    for row in rows:
        record = year.get("licence_record", row["Núm."])
        moved = Licence.objects.filter(m01_record_ref=record.pk).first()
        goes = row["Tipus"] in types and year.day(row["Des del"]) <= last
        assert (moved is not None) == goes, row
        if moved:
            until = year.day(row["Caduca"]) if row["Caduca"] else None
            waits = until is None or row["Com es confirma"] == "La diu el soci"
            assert (moved.expires_on, moved.expiry_confirmed) == (until, not waits), row
    batches = ImportBatch.objects.filter(kind=ImportBatch.Kind.LICENCES).order_by("pk")
    done = [step for step in steps if step["Què fa"] == "Passa"]
    assert len(batches) == len(done) and batches[0].status == ImportBatch.Status.UNDONE


def check_els_avisos_de_venciment(year):
    """Cada any que ha acabat, els tres trams; ningú que ja l'ha renovada no en rep cap més."""
    for number in range(demo_year.START.year, year.today.year):
        last = datetime.date(number, 12, 31)
        sent = LicenceReminder.objects.filter(licence__expires_on=last)
        assert set(sent.values_list("days_before", flat=True)) == {60, 30, 7}, number
    assert not LicenceReminder.objects.filter(licence__expiry_confirmed=False).exists()


def check_els_documents(year):
    for row in demo_year.table("8.7"):
        document = year.get("licence_document", row["Núm."])
        assert document.file and document.document_type.name == row["Tipus"], row
