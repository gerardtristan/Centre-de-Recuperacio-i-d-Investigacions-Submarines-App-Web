"""Els altres casos de llicència del conjunt «any» (docs/guies/dades-demo-any-llicencies.md): els
canvis al catàleg de tipus (3.7), les de no socis i d'un dia (8.4), les pagades i cancel·lades
(8.5), les que venien de la fitxa (8.6) i els documents (8.7)."""

import datetime
import re

from apps.core import business_settings, demo_documents, demo_year
from apps.members import licences as record_licences
from apps.members.models import LicenceRecord
from apps.payments.demo_year import pay

from . import documents, filing, guests, imports, services, tasks, types
from .models import Licence, LicenceDocumentType, LicenceType, ValidityRule

DAY = datetime.timedelta(days=1)
OPENED_ON = "15/01/2025"


def plan(year):
    year.at(OPENED_ON, "09:00", open_to_everyone, year)
    for row in demo_year.tables("3.7")[1]:
        year.at(row["Dia"], "09:10" if row["Dia"] == OPENED_ON else "08:10", change_type, year, row)
    plan_reminders(year)
    downloads = re.search(r"baixa el fitxer per a la federació (.+?)\.", demo_year.text("8.2"))
    for day in re.findall(r"\d\d/\d\d/\d{4}", downloads[1]):
        year.at(day, "13:00", export, year)
    for row in demo_year.table("8.4"):
        plan_non_member(year, row)
    for row in demo_year.table("8.5"):
        plan_cancelled(year, row)
    plan_records(year)
    for row in demo_year.table("8.7"):
        year.at(row["Dia"], "18:30", upload, year, row)


# --- Catàleg (3.7) -----------------------------------------------------------------------------


def open_to_everyone(year):
    by = year.get("admin", "admin-demo")
    for key in (services.NON_MEMBERS_ENABLED, services.DAY_ENABLED):
        business_settings.change(key, True, by)


def change_type(year, row):
    by, name = year.get("admin", "admin-demo"), row["Tipus"]
    if not row["Categoria"]:
        kind = LicenceType.objects.get(name=name)
        types.set_active(kind, row["Queda"] == "Actiu", actor=by)
        return
    category = next(c for c in LicenceType.Category if c.label == row["Categoria"])
    rule = next(r for r in ValidityRule if r.label == row["Validesa"])
    types.create_type(
        name=name, category=category, validity_rule=rule, description=row["Descripció"], actor=by
    )


def plan_reminders(year):
    """La tasca és diària i només avisa de les que caduquen d'aquí a 60, 30 o 7 dies justos: la
    passada setmanal no els encerta tots."""
    for number in range(demo_year.START.year, year.today.year + 1):
        for before in (60, 30, 7):
            day = datetime.date(number, 12, 31) - before * DAY
            if day <= year.today:
                year.at(day, "07:00", tasks.send_reminders, 0)


def export(year):
    filing.export(year.get("admin", "secretaria-demo"))


# --- No socis i d'un dia (8.4) -----------------------------------------------------------------


def plan_non_member(year, row):
    asked, ends = year.day(row["Demanada"]), row["Com queda"]
    ref = f"{row['Ref.']}/{row['Demanada']}"
    year.at(asked, "19:00", request_as_non_member, year, ref, row)
    if ends.startswith("Demanada"):
        return
    year.at(asked, "19:10", pay_licence, year, ref)
    if ends.startswith("Activa"):
        year.at(asked + DAY, "17:00", file, year, ref)
        year.at(ends, "10:00", activate, year, ref)
    elif ends.startswith("Tramitada"):
        year.at(asked + DAY, "17:00", file, year, ref)
    elif refunded := re.search(r"devolució feta el (\S+)", ends):
        year.at(refunded[1], "18:00", decide, year, ref, True, "No es va tramitar a temps")


def request_as_non_member(year, ref, row):
    code, kind = row["Ref."], LicenceType.objects.get(name=row["Tipus"])
    starts_on = year.day(row["Per al dia"]) if row["Per al dia"] else None
    if code.startswith("W"):
        first, _, last = row["Nom i cognoms"].partition(" ")
        email = f"{first}.{last.split()[0]}@example.org".lower()
        licence = guests.request_as_guest(
            kind,
            {
                "first_name": first, "last_name": last, "contact_email": _plain(email),
                "phone": f"+346000004{code[1:]}", "birth_date": year.day(row["Naixement"]),
                "accept_privacy": True,
            },
            starts_on,
        )  # fmt: skip
        year.put("person", code, licence.person)
    else:
        licence = services.request(
            year.get("person", code), kind, starts_on, actor=year.get("account", code)
        )
    year.put("licence", ref, licence)


def _plain(email) -> str:
    return email.translate(str.maketrans("àèéíïòóúüç", "aeeiioouuc"))


def pay_licence(year, ref):
    pay(year, year.get("licence", ref).charge, "targeta")


def file(year, ref):
    filing.mark_filed(year.get("licence", ref), actor=year.get("admin", "secretaria-demo"))


def activate(year, ref):
    number = f"PROVA-FED-{ref.split('/')[0]}"
    actor = year.get("admin", "secretaria-demo")
    filing.mark_active(year.get("licence", ref), number, actor=actor)


def decide(year, ref, approve, note):
    proposal = year.get("licence", ref).refund_proposal
    services.decide_refund(
        proposal, approve=approve, note=note, actor=year.get("admin", "tresorer-demo")
    )


# --- Pagades i cancel·lades (8.5) --------------------------------------------------------------


