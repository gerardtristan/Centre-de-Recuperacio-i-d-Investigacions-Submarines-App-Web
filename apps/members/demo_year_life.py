"""La vida dels socis al conjunt «any» (docs/guies/dades-demo-any.md, apartats 5, 6 i 8.1): altes,
quotes pagades, canvis i baixes. Les quotes de renovació les genera l'app (`tasks.daily_fees`);
les domiciliades es cobren amb les remeses de `payments.demo_year`."""

import datetime
import re

from apps.accounts.demo_year import open_personal
from apps.activities import filings
from apps.core import business_settings, demo_year, files, persons, privacy
from apps.core.models import Charge, Person
from apps.payments.demo_year import pay

from . import (
    admissions,
    demo_year_cases,
    fees,
    instalments,
    join,
    member_requests,
    services,
    tasks,
)
from . import settings as values
from .demo_year import (
    FULL,
    LAST_IMPORTED,
    NO_IMAGES,
    POLICIES,
    code_of,
    contact,
    first_type,
    load_certifications,
    person_fields,
    split_name,
)  # fmt: skip
from .models import AnnualFee, MemberRequest, MembershipType

WITHOUT_ACCOUNT = "sense compte"  # nota de l'apartat 4
TYPES = {FULL: "full", "Simpatitzant": "supporter"}
PHYSICAL_CARD_CENTS = 500  # el document no en diu el preu, i sense preu l'app no l'ofereix
DAY = datetime.timedelta(days=1)


def plan(year):
    # Les tasques diàries de l'app, i les quotes de setembre, que l'antic programa no avisava.
    for task in (tasks.daily_leaves, tasks.licence_check, tasks.daily_fees):
        year.every_week(task)
    year.at(demo_year.START + DAY, "06:00", tasks.daily_fees, 0)
    year.at(demo_year.START, "08:35", generate_fees_earlier, year)
    year.at(demo_year.START, "08:35", offer_physical_card, year)
    year.at(demo_year.START, "08:35", offer_instalments, year)
    plan_prices(year)
    plan_joins(year)
    plan_payments(year)
    plan_exemptions(year)
    plan_leaves(year)
    plan_type_changes(year)
    plan_changes(year)
    plan_pending(year)
    plan_homologations(year)
    demo_year_cases.plan(year)


# --- Altes (6.1) ----------------------------------------------------------------------------


def plan_joins(year):
    """Demanades cinc dies abans i aprovades el dia de l'alta, que és la data que hi posa l'app
    (A-14). Els números van per ordre d'aprovació."""
    guardians = guardians_of_minors()
    for row in demo_year.table("4"):
        code, note = row["Núm."], row["Nota"].lower()
        if int(code) <= LAST_IMPORTED:
            continue
        joined, account = year.day(row["Alta"]), WITHOUT_ACCOUNT not in note
        year.at(
            joined - 5 * DAY, "11:00", request_join, year, code, kind=first_type(row),
            guardian=guardians.get(code), in_person=not account, **person_fields(row),
        )  # fmt: skip
        year.at(joined, "10:00", approve, year, code, account=account)


def guardians_of_minors() -> dict:
    """Apartat 4.1: els camps del representant de cada menor, pel número del menor."""
    return {
        code: guardian_fields(row["Representant"], row["Correu"], row["Codi"])
        for row in demo_year.table("4.1")
        for code in row["Menor"].split(", ")
    }


def guardian_fields(name, email, code) -> dict:
    fields = split_name(name) | contact(code) | {"email": email}
    return {f"guardian_{key}": value for key, value in fields.items()}


def guardian(written: str) -> dict:
    """El pare o la mare d'un menor: «Nom i cognoms, pare, correu, telèfon»."""
    name, email, code = re.search(
        r"([^:,]+), (?:pare|mare), `?([\w.@]+)`?, \+34 600 000 (\d+)", written
    ).groups()
    return guardian_fields(name.strip(), email, code)


