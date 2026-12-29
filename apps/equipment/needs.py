"""Necessitats de material a la inscripció (T-M03-07; P-M03-C; HU-M03-04; MT1).

El bloc es registra al 02 (`extensions.register_enrolment_section`) des del `ready()` del 03. El
formulari d'inscripció pregunta, per a cada material de l'activitat (ENC-148; RN-M03-17):

- **Obligatori:** «el porto» o «el necessito». Sense resposta no hi ha inscripció.
- **Opcional:** la casella «en vull». Si no es marca, no es desa res.

El 02 crida `section_save` dins la transacció de la inscripció, amb l'activitat bloquejada, també
per a la llista d'espera. Allà es torna a mirar tot: les línies poden haver canviat mentre
s'omplia el formulari.

- La talla (o els litres) només cal quan es necessita la peça: és el que farà servir l'assignació
  (T-M03-08). Si es porta la pròpia, es pot donar però no s'exigeix.
- Una resposta d'un tipus que l'activitat no demana, o no d'aquella manera, es rebutja.
- Un obligatori afegit quan ja hi ha gent inscrita no s'inventa cap resposta: `unanswered`.
- Són dades de la persona (talles): les veuen ella mateixa, el responsable de material i, per a les
  seves sessions, l'instructor (M03-4). Cap dada de salut.

**Fora d'aquesta peça:** canviar les necessitats després d'inscriure's i el RGPD del 03 (L-M03-07).
"""

from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.activities.models import Enrolment

from .measures import clean_measure
from .models import EquipmentNeed, EquipmentType
from .typical import activity_lines

SECTION_KEY = "equipment.needs"
NO_ANSWER = _("Falta dir si el porta o el necessita.")
OWN, NEED = "own", "need"
CHOICES = ((OWN, _("El porto")), (NEED, _("El necessito")))


def _asked(activity) -> list:
    """Les línies que es demanen: les dels tipus actius (un de desactivat no es podria assignar;
    P-1085)."""
    return [line for line in activity_lines(activity) if line.equipment_type.active]


def section_fields(activity, person=None) -> dict:
    """Camps del bloc del 03: per a cada tipus, la tria i la mida que porta el tipus."""
    fields = {}
    for line in _asked(activity):
        equipment_type = line.equipment_type
        pk = equipment_type.pk
        if line.is_required:
            answer = fields[f"need_{pk}"] = forms.ChoiceField(
                label=equipment_type.name, choices=CHOICES, widget=forms.RadioSelect,
                error_messages={"required": NO_ANSWER},
            )  # fmt: skip
        else:
            answer = fields[f"want_{pk}"] = forms.BooleanField(
                label=_("%(name)s: en vull") % {"name": equipment_type.name}, required=False
            )
        answer.material = equipment_type.name
        if equipment_type.sizing == EquipmentType.Sizing.SIZE:
            fields[f"size_{pk}"] = forms.CharField(label=_("Talla"), max_length=10, required=False)
        elif equipment_type.sizing == EquipmentType.Sizing.LITRES:
            fields[f"litres_{pk}"] = forms.DecimalField(
                label=_("Litres"), max_digits=4, decimal_places=1, required=False
            )
    return fields


def _answers(activity, data: dict) -> list[EquipmentNeed]:
    asked = {
        f"{'need' if line.is_required else 'want'}_{line.equipment_type.pk}": line.equipment_type
        for line in _asked(activity)
    }
    if any(data[key] and key not in asked for key in data if key.startswith(("need_", "want_"))):
        raise ValidationError(
            _("El material que demana aquesta activitat ha canviat. Torna'l a triar.")
        )
    needs = []
    for key, equipment_type in asked.items():
        choice = data.get(key)
        if key.startswith("want_"):
            if not choice:
                continue
            choice = NEED
        if choice not in (OWN, NEED):
            raise ValidationError(_("%(name)s: falta la resposta.") % {"name": equipment_type.name})
        size = data.get(f"size_{equipment_type.pk}") or ""
        litres = data.get(f"litres_{equipment_type.pk}")
        brings_own = choice == OWN
        if not brings_own or size or litres is not None:
            size, litres = clean_measure(equipment_type, size, litres)
        needs.append(
            EquipmentNeed(
                equipment_type=equipment_type, brings_own=brings_own, size=size, litres=litres
            )
        )
    return needs


def section_save(enrolment, data: dict) -> list[EquipmentNeed]:
    """Desa les necessitats de la inscripció. Torna a escriure-les totes si ja n'hi havia."""
    needs = _answers(enrolment.activity, data)
    EquipmentNeed.objects.filter(enrolment=enrolment).delete()
    for need in needs:
        need.enrolment = enrolment
    return EquipmentNeed.objects.bulk_create(needs)


def unanswered(activity, needs) -> dict[int, list]:
    """{inscripció confirmada: noms dels obligatoris sense resposta}: els que s'han afegit a
    l'activitat quan ja s'havia inscrit. `needs`: les de `needs_of`."""
    required = [line.equipment_type for line in _asked(activity) if line.is_required]
    if not required:
        return {}
    answered = {(need.enrolment_id, need.equipment_type_id) for need in needs}
    confirmed = activity.enrolments.filter(status=Enrolment.Status.CONFIRMED)
    return {
        pk: [kind.name for kind in required if (pk, kind.pk) not in answered]
        for pk in confirmed.values_list("pk", flat=True)
    }


def needs_of(activity):
    """Les necessitats de les inscripcions de l'activitat, per al material de l'activitat."""
    return (
        EquipmentNeed.objects.filter(enrolment__activity=activity)
        .select_related("equipment_type", "enrolment")
        .order_by("enrolment_id", "equipment_type__name")
    )
