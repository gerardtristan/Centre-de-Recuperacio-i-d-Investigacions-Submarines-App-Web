"""Les línies d'una llista de material o d'una activitat en un formulari (ENC-148). Els camps es
diuen com els envia la peça `equipment/_llista_material.html`; l'id és el del tipus de material."""

from django import forms
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import quick_add

from .lists import MAX_QUANTITY
from .models import EquipmentType
from .views_kinds import TYPE

REQUIRED = (("1", gettext_lazy("Obligatori")), ("0", gettext_lazy("Opcional")))


class LinesForm(forms.Form):
    """Cada línia que s'ha ensenyat i una de nova. Un camp que no arriba no és una línia que es
    treu: es queda com està."""

    def __init__(self, data=None, *, request, lines, **kwargs):
        super().__init__(data, **kwargs)
        self.lines = {line.equipment_type.pk: line for line in lines}
        for pk, line in self.lines.items():
            names = f"obligatori_{pk}", f"quantitat_{pk}"
            now = line.is_required, line.quantity_per_participant
            self._add(names, line.equipment_type.name, *now)
        self.fields["treu"] = forms.TypedMultipleChoiceField(
            choices=[(pk, line.equipment_type.name) for pk, line in self.lines.items()],
            coerce=int, required=False, label=_("Treu"),
        )  # fmt: skip
        free = EquipmentType.objects.filter(active=True).exclude(pk__in=self.lines)
        self.fields["nou_tipus"] = forms.ModelChoiceField(
            free, required=False, label=_("Material nou"), empty_label=_("Tria…")
        )
        self._add(("nou_obligatori", "nova_quantitat"), _("Material nou"), True, 1)
        quick_add.offer(request, self, nou_tipus=TYPE)

    def _add(self, names, material, is_required, amount):
        self.fields[names[0]] = forms.ChoiceField(
            choices=REQUIRED, initial="1" if is_required else "0", required=False,
            label=_("%(name)s: obligatori o opcional") % {"name": material},
        )  # fmt: skip
        self.fields[names[1]] = forms.IntegerField(
            min_value=1, max_value=MAX_QUANTITY, initial=amount, required=False,
            label=_("%(name)s: quantitat per participant") % {"name": material},
        )  # fmt: skip

    def clean(self):
        data = super().clean()
        for pk in self.lines:
            name = f"quantitat_{pk}"
            if pk in data.get("treu", ()):
                self.errors.pop(name, None)  # es treu: la quantitat ja no hi fa res
            elif name in self.data and name not in self.errors and data.get(name) is None:
                self.add_error(name, _("Posa la quantitat, o treu la línia."))
        return data

    def rows(self) -> list[dict]:
        """Cada línia, amb el que s'ha escrit."""
        removed = self["treu"].value() or ()
        return [
            {
                "line": line,
                "required": self[f"obligatori_{pk}"],
                "amount": self[f"quantitat_{pk}"],
                "removed": str(pk) in removed,
            }
            for pk, line in self.lines.items()
        ]

    def changes(self) -> dict:
        """{tipus: (quantitat, obligatori)}: el que canvia, el que es treu i el que s'afegeix."""
        found, data = {}, self.cleaned_data
        for pk, line in self.lines.items():
            now = line.quantity_per_participant, line.is_required
            if pk in data["treu"]:
                found[line.equipment_type] = (0, line.is_required)
                continue
            required = data[f"obligatori_{pk}"]
            value = (data.get(f"quantitat_{pk}") or now[0], required == "1" if required else now[1])
            if value != now:
                found[line.equipment_type] = value
        if new := data["nou_tipus"]:
            found[new] = (data["nova_quantitat"] or 1, data["nou_obligatori"] != "0")
        return found

    def first_error(self) -> str:
        """Per a la peça de la llista, que només en diu un, a dalt."""
        for name, errors in self.errors.items():
            label = "" if name == "__all__" else f"{self.fields[name].label}. "
            return f"{label}{errors[0]}"
        return ""
