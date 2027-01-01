"""Socis i persones del conjunt «any» (docs/guies/dades-demo-any.md, apartats 4, 7 i 8.1): els
importats de l'antic programa, les persones que no són sòcies i les titulacions que no surten de
cap curs del club."""

import datetime
import re

from apps.accounts.demo_year import open_personal
from apps.activities import catalogue, certification_records
from apps.activities.models import CertificationAgency, DiverCertification
from apps.core import consents, demo_year
from apps.core.models import Consent, Person
from apps.core.persons import create_or_get

from .demo_data import _Builder

LAST_IMPORTED = 138
FOUNDER = "110"  # el primer administrador: la seva persona hi és abans que la importació
POLICIES = ("privacy", "membership_terms")
FULL, SUPPORTER = "Ple dret", "Simpatitzant"
NO_IMAGES = {"104", "118", "126", "139", "149"}  # apartat 4
GUEST_ACCOUNTS = {"G01", "G08", "G09"}  # apartat 7
# El que portava la importació; el 128 ho corregeix des del compte (apartat 6.2).
OLD_CONTACT = {"128": {"address": "Carrer Vell, 12, 08003 Barcelona", "phone": "+34 600 000 928"}}


def plan(year):
    rows = demo_year.table("4")
    imported = [row for row in rows if int(row["Núm."]) <= LAST_IMPORTED]
    first = next(row for row in imported if row["Núm."] == FOUNDER)
    year.at(demo_year.START, "08:00", create_person, year, FOUNDER, Person.Origin.CLUBER_IMPORT,
            **person_fields(first))  # fmt: skip
    year.at(demo_year.START, "08:25", import_members, year, imported)
    year.at(demo_year.START, "08:40", open_accounts, year, imported)
    year.at(demo_year.START, "08:45", create_levels, year)
    for row in demo_year.table("8.1"):
        if int(row["Núm."]) <= LAST_IMPORTED:
            year.at(demo_year.START, "08:50", load_certifications, year, row)
    year.at(demo_year.START, "08:55", create_others, year)


# --- Persones -------------------------------------------------------------------------------


def split_name(name: str) -> dict:
    """Nom i dos cognoms, que és com són tots els noms del document."""
    first, *last = name.rsplit(" ", 2)
    return {"first_name": first, "last_name": " ".join(last)}


def contact(code: str) -> dict:
    """Telèfon i passaport inventats: surten del número, amb tres xifres (apartats 4 i 7)."""
    code = code.zfill(3)
    return {
        "phone": f"+34 600 000 {code}",
        "id_document_type": Person.DocumentType.PASSPORT,
        "id_document_number": f"PROVA0{code}",
    }


def person_fields(row: dict) -> dict:
    """Els camps de la persona d'una fila de la taula de socis."""
    email = row["Correu"]
    return {
        **split_name(row["Nom i cognoms"]),
        **contact(row["Núm."]),
        "contact_email": email if "@" in email else "",  # el d'un menor, del tutor
        "address": f"{row['Adreça']}, {row['CP i població']}",
        "birth_date": birth(row),
    }


def first_type(row: dict) -> str:
    """El tipus abans de cap canvi (6.5): la taula de socis diu el del dia D."""
    code = row["Núm."]
    changed = [change for change in demo_year.table("6.5") if code_of(change["Soci"]) == code]
    if not changed:
        return row["Tipus"]
    return SUPPORTER if changed[0]["Passa a"] == FULL else FULL


def code_of(written: str) -> str:
    """El número de «146 Laura Benet Rosell»."""
    return written.split(" ", 1)[0]


def birth(row: dict) -> datetime.date:
    return datetime.datetime.strptime(row["Naixement"], "%d/%m/%Y").date()


def create_person(year, code, origin, **fields):
    return year.put("person", code, create_or_get(origin=origin, **fields)[0])


def create_others(year):
    """Apartat 7. Les que tenen compte s'han donat d'alta al web; la resta, presencialment."""
    rows = [
        (row["Ref."], f"2{row['Ref.'][1:]}", row["Nom i cognoms"], row["Correu"], birth(row))
        for row in demo_year.table("7")
    ]
    rows += [
        (row["Ref."], row["Ref."], row["Representant"], row["Correu"], None)
        for row in demo_year.table("7.1")
    ]
    for ref, code, name, email, born in rows:
        web = ref in GUEST_ACCOUNTS
        person = create_person(
            year, ref, Person.Origin.WEB if web else Person.Origin.IN_PERSON,
            **split_name(name), **contact(code), contact_email=email, birth_date=born,
        )  # fmt: skip
        if web:
            open_personal(year, ref, accepts=("privacy",))
        else:
            in_person_consents(year, person, ("privacy",))


