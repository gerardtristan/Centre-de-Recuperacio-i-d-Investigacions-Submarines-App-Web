"""Catàleg, llocs i titulacions inventats de l'ampliació de les dades de demostració (MILLORES C4;
decisions 090 i 099). Només els crida `seed_demo_data`, que es nega fora de desenvolupament amb
`DEBUG` i amb una base que no sigui buida. Va al final del seed i passa pels serveis del 02, amb
els comptes de prova del responsable de cursos i sortides i de la secretaria.

Què crea: dues agències inventades amb tres nivells d'estrelles i dos de l'altra agència; cursos
i especialitats del catàleg; llocs de sortida i d'entrenament amb noms genèrics i preu; tipus de
sortida i subtipus de medi ambient que falten; i titulacions declarades i importades (unes
verificades, d'altres no) de socis i d'alguna persona que no ho és. Cap nom, preu ni nivell és
real, tots porten «de prova»; cap dada de contacte. Les titulacions d'origen del club les crea
l'emissió d'un certificat (`apps/activities/demo_rich_activities.py`), no pas aquest fitxer.
"""

import datetime
from dataclasses import dataclass

from django.utils import timezone

from . import catalogue, certification_records
from .models import DiverCertification, OutingType, TrainingCatalogueEntry

K = TrainingCatalogueEntry.Kind
S = DiverCertification.Source

# (nom, preu de soci, preu de no soci, places, nivell [índex a LEVELS] o `None`)
COURSES = [
    ("Bussejador 1 estrella (prova)", 15000, 19000, 8, 0),
    ("Bussejador 2 estrelles (prova)", 18000, 22000, 8, 1),
    ("Bussejador 3 estrelles (prova)", 22000, 27000, 6, 2),
]
SPECIALITIES = [
    ("Especialitat de prova: orientació submarina", 5000, 7000, 6),
    ("Especialitat de prova: fotografia submarina", 6500, 8500, 6),
    ("Especialitat de prova: busseig amb vaixell", 4500, 6500, 8),
]
# (nom, rang, índex a AGENCIES); el rang és únic a tota la llista de nivells.
LEVELS = [
    ("1 estrella (prova)", 30, 0),
    ("2 estrelles (prova)", 40, 0),
    ("3 estrelles (prova)", 50, 0),
]
OTHER_LEVELS = [
    ("Nivell A d'una altra agència (prova)", 32, 1),
    ("Nivell B d'una altra agència (prova)", 42, 1),
]
AGENCIES = ["Federació de prova", "Agència internacional de prova"]
# (nom, preu de soci, preu de no soci); sense preu: una piscina o l'aula, sense preu de sortida.
PLACES = [
    ("Illes de prova, a mar obert", 5500, 7500),
    ("Cap de prova, cala de l'est", 4500, 6500),
    ("Costa de prova, port esportiu", 4000, 6000),
    ("Platja de prova, fons de sorra", 3500, 5500),
    ("Piscina municipal de prova", None, None),
    ("Aula del club (prova)", None, None),
]
OUTING_TYPES = [("Bateig de mar (prova)", False)]
SUBTYPES = ["Seguiment de fauna (prova)", "Inventari de posidònia (prova)"]


@dataclass(frozen=True)
class Catalogue:
    levels: list  # nivells d'estrelles del club
    other_levels: list
    courses: list
    specialities: list
    places: dict  # nom → lloc
    outing_types: dict


def create_catalogue(*, manager, department, today=None) -> Catalogue:
    today = today or timezone.localdate()
    agencies = [catalogue.create_agency(by=manager, name=name) for name in AGENCIES]
    levels = [
        catalogue.create_level(by=manager, name=n, rank=r, agency=agencies[a]) for n, r, a in LEVELS
    ]
    other = [
        catalogue.create_level(by=manager, name=n, rank=r, agency=agencies[a])
        for n, r, a in OTHER_LEVELS
    ]
    courses = [
        catalogue.create_entry(
            by=manager,
            kind=K.COURSE,
            name=name,
            level=levels[level],
            default_places=places,
            price_member_cents=member,
            price_non_member_cents=guest,
            department=department,
            open_to_non_members=True,
            min_age=14,
            today=today,
        )  # fmt: skip
        for name, member, guest, places, level in COURSES
    ]
    specialities = [
        catalogue.create_entry(
            by=manager,
            kind=K.SPECIALITY,
            name=name,
            default_places=places,
            price_member_cents=member,
            price_non_member_cents=guest,
            department=department,
            today=today,
        )  # fmt: skip
        for name, member, guest, places in SPECIALITIES
    ]
    places = {}
    for name, member, guest in PLACES:
        place = catalogue.create_place(by=manager, name=name, notes="Lloc inventat.")
        if member is not None:
            start = today - datetime.timedelta(days=90)
            catalogue.change_place_price(
                place, by=manager, price_member_cents=member, price_non_member_cents=guest,
                valid_from=start, today=start, note="Dada de prova: preu de sortida del lloc.",
            )  # fmt: skip
        places[name] = place
    types = {
        name: catalogue.create_outing_type(
            by=manager, name=name, default_department=department, is_environmental=env
        )
        for name, env in OUTING_TYPES
    }
    for name in SUBTYPES:
        catalogue.create_subtype(by=manager, name=name)
    types |= {
        t.name: t
        for t in OutingType.objects.filter(
            name__in=["Sortida de busseig", "Sortida de medi ambient", "Sèniors", "Jornada oberta"]
        )
    }
    return Catalogue(levels, other, courses, specialities, places, types)


def load_certifications(*, secretary, cat: Catalogue, members, others) -> int:
    """Titulacions declarades i importades de `members` (persones sòcies) i `others` (no sòcies).
    Una de cada quatre queda per verificar; la resta, verificades per la secretaria."""
    plan = [
        (S.DECLARED, "level", 0, False), (S.IMPORTED, "level", 1, True),
        (S.DECLARED, "speciality", 0, True), (S.IMPORTED, "other", 0, False),
        (S.DECLARED, "level", 1, True), (S.IMPORTED, "speciality", 1, False),
    ]  # fmt: skip
    created = 0
    for i, person in enumerate([*members, *others]):
        if i % 4 == 3 and person in members:
            continue  # alguns socis no tenen cap titulació
        source, what, pos, verified = plan[i % len(plan)]
        kwargs = {
            "level": {"level": cat.levels[pos]},
            "other": {"level": cat.other_levels[pos]},
            "speciality": {"speciality": cat.specialities[pos]},
        }[what]
        certification = certification_records.load(
            person, by=secretary, source=source, number=f"PROVA-T-{i + 1:03d}",
            issued_on=datetime.date(2015 + i % 9, 1 + i % 12, 1 + i % 28), **kwargs,
        )  # fmt: skip
        if verified:
            certification_records.verify(certification, by=secretary)
        created += 1
    return created
