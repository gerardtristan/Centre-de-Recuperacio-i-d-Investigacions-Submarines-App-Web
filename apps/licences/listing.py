"""Llistat de llicències de la secretaria, amb filtres i venciments (T-M06-09; HU-M06-05; LC4 i
C6). Només lectura. La vista arriba amb la PR del nucli del 06.

- `found(actor, ...)`: les llicències que compleixen els filtres, per al servei comú de llistats
  (ENC-121). `rows` en fa les files, i `licence_list`, totes dues coses.
- Una fila per llicència amb l'estat que es veu (M06-5). El número
  federatiu, la categoria i el venciment només hi surten amb el camp C6 (059, CA-M06-33). Mai la
  data de naixement ni el document.
- `expiring(days, today)`: les vigents que caduquen d'aquí a `days` dies o menys (M06-8; per als
  trams de 60, 30 i 7 dies i per al 08).
"""

import datetime
from dataclasses import dataclass

from django.db.models import Case, IntegerField, Q, Value, When
from django.http import Http404
from django.utils import timezone

from apps.core import business_settings, charges
from apps.core.listing import between, full_name, matches
from apps.core.models import Person
from apps.core.permissions import effective_permissions, has_perm

from . import documents
from .models import Licence, ValidityRule

LIST_PERMISSION = "licences.list"  # LC4
DETAILS_FIELD = "licences.field.details"  # C6
TO_RENEW_DAYS = "licences.to_renew_days"  # VC-41
S = Licence.Status
# La caducitat que es veu: d'una llicència sense confirmar, cap (tampoc per filtrar ni ordenar).
SHOWN_EXPIRY = Case(When(expiry_confirmed=True, then="expires_on"))


@dataclass(frozen=True)
class LicenceRow:
    licence_id: int
    person_id: int
    person: Person  # ENC-122: per a l'enllaç a la fitxa (`{% persona %}`), amb el soci carregat
    person_name: str
    licence_type: str
    status: str  # estat que es veu (`Licence.Display`)
    origin: str
    category: str | None  # només amb C6
    expires_on: datetime.date | None  # només amb C6
    federation_number: str | None  # només amb C6
    payable_charge_id: int | None  # ENC-027: el càrrec pendent, només a qui el pot registrar a mà
    identity_missing: bool = False  # «Falta la còpia del DNI» (ENC-134), amb LC12 i C2


def expiring(days: int, today: datetime.date | None = None):
    """Vigents (no les d'un dia) que caduquen entre avui i d'aquí a `days` dies, per data i nom."""
    today = today or timezone.localdate()
    return (
        Licence.objects.filter(
            status=Licence.Status.ACTIVE,
            expiry_confirmed=True,
            expires_on__gte=today,
            expires_on__lte=today + datetime.timedelta(days=days),
        )
        .exclude(validity_rule=ValidityRule.SINGLE_DAY)
        .select_related("person", "licence_type", "charge")
        .order_by("expires_on", "person__last_name", "person__first_name", "pk")
    )


def to_renew(today: datetime.date | None = None):
    """Les que es veuen «Per renovar» (M06-5): vigents, ja començades, que caduquen dins dels dies
    de l'ajust (VC-41). La xifra del dashboard i el filtre per estat surten d'aquí (ENC-129)."""
    today = today or timezone.localdate()
    return expiring(business_settings.get(TO_RENEW_DAYS, today), today).filter(starts_on__lte=today)


def orders(details: bool, today: datetime.date) -> dict:
    """Les columnes que ordenen el llistat. La caducitat, només amb C6: primer la que caduca abans
    i, sempre al final, les caducades, les cancel·lades i les no tramitades (P-1303)."""
    name = ["person__last_name", "person__first_name"]
    found = {"titular": name, "tipus": ["licence_type__name", *name]}
    if details:
        closed = Q(shown_expiry__lt=today) | Q(status__in=[S.CANCELLED, S.LAPSED])
        # Sense valor, `Listing` les deixa al final en tots dos sentits.
        still_open = Case(
            When(closed, then=Value(None)), default=Value(1), output_field=IntegerField()
        )
        found["caduca"] = [still_open, "shown_expiry", *name]
    return found


