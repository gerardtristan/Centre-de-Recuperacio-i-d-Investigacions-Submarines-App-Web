"""Les línies d'una llista de material o d'una activitat en un formulari (ENC-148). Els camps es
diuen com els envia la peça `equipment/_llista_material.html`; l'id és el del tipus de material.

Dues persones alhora (`SeenForm`): la pantalla torna a enviar el que va ensenyar. Qui desa només
canvia el que ha tocat i, si una altra persona ha canviat el mateix mentrestant, no es desa res."""

import re

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import quick_add

from .lists import MAX_QUANTITY
from .models import EquipmentType
from .views_kinds import TYPE

REQUIRED = (("1", gettext_lazy("Obligatori")), ("0", gettext_lazy("Opcional")))


class SeenForm(forms.Form):
    """Un formulari que sap què s'havia ensenyat: va amagat amb cada camp (`show_hidden_initial`).
    Qui el crea amb dades ja ha de tenir el bloqueig, perquè «ara» no canviï abans de desar."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.changed_by_others = []

    def watch(self, *names, acting=False) -> None:
        """Posa al dia el que aquesta persona no ha tocat i apunta el que han canviat totes dues.
        `acting`: hi actua encara que el valor sigui el mateix (treure la línia)."""
        data = self.data.copy()
        for name in names:
            field = self.fields[name]
            field.show_hidden_initial = True
            key, shown = self.add_prefix(name), self.add_initial_prefix(name)
            if key not in data:
                continue  # el que no arriba no es toca
            now = str(self.get_initial_for_field(field, name) or "")
            seen, mine = data.get(shown, now), data[key].strip()
            if mine == seen and not acting:
                data[key] = now
            elif seen != now and (acting or mine != now):
                texts = {str(value): text for value, text in getattr(field, "choices", ())}
                self.told(field.label, texts.get(now, now) if now else _("cap"))
            data[shown] = now  # ja se li diu: si torna a desar, val el seu canvi
        self.data = data

    def told(self, what, now) -> None:
        self.changed_by_others.append(_("%(what)s (ara, %(now)s)") % {"what": what, "now": now})

    def conflict(self) -> str:
        if not self.changed_by_others:
            return ""
        return _(
            "Una altra persona ha canviat això mentre ho tenies obert: %(what)s. No s'ha desat "
            "res. Si vols el teu canvi, torna a desar."
        ) % {"what": "; ".join(self.changed_by_others)}

    def clean(self):
        if self.changed_by_others:
            self.add_error(None, self.conflict())
        return super().clean()

    def seen(self) -> list[dict]:
        """Per a la peça, que pinta els camps ella mateixa: el que ha de tornar a enviar."""
        return [
            {"nom": self[name].html_initial_name, "valor": self.get_initial_for_field(field, name)}
            for name, field in self.fields.items()
            if field.show_hidden_initial
        ]


def saved(form, save) -> bool:
    """Tot o res; l'error, al formulari, amb el que s'havia escrit."""
    if not form.is_valid():
        return False
    try:
        with transaction.atomic():
            save()
    except ValidationError as error:
        form.add_error(None, error)
        return False
    return True


class LinesForm(SeenForm):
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
            error_messages={"invalid_choice": _("Aquest material ja no és a la llista.")},
        )  # fmt: skip
        free = EquipmentType.objects.filter(active=True).exclude(pk__in=self.lines)
        self.fields["nou_tipus"] = forms.ModelChoiceField(
            free,
            required=False,
            label=_("Material nou"),
            empty_label=_("Tria…"),
            error_messages={"invalid_choice": _("Aquest material ja hi és o ja no es pot triar.")},
        )
        self._add(("nou_obligatori", "nova_quantitat"), _("Material nou"), True, 1)
        quick_add.offer(request, self, nou_tipus=TYPE)
        if self.is_bound:
            self._told_gone()
        removed = self["treu"].value() or ()
        for pk in self.lines:
            names = f"quantitat_{pk}", f"obligatori_{pk}"
            self.watch(*names, acting=str(pk) in removed)

    def _told_gone(self) -> None:
        """Les línies que aquesta persona ha canviat i que una altra ha tret mentrestant."""
        shown = re.compile(r"initial-((?:quantitat|obligatori)_(\d+))")
        found = {
            int(match[2])
            for key in self.data
            if (match := shown.fullmatch(key)) and int(match[2]) not in self.lines
            and self.data.get(match[1], self.data[key]) != self.data[key]
        }  # fmt: skip
        for kind in EquipmentType.objects.filter(pk__in=found):
            self.told(kind.name, _("tret"))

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
        new = {"nou_tipus", "nou_obligatori", "nova_quantitat"}
        if not data.get("nou_tipus") and not new & set(self.errors):
            written = data.get("nou_obligatori") == "0" or (data.get("nova_quantitat") or 1) != 1
            if written:
                self.add_error("nou_tipus", _("Tria quin material hi vols afegir."))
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
        if general := self.non_field_errors():
            return general[0]
        for name, errors in self.errors.items():
            return f"{self.fields[name].label}. {errors[0]}"
        return ""
