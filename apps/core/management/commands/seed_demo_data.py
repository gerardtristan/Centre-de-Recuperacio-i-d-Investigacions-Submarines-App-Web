"""Dades inventades i reproduïbles per a captures, demostracions i la revisió conjunta. Mai en
producció.

Crea persones fictícies, textos legals de prova (inclosos els provisionals del butlletí i de les
imatges, [A validar]), consentiments, un departament i càrrecs en diversos estats, i els socis de
la revisió (T-M01-27, `apps/members/demo_data.py`): quotes, carnets, sol·licituds, llicències i
un fitxer de Cluber inventat. També la tresoreria (T-M04-18, `apps/treasury/demo_data.py`):
moviments, liquidacions, extractes en CSV i Norma 43, conciliació i remeses. Els pagaments
(T-M05b-17, `apps/payments/demo_data.py`): intents en cada estat, notificacions, una remesa
liquidada, retornats, una devolució, convidats i mandats. I les activitats (T-M02-25,
`apps/activities/demo_data.py`): catàleg, llocs, activitats en cada estat, inscrits i avaluacions,
amb l'instructor de prova soci i amb llicència tècnica (T-M02-30). I la web pública (T-M07-17,
`apps/website/demo_data.py`): contacte en cada estat, subscripcions i un butlletí en esborrany, i
les pàgines inicials publicades amb la portada encesa (R18-14, només a la demo i al staging).
Tot passa pels serveis, perquè el registre d'activitat quedi com quedaria de debò.

Comptes de prova (074, punt 21): un d'administració per a cada rol de la revisió, amb la
contrasenya de proves i el mateix secret TOTP públic de prova, i comptes personals per a alguns
socis. Només es creen quan l'ordre pot córrer (`check_can_run`): fora de desenvolupament amb
`DEBUG`, o amb una base que no sigui local i buida, es nega i no crea res.

Entorn de proves (decisió 090; `config/settings/staging.py`): hi corre sense `DEBUG`, contra la
base del servidor («db»), i els comptes d'administració fan servir el secret TOTP del servidor
(`STAGING_TOTP_SECRET`), mai el de prova, que continua refusat sense `DEBUG` (RN-M01-84).
"""

import base64
import binascii
import datetime
import random
import tempfile
import unicodedata
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.urls import reverse
from django.utils import timezone

from apps.accounts import demo_year as accounts_year
from apps.accounts.models import Account, TotpDevice
from apps.accounts.totp import DEMO_TOTP_SECRET
from apps.activities import demo_data as activities_demo
from apps.activities import demo_rich as activities_rich
from apps.activities import demo_rich_activities as activities_rich_activities
from apps.activities import demo_year as activities_year
from apps.activities import demo_year_outings as outings_year
from apps.activities import guests
from apps.core import audit, charges, consents, demo_year
from apps.core import demo_year_admin as admin_year
from apps.core.crypto import encrypt
from apps.core.models import Charge, Consent, LegalText, Payment, Person, Role
from apps.core.roles import assign_role, grant_initial_administrator
from apps.equipment import demo_data as equipment_demo
from apps.equipment import demo_year as equipment_year
from apps.expenses import demo_year as expenses_year
from apps.grants import demo_year as grants_year
from apps.licences import demo_year as licences_year
from apps.licences import demo_year_life as licences_life
from apps.licences import services as licences
from apps.licences import types as licence_types
from apps.licences.models import LicenceType, ValidityRule
from apps.margins import demo_year as margins_year
from apps.members import demo_data
from apps.members import demo_rich as members_rich
from apps.members import demo_year as members_year
from apps.members import demo_year_life as members_life
from apps.members.join import OPTIONAL_TEXT_CONTENT
from apps.payments import demo_data as payments_demo
from apps.payments import demo_year as payments_year
from apps.treasury import demo_data as treasury_demo
from apps.treasury import demo_year as treasury_year
from apps.treasury import demo_year_bank as bank_year
from apps.website import demo_data as website_demo
from apps.website import demo_year as website_year

