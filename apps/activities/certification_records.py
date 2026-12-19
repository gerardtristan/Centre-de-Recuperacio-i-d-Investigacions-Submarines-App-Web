"""Titulacions inicials: carregar-les a mà i verificar-les (T-M02-52, part de la T-M02-31;
RN-M02-32; AC29, P-459 i decisió 105).

- `load`: la secretaria, el responsable de cursos i sortides o l'administrador (AC29 amb «Sí»)
  carreguen una titulació d'una persona amb origen `declared` o `imported`, sense verificar.
  L'agència d'un nivell és la del nivell; la d'una especialitat, la que es doni.
- `verify`: els mateixos la verifiquen; queda qui i quan. Una de verificada no canvia. Només es
  verifiquen les declarades o importades: les del club i les de la federació ja ho són per origen.

- `declare` (RN-M02-66, P-1105): la persona declara una titulació seva (agència, nivell i any, sense
  foto: depèn de VC-56). Queda `declared` i sense verificar, «pendent de verificar»: en mode de
  bloqueig no compta fins que `verify` la verifica. L'any es desa com l'1 de gener d'aquell any
  (el model només té una data) i les pantalles en mostren només l'any.
- `load(verified=True)`: l'homologació a mà d'una sola persona (RN-M02-66): la secretaria
  carrega la titulació i, comprovat el carnet en persona, la deixa verificada en el mateix pas.

La Junta té AC29 de només consulta: no en carrega ni en verifica cap. Sense el permís, «no
trobat». Ningú no carrega ni verifica les seves pròpies titulacions (conflicte d'interès, com a
la fitxa del soci, S-M01-22). Tot queda al registre d'activitat, només amb identificadors (cap
nom ni número). La importació des de Cluber és `certification_import.py` (T-M02-31). La pantalla
és `views/admin_certifications.py` (T-M02-52b).
"""

import datetime

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.accounts.models import Account
from apps.core import audit

from . import permissions
from .models import (
    CertificationAgency,
    CertificationLevel,
    DiverCertification,
    TrainingCatalogueEntry,
)

S = DiverCertification.Source
LOADED = "activities.certification.loaded"
VERIFIED = "activities.certification.verified"
DECLARED = "activities.certification.declared"
MIN_YEAR = 1950  # límit de sanitat de l'any declarat, no un valor de negoci
MANUAL_SOURCES = (S.DECLARED, S.IMPORTED)


def _require(by, person_id, request) -> None:
    permissions.require(by, permissions.CERTIFICATIONS, request=request)
    if getattr(by, "person_id", None) == person_id:
        raise ValidationError(_("No pots carregar ni verificar les teves pròpies titulacions."))


@transaction.atomic
def load(
    person, *, by, source, level=None, speciality=None, agency=None, number="", issued_on=None,
    verified=False, request=None,
) -> DiverCertification:  # fmt: skip
    """RN-M02-32: una titulació carregada a mà queda sense verificar, tret que `verified`
    (RN-M02-66: la secretaria ha comprovat el carnet i la verifica en el mateix pas, tot o res)."""
    _require(by, person.pk, request)
    if source not in MANUAL_SOURCES:
        raise ValidationError(_("Una titulació carregada a mà és declarada o importada."))
    if (level is None) == (speciality is None):
        raise ValidationError(_("Cal un nivell o una especialitat, només un dels dos."))
    if level is not None and not isinstance(level, CertificationLevel):
        raise ValidationError(_("El nivell no és vàlid."))
    if speciality is not None and (
        not isinstance(speciality, TrainingCatalogueEntry) or speciality.kind != "speciality"
    ):
        raise ValidationError(_("L'especialitat no és vàlida."))
    number = (number or "").strip()
    if len(number) > 40:
        raise ValidationError(_("El número té 40 caràcters com a màxim."))
    certification = DiverCertification.objects.create(
        person=person, level=level, speciality=speciality, number=number, issued_on=issued_on,
        source=source, agency=level.agency if level is not None else agency,
    )  # fmt: skip
    audit.record(
        LOADED, actor=by, target=certification, details={"source": source}, request=request
    )
    return verify(certification, by=by, request=request) if verified else certification


@transaction.atomic
def declare(person, *, by, level, agency, year, request=None) -> DiverCertification:
    """RN-M02-66: la persona declara una titulació seva. Només a nom seu: el compte ha de ser el
    personal de la persona (si no, «no trobat»). Queda `declared` i sense verificar."""
    if not (
        isinstance(by, Account) and by.kind == Account.Kind.PERSONAL and by.person_id == person.pk
    ):
        raise Http404
    if not isinstance(level, CertificationLevel) or not level.active:
        raise ValidationError(_("Tria un nivell de la llista."))
    if not isinstance(agency, CertificationAgency) or not agency.active:
        raise ValidationError(_("Tria l'agència o federació."))
    if level.agency_id not in (None, agency.pk):
        raise ValidationError(_("Aquest nivell no és d'aquesta agència."))
    if isinstance(year, bool) or not isinstance(year, int):
        raise ValidationError(_("Escriu l'any en què te la vas treure."))
    if not MIN_YEAR <= year <= timezone.localdate().year:
        raise ValidationError(
            _("L'any ha d'estar entre %(min)s i l'any actual.") % {"min": MIN_YEAR}
        )
    if DiverCertification.objects.filter(person=person, level=level).exists():
        raise ValidationError(_("Ja tens aquest nivell apuntat."))
    certification = DiverCertification.objects.create(
        person=person, level=level, agency=agency, source=S.DECLARED,
        issued_on=datetime.date(year, 1, 1),
    )  # fmt: skip
    audit.record(
        DECLARED, actor=by, target=certification, details={"source": S.DECLARED}, request=request
    )
    return certification


@transaction.atomic
def verify(certification, *, by, now=None, request=None) -> DiverCertification:
    """RN-M02-32: qui i quan. Idempotent: una de verificada es torna tal com és."""
    _require(by, certification.person_id, request)
    locked = DiverCertification.objects.select_for_update().get(pk=certification.pk)
    if locked.is_verified:
        return locked
    if locked.source not in MANUAL_SOURCES:
        raise ValidationError(_("Només es verifiquen les titulacions declarades o importades."))
    locked.verified_by, locked.verified_at = by, now or timezone.now()
    locked.save(update_fields=["verified_by", "verified_at"])
    audit.record(VERIFIED, actor=by, target=locked, request=request)
    return locked
