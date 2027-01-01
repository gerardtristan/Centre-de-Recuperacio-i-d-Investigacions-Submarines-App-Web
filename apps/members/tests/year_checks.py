"""Persones, comptes, altes, baixes i quotes del conjunt «any» (docs/guies/dades-demo-any.md,
apartats 4 a 7 i 16.1). Les executa `apps/core/tests/test_demo_year_full.py`, amb una sola
càrrega per a totes les apps."""

import datetime
from collections import Counter

from django.utils import timezone

from apps.accounts.models import Account
from apps.activities.models import CertificationFiling, DiverCertification
from apps.core import consents, demo_year
from apps.core.models import AuditEntry, Charge, ErasureRequest, Payment, Person, PrivateFile
from apps.members import cards, fees
from apps.members import demo_year as members_year
from apps.members.models import AnnualFee, Member, MemberRequest, PhysicalCardOrder

S, R = Member.Status, MemberRequest.Status
TYPES = {"Ple dret": "full", "Simpatitzant": "supporter"}
STATUS = {"Actiu": S.ACTIVE, "Impagat": S.UNPAID, "Baixa": S.LEFT}
METHODS = {
    "Domiciliació": "direct_debit", "Targeta": "card", "Bizum": "bizum",
    "Transferència": "transfer", "Manual": "manual",
}  # fmt: skip


def _numbered():
    """Les fitxes de la taula 4: sense els pendents, que són a la 6.3."""
    return Member.objects.filter(member_number__in=[r["Núm."] for r in demo_year.table("4")])


def _managed(action):
    """Les files de «Altres gestions» (6.6) d'una gestió: {número: fila}."""
    rows = [row for row in demo_year.table("6.6") if row["Gestió"] == action]
    return {members_year.code_of(row["Qui"]): row for row in rows}


def check_cada_soci_queda_com_a_la_taula(year):
    corrected, revoked = _managed("Data d'alta corregida"), _managed("Carnet revocat")
    cleared, renewed = _managed("Correu esborrat"), _managed("Carnet nou")
    for row in demo_year.table("4"):
        member = Member.objects.select_related("type", "person").get(member_number=row["Núm."])
        person = member.person
        number = row["Núm."].zfill(3)
        assert f"{person.first_name} {person.last_name}" == row["Nom i cognoms"]
        assert person.birth_date == members_year.birth(row), row
        assert (person.phone, person.id_document_number, person.id_document_type) == (
            f"+34600000{number}", f"PROVA0{number}", "passport",
        )  # fmt: skip
        assert person.address == f"{row['Adreça']}, {row['CP i població']}"
        assert member.type.code == TYPES[row["Tipus"]], row
        joined = corrected[row["Núm."]]["Detall"] if row["Núm."] in corrected else row["Alta"]
        assert member.joined_on == year.day(joined), (row, member.joined_on)
        assert not (row["Núm."] in cleared and person.contact_email), row
        assert member.status == STATUS[row["Estat a D"].split()[0]], (row, member.status)
        # Carnet vigent, tret de les baixes i dels revocats que no n'han demanat cap de nou.
        without = member.status == S.LEFT or (row["Núm."] in revoked.keys() - renewed.keys())
        assert (cards.active_card(member) is None) == without, row


def check_recomptes_de_socis(year):
    written = {r["Què"]: r["Valor"] for r in demo_year.table("16.1")}
    members = _numbered()
    found = Counter(members.values_list("status", flat=True))
    states = f"{found[S.ACTIVE]}/{found[S.UNPAID]}/{found[S.LEFT]}"
    assert states == written["Socis actius / impagats / baixes"], states
    assert str(members.count()) == next(v for k, v in written.items() if k.startswith("Fitxes"))
    joins = MemberRequest.objects.filter(kind=MemberRequest.Kind.JOIN, status=R.PENDING)
    assert str(joins.count()) == written["Altes pendents"], joins.count()
    others = [year.get("person", row["Ref."]) for row in demo_year.table("7")]
    assert str(len(others)) == written["No socis de la llista G"]
    assert not Member.objects.filter(person__in=others).exists()
    demo = Account.objects.filter(kind=Account.Kind.ADMIN, login__endswith="-demo")
    assert str(demo.count()) == written["Dels d'administració, els de la taula 2.1"]


def check_els_comptes_personals(year):
    """Ningú «sense compte» ni de menys de 14 anys en té."""
    for row in demo_year.table("4"):
        member = Member.objects.get(member_number=row["Núm."])
        accounts = Account.objects.filter(person=member.person, kind=Account.Kind.PERSONAL)
        birth, today = members_year.birth(row), year.today
        under_14 = (
            today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
        ) < 14
        without = "ense compte" in row["Nota"] or under_14
        assert accounts.exists() != without, row


def check_cada_quota_de_la_taula(year):
    """Una fila de la taula 5, una quota: el dia, l'import, el mètode i com ha quedat."""
    expected, seen = Counter(), Counter()
    for row in demo_year.table("5"):
        if row["Nota"].startswith("Anterior"):
            continue
        if row["Estat"] == "Pagada" and row["Concepte"] != "Suplement de canvi de tipus":
            cents, method = demo_year.cents(row["Import"]), METHODS[row["Mètode"].split(" (")[0]]
            expected[int(row["Núm."]), year.day(row["Data"]), cents, method] += 1
    payments = Payment.objects.filter(charge__kind=Charge.Kind.FEE, cancellation=None)
    for payment in payments.select_related("charge__annual_fee__member"):
        fee = payment.charge.annual_fee
        if fee.kind == AnnualFee.Kind.TYPE_CHANGE_SUPPLEMENT:
            continue
        day = timezone.localdate(payment.created_at)
        seen[fee.member.member_number, day, payment.amount_cents, payment.method] += 1
    assert seen == expected, f"de més {seen - expected}, falten {expected - seen}"