ORIGIN = "seed_demo_data"
ADMIN_LOGIN = "admin-demo"
# L'única contrasenya de proves permesa (CLAUDE.md, `.gitleaks.toml`).
PASSWORD = "contrasenya-de-proves-1954"  # noqa: S105 (dada inventada de proves)
# Comptes d'administració de prova: identificador, nom i rol de la configuració inicial (059).
ROLE_ACCOUNTS = [
    (ADMIN_LOGIN, "Administració", Role.Code.ADMINISTRATOR),
    ("secretaria-demo", "Secretaria", Role.Code.SECRETARY),
    ("tresorer-demo", "Tresorer", Role.Code.TREASURER),
    ("president-demo", "President", Role.Code.PRESIDENT),
    ("instructor-demo", "Instructor", Role.Code.INSTRUCTOR),
    ("cursos-demo", "Cursos", Role.Code.COURSES_MANAGER),
]
# Conjunt «any» (docs/guies/dades-demo-any.md): el `plan` de cada app, que hi posa els seus fets.
YEAR_PLANS: list = [
    accounts_year.plan, treasury_year.plan, licences_year.plan, members_year.plan,
    members_life.plan, licences_life.plan, payments_year.plan,
    equipment_year.plan, activities_year.plan, outings_year.plan,
    margins_year.plan, expenses_year.plan, grants_year.plan,
    bank_year.plan,
    website_year.plan, admin_year.plan,
]  # fmt: skip
CLUBER_FILE = Path(tempfile.gettempdir()) / "cris-cluber-inventat.csv"
ALLOWED_SETTINGS = {"config.settings.dev", "config.settings.test"}
STAGING_SETTINGS = "config.settings.staging"
LOCAL_HOSTS = {"", "localhost", "127.0.0.1", "::1"}  # "" és el sòcol local de PostgreSQL
DEFAULT_SEED = 1954
PEOPLE = 12
# Codi de sortida quan la base ja té dades: l'arrencada del portàtil (deploy/proves/entrypoint.sh)
# el distingeix d'una càrrega que ha fallat (1, o 137 si el sistema la mata per falta de memòria).
HAS_DATA = 3

# Cognoms de fauna marina: no es poden confondre amb dades reals.
FIRST_NAMES = ["Anna", "Pau", "Laia", "Jordi", "Marta", "Oriol", "Núria", "Arnau", "Clara", "Biel"]
LAST_NAMES = ["Mero", "Llobarro", "Dorada", "Sard", "Pop", "Rap", "Corball", "Serrà", "Donzella"]


def demo_people(seed: int) -> list[dict]:
    """Les persones que crea l'ordre: sempre les mateixes per a la mateixa llavor."""
    rng = random.Random(seed)  # noqa: S311 (reproduïble a propòsit; no protegeix res)
    names = rng.sample([(f, la) for f in FIRST_NAMES for la in LAST_NAMES], PEOPLE)
    people = []
    for i, (first, last) in enumerate(names, start=1):
        ascii_name = unicodedata.normalize("NFKD", f"{first}.{last}").encode("ascii", "ignore")
        people.append(
            {
                "first_name": first,
                "last_name": last,
                # example.org és un domini reservat (RFC 2606): cap correu arriba a ningú.
                "contact_email": f"{ascii_name.decode().lower()}@example.org",
                "id_document_type": Person.DocumentType.PASSPORT,
                "id_document_number": f"PROVA{i:04d}",
                "origin": rng.choice([Person.Origin.WEB, Person.Origin.IN_PERSON]),
            }
        )
    return people


def is_staging() -> bool:
    """L'entorn de proves (090): la seva configuració i l'interruptor que només ella encén."""
    return settings.SETTINGS_MODULE == STAGING_SETTINGS and settings.DEMO_DATA_ALLOWED


