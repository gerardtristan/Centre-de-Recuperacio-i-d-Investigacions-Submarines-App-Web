"""Representant d'un convidat menor de 14 anys (ENC-025; P-1052 B, decisió 128; RN-M02-35).

Un convidat (qui no és soci) de menys de 14 anys no s'inscriu al web: ho fa el taulell (AC5), amb
el nom, el correu i el telèfon del pare, la mare o el tutor legal i la seva autorització per a
aquella activitat. És el mínim: cap document, cap dada de salut, i del menor no se'n desa ni correu
ni telèfon. L'autorització és de cada inscripció (`EnrolmentGuardian`), amb qui l'ha registrada i
quan.

- `needed(persona)`: convidat i menor de 14 anys avui. Sense data de naixement no se sap: no.
- `missing(inscripció)`: en necessita un i no en té (una inscripció d'abans de l'ENC-025). No se li
  ofereix ni accepta cap plaça fins que el taulell el registra (`guests.record_guardian`).
- `latest(persona)`: el representant més recent, per a la regla del destinatari dels correus
  (`members.recipients`), que és una sola per a tota la plataforma.

shortcut: els correus van al representant més recent del menor, no al de cada inscripció. Si dues
inscripcions vives tenen representants diferents, tots van a l'últim; caldria passar la inscripció
a la regla del destinatari i als enllaços de convidat.

Els menors de 14 a 17 anys i els socis menors no canvien (protocol de menors, §6): la decisió 128
només parla dels convidats de menys de 14 anys.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _lazy

from apps.accounts.invitations import MIN_AGE
from apps.core import audit
from apps.core.normalization import normalize_email
from apps.core.persons import age_on
from apps.members import services as members

from .models import EnrolmentGuardian

RECORDED = "activities.guardian.recorded"
CHANGED = "activities.guardian.changed"
FIELDS = ("name", "email", "phone")
REQUIRED = _lazy(
    "Cal el nom, el correu i el telèfon del pare, la mare o el tutor legal i la seva autorització "
    "per a aquesta activitat."
)
# Al web, sense dir per què ni cap altra dada (decisió 128).
CONTACT_CLUB = _lazy(
    "Aquesta inscripció no es pot fer des del web. Posa't en contacte amb el club i t'ajudarem."
)


def under_14(birth_date, today=None) -> bool:
    return birth_date is not None and age_on(birth_date, today or timezone.localdate()) < MIN_AGE


def needed(person, now=None) -> bool:
    today = timezone.localdate(now)
    return under_14(person.birth_date, today) and not members.is_member(person, on=today)


def missing(enrolment, now=None) -> bool:
    return (
        needed(enrolment.person, now)
        and not EnrolmentGuardian.objects.filter(enrolment=enrolment).exists()
    )


def latest(person):
    """`(quan, correu)` del representant més recent, o `None`."""
    return (
        EnrolmentGuardian.objects.filter(enrolment__person=person)
        .exclude(email="")
        .order_by("-authorised_at", "-pk")
        .values_list("authorised_at", "email")
        .first()
    )


def clean(data) -> dict:
    data = data or {}
    fields = {name: str(data.get(f"guardian_{name}") or "").strip() for name in FIELDS}
    if not all(fields.values()) or data.get("guardian_authorised") is not True:
        raise ValidationError(REQUIRED)
    return {**fields, "email": normalize_email(fields["email"])}


@transaction.atomic
def save(enrolment, data, *, by, request=None) -> EnrolmentGuardian:
    """Desa o corregeix el representant de la inscripció. Qui crida ja ha comprovat el permís. Al
    registre, l'alta sense cap dada seva; una correcció, amb el valor anterior (l'esborrat el
    substitueix, `privacy.audit_targets`)."""
    fields = clean(data)
    row = EnrolmentGuardian.objects.select_for_update().filter(enrolment=enrolment).first()
    created = row is None
    row = row or EnrolmentGuardian(enrolment=enrolment)
    changes = {name: (getattr(row, name), value) for name, value in fields.items()}
    if not created and all(old == new for old, new in changes.values()):
        return row
    for name, value in fields.items():
        setattr(row, name, value)
    row.authorised_at, row.recorded_by = timezone.now(), by
    row.full_clean(exclude=["enrolment", "recorded_by"])
    row.save()
    if created:
        audit.record(RECORDED, actor=by, target=row, details={"enrolment": enrolment.pk},
                     request=request)  # fmt: skip
    else:
        audit.record_changes(CHANGED, actor=by, target=row, changes=changes, request=request)
    return row
