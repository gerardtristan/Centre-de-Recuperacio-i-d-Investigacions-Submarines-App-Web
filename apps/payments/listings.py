"""La cerca comuna dels llistats de pagaments i de tresoreria (ENC-121 a, decisió 134): el servei
de llistats del nucli (`core.listing`) més el que és dels diners, l'import i la referència de
transferència. Qui crida només hi passa el que el compte pot veure; aquí no es decideix cap
permís. L'IBAN no hi és mai: cap d'aquests models no en té cap camp, el del mandat no s'hi passa, i
el concepte del banc es desa amb els números de compte tapats (`bank_statement.mask`)."""

from django.db.models import Case, Q, Value, When

from apps.core.listing import full_name, matches
from apps.core.models import Person
from apps.core.money import parse_amount
from apps.treasury.references import charge_of_reference

NAMES = "members.list"  # P4: buscar pel nom d'una persona


def person_name(path):
    """El nom de la persona que hi ha al camí (`"charge__person__"`). El d'una persona anonimitzada
    no es veu, i tampoc no es busca."""
    active = Q(**{f"{path}status": Person.Status.ACTIVE})
    return Case(When(active, then=full_name(path)), default=Value(""))


def search(rows, text, *fields, person=None, amount=None, charges=None, number=None):
    """Les files on surt el text. `person`: el camí de la persona, només amb P4. `amount`: el camp
    de l'import. `charges`: de la clau d'un càrrec, la condició de les seves files. `number`: el
    camp del número de soci, que es busca sencer."""
    if not text:
        return rows
    if person:
        rows, fields = rows.alias(person_name=person_name(person)), [*fields, "person_name"]
    found = matches(text, *fields) if fields else Q(pk__in=[])
    if number and text.isdecimal():
        found |= Q(**{number: int(text)})
    if amount:
        try:  # el signe no hi compta: «4,50» i «-4,50» troben el mateix
            cents = parse_amount(text, signed=True)
            found |= Q(**{f"{amount}__in": [cents, -cents]})
        except ValueError:
            pass  # no és cap import
    if charges and (charge := charge_of_reference(text)):
        found |= charges(charge)
    return rows.filter(found)