def is_demo_environment() -> bool:
    """Desenvolupament amb DEBUG o l'entorn de proves (090): els dos únics llocs on l'ordre pot
    córrer i, per tant, on pot publicar la web (R18-14). És la mateixa condició de `check_can_run`;
    mai producció."""
    return is_staging() or (settings.SETTINGS_MODULE in ALLOWED_SETTINGS and settings.DEBUG)


def _valid_staging_secret(secret: str) -> bool:
    """Base32 d'almenys 160 bits (RFC 4226) i diferent del secret de prova, que és públic."""
    if not secret or secret == DEMO_TOTP_SECRET or len(secret) < 32:
        return False
    try:
        base64.b32decode(secret, casefold=True)
    except (binascii.Error, ValueError):
        return False
    return True


def totp_secret() -> str:
    """El secret dels comptes de prova: el del servidor a l'entorn de proves; si no, el de prova."""
    return settings.STAGING_TOTP_SECRET if is_staging() else DEMO_TOTP_SECRET


def demo_password() -> str:
    """La contrasenya del conjunt «any»: la de `DEMO_PASSWORD` (en local i a proves) o la única."""
    return settings.DEMO_PASSWORD or PASSWORD


def check_can_run() -> None:
    staging = is_staging()
    if not staging and (settings.SETTINGS_MODULE not in ALLOWED_SETTINGS or not settings.DEBUG):
        raise CommandError(
            "Només s'executa en desenvolupament o proves, amb DEBUG actiu. Mai en producció."
        )
    if staging and not _valid_staging_secret(settings.STAGING_TOTP_SECRET):
        raise CommandError(
            "A l'entorn de proves cal STAGING_TOTP_SECRET: base32 propi del servidor, de 32 "
            "caràcters o més, mai el secret de prova."
        )
    hosts = LOCAL_HOSTS | set(settings.DEMO_DATA_DB_HOSTS) if staging else LOCAL_HOSTS
    if connection.settings_dict["HOST"] not in hosts:
        raise CommandError("Només s'executa amb una base de dades local.")
    if Person.objects.exists() or Account.objects.exists() or LegalText.objects.exists():
        raise CommandError(
            "La base de dades no és buida. Fes servir una base de dades nova i migrada.",
            returncode=HAS_DATA,
        )


def _admin_account(login: str, first_name: str, person=None) -> Account:
    """Compte d'administració de prova, operatiu: contrasenya de proves i TOTP de prova."""
    person = person or Person.objects.create(
        first_name=first_name, last_name="Demo", origin=Person.Origin.IN_PERSON
    )
    account = Account.objects.create_admin(person, login, password=PASSWORD)
    TotpDevice.objects.create(
        account=account, secret_encrypted=encrypt(totp_secret()), confirmed_at=timezone.now()
    )
    return account