def check_les_quotes_cobrades_mes_a_mes(year):
    collected = Counter()
    for payment in Payment.objects.filter(charge__kind=Charge.Kind.FEE, cancellation=None):
        if payment.charge.annual_fee.kind != AnnualFee.Kind.TYPE_CHANGE_SUPPLEMENT:
            collected[f"{timezone.localdate(payment.created_at):%m/%Y}"] += payment.amount_cents
    written = {
        r["Mes"]: demo_year.cents(r["Quotes"]) for r in demo_year.table("16.2") if "/" in r["Mes"]
    }
    written = {month: cents for month, cents in written.items() if cents}
    wrong = {m: (collected.get(m), written.get(m)) for m in collected | written
             if collected.get(m) != written.get(m)}  # fmt: skip
    assert not wrong, f"mes: (cobrat, escrit) {wrong}"


def check_les_properes_renovacions_surten_soles(year):
    due = {
        int(number): year.day(row["Venciment"])
        for row in demo_year.table("5.1")
        for number in row["Socis"].split(", ")
    }
    found = {}
    for number in due:
        member = cards.load_member(Member.objects.get(member_number=number).pk)
        pending = AnnualFee.objects.filter(member=member, charge__status=Charge.Status.PENDING)
        fee = pending.exclude(kind=AnnualFee.Kind.TYPE_CHANGE_SUPPLEMENT).first()
        found[number] = fee.due_on if fee else fees.next_fee_due(member)
    wrong = {n: (found[n], due[n]) for n in due if found[n] != due[n]}
    assert not wrong, f"núm.: (app, taula) {wrong}"


def check_les_baixes_i_les_readmissions(year):
    leaves = MemberRequest.objects.filter(kind=MemberRequest.Kind.LEAVE, status=R.APPROVED)
    for row in demo_year.table("6.4"):
        number, day = int(members_year.code_of(row["Soci"])), year.day(row["Data"])
        leave = leaves.get(member__member_number=number, effective_on=day)
        assert leave.applied_at, row
        assert leave.request_reason == row["Motiu"], row
        if row["Readmissió"]:
            back = leave.member.status_changes.filter(to_status=S.ACTIVE).latest("pk")
            assert back.effective_on == year.day(row["Readmissió"]), row


def check_els_consentiments_dels_importats(year):
    for number in ("101", "113"):  # amb compte i sense
        assert consents.has_consent(year.get("person", number), "membership_terms")


def check_les_titulacions_i_les_homologacions(year):
    held = DiverCertification.objects.select_related("level", "verified_by")
    for row in demo_year.table("8.1"):
        levels = {
            c.level.name
            for c in held.filter(person=year.get("person", row["Núm."]), level__isnull=False)
        }
        if "en tràmit" in row["Nota"]:
            assert row["Nivell"] not in levels, row
            filing = CertificationFiling.objects.get(person=year.get("person", row["Núm."]))
            sent = "enviada a la federació" in row["Nota"]
            assert filing.status == ("filed" if sent else "requested"), row
        else:
            assert row["Nivell"] in levels, (row, levels)


def check_els_canvis_de_dades(year):
    delivered = PhysicalCardOrder.objects.get(card__member__member_number=135).delivered_at
    assert timezone.localdate(delivered) == datetime.date(2026, 5, 28)
    export = PrivateFile.objects.get(owner=year.get("person", "120"))
    assert timezone.localdate(export.created_at) == datetime.date(2026, 4, 30)
    contact = AuditEntry.objects.filter(
        target_type="core.person", target_id=str(year.get("person", "128").pk),
        actor_account=year.get("account", "128"), field__in=("address", "phone"),
    )  # fmt: skip
    assert contact.count() == 2


def check_hi_ha_un_cas_de_cada_estat(year):
    """Perquè cada llistat i cada filtre de les persones tinguin alguna fila (4.2, 6.3 i 6.6)."""
    requests = set(MemberRequest.objects.values_list("kind", "status"))
    kinds = MemberRequest.Kind
    for kind in (kinds.JOIN, kinds.CHANGE_TYPE, kinds.LEAVE):
        for status in (R.PENDING, R.APPROVED, R.REJECTED):
            assert (kind, status) in requests, (kind, status)
    assert (kinds.CHANGE_TYPE, R.CANCELLED) in requests
    erasures = set(ErasureRequest.objects.values_list("status", "channel"))
    assert erasures >= {
        ("pending", "web"), ("pending", "in_person"), ("rejected", "web"), ("executed", "web"),
    }, erasures  # fmt: skip
    orders = PhysicalCardOrder.objects
    assert orders.filter(paid_at=None).exists()
    assert orders.filter(paid_at__isnull=False, delivered_at=None).exists()
    delivered = len(_managed("Carnet físic lliurat")) + 1  # i el del 135, a 6.3
    assert orders.filter(delivered_at__isnull=False).count() == delivered
    assert fees.payments_to_review()
    reviewed = AuditEntry.objects.filter(action=fees.PAYMENT_REVIEWED)
    assert reviewed.exists()
    for number in ("116", "127"):
        assert not consents.has_consent(year.get("person", number), "images"), number
    assert not consents.has_consent(year.get("person", "128"), "newsletter")


def check_les_persones_esborrades_queden_anonimes(year):
    for code in _managed("Esborrat fet"):
        assert year.get("person", code).status == Person.Status.ANONYMISED, code


def check_res_no_passa_abans_de_l_any_ni_despres_d_avui(year):
    dates = [timezone.localdate(d) for d in AuditEntry.objects.datetimes("created_at", "day")]
    assert min(dates) == demo_year.START
    assert max(dates) <= year.today
