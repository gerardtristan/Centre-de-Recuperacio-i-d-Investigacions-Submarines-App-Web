"""Quotes, altes, canvis, baixes i llicències del conjunt «any» (docs/guies/dades-demo-any.md,
apartats 5, 6 i 8.2), amb una sola càrrega per a tot el fitxer. El que l'app fa diferent del
document (una regla seva) hi surt amb el motiu."""

import datetime
import re
from collections import Counter

import pytest
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts import demo_year as accounts_year
from apps.accounts.models import Account
from apps.activities.models import CertificationFiling, DiverCertification
from apps.core import demo_year
from apps.core.models import AuditEntry, Charge, Payment, Person, PrivateFile
from apps.licences import demo_year as licences_year
from apps.licences import demo_year_life as licences_life
from apps.licences.models import Licence
from apps.members import cards, fees
from apps.members import demo_year as members_year
from apps.members import demo_year_life as members_life
from apps.members.models import AnnualFee, Member, MemberRequest, PhysicalCardOrder
from apps.payments import demo_year as payments_year
from apps.payments.models import DirectDebitItem, DirectDebitRemittance, SepaMandate
from apps.treasury import demo_year as treasury_year

pytestmark = pytest.mark.django_db

TODAY = datetime.date(2026, 12, 22)
PASSWORD = "contrasenya-de-proves-1954"  # noqa: S105 (dada inventada de proves)
SECRET = "PROVESCRISNOESSECRETPROVESCRIS22"  # noqa: S105 gitleaks:allow (TOTP de prova)
S, R = Member.Status, MemberRequest.Status
APPS = (
    accounts_year, treasury_year, licences_year, members_year, members_life, licences_life,
    payments_year,
)  # fmt: skip