class Command(BaseCommand):
    help = "Crea dades inventades (persones, socis i comptes de prova) per a captures i revisió."

    def add_arguments(self, parser):
        parser.add_argument(
            "--conjunt",
            choices=["proves", "any"],
            default="proves",
            help="«proves», el de sempre; «any», un any de vida del club",
        )
        parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="llavor fixa")
        parser.add_argument(
            "--cluber-file", type=Path, default=CLUBER_FILE, help="on es desa el fitxer de Cluber"
        )
        parser.add_argument(
            "--without-cluber-batch",
            action="store_true",
            help="sense els socis importats ni el lot confirmat, per provar la previsualització",
        )

    def handle(self, *args, conjunt, seed, cluber_file, without_cluber_batch, **options):
        check_can_run()
        if conjunt == "any":
            year = demo_year.Year(password=demo_password(), totp_secret=totp_secret())
            for plan in YEAR_PLANS:
                plan(year)
            self._say("Càrrega de la demostració: mes simulat i fets fets (el total és aproximat).")
            done = year.run(progress=self._say)
            self._say(f"Conjunt «any»: {done} fets, fins al {year.today:%d/%m/%Y}.")
            return
        with transaction.atomic():
            counts, review = self._create(seed, with_cluber_batch=not without_cluber_batch)
        cluber_file.write_bytes(demo_data.cluber_file())
        out = self.stdout.write
        out(
            f"Llavor {seed}: {counts['people']} persones, {counts['charges']} càrrecs, "
            f"{counts['consents']} consentiments."
        )
        treasury = counts["treasury"]
        out(
            f"Tresoreria: {treasury['movements']} moviments, {treasury['settlements']} "
            f"liquidacions, {treasury['statements']} extractes (CSV i Norma 43) i remeses "
            f"«{treasury['remittances'][0]}» i «{treasury['remittances'][1]}»."
        )
        payments = counts["payments"]
        out(
            f"Pagaments: {payments['attempts']} intents, {payments['notifications']} "
            "notificacions, una remesa liquidada amb dos rebuts retornats, una devolució, "
            "pagaments de convidats i mandats actius, revocat, caducat i bloquejat."
        )
        activities = counts["activities"]
        out(
            f"Mòdul 02: {activities.entries} fitxes del catàleg, {activities.activities} "
            f"activitats i {activities.enrolments} inscripcions."
        )
        website = counts["website"]
        out(
            f"Mòdul 07: {website['messages']} missatges de contacte, "
            f"{website['subscriptions']} subscripcions al butlletí i un butlletí en esborrany."
        )
        live = website["live"]
        out(
            f"Web pública: {live['published']} pàgines publicades i la portada "
            f"{'encesa' if live['home'] else 'apagada'}."
        )
        if live["failed"]:
            out(f"  No s'han pogut publicar (queden en esborrany): {', '.join(live['failed'])}.")
        rich = counts["rich"]
        out(
            f"Ampliació: {rich['members']} socis més, {rich['others']} persones que no són "
            f"sòcies, {rich['certs']} titulacions, {rich['activities']} activitats i "
            f"{rich['enrolments']} inscripcions més."
        )
        out("")
        out(f"Administració: {reverse('administration:login')}  (contrasenya: {PASSWORD})")
        for login, _name, role in ROLE_ACCOUNTS:
            out(f"  {login:<16} {Role.Code(role).label}")
        if is_staging():
            # El secret del servidor no surt als registres: el rep la bústia de proves.
            out("Codi TOTP: el secret STAGING_TOTP_SECRET del servidor (el mateix per a tots).")
        else:
            out(f"Codi TOTP de prova: secret {DEMO_TOTP_SECRET} (el mateix per a tots).")
            out("  Afegeix-lo a una app d'autenticació o calcula el codi amb:")
            out(f"  python -c \"import pyotp; print(pyotp.TOTP('{DEMO_TOTP_SECRET}').now())\"")
        out("")
        out(f"Àrea personal: {reverse('accounts:login')}  (contrasenya: {PASSWORD})")
        for case in review.cases:
            number = f"núm. {case.member.member_number}" if case.member else "sense número"
            login = f" · entra amb {case.login}" if case.login else ""
            name = f"{case.person.first_name} {case.person.last_name}"
            out(f"  {case.label}: {name}, {number}{login}")
        out("")
        out(f"Carnet vàlid: {reverse('members:card_verify', args=[review.valid_token])}")
        out(f"Carnet revocat: {reverse('members:card_verify', args=[review.revoked_token])}")
        out(f"Fitxer de Cluber inventat: {cluber_file}")
        if not without_cluber_batch:
            out(
                "  Aquesta base ja té una importació de Cluber confirmada: la previsualització "
                "el rebutjarà. Per provar-la, carrega una base nova amb --without-cluber-batch."
            )

    def _say(self, line: str) -> None:
        """Surt al moment, també cap a un registre: arrenca.ps1 hi llegeix l'avanç."""
        self.stdout.write(line)
        self.stdout.flush()

    def _instructor(self, accounts, admin) -> Account:
        """T-M02-30 (RN-M02-26): l'instructor de prova és soci actiu amb una llicència tècnica
        vigent, perquè les sessions de prova tinguin instructor també en mode «bloqueig»."""
        secretary = accounts[Role.Code.SECRETARY]
        member = demo_data.instructor_member(
            secretary=secretary, treasurer=accounts[Role.Code.TREASURER], admin=admin,
            password=PASSWORD,
        )  # fmt: skip
        login, name, role = next(row for row in ROLE_ACCOUNTS if row[2] == Role.Code.INSTRUCTOR)
        account = _admin_account(login, name, person=member.person)
        assign_role(account, role, by=admin)
        technical = licence_types.create_type(
            name="Tècnic (prova)", category=LicenceType.Category.TECHNICAL,
            validity_rule=ValidityRule.DAYS_365, actor=accounts[Role.Code.TREASURER],
        )  # fmt: skip
        licences.declare_existing(
            member.person, technical, federation_number="PROVA-T-0001",
            expires_on=timezone.localdate() + datetime.timedelta(days=365), actor=secretary,
        )  # fmt: skip
        return account

    def _create(self, seed: int, *, with_cluber_batch: bool):
        rng = random.Random(seed)  # noqa: S311 (reproduïble a propòsit; no protegeix res)
        system = audit.system(ORIGIN)

        # L'instructor es crea després, sobre un soci de prova (T-M02-30).
        accounts = {
            role: _admin_account(login, name)
            for login, name, role in ROLE_ACCOUNTS
            if role != Role.Code.INSTRUCTOR
        }
        admin = accounts[Role.Code.ADMINISTRATOR]
        grant_initial_administrator(admin, origin=ORIGIN)
        for role, account in accounts.items():
            if role != Role.Code.ADMINISTRATOR:
                assign_role(account, role, by=admin)

        for kind, content in [
            ("privacy", "Text de prova de la política de privacitat, versió 1."),
            ("privacy", "Text de prova de la política de privacitat, versió 2."),
            # Butlletí i imatges: els textos de la 085 (G-4), primera versió.
            *OPTIONAL_TEXT_CONTENT.items(),
            # Formulari d'alta (T-M01-13). Textos de prova: no serveixen per a producció (H1).
            ("membership_terms", "Text de prova de les condicions de soci, versió 1."),
            # «Soc major d'edat» dels convidats del 02 (T-M02-34): la proposta [A validar: P-458].
            (guests.ADULT, guests.ADULT_PROPOSAL),
            # Alta d'un menor (068): l'autorització del pare, la mare o el tutor legal.
            (
                "guardian_authorization",
                "Text de prova: com a pare, mare o tutor legal, autoritzo l'alta del menor.",
            ),
        ]:
            consents.publish_text(kind, content, by=admin)
        # T-M01-16b: la versió de la junta (115) és la vigent; les de dalt en són l'historial.
        consents.publish_board_texts(by=admin)

        activities = charges.create_department("Activitats (prova)", by=admin)

        people = [Person.objects.create(**fields) for fields in demo_people(seed)]
        n_consents = n_charges = 0
        for person in people:
            in_person = person.origin == Person.Origin.IN_PERSON
            channel = Consent.Channel.IN_PERSON if in_person else Consent.Channel.WEB
            by = admin if in_person else None
            consents.grant(person, "privacy", channel=channel, by=by)
            n_consents += 1
            if rng.random() < 0.5:
                consents.grant(person, "newsletter", channel=channel, by=by)
                n_consents += 1
                if rng.random() < 0.3:
                    consents.withdraw(person, "newsletter", channel=channel, by=by)
                    n_consents += 1

            fee = charges.create_charge(
                person,
                kind=Charge.Kind.FEE,
                amount_cents=5000,
                concept="Quota de prova",
                origin=ORIGIN,
                by=system,
            )
            n_charges += 1
            outcome = rng.choice(["pending", "paid", "paid", "cancelled"])
            if outcome == "paid":
                charges.record_payment(
                    fee,
                    method=Payment.Method.CARD,
                    origin="provider",
                    by=system,
                    provider_status="prova",
                    provider_reference=f"PROVA-{fee.pk}",
                )
            elif outcome == "cancelled":
                charges.cancel(fee, "Dada de prova: anul·lat per mostrar l'estat.", by=admin)

            if rng.random() < 0.4:
                charges.create_charge(
                    person,
                    kind=Charge.Kind.ENROLMENT,
                    amount_cents=rng.choice([2500, 4000, 12000]),
                    concept="Inscripció de prova",
                    origin=ORIGIN,
                    department=activities,
                    by=system,
                )
                n_charges += 1

        review = demo_data.create(
            secretary=accounts[Role.Code.SECRETARY],
            treasurer=accounts[Role.Code.TREASURER],
            admin=admin,
            password=PASSWORD,
            with_cluber_batch=with_cluber_batch,
        )
        # Pagaments (T-M05b-17): el mandat caducat va abans de cap altre mandat (vegeu el mòdul).
        payments_demo.expired_mandate(
            admin=admin, secretary=accounts[Role.Code.SECRETARY], password=PASSWORD
        )
        # Tresoreria (T-M04-18): moviments, liquidacions, extractes, conciliació i remeses.
        treasury = treasury_demo.create(
            treasurer=accounts[Role.Code.TREASURER],
            secretary=accounts[Role.Code.SECRETARY],
            admin=admin,
            password=PASSWORD,
        )
        # Pagaments (T-M05b-17): intents, notificacions, remesa liquidada, retornats, devolució,
        # convidats i mandats.
        payments = payments_demo.create(
            treasurer=accounts[Role.Code.TREASURER],
            secretary=accounts[Role.Code.SECRETARY],
            admin=admin,
            review=review,
            password=PASSWORD,
        )
        accounts[Role.Code.INSTRUCTOR] = self._instructor(accounts, admin)
        # Activitats (T-M02-25): catàleg, llocs, activitats en cada estat, inscrits i avaluacions.
        activities_result = activities_demo.create(
            manager=accounts[Role.Code.COURSES_MANAGER],
            instructor=accounts[Role.Code.INSTRUCTOR],
            department=activities,
            participants=people[:4],
        )
        # Material (T-M03-20): centres, material típic, inventari i una revisió prevista.
        equipment = equipment_demo.create(admin=admin)
        counts = {"people": len(people), "charges": n_charges, "consents": n_consents}
        counts |= {"treasury": treasury, "payments": payments, "activities": activities_result}
        counts["equipment"] = equipment
        # Web pública (T-M07-17): contacte en cada estat, subscripcions i un butlletí esborrany.
        counts["website"] = website_demo.create(
            secretary=accounts[Role.Code.SECRETARY], admin=admin, publish=is_demo_environment()
        )
        counts["rich"] = self._rich(accounts, admin, activities, review)
        return counts, review

    def _rich(self, accounts, admin, department, review) -> dict:
        """Ampliació de la demostració (MILLORES C4): més socis en cada estat, persones que no ho
        són, catàleg, llocs i titulacions. Al final, perquè no canviï cap número dels casos de
        la revisió; els socis nous surten a la llista de casos de l'àrea personal."""
        secretary, treasurer = accounts[Role.Code.SECRETARY], accounts[Role.Code.TREASURER]
        cases = members_rich.create(
            secretary=secretary, treasurer=treasurer, admin=admin, password=PASSWORD
        )
        review.cases.extend(cases)
        catalogue = activities_rich.create_catalogue(
            manager=accounts[Role.Code.COURSES_MANAGER], department=department
        )
        active = [c.person for c in cases if c.member and c.member.status == "active"]
        others = [c.person for c in cases if c.member is None]
        certifications = activities_rich.load_certifications(
            secretary=secretary, cat=catalogue, members=active, others=others
        )
        made = activities_rich_activities.create(
            manager=accounts[Role.Code.COURSES_MANAGER],
            instructor=accounts[Role.Code.INSTRUCTOR],
            cat=catalogue,
            members=active,
            guests=others,
        )
        return {
            "members": len(cases) - len(others),
            "others": len(others),
            "certs": certifications,
            **made,
        }