def found(
    actor, *, today=None, licence_type=None, category=None, status=None, expiring_within=None,
    text="", by_name=True, dates=None,
):  # fmt: skip
    """LC4; sense permís, «no trobat». Filtres: tipus, categoria, estat que es veu, venciment
    (`expiring_within` dies), dates de caducitat i text (titular i, amb C6, número federatiu; una
    persona anonimitzada no es busca). Filtrar per categoria o caducitat demana C6. Sense `by_name`,
    el text només es busca al número: a la cerca global, el nom demana P4 (RN-M01-110)."""
    perms = effective_permissions(actor)
    if not has_perm(actor, LIST_PERMISSION, permissions=perms):
        raise Http404
    details = has_perm(actor, DETAILS_FIELD, permissions=perms)
    if not details and (category is not None or expiring_within is not None or dates):
        raise Http404
    today = today or timezone.localdate()
    if expiring_within is not None:
        licences = expiring(expiring_within, today)
    else:
        licences = Licence.objects.select_related("person", "licence_type", "charge").order_by(
            "person__last_name", "person__first_name", "-expires_on", "pk"
        )
    if licence_type is not None:
        licences = licences.filter(licence_type=licence_type)
    if category is not None:
        licences = licences.filter(licence_type__category=category)
    licences = licences.alias(shown_expiry=SHOWN_EXPIRY).filter(
        between(dates or {}, "shown_expiry")
    )
    if text:
        asked = (("full_name", by_name), ("federation_number", details))
        fields = [name for name, allowed in asked if allowed]
        licences = licences.alias(full_name=full_name("person__")).filter(
            matches(text, *fields), person__status=Person.Status.ACTIVE
        )
    if status == Licence.Display.TO_RENEW:
        licences = licences.filter(pk__in=to_renew(today).values("pk"))
    elif status is not None:  # l'estat que es veu es calcula: no és cap camp
        days = business_settings.get(TO_RENEW_DAYS, today)
        shown = [lic.pk for lic in licences if lic.display_status(today, days) == status]
        licences = licences.filter(pk__in=shown)
    return licences.select_related("person__member")


def licence_list(actor, *, today=None, **filters) -> list[LicenceRow]:
    return rows(actor, found(actor, today=today, **filters), today=today)


def rows(actor, licences, *, today=None) -> list[LicenceRow]:
    """Les files, amb el que el compte pot veure."""
    perms = effective_permissions(actor)
    details = has_perm(actor, DETAILS_FIELD, permissions=perms)
    today = today or timezone.localdate()
    to_renew_days = business_settings.get(TO_RENEW_DAYS, today)
    licences, shown = list(licences), []
    missing = documents.missing_identity(
        [row for row in licences
         if documents.may(actor, row.person, identity=True, permissions=perms)]
    )  # fmt: skip
    for licence in licences:
        shown.append(
            LicenceRow(
                licence_id=licence.pk,
                person_id=licence.person_id,
                person=licence.person,
                person_name=f"{licence.person.last_name}, {licence.person.first_name}".strip(", "),
                licence_type=licence.licence_type.name,
                status=licence.display_status(today, to_renew_days),
                origin=licence.origin,
                category=licence.licence_type.category if details else None,
                expires_on=licence.expires_on if details and licence.expiry_confirmed else None,
                federation_number=(licence.federation_number or None) if details else None,
                payable_charge_id=licence.charge_id
                if licence.charge
                and charges.can_record_manual_payment(actor, licence.charge, permissions=perms)
                else None,
                identity_missing=licence.pk in missing,
            )
        )
    return shown
