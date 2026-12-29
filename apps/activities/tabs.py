"""Les pestanyes de la fitxa d'una activitat (ENC-146 i 150): cada una és una pàgina i només hi surt
si el compte la pot obrir. Cada vista torna a comprovar el seu permís."""

from django.urls import reverse
from django.utils.translation import gettext as _

from apps.core.permissions import has_perm

from . import comments, traits
from .permissions import MANAGE, can

MATERIAL = "equipment.participants.view"  # MT7: el material és del 03; aquí només l'enllaç


def of(account, activity, current) -> list[dict]:
    """`current`: la ruta de la pantalla que les pinta (un POST a una altra ruta també ho fa)."""
    tabs = [
        ("activity_detail", _("Resum"), can(account, MANAGE, write=False)),  # AC7
        (
            "equipment_activity_assignments",
            _("Material"),
            traits.has(activity, "is_diving") and has_perm(account, MATERIAL, activity),
        ),
        # AC14, o AC7 pels comentaris
        ("activity_environment", _("Impacte ambiental"), comments.can_see(account, activity)),
    ]
    return [
        {
            "url": reverse(f"administration:{name}", args=[activity.pk]),
            "label": label,
            "current": name == current,
        }
        for name, label, allowed in tabs
        if allowed
    ]