def request_join(year, code, *, kind, guardian=None, in_person=False, **person):
    """Al web (els adults) o al club, amb el representant. El web no admet passaports (Q-017):
    la secretaria corregeix el tipus de document quan rep la sol·licitud."""
    secretary, web = year.get("admin", "secretaria-demo"), guardian is None and not in_person
    channel = MemberRequest.Channel.WEB if web else MemberRequest.Channel.IN_PERSON
    data = {
        **person, **(guardian or {}), "guardian_authorization": guardian is not None,
        "membership_type": MembershipType.objects.get(code=TYPES[kind]),
        "accept_images": code not in NO_IMAGES,
    }  # fmt: skip
    if web:
        data["id_document_type"] = Person.DocumentType.DNI
    request = join.submit(data, channel=channel, by=None if web else secretary).request
    if web:
        passport = Person.DocumentType.PASSPORT
        persons.update(request.person, by=secretary, id_document_type=passport)
    year.put("join", code, request)
    year.put("person", code, request.person)


def approve(year, code, *, account=True):
    request = year.get("join", code)
    member = admissions.approve_join(
        request,
        by=year.get("admin", "secretaria-demo"),
        identity_checked=admissions.needs_identity_check(request),
        guardian_checked=admissions.needs_guardian_check(request),
    )
    year.put("member", code, member)
    for kind, row in (("member", member), ("person", member.person)):  # el 174 entra com a «305»
        year.put(kind, str(member.member_number), row)
    if account:
        # Les acceptacions d'un adult venen de la sol·licitud; un menor les fa en entrar.
        minor = admissions.needs_guardian_check(request)
        open_personal(year, code, accepts=POLICIES if minor else ())


# --- Quotes (5) -----------------------------------------------------------------------------


def generate_fees_earlier(year):
    """Trenta dies abans del venciment, com diu l'apartat 5, i no quinze: les remeses demanen
    catorze dies d'avís previ. L'avís de renovació ha de sortir abans (P-360)."""
    by, note = year.get("admin", "tresorer-demo"), "Marge per preparar les remeses."
    business_settings.change(values.RENEWAL_NOTICE_MONTHS, 2, by, note)
    business_settings.change(values.FEE_REMINDER_OFFSETS, [-30, -1, 0, 15, 30], by, note)


def plan_prices(year):
    """Apartat 5.3. Els nous es desen sis setmanes abans d'entrar en vigor."""
    for row in demo_year.table("5.3"):
        starts_on = year.day(row["En vigor"])
        told = max(starts_on - 47 * DAY, demo_year.START)
        year.at(told, "08:15" if told == demo_year.START else "18:00", set_price, year,
                TYPES[row["Tipus"]], demo_year.cents(row["Import"]), starts_on)  # fmt: skip


def set_price(year, kind, cents, starts_on):
    key = values.price_key(MembershipType.objects.get(code=kind))
    by, note = year.get("admin", "admin-demo"), "Quota aprovada per l'assemblea."
    business_settings.change(key, cents, by, note, effective_from=starts_on)


def offer_instalments(year):
    by, note = year.get("admin", "admin-demo"), "La quota de ple dret, en tres terminis."
    business_settings.change(values.INSTALMENTS_ENABLED, True, by, note)


def plan_payments(year):
    for row in demo_year.table("5"):
        code, note, method = row["Núm."], row["Nota"], row["Mètode"]
        if note.startswith("Anterior"):
            continue
        if unpaid := re.search(r"impagat el (\S+)", note):
            day = year.day(unpaid[1])
            reason = (
                "Quota retornada pel banc i sense pagar"
                if method == "Domiciliació"
                else "Quota sense pagar després dels recordatoris"
            )
            year.at(day, "10:00", mark_unpaid, year, code, day, reason)
        if method != "Domiciliació" and row["Estat"] == "Pagada":
            if "termini 1 de" in row["Concepte"]:
                year.at(row["Data"], "11:45", choose_instalments, year, code)
            year.at(row["Data"], "12:00", pay_fee, year, code, method.split(" (")[0])


def _pending_fee(year, code):
    """La quota, el termini o el suplement que li toca pagar."""
    pending = AnnualFee.objects.filter(
        member=year.get("member", code), charge__status=Charge.Status.PENDING
    )
    return pending.select_related("member", "charge").earliest("due_on", "pk")


