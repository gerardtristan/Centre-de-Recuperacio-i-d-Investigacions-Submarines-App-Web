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
- `withdraw` i `reject` (RN-M02-66, P-1117 C, decisió 131): mentre no s'ha verificat ni rebutjat,
  la persona **retira** una declaració seva (s'esborra) i qui té AC29 la pot **rebutjar** amb
  motiu (la persona ho veu i en rep l'avís; pot tornar a declarar el nivell). En tots dos casos es
  torna a mirar què li falta a les activitats on és inscrita (`requirement_acceptance.rechecked`).
- L'ajust `ENABLED_KEY` (VC-74) apaga les declaracions noves. Les que hi ha es continuen veient,
  verificant, rebutjant i retirant.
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
from django.db.models import ProtectedError
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.accounts.models import Account
from apps.core import audit, business_settings, notices

from . import certifications, permissions, requirement_acceptance
from .models import (
    CertificationAgency,
    CertificationFiling,
    CertificationLevel,
    DiverCertification,
    TrainingCatalogueEntry,
)

S = DiverCertification.Source
LOADED = "activities.certification.loaded"
VERIFIED = "activities.certification.verified"
DECLARED = "activities.certification.declared"
WITHDRAWN = "activities.certification.withdrawn"
REJECTED = "activities.certification.rejected"
ENABLED_KEY = "activities.declared_certifications_enabled"  # VC-74
MAX_REASON = 500
MIN_YEAR = 1950  # límit de sanitat de l'any declarat, no un valor de negoci
MANUAL_SOURCES = (S.DECLARED, S.IMPORTED)


def _require(by, person_id, request) -> None:
    permissions.require(by, permissions.CERTIFICATIONS, request=request)
    if getattr(by, "person_id", None) == person_id:
        raise ValidationError(
            _("No pots carregar, verificar ni rebutjar les teves pròpies titulacions.")
        )


def _require_own(by, person_id) -> None:
    """Només el compte personal de la persona; si no, «no trobat»."""
    personal = isinstance(by, Account) and by.kind == Account.Kind.PERSONAL
    if not personal or by.person_id != person_id:
        raise Http404


def _locked_undecided(certification) -> DiverCertification:
    locked = get_object_or_404(DiverCertification.objects.select_for_update(), pk=certification.pk)
    if not locked.is_undecided:
        raise ValidationError(
            _("Aquesta titulació ja està verificada o rebutjada, o no és una declaració.")
        )
    return locked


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
    _require_own(by, person.pk)
    if not business_settings.get(ENABLED_KEY):
        raise ValidationError(_("Ara mateix no es poden declarar titulacions."))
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
    if certifications.of(person).filter(level=level).exists():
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
    if locked.is_rejected:
        raise ValidationError(_("Aquesta titulació s'ha rebutjat."))
    if locked.source not in MANUAL_SOURCES:
        raise ValidationError(_("Només es verifiquen les titulacions declarades o importades."))
    locked.verified_by, locked.verified_at = by, now or timezone.now()
    locked.save(update_fields=["verified_by", "verified_at"])
    audit.record(VERIFIED, actor=by, target=locked, request=request)
    return locked


@transaction.atomic
def withdraw(certification, *, by, request=None) -> None:
    """RN-M02-66 (P-1117 C): la persona treu una declaració seva. S'esborra; al registre en queda
    el nivell o l'especialitat, amb els identificadors."""
    _require_own(by, certification.person_id)
    locked = _locked_undecided(certification)
    audit.record(
        WITHDRAWN, actor=by, target=locked,
        details={"level": locked.level_id, "speciality": locked.speciality_id}, request=request,
    )  # fmt: skip
    try:
        with requirement_acceptance.rechecked(locked.person, by=by, request=request):
            locked.delete()
    except ProtectedError as error:
        raise ValidationError(
            _(
                "Aquesta titulació té una homologació demanada o una foto del carnet: "
                "no la pots retirar."
            )
        ) from error


@transaction.atomic
def reject(certification, *, by, reason, request=None) -> DiverCertification:
    """RN-M02-66 (P-1117 C): la secretaria no accepta una declaració, amb motiu."""
    _require(by, certification.person_id, request)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Escriu el motiu del rebuig."))
    if len(reason) > MAX_REASON:
        raise ValidationError(
            _("El motiu no pot passar de %(max)s caràcters.") % {"max": MAX_REASON}
        )
    locked = _locked_undecided(certification)
    if locked.filings.filter(status__in=CertificationFiling.OPEN).exists():
        raise ValidationError(_("Té una homologació oberta: tanca-la abans."))
    with requirement_acceptance.rechecked(locked.person, by=by, request=request):
        locked.rejected_by, locked.rejected_at = by, timezone.now()
        locked.rejection_reason = reason
        locked.save(update_fields=["rejected_by", "rejected_at", "rejection_reason"])
    audit.record(REJECTED, actor=by, target=locked, reason=reason, request=request)
    notices.create_for_person(
        locked.person, _("La titulació que vas declarar s'ha rebutjat"),
        _("%(level)s: el motiu és a «Les meves titulacions».") % {"level": locked},
        url=reverse("activities:my_certifications"),
    )  # fmt: skip
    return locked