def in_person_consents(year, person, kinds):
    by = year.get("admin", "secretaria-demo")
    for kind in kinds:
        consents.grant(person, kind, channel=Consent.Channel.IN_PERSON, by=by)


# --- Socis d'abans de l'1/09/2024 -------------------------------------------------------------


def import_members(year, rows):
    """L'última renovació és el pagament «anterior al període de demostració» de l'apartat 5: d'allà
    compten el carnet i la quota següent. L'app no hi crea cap quota ni cap càrrec (RN-M01-33)."""
    builder = _Builder(
        secretary=None, treasurer=None, admin=year.get("admin", "admin-demo"), password=""
    )
    types = {FULL: builder.full, SUPPORTER: builder.supporter}
    renewed = {
        row["Núm."]: year.day(row["Data"])
        for row in demo_year.table("5")
        if row["Nota"].startswith("Anterior")
    }
    for row in rows:
        code, fields = row["Núm."], person_fields(row) | OLD_CONTACT.get(row["Núm."], {})
        member = builder.imported(
            int(code),
            fields.pop("first_name"),
            fields.pop("last_name"),
            fields.pop("contact_email"),
            new_count=len(rows),
            person=fields,
            type=types[first_type(row)],
            joined_on=year.day(row["Alta"]),
            joined_on_is_approximate="aprox" in row["Alta"],
            cluber_renewed_on=renewed[code],
        )
        year.put("member", code, member)
        year.put("person", code, member.person)


def open_accounts(year, rows):
    """Els importats accepten les polítiques en entrar per primer cop; sense compte, al club."""
    for row in rows:
        code = row["Núm."]
        accepts = POLICIES if code in NO_IMAGES else (*POLICIES, "images")
        if row["Nota"] == "Sense compte":
            in_person_consents(year, year.get("person", code), accepts)
        else:
            open_personal(year, code, accepts=accepts)


# --- Nivells i titulacions (3.5 i 8.1) --------------------------------------------------------


def create_levels(year):
    """L'ordre és únic a tota la llista: els de la FECDAS van de deu en deu i els de PADI, just
    després de l'equivalent, perquè hi compleixin els requisits (8.1)."""
    by = year.get("admin", "cursos-demo")
    agencies = re.findall(r"Agència (\w+): ([^.]+)\.", demo_year.text("3.5"))
    for offset, (agency, levels) in enumerate(agencies):
        agency = CertificationAgency.objects.get(name=agency)
        for name, rank in re.findall(r"(\w[\w ]*) \((?:rang )?(\d)\)", levels):
            level = catalogue.create_level(
                by=by, name=name, rank=10 * int(rank) + offset, agency=agency
            )
            year.put("level", name, level)


def load_certifications(year, row):
    """Verificades per la secretaria (les d'ella mateixa, per l'administració: conflicte
    d'interès). Una d'una altra agència és la d'origen; un importat ja té també la homologada."""
    code, note = row["Núm."], row["Nota"]
    person = year.get("person", code)
    imported = int(code) <= LAST_IMPORTED
    source = DiverCertification.Source.IMPORTED if imported else DiverCertification.Source.DECLARED
    own = year.get("admin", "secretaria-demo").person_id == person.pk
    by = year.get("admin", "admin-demo" if own else "secretaria-demo")

    def load(level, issued_on):
        return certification_records.load(
            person, by=by, source=source, level=year.get("level", level),
            number=f"PROVA-T-{code}", issued_on=issued_on, verified=True,
        )  # fmt: skip

    january = datetime.date(int(row["Any"]), 1, 1)  # l'app desa així un any (RN-M02-66)
    if not note.startswith("PADI"):
        return load(row["Nivell"], january)
    level = "Advanced Open Water Diver" if "Advanced" in note else "Open Water Diver"
    origin = load(level, january)
    if imported:
        return load(row["Nivell"], year.day(note))
    return year.put("origin", code, origin)