def choose_instalments(year, code):
    instalments.choose(_pending_fee(year, code), by=year.get("account", code))


def pay_fee(year, code, method):
    pay(year, _pending_fee(year, code).charge, method)


def mark_unpaid(year, code, day, reason):
    services.mark_unpaid(
        year.get("member", code), by=year.get("admin", "tresorer-demo"), effective_on=day,
        reason=reason,
    )  # fmt: skip


def plan_exemptions(year):
    for row in demo_year.table("5.4"):
        year.at(row["Eximida"], "18:00", exempt, year, code_of(row["Soci"]),
                year.day(row["Venciment"]), row["Motiu"])  # fmt: skip


def exempt(year, code, due_on, reason):
    fee = AnnualFee.objects.get(member=year.get("member", code), due_on=due_on)
    fees.exempt_fee(fee, by=year.get("admin", "tresorer-demo"), reason=reason)


# --- Canvis i baixes (6.2, 6.4 i 6.5) --------------------------------------------------------


def plan_leaves(year):
    left = [
        (code_of(row["Soci"]), row["Data"], re.search("«(.+)»", row["Què passa"])[1], False)
        for row in demo_year.table("6.2")
        if "Baixa" in row["Què passa"]
    ]
    for row in demo_year.table("6.4"):
        code = code_of(row["Soci"])
        left.append((code, row["Data"], row["Motiu"], row["Demanada"] == "A la fitxa"))
        if row["Readmissió"]:
            day = year.day(row["Readmissió"])
            year.at(day, "09:30", request_readmission, year, code)
            year.at(day, "10:00", approve, year, code, account=False)  # ja en té
    for code, written, reason, at_club in left:
        day = year.day(written)
        year.at(day - 15 * DAY, "11:00", request_leave, year, code, reason, at_club)
        year.at(day - 14 * DAY, "10:00", approve_leave, year, code, day)
        year.at(day, "05:45", tasks.daily_leaves, 0)


def request_readmission(year, code):
    row = next(row for row in demo_year.table("4") if row["Núm."] == code)
    request_join(year, code, kind=row["Tipus"], in_person=True, **person_fields(row))


def plan_type_changes(year):
    """El suplement d'un pas a ple dret el paga `plan_payments`; un pas a simpatitzant el fa
    l'app el dia de la renovació (`tasks.daily_fees`)."""
    for row in demo_year.table("6.5"):
        ask = request_type_change if row["Passa a"] == FULL else request_downgrade
        code = code_of(row["Soci"])
        year.at(row["Demanat"], "11:00", ask, year, code)
        year.at(row["Aprovat"], "10:00", approve_type_change, year, code)


def plan_changes(year):
    rows = {code_of(row["Soci"]): row for row in demo_year.table("6.2")}
    year.at(rows["128"]["Data"], "19:00", correct_contact, year, "128")
    year.at(rows["120"]["Data"], "19:00", export_own_data, year, "120")
    year.at(rows["135"]["Data"], "19:00", order_card, year, "135")
    delivered = re.search(r"lliurat el (\S+)", rows["135"]["Què passa"])[1]
    year.at(delivered, "19:00", demo_year_cases.deliver_physical_card, year, "135", "")


def request_leave(year, code, reason, at_club=False):
    """Des del compte o, si ho diu al club, la secretaria la crea a la seva fitxa."""
    by = year.get("admin", "secretaria-demo") if at_club else year.get("account", code)
    leave = member_requests.request_leave(year.get("member", code), by=by, reason=reason)
    year.put("leave", code, leave)


def approve_leave(year, code, day):
    by = year.get("admin", "secretaria-demo")
    member_requests.approve_leave(year.get("leave", code), by=by, effective_on=day)


def request_type_change(year, code):
    member, account = year.get("member", code), year.get("account", code)
    year.put("type_change", code, member_requests.request_type_change(member, by=account))


def approve_type_change(year, code):
    by = year.get("admin", "secretaria-demo")
    member_requests.approve_type_change(year.get("type_change", code), by=by)


