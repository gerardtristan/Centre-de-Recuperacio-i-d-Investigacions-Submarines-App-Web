"""RGPD de les despeses (ENC-021; M09-12; decisions 028 i 058, punt 7). Es registra a la base
comuna des de `ExpensesConfig.ready`; la 00 no importa el mòdul.

Una despesa no porta cap persona (M09-6). La persona només hi surt com a avisada d'un document
il·legible que havia pujat (`DocumentIllegibleMark.notified_person`).

- **Exportació:** les marques de document il·legible de què va ser avisada (quin document, quan i
  si s'ha substituït). El motiu l'escriu el tresorer: va a les notes (`admin_notes`).
- **Anonimització:** res no canvia. La marca és part de la justificació de la despesa, un registre
  econòmic que no s'esborra ni es modifica (un activador de PostgreSQL ho impedeix): queda lligada
  a la persona anonimitzada. Les seves entrades del registre tampoc no se substitueixen.
"""

from django.utils.translation import gettext as _

from apps.core.privacy import note

from .models import DocumentIllegibleMark


def _marks(person):
    return DocumentIllegibleMark.objects.filter(notified_person=person)


def export_personal_data(person) -> dict:
    return {
        "documents_illegibles": [
            {
                "document": mark.get_document_display(),
                "marcat_el": mark.marked_at,
                "substituit_el": mark.replaced_at,
            }
            for mark in _marks(person).order_by("marked_at", "pk")
        ]
    }


def admin_notes(person) -> list[dict]:
    return [
        note(f"expenses.illegible_mark.{mark.pk}", _("Document il·legible (%(document)s)")
             % {"document": mark.get_document_display()}, mark.marked_at, mark.reason)
        for mark in _marks(person)
    ]  # fmt: skip


def audit_targets(person) -> dict:
    return {}


def anonymise(person, *, by, request=None) -> None:
    """Res a fer: vegeu el docstring del mòdul."""
