"""Socis i persones inventats de l'ampliació de les dades de demostració (MILLORES C4; decisions
090 i 099). Només els crida `seed_demo_data`, que es nega fora de desenvolupament amb `DEBUG` i
amb una base que no sigui buida. Es creen al final, després de tots els altres casos, perquè cap
número ni cap identificador dels casos de la revisió (T-M01-27) canviï.

Tot passa pels serveis del 01, com a `demo_data`: alta presencial, aprovació, pagament, retornat,
impagat i baixa. Dades inventades: noms de fauna marina, passaports `PROVAS1…` i `PROVAN…`, correus
`@example.org`, telèfons `+34 600 000 …` i cap IBAN. La llavor només decideix les edats.
"""

import random
import unicodedata

from apps.core import charges
from apps.core.models import Charge, Person
from apps.core.persons import create_or_get

from . import cards, demo_data, member_requests, services

# (nom, cognom, tipus, cas, amb compte personal)
MEMBERS = [
    ("Aina", "Escórpora", "full", "active", True),
    ("Quim", "Rajada", "full", "active", False),
    ("Mireia", "Gerret", "full", "active", False),
    ("Roger", "Molva", "full", "active", True),
    ("Carlota", "Cavallot", "full", "active", False),
    ("Nil", "Alatxa", "full", "active", False),
    ("Berta", "Sípia", "full", "active", True),
    ("Marc", "Clòtxina", "full", "active", False),
    ("Jana", "Bonítol", "supporter", "active", False),
    ("Eloi", "Orada", "supporter", "active", True),
    ("Ramon", "Aranya", "full", "active", False),
    ("Pere", "Sargo", "full", "active", False),
    ("Lluc", "Esparrall", "full", "active", False),
    ("Gal·la", "Moll", "full", "pending", False),  # aprovat, quota sense pagar
    ("Dani", "Sorell", "supporter", "pending", False),
    ("Rut", "Mòlla", "full", "unpaid", False),
    ("Hug", "Garota", "full", "unpaid", False),
    ("Teo", "Tonyina", "full", "left", False),
    ("Alba", "Castanyola", "supporter", "left", False),
]
LABELS = {
    "active": "Soci actiu",
    "pending": "Soci pendent (quota sense pagar)",
    "unpaid": "Soci impagat (quota retornada)",
    "left": "Soci de baixa",
}
# Persones que no són sòcies: es poden inscriure a les activitats com a convidades (decisió 021).
NON_MEMBERS = [
    ("Lia", "Escurçana"),
    ("Nuri", "Gambeta"),
    ("Orestes", "Capellà"),
    ("Sira", "Verat"),
]
FIRST_NUMBER = 100  # els passaports de prova d'aquí no coincideixen amb els de `demo_data`


def _email(first, last):
    ascii_name = unicodedata.normalize("NFKD", f"{first}.{last}").encode("ascii", "ignore")
    return f"{ascii_name.decode().lower().replace('·', '')}@example.org"


def ages(seed) -> list[int]:
    """L'edat de cada soci: sempre la mateixa per a la mateixa llavor."""
    rng = random.Random(seed)  # noqa: S311 (reproduïble a propòsit; no protegeix res)
    return [rng.randint(22, 68) for _ in MEMBERS]


def create(*, secretary, treasurer, admin, password, seed=1954) -> list:
    """Crea els socis i les persones que no ho són. Torna els casos (`demo_data.Case`)."""
    b = demo_data._Builder(secretary=secretary, treasurer=treasurer, admin=admin, password=password)
    b.n = FIRST_NUMBER
    cases = []
    for (first, last, code, case, account), age in zip(MEMBERS, ages(seed), strict=True):
        mtype = b.full if code == "full" else b.supporter
        email = _email(first, last)
        request = b.submit(first, last, email, b.born(age), mtype)
        label = f"{LABELS[case]} ({mtype.name})"
        member = b.approve(request)
        if case in ("active", "unpaid", "left"):
            b.pay(member.fees.get())
            member.refresh_from_db()
        if case == "unpaid":
            fee = member.fees.get()
            # shortcut: la devolució la notificarà la 05b; fins aleshores, la transició de la 00.
            charges._transition(fee.charge, Charge.Status.RETURNED, by=b.system, reason="Prova")
            services.on_fee_returned(fee.pk)
            services.mark_unpaid(
                member, by=treasurer, effective_on=b.today, reason="Dada de prova: quota retornada."
            )
        if case == "left":
            cards.replace_card(member, by=b.system, reason="Dada de prova")
            leave = member_requests.request_leave(
                member, by=secretary, reason="Dada de prova: ho demana per escrit."
            )
            member_requests.approve_leave(leave, by=secretary, effective_on=b.today)
            member.refresh_from_db()
        login = b.personal(member.person) if account else None
        cases.append(demo_data.Case(label, member, member.person, login.login if login else ""))
    for i, (first, last) in enumerate(NON_MEMBERS, start=1):
        person, _created, _check = create_or_get(
            origin=Person.Origin.IN_PERSON,
            first_name=first,
            last_name=last,
            contact_email=_email(first, last),
            id_document_type=Person.DocumentType.PASSPORT,
            id_document_number=f"PROVAN{i:03d}",
        )
        cases.append(demo_data.Case("No soci (es pot inscriure com a convidat)", None, person))
    return cases