def correct_contact(year, code):
    """Deixa l'adreça i el telèfon de la taula 4: la importació en portava uns d'antics."""
    row = next(row for row in demo_year.table("4") if row["Núm."] == code)
    new = {key: person_fields(row)[key] for key in ("address", "phone")}
    account = year.get("account", code)
    persons.update_profile(year.get("person", code), actor=account, **new)


def export_own_data(year, code):
    person, account = year.get("person", code), year.get("account", code)
    files.signed_url(account, privacy.request_export(person, by=account))


def offer_physical_card(year):
    by, note = year.get("admin", "admin-demo"), "Preu de prova."
    business_settings.change(values.PHYSICAL_CARD_PRICE, PHYSICAL_CARD_CENTS, by, note,
                             effective_from=demo_year.START)  # fmt: skip
    business_settings.change(values.PHYSICAL_CARD_ENABLED, True, by, note)


def order_card(year, code):
    demo_year_cases.new_card(year, code, "")
    demo_year_cases.pay_physical_card(year, code, "targeta")


# --- Pendents de resoldre avui (6.3) --------------------------------------------------------


def plan_pending(year):
    for row in demo_year.table("6.3"):
        day, who, what, data = row["Data"], row["Qui"], row["Què demana"], row["Dades"]
        if not data:  # ja és soci
            code = code_of(who)
            if "Baixa" in what:
                reason = re.search("«(.+)»", what)[1]
                year.at(day, "11:00", request_leave, year, code, reason)
            else:
                year.at(day, "11:00", request_downgrade, year, code)
            continue
        code = re.search(r"PROVA0(\d+)", data)[1]
        town = re.search(r", ([^,]+) (\d{5})", data)
        email = re.search(r"[\w.]+@[\w.]+", data)
        year.at(
            day, "09:00", request_join, year, code,
            kind="Simpatitzant" if "simpatitzant" in what else FULL,
            guardian=guardian(what) if "tutora" in what else None,
            **split_name(who.split(",")[0]), **contact(code),
            contact_email=email[0] if email else "",
            address=f"{town[2]} {town[1]}" if town else "",
            birth_date=year.day(data),
        )  # fmt: skip
        if "aprovada" in what:
            year.at(year.day(day) + DAY, "10:00", approve, year, code, account=False)
        elif "rebutjada" in what:
            reason = re.search("«(.+)»", what)[1]
            year.at(day, "17:00", reject, year, code, reason)


def request_downgrade(year, code):
    member, account = year.get("member", code), year.get("account", code)
    year.put("type_change", code, member_requests.request_downgrade(member, by=account))


def reject(year, code, reason):
    by = year.get("admin", "secretaria-demo")
    admissions.reject_join(year.get("join", code), by=by, reason=reason)


# --- Titulacions d'una altra agència (8.1) --------------------------------------------------


def plan_homologations(year):
    """El document diu el dia que es va fer o, si encara és en tràmit, el que es va demanar."""
    joined = {row["Núm."]: row["Alta"] for row in demo_year.table("4")}
    for row in demo_year.table("8.1"):
        code, note = row["Núm."], row["Nota"]
        if int(code) <= LAST_IMPORTED:
            continue
        year.at(joined[code], "10:30", load_certifications, year, row)
        if not note:  # ja la té de la FECDAS
            continue
        day = year.day(note)
        if "en tràmit" in note:
            year.at(day, "11:00", request_homologation, year, code)
        else:
            year.at(day - 13 * DAY, "11:00", request_homologation, year, code)
            year.at(day, "11:00", finish_homologation, year, row, day)


def request_homologation(year, code):
    filing = filings.request_homologation(year.get("origin", code), by=year.get("account", code))
    year.put("homologation", code, filing)


def finish_homologation(year, row, day):
    code, by = row["Núm."], year.get("admin", "secretaria-demo")
    filing = filings.mark_filed(year.get("homologation", code), by=by)
    filings.mark_done(
        filing, by=by, target_level=year.get("level", row["Nivell"]),
        number=f"PROVA-T-{code}", issued_on=day,
    )  # fmt: skip