def plan_cancelled(year, row):
    code, asked = row["Núm."], year.day(row["Demanada"])
    ref = f"{code}/{row['Demanada']}"
    year.at(asked, "13:00", request_as_member, year, ref, row)
    year.at(asked, "13:10", pay_licence, year, ref)
    decided = re.match(r"(Feta|No feta) el (\S+): «(.+)»", row["Devolució"])
    if decided and decided[1] == "No feta":  # ja era a la federació
        year.at(asked + DAY, "17:00", file, year, ref)
    year.at(row["Cancel·lada"], "10:30", cancel, year, ref, row["Motiu"])
    if decided:
        year.at(decided[2], "18:00", decide, year, ref, decided[1] == "Feta", decided[3])


def request_as_member(year, ref, row):
    code, kind = row["Núm."], LicenceType.objects.get(name=row["Tipus"])
    licence = services.request(year.get("person", code), kind, actor=year.get("account", code))
    year.put("licence", ref, licence)


def cancel(year, ref, reason):
    actor = year.get("admin", "secretaria-demo")
    services.cancel(year.get("licence", ref), reason, actor=actor)


# --- Les de la fitxa (8.6) ---------------------------------------------------------------------


def plan_records(year):
    rows, steps = demo_year.tables("8.6")
    in_bulk = {}  # (on, dia) → [números]
    for row in rows:
        code, how = row["Núm."], row["Com es confirma"]
        if row["Origen"] == "Fitxa":
            year.at(row["Des del"], "11:00", add_record, year, row)
        else:
            year.at(demo_year.START, "08:55", import_record, year, row)
        if said := re.match(r"El soci diu la data el (\S+); ", how):
            until = year.day(row["Caduca"])
            year.at(said[1], "12:00", declare_at_the_record, year, code, until)
            year.at(row["Dia"], "12:00", confirm_at_the_record, year, code, until)
        elif how.startswith("En bloc"):
            in_bulk.setdefault((how, row["Dia"]), []).append(code)
        elif how:
            year.at(row["Dia"], "12:00", CONFIRMED_BY[how], year, code, year.day(row["Caduca"]))
    for (how, day), codes in in_bulk.items():
        at_the_record = how == "En bloc, a la fitxa"
        year.at(day, "12:30", confirm_in_bulk, year, codes, at_the_record)
    for order, row in enumerate(steps):
        year.at(row["Dia"], f"{13 + order}:00", move_records, year, row)


def import_record(year, row):
    # shortcut: la caducitat desconeguda només ve de Cluber i la seva importació no té servei de
    # llicències (RN-M01-50): es crea com a `members.demo_data`.
    record = LicenceRecord.objects.create(
        member=year.get("member", row["Núm."]), licence_type=row["Tipus"],
        issued_on=year.day(row["Des del"]), expires_on=None, source=LicenceRecord.Source.CLUBER,
    )  # fmt: skip
    year.put("licence_record", row["Núm."], record)


def add_record(year, row):
    record = record_licences.add_record(
        year.get("member", row["Núm."]), by=year.get("admin", "secretaria-demo"),
        licence_type=row["Tipus"], issued_on=year.day(row["Des del"]),
        expires_on=year.day(row["Caduca"]),
    )  # fmt: skip
    year.put("licence_record", row["Núm."], record)


def _moved(year, code) -> Licence:
    """La llicència que va sortir del registre de la fitxa."""
    return Licence.objects.get(m01_record_ref=year.get("licence_record", code).pk)


def declare_at_the_record(year, code, until):
    record_licences.declare_expiry(
        year.get("licence_record", code), by=year.get("account", code), expires_on=until
    )


def confirm_at_the_record(year, code, until):
    record = year.get("licence_record", code)
    record_licences.correct_record(
        record, by=year.get("admin", "secretaria-demo"), licence_type=record.licence_type,
        issued_on=record.issued_on, expires_on=until,
    )  # fmt: skip


def declare(year, code, until):
    services.declare_expiry(_moved(year, code), until, actor=year.get("account", code))


def confirm_one(year, code, until):
    actor = year.get("admin", "secretaria-demo")
    imports.confirm_expiry(_moved(year, code), until, actor=actor)


CONFIRMED_BY = {
    "La diu el soci": declare,
    "D'una en una": confirm_one,
}


def confirm_in_bulk(year, codes, at_the_record):
    by, this_year = year.get("admin", "secretaria-demo"), demo_year.START.year
    if at_the_record:
        ids = [year.get("licence_record", code).pk for code in codes]
        record_licences.confirm_in_bulk(ids, year=this_year, by=by)
    else:
        imports.confirm_in_bulk([_moved(year, code).pk for code in codes], this_year, actor=by)


def move_records(year, row):
    by = year.get("admin", "admin-demo")
    if row["Què fa"] == "Passa":
        year.put("import_batch", "licences", imports.confirm(by, reason=row["Motiu"]))
    else:
        imports.undo(year.get("import_batch", "licences"), by, reason=row["Motiu"])


# --- Documents (8.7) ---------------------------------------------------------------------------


def upload(year, row):
    own = row["El puja"] == "El soci"
    by = year.get("account", row["Núm."]) if own else year.get("admin", "secretaria-demo")
    kind = LicenceDocumentType.objects.get(name=row["Tipus"])
    file = demo_documents.upload(row["Document"])
    attachment = documents.upload(year.get("licence", row["Núm."]), kind, file, by=by)
    year.put("licence_document", row["Núm."], attachment)
