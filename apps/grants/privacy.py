"""RGPD dels ajuts (ENC-021; M09-ajuts-12; decisions 028 i 058, punt 7). Es registra a la base
comuna des de `GrantsConfig.ready`; la 00 no importa el mòdul.

La persona hi surt només com a responsable d'una sol·licitud o d'un requeriment d'esmena (amb rol
de tresorer, junta o administrador). Les sol·licituds són del club, no de la persona.

- **Exportació:** les sol·licituds i els requeriments de què és responsable (convocatòria, estat i
  dates); cap import ni text del club.
- **Anonimització:** res no canvia: el responsable queda lligat a la persona anonimitzada, que ja
  només porta la referència. Les entrades del registre de les sol·licituds no són de la persona i
  no se substitueixen (el responsable hi surt pel seu identificador, que porta a la referència).
- **Qui aprova l'esborrat** veu un avís si és responsable d'una sol·licitud oberta (no tancada) o
  d'un requeriment sense respondre (`describe`). Mentre `GRANTS_ERASE_OPEN_RESPONSIBLE_ALLOWED`
  és apagat (P-1044 A, decisió 128), l'esborrat no s'aprova fins que la sol·licitud oberta té una
  altra persona responsable (`blockers`). Encès, s'esborra i la sol·licitud surt a «Sense
  responsable» (RN-RP-12); els avisos dels terminis continuen anant al tresorer.
"""

from django.conf import settings
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from .models import GrantApplication, GrantRequirement


def _applications(person):
    return GrantApplication.objects.filter(responsible=person).select_related("call")


def _open_applications(person):
    return _applications(person).exclude(status=GrantApplication.Status.CLOSED)


def _requirements(person):
    return GrantRequirement.objects.filter(responsible=person).select_related("application__call")


def export_personal_data(person) -> dict:
    return {
        "sollicituds_de_que_es_responsable": [
            {
                "convocatoria": str(row.call),
                "estat": row.get_status_display(),
                "creada_el": row.created_at,
            }
            for row in _applications(person).order_by("created_at", "pk")
        ],
        "requeriments_de_que_es_responsable": [
            {
                "convocatoria": str(row.application.call),
                "rebut_el": row.received_on,
                "data_limit": row.due_on,
                "respost_el": row.answered_on,
            }
            for row in _requirements(person).order_by("received_on", "pk")
        ],
    }


def describe(person) -> list[str]:
    lines = []
    if count := _open_applications(person).count():
        lines.append(
            ngettext(
                "Avís: és responsable d'%(count)s sol·licitud d'ajut oberta. Cal que n'hi hagi "
                "una altra persona responsable («Sense responsable»).",
                "Avís: és responsable de %(count)s sol·licituds d'ajut obertes. Cal que n'hi hagi "
                "una altra persona responsable («Sense responsable»).",
                count,
            )
            % {"count": count}
        )
    if count := _requirements(person).filter(answered_on__isnull=True).count():
        lines.append(
            ngettext(
                "Avís: és responsable d'%(count)s requeriment d'esmena sense respondre; els avisos "
                "del termini continuaran anant al tresorer.",
                "Avís: és responsable de %(count)s requeriments d'esmena sense respondre; els "
                "avisos del termini continuaran anant al tresorer.",
                count,
            )
            % {"count": count}
        )
    return lines


def blockers(person) -> list[str]:
    if settings.GRANTS_ERASE_OPEN_RESPONSIBLE_ALLOWED or not _open_applications(person).exists():
        return []
    return [
        _(
            "És responsable d'una sol·licitud d'ajut oberta: l'esborrat no es pot aprovar fins "
            "que la sol·licitud tingui una altra persona responsable."
        )
    ]


def audit_targets(person) -> dict:
    return {}


def anonymise(person, *, by, request=None) -> None:
    """Res a fer: vegeu el docstring del mòdul."""
