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

from . import admissions, cards, join, member_requests, physical_cards, services, tasks
from . import settings as values
from .demo_year import (
    LAST_IMPORTED,
    NO_IMAGES,
    POLICIES,
    contact,
    load_certifications,
    person_fields,
    split_name,
)  # fmt: skip
from .models import AnnualFee, MemberRequest, MembershipType

EXEMPT = "154"  # menor d'edat, sense quota (Q-002): l'aprova la secretaria l'últim dels d'abril
PHYSICAL_CARD_CENTS = 500  # el document no en diu el preu, i sense preu l'app no l'ofereix
DAY = datetime.timedelta(days=1)


def plan(year):
    # Les tasques diàries de l'app, i les quotes de setembre, que l'antic programa no avisava.
    for task in (tasks.daily_leaves, tasks.licence_check, tasks.daily_fees):
        year.every_week(task)
    year.at(demo_year.START + DAY, "06:00", tasks.daily_fees, 0)
    year.at(demo_year.START, "08:35", generate_fees_earlier, year)
    year.at(demo_year.START, "08:35", offer_physical_card, year)
    plan_joins(year)
    plan_payments(year)
    plan_changes(year)
    plan_pending(year)
    plan_homologations(year)


# --- Altes (6.1) ----------------------------------------------------------------------------


def plan_joins(year):
    """Demanades cinc dies abans i aprovades el dia de l'alta, que és la data que hi posa l'app
    (A-14). Els números van per ordre d'aprovació: el germà petit, després del 153."""
    rows = {r["Núm."]: r for r in demo_year.table("4") if int(r["Núm."]) > LAST_IMPORTED}
    first = {r["Núm."]: r["Import"] for r in demo_year.table("5") if r["Concepte"] == "Alta"}
    father = guardian(demo_year.text("4"))
    for code, row in rows.items():
        joined = year.day(row["Alta"])
        year.at(
            max(joined - 5 * DAY, demo_year.START), "11:00", request_join, year, code,
            # El tipus de l'alta és el de la primera quota: el 146 el va canviar després.
            full=first[code] == "90,00 €", guardian=father if "Menor" in row["Nota"] else None,
            **person_fields(row),
        )  # fmt: skip
        if code == EXEMPT:
            joined = year.day(rows["153"]["Alta"])
        year.at(joined, "10:00", approve, year, code, account="sense" not in row["Nota"])


def guardian(written: str) -> dict:
    """El pare o la mare d'un menor: «Nom i cognoms, pare, correu, telèfon»."""
    name, email, code = re.search(
        r"([^:,]+), (?:pare|mare), `?([\w.@]+)`?, \+34 600 000 (\d+)", written
    ).groups()
    fields = split_name(name.strip()) | contact(code) | {"email": email}
    return {f"guardian_{key}": value for key, value in fields.items()}


def request_join(year, code, *, full, guardian=None, **person):
    """Al web (els adults) o al club, amb el representant. El web no admet passaports (Q-017):
    la secretaria corregeix el tipus de document quan rep la sol·licitud."""
    secretary, web = year.get("admin", "secretaria-demo"), guardian is None
    channel = MemberRequest.Channel.WEB if web else MemberRequest.Channel.IN_PERSON
    data = {
        **person, **(guardian or {}), "guardian_authorization": not web,
        "membership_type": MembershipType.objects.get(code="full" if full else "supporter"),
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


def plan_payments(year):
    for row in demo_year.table("5"):
        code, note = row["Núm."], row["Nota"]
        if note.startswith("Anterior") or code == EXEMPT:
            continue
        if not row["Mètode"].startswith("Domiciliació"):
            method = row["Mètode"].split(" (")[0]
            year.at(row["Data"], "12:00", pay_fee, year, code, method)
        elif unpaid := re.search(r"impagat el (\S+)", note):
            day = year.day(unpaid[1])
            year.at(day, "10:00", mark_unpaid, year, code, day)


def pay_fee(year, code, method):
    """La quota o el suplement que té pendent."""
    fee = AnnualFee.objects.get(
        member=year.get("member", code), charge__status=Charge.Status.PENDING
    )
    pay(year, fee.charge, method)


def mark_unpaid(year, code, day):
    services.mark_unpaid(
        year.get("member", code), by=year.get("admin", "tresorer-demo"), effective_on=day,
        reason="Quota retornada dues vegades",
    )  # fmt: skip


# --- Canvis i baixes (6.2) ------------------------------------------------------------------


def plan_changes(year):
    rows = {row["Soci"][:3]: row for row in demo_year.table("6.2")}
    for code, row in rows.items():
        if "Baixa" in row["Què passa"]:
            day, reason = year.day(row["Data"]), re.search("«(.+)»", row["Què passa"])[1]
            year.at(day - 15 * DAY, "11:00", request_leave, year, code, reason)
            year.at(day - 14 * DAY, "10:00", approve_leave, year, code, day)
            year.at(day, "05:45", tasks.daily_leaves, 0)
    paid = year.day(rows["146"]["Data"])  # el suplement el paga `plan_payments`
    year.at(paid - 8 * DAY, "11:00", request_type_change, year, "146")
    year.at(paid - 6 * DAY, "10:00", approve_type_change, year, "146")
    year.at(rows["128"]["Data"], "19:00", correct_contact, year, "128")
    year.at(rows["120"]["Data"], "19:00", export_own_data, year, "120")
    year.at(rows["135"]["Data"], "19:00", order_card, year, "135")
    delivered = re.search(r"lliurat el (\S+)", rows["135"]["Què passa"])[1]
    year.at(delivered, "19:00", deliver_card, year)


def request_leave(year, code, reason):
    leave = member_requests.request_leave(
        year.get("member", code), by=year.get("account", code), reason=reason
    )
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
    member, account = year.get("member", code), year.get("account", code)
    cards.request_new_card(member, by=account)
    order = physical_cards.order(member, by=account)
    pay(year, order.charge, "targeta")


def deliver_card(year):
    order = physical_cards.to_deliver().get()
    physical_cards.mark_delivered(order, by=year.get("admin", "secretaria-demo"))


# --- Pendents de resoldre avui (6.3) --------------------------------------------------------


def plan_pending(year):
    for row in demo_year.table("6.3"):
        day, who, what, data = row["Data"], row["Qui"], row["Què demana"], row["Dades"]
        if not data:  # ja és soci
            code = who[:3]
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
            full="simpatitzant" not in what,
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
    member_requests.request_downgrade(year.get("member", code), by=year.get("account", code))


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
        day = year.day(note)
        year.at(joined[code], "10:30", load_certifications, year, row)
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