@pytest.fixture(scope="module")
def year(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock(), transaction.atomic():
        year = demo_year.Year(password=PASSWORD, totp_secret=SECRET, today=TODAY)
        for app in APPS:
            app.plan(year)
        year.run()
        yield year
        transaction.set_rollback(True)


def paid_by_month(kind) -> dict:
    """El que queda cobrat de debò, pel mes del pagament: sense els pagaments retornats."""
    totals = Counter()
    for payment in Payment.objects.filter(charge__kind=kind, cancellation=None):
        totals[f"{timezone.localdate(payment.created_at):%m/%Y}"] += payment.amount_cents
    return dict(totals)


def written_by_month(column) -> dict:
    rows = {
        r["Mes"]: demo_year.cents(r[column]) for r in demo_year.table("16.2") if "/" in r["Mes"]
    }
    return {month: cents for month, cents in rows.items() if cents}


def test_recomptes_de_socis_i_comptes(year):
    members = Member.objects.exclude(person=year.get("person", "305"))
    assert Counter(members.values_list("status", flat=True)) == {
        S.ACTIVE: 52,
        S.UNPAID: 1,
        S.LEFT: 3,
    }
    pending = year.get("member", "305")
    assert (pending.status, pending.member_number) == (S.PENDING, 157)
    assert Account.objects.filter(kind=Account.Kind.ADMIN).count() == 12
    guests = [row["Ref."] for row in demo_year.table("7")]
    assert len(guests) == 12
    assert not Member.objects.filter(person__in=[year.get("person", g) for g in guests]).exists()


def test_cada_soci_queda_com_a_la_taula(year):
    types = {"Ple dret": "full", "Simpatitzant": "supporter"}
    for row in demo_year.table("4"):
        member = Member.objects.select_related("type", "person").get(member_number=row["Núm."])
        person = member.person
        assert f"{person.first_name} {person.last_name}" == row["Nom i cognoms"]
        assert person.birth_date == members_year.birth(row)
        assert (person.phone, person.id_document_number, person.id_document_type) == (
            f"+34600000{row['Núm.']}", f"PROVA0{row['Núm.']}", "passport",
        )  # fmt: skip
        assert person.address == f"{row['Adreça']}, {row['CP i població']}"
        assert member.type.code == types[row["Tipus"]], row
        joined = datetime.date(2026, 4, 1) if row["Núm."] == "154" else year.day(row["Alta"])
        assert member.joined_on == joined, row
        # Carnet vigent, tret de les baixes.
        assert (cards.active_card(member) is None) == row["Estat a D"].startswith("Baixa"), row


def test_les_quotes_cobrades_mes_a_mes(year):
    written = written_by_month("Quotes")
    # L'app no cobra quota al 154, exempt per edat el 2026 (Q-002): 35 € menys.
    written["03/2026"] -= 3500
    collected = Counter(paid_by_month(Charge.Kind.FEE))
    supplement = AnnualFee.objects.get(kind=AnnualFee.Kind.TYPE_CHANGE_SUPPLEMENT)
    collected["05/2026"] -= supplement.charge.amount_cents  # la taula no el compta
    assert dict(collected) == written
    assert sum(written.values()) == 573000


def test_les_llicencies_cobrades_mes_a_mes(year):
    assert paid_by_month(Charge.Kind.LICENCE) == written_by_month("Llicències")


def test_les_remeses(year):
    remittances = DirectDebitRemittance.objects.all()
    assert {r.status for r in remittances} == {DirectDebitRemittance.Status.SETTLED}
    assert remittances.count() == 26  # una per dia de cobrament, amb el reintent del 131
    by_month = Counter()
    for remittance in remittances.exclude(collection_date=datetime.date(2026, 4, 13)):
        by_month[f"{remittance.collection_date:%m/%Y}"] += remittance.total_cents
    assert by_month == {r["Mes"]: demo_year.cents(r["Total"]) for r in demo_year.table("5.2")}
    returned = DirectDebitItem.objects.filter(status=DirectDebitItem.Status.RETURNED)
    assert sorted(
        (i.mandate.member.member_number, i.returned_on, i.return_reason_code) for i in returned
    ) == [
        (122, datetime.date(2026, 2, 16), "AM04"),
        (131, datetime.date(2026, 3, 24), "AM04"),
        (131, datetime.date(2026, 4, 13), "AM04"),
    ]
    mandates = Counter(SepaMandate.objects.values_list("member__member_number", "status"))
    assert mandates.pop((134, "revoked")) == 1
    numbers = {int(r["Núm."]) for r in demo_year.table("5") if r["Mètode"] == "Domiciliació"}
    # L-M05a-05: el d'un soci de baixa queda revocat el dia de la baixa (ENC-061).
    gone = {n for n in numbers if Member.objects.get(member_number=n).left_on}
    assert gone
    assert mandates == {(n, "revoked" if n in gone else "active"): 1 for n in numbers}
    for mandate in SepaMandate.objects.filter(revoked_reason="baixa"):
        assert timezone.localdate(mandate.revoked_at) == mandate.member.left_on


def test_les_properes_renovacions_surten_soles(year):
    due = {}
    for row in demo_year.table("5.1"):
        for number in row["Socis"].split(", "):
            due[int(number)] = year.day(row["Venciment"])
    found = {}
    for number in due:
        member = cards.load_member(Member.objects.get(member_number=number).pk)
        fee = AnnualFee.objects.filter(member=member, charge__status=Charge.Status.PENDING).first()
        found[number] = fee.due_on if fee else fees.next_fee_due(member)
    assert found == due
    # Pendents a D: les que vencen dins de 30 dies, la del 131 (impagat) i la del nou (157).
    pending = AnnualFee.objects.filter(charge__status=Charge.Status.PENDING)
    numbers = set(pending.values_list("member__member_number", flat=True))
    assert numbers == {105, 118, 131, 147, 157}


def test_les_altes_i_els_canvis(year):
    joins = MemberRequest.objects.filter(kind=MemberRequest.Kind.JOIN)
    assert Counter(joins.values_list("status", flat=True)) == {
        R.APPROVED: 17, R.PENDING: 3, R.REJECTED: 1,
    }  # fmt: skip
    nil = joins.get(person=year.get("person", "149"))
    assert (nil.guardian_last_name, nil.guardian_id_document_number) == (
        "Rovira Sants",
        "PROVA0249",
    )
    jana = joins.get(person=year.get("person", "303"))
    assert (jana.guardian_first_name, jana.guardian_phone) == ("Olga", "+34600000304")
    left = MemberRequest.objects.filter(kind=MemberRequest.Kind.LEAVE, status=R.APPROVED)
    assert sorted(left.values_list("member__member_number", "effective_on", "request_reason")) == [
        (121, datetime.date(2026, 3, 31), "Ja no viatjo per bussejar"),
        (133, datetime.date(2026, 9, 30), "Canvi de residència"),
        (143, datetime.date(2026, 8, 31), "No continuo amb el busseig"),
    ]
    assert all(leave.applied_at for leave in left)
    waiting = MemberRequest.objects.filter(status=R.PENDING).exclude(kind=MemberRequest.Kind.JOIN)
    assert set(waiting.values_list("kind", "member__member_number")) == {
        ("leave", 137), ("change_type", 153),
    }  # fmt: skip
    unpaid = year.get("member", "131").status_changes.get(to_status=S.UNPAID)
    assert unpaid.effective_on == datetime.date(2026, 5, 8)
    delivered = PhysicalCardOrder.objects.get().delivered_at
    assert timezone.localdate(delivered) == datetime.date(2026, 5, 28)
    export = PrivateFile.objects.get(owner=year.get("person", "120"))
    assert timezone.localdate(export.created_at) == datetime.date(2026, 4, 30)
    contact = AuditEntry.objects.filter(
        target_type="core.person", target_id=str(year.get("person", "128").pk),
        actor_account=year.get("account", "128"), field__in=("address", "phone"),
    )  # fmt: skip
    assert contact.count() == 2


def test_les_homologacions(year):
    done = CertificationFiling.objects.filter(status=CertificationFiling.Status.DONE)
    levels = done.values_list("person__member__member_number", "target_level__name")
    assert set(levels) == {(147, "B2E"), (148, "B1E")}
    waiting = CertificationFiling.objects.get(status=CertificationFiling.Status.REQUESTED)
    assert waiting.person == year.get("person", "156")
    origin = DiverCertification.objects.get(person=waiting.person)
    assert (origin.level.name, origin.is_verified) == ("Open Water Diver", True)


def test_les_llicencies_queden_com_a_la_taula(year):
    seen = Counter()
    for row in demo_year.table("8.2"):
        note = row["Estat o nota"]
        if note.startswith("Inclosa"):
            continue  # la dona l'app en tancar el curs
        until = year.day(row["Fins al"])
        if "365" in row["Tipus"]:
            until -= datetime.timedelta(days=1)  # l'app compta 365 dies amb el primer inclòs
        licence = Licence.objects.get(person=year.get("person", row["Núm."]), expires_on=until)
        expected = {
            "Activa": "active", "DECLARADA": "active", "Pagada, per tramitar": "paid",
            "Tramitada, esperant el número": "filed", "Demanada, pendent de pagar": "requested",
        }.get(re.split(r" des de|:", note)[0], "cancelled")  # fmt: skip
        assert (licence.status, licence.licence_type.name) == (expected, row["Tipus"]), row
        seen[expected] += 1
    assert seen == {"active": 42, "paid": 3, "filed": 1, "requested": 2, "cancelled": 1}
    first = Licence.objects.filter(expires_on=datetime.date(2025, 12, 31))
    assert set(first.values_list("origin", "status")) == {("external", "active")}
    levels = {r["Núm."] for r in demo_year.table("8.1") if int(r["Núm."]) <= 140}
    assert first.count() == len(levels)
    # La federació cobra les tramitades (16.3).
    filed = Licence.objects.exclude(filed_at=None)
    assert filed.aggregate(Sum("price_cents"))["price_cents__sum"] == 280000


def test_res_no_passa_abans_de_l_any_ni_despres_d_avui(year):
    dates = {timezone.localdate(d) for d in AuditEntry.objects.datetimes("created_at", "day")}
    assert min(dates) == demo_year.START
    assert max(dates) == TODAY
    assert not Person.objects.filter(created_at__date__gt=TODAY).exists()
