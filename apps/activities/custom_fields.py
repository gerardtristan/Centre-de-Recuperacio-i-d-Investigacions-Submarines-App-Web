"""Dades pròpies (ENC-164, decisió 134; RN-M02-71): els camps que el club afegeix, sense programar
res, als resultats de medi ambient o a la fitxa de les activitats.

- **Definir-les** (`create`, `update` i `catalogue.set_active`): AC6. Cada canvi queda al registre
  amb el valor anterior. No s'esborren: es desactiven.
- **Amb algun valor desat**, no canvien de tipus de dada, d'unitat ni de lloc (P-1343): una suma no
  barreja mai unitats i ningú no passa a veure el que no podia. Tampoc no perden cap opció triada.
- **Els valors** (`save`) es desen amb els resultats o amb la fitxa, dins de la seva transacció, que
  ja ha comprovat el permís (AC14 o AC7) i ha bloquejat l'activitat. Un camp desactivat, o que ja no
  és d'aquell tipus, no es demana, però el valor que té es continua veient (`shown`).
- **Dues persones alhora** (P-1346 B): `version` és l'empremta del que s'ha vist; si ja no és la
  mateixa, `save` no desa res.
- Són internes: no surten a la web, ni als correus, ni al dashboard. Com les observacions, no són a
  les dades d'una persona (`privacy.py`): no s'hi escriuen persones.
"""

import datetime
import hashlib
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, F, OuterRef, Q, Sum, Value
from django.utils.dateformat import format as format_date
from django.utils.formats import number_format
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _lazy

from apps.core import audit, money

from . import catalogue, permissions
from .models import CustomField, CustomFieldValue, OutingType

K = CustomField.Kind
RESULTS, ACTIVITY = CustomField.Place.RESULTS, CustomField.Place.ACTIVITY
LISTS = (K.CHOICE, K.CHOICES)
FIELDS = ("name", "help_text", "kind", "unit", "options", "shown_in", "required", "order")
COLUMNS = {K.NUMBER: "number", K.EUROS: "cents"}  # els altres, al text
YES_NO = {"yes": _lazy("Sí"), "no": _lazy("No")}
MAX_LENGTH = {K.TEXT: 200, K.LONG_TEXT: 2000}
MAX_DIGITS, DECIMALS = 12, 3  # com la columna
MAX_ORDER = 32767  # com la columna
CHANGED = "changed"  # el codi de l'error si algú altre ha desat mentrestant
FIXED = ("kind", "unit", "shown_in")  # amb valors, no canvien


def _clean(data: dict) -> dict:
    data["name"] = catalogue._name(data["name"])
    for name in ("help_text", "unit", "options"):
        data[name] = (data.get(name) or "").strip()
    lines = (" ".join(line.split()) for line in data["options"].splitlines())
    data["options"] = "\n".join(dict.fromkeys(line for line in lines if line))
    if data["kind"] not in K.values or data["shown_in"] not in CustomField.Place.values:
        raise ValidationError(_("Tria el tipus de dada i on surt."))
    if data["unit"] and data["kind"] != K.NUMBER:
        raise ValidationError(_("Només un nombre porta unitat."))
    if bool(data["options"]) != (data["kind"] in LISTS):
        raise ValidationError(_("Escriu les opcions, una per línia, només si és una llista."))
    if data.get("required") and data["shown_in"] != RESULTS:  # P-1344
        raise ValidationError(_("Només pot ser obligatori un camp dels resultats."))
    if not 0 <= data.get("order", 0) <= MAX_ORDER:
        raise ValidationError(
            _("L'ordre ha de ser un nombre del 0 al %(max)s.") % {"max": MAX_ORDER}
        )
    return data


def create(*, by, outing_types=(), subtypes=(), request=None, **data) -> CustomField:
    permissions.require(by, permissions.CATALOGUE)
    with transaction.atomic():
        field = catalogue._create_named(CustomField, by=by, request=request, **_clean(data))
        field.outing_types.set(outing_types)
        field.subtypes.set(subtypes)
    return field


@transaction.atomic
def update(field, *, by, outing_types, subtypes, request=None, **data) -> list[str]:
    """Torna el que ha canviat. Canviar el nom no toca cap valor."""
    permissions.require(by, permissions.CATALOGUE)
    # Primer els tipus i després el camp, com qui desa una activitat: així no es bloquegen.
    list(
        OutingType.objects.select_for_update()
        .filter(pk__in=[t.pk for t in outing_types])
        .order_by("pk")
    )
    locked = CustomField.objects.select_for_update().get(pk=field.pk)
    data = _clean(data)
    if CustomField.objects.filter(name=data["name"]).exclude(pk=locked.pk).exists():
        raise ValidationError(_("Ja n'hi ha un amb aquest nom."))
    if locked.values.exists() and any(data[n] != getattr(locked, n) for n in FIXED):
        raise ValidationError(
            _(
                "Aquest camp ja té valors: no se'n pot canviar el tipus de dada, la unitat ni on "
                "surt. Desactiva'l i crea'n un de nou."
            )
        )
    if locked.kind in LISTS:
        gone = set(locked.options.splitlines()) - set(data["options"].splitlines())
        chosen = locked.values.values_list("text", flat=True) if gone else ()
        if used := sorted(gone & {line for text in chosen for line in text.splitlines()}):
            raise ValidationError(
                _("Hi ha activitats amb aquesta opció, que no es pot treure: %(names)s.")
                % {"names": ", ".join(used)}
            )
    changes = {n: (getattr(locked, n), data[n]) for n in FIELDS if getattr(locked, n) != data[n]}
    for name in changes:
        setattr(locked, name, data[name])
    locked.save(update_fields=FIELDS)
    for name, chosen in (("outing_types", outing_types), ("subtypes", subtypes)):
        rows = getattr(locked, name)
        old, new = sorted(row.pk for row in rows.all()), sorted(row.pk for row in chosen)
        if old != new:
            rows.set(chosen)
            changes[name] = (old, new)
    audit.record_changes(
        catalogue.ENTRY_UPDATED, actor=by, target=locked, changes=changes, request=request
    )
    return sorted(changes)


# --- Els valors -----------------------------------------------------------------------------------


def asked(shown_in, outing_type=None, subtype=None):
    """Els camps que es demanen a una activitat d'aquest tipus i subtipus. Un curs no en té: només
    els camps que surten a totes."""
    scope = Q(outing_types=None, subtypes=None)
    if outing_type:
        scope |= Q(outing_types=outing_type)
    if subtype:
        scope |= Q(subtypes=subtype)
    return CustomField.objects.filter(scope, active=True, shown_in=shown_in).distinct()


def asked_of(activity, shown_in):
    return asked(shown_in, activity.outing_type, activity.subtype)


def raw(value):
    """El que hi ha desat: `Decimal`, cèntims o text; sense fila, `None`."""
    return value and getattr(value, COLUMNS.get(value.field.kind, "text"))


def _check(field, value):
    """El valor tal com es desa, o `None` si no n'hi ha."""
    if value in (None, "", []):
        return None
    kind, valid = field.kind, True
    if kind == K.NUMBER:
        valid = isinstance(value, Decimal) and value.is_finite()
        valid = valid and abs(value) < 10 ** (MAX_DIGITS - DECIMALS)
        valid = valid and value == round(value, DECIMALS)
    elif kind == K.EUROS:
        valid = catalogue._cents(value) <= money.MAX_CENTS
    elif kind == K.DATE:
        valid = isinstance(value, datetime.date) and not isinstance(value, datetime.datetime)
        value = value.isoformat() if valid else value
    elif kind == K.YES_NO:
        valid = value in YES_NO
    elif kind in LISTS:
        chosen = value if isinstance(value, list) else [value]
        options = field.options.splitlines()
        valid = set(chosen) <= set(options) and (kind == K.CHOICES or len(chosen) == 1)
        value = "\n".join(option for option in options if option in chosen)
    else:
        value = value.strip()
        valid = len(value) <= MAX_LENGTH[kind]
    if not valid:
        raise ValidationError(_("«%(name)s» té un valor que no val.") % {"name": field.name})
    return value if value != "" else None


def version(activity, shown_in, *more) -> str:
    """Empremta del que hi ha desat (i de `more`), com `reassign.version`; sense res, buida. S'ha de
    llegir abans que el que s'ensenya: així un canvi d'entremig es nota en desar."""
    held = sorted((value.field_id, str(raw(value))) for value in _values(activity, shown_in))
    if not held and not any(more):
        return ""
    return hashlib.sha256(repr((more, held)).encode()).hexdigest()[:16]


def save(activity, shown_in, values: dict, *, by, action, seen=None, request=None) -> bool:
    """Desa els valors ({id del camp: valor}); torna si n'ha canviat cap. El que no hi ve es queda
    com és. S'ha de cridar amb l'activitat bloquejada i el permís comprovat. `seen`: la versió que
    ha vist qui desa."""
    # Bloquejats: ningú no en pot canviar el tipus ni les opcions fins que acabem.
    fields = CustomField.objects.filter(
        pk__in=asked_of(activity, shown_in).values("pk"), active=True, shown_in=shown_in
    )
    fields = {field.pk: field for field in fields.select_for_update().order_by("pk")}
    if set(values) - set(fields):
        raise ValidationError(_("Hi ha una dada que no es demana en aquesta activitat."))
    held = {v.field_id: raw(v) for v in _values(activity, shown_in)}
    new = {pk: _check(fields[pk], value) for pk, value in values.items()}
    if missing := [
        f.name for pk, f in fields.items() if f.required and new.get(pk, held.get(pk)) is None
    ]:
        raise ValidationError(_("Falten dades obligatòries: %(fields)s.")
                              % {"fields": ", ".join(missing)})  # fmt: skip
    changes = {pk: (held.get(pk), value) for pk, value in new.items() if held.get(pk) != value}
    if changes and seen is not None and seen != version(activity, shown_in):
        raise ValidationError(
            _(
                "Algú ha canviat les dades pròpies mentrestant i no s'ha desat res. Els "
                "camps que no coincideixen diuen què hi ha ara: compara-ho i torna a desar."
            ),
            code=CHANGED,
        )
    for pk, (_old, value) in changes.items():
        if value is None:
            activity.custom_values.filter(field=pk).delete()
        else:
            column = COLUMNS.get(fields[pk].kind, "text")
            activity.custom_values.update_or_create(field=fields[pk], defaults={column: value})
    for pk, pair in changes.items():
        # Al registre, el nom i els valors com es llegien aquell dia: qui el mira no sap què és el
        # camp 12, i el nom i les opcions poden canviar.
        old, new = (None if value is None else display(fields[pk], value) for value in pair)
        audit.record(
            action, actor=by, target=activity, request=request, field=f"custom_field_{pk}",
            old=old, new=new, details={"field_label": fields[pk].name},
        )  # fmt: skip
    return bool(changes)


def _plain(value) -> Decimal:
    """Sense els zeros de la columna: «12.500» és 12.5, i 100 no es torna 1E+2."""
    return Decimal(format(value.normalize(), "f"))


def _values(activity, shown_in):
    return activity.custom_values.filter(field__shown_in=shown_in).select_related("field")


def display(field, value) -> str:
    """El valor (`raw`) o la suma, com es llegeix; sense valor, buit."""
    if value is None:
        return ""
    if field.kind == K.NUMBER:
        text = number_format(value.normalize(), force_grouping=True)
        return f"{text} {field.unit}".strip()
    if field.kind == K.EUROS:
        return money.euros(value)
    if field.kind == K.YES_NO:
        return str(YES_NO[value])
    if field.kind == K.DATE:
        return format_date(datetime.date.fromisoformat(value), "d/m/Y")
    return ", ".join(value.splitlines()) if field.kind in LISTS else value


def shown(activity, shown_in) -> list[tuple]:
    """(camp, text) per llegir: el que es demana i el que té valor encara que ja no es demani."""
    values = {
        value.field: display(value.field, raw(value)) for value in _values(activity, shown_in)
    }
    fields = {*asked_of(activity, shown_in), *values}
    return [(f, values.get(f, "")) for f in _in_order(fields)]


def _in_order(fields) -> list[CustomField]:
    return sorted(fields, key=lambda f: (f.order, f.name))


def sums(rows, group=None) -> dict:
    """{grup: {camp: suma}} dels nombres i els imports dels resultats de les activitats de `rows`;
    sense `group`, un sol grup (""). Cada suma és d'un sol camp: mai no barreja unitats."""
    found = CustomFieldValue.objects.filter(
        activity__in=rows, field__shown_in=RESULTS, field__kind__in=COLUMNS
    ).annotate(group=F(f"activity__{group}") if group else Value(""))
    found = found.values_list("group", "field").annotate(Sum("number"), Sum("cents"))
    fields = CustomField.objects.in_bulk({pk for _group, pk, *_sums in found})
    totals = {}
    for name, pk, number, cents in found:
        totals.setdefault(name, {})[fields[pk]] = cents if number is None else number
    return totals


def row(fields, held: dict) -> list[tuple]:
    """(camp, valor, text) de cada camp de `fields`, tingui valor o no."""
    return [(f, held.get(f), display(f, held.get(f))) for f in _in_order(fields)]


def columns() -> list[CustomField]:
    """Les columnes del CSV: els camps dels resultats que són actius o tenen algun valor."""
    held = Exists(CustomFieldValue.objects.filter(field=OuterRef("pk")))
    return list(CustomField.objects.filter(Q(active=True) | held, shown_in=RESULTS))


def results_of(rows) -> dict:
    """{id de l'activitat: {camp: valor}} dels resultats de les activitats de `rows`."""
    found = {}
    values = CustomFieldValue.objects.filter(activity__in=rows, field__shown_in=RESULTS)
    for value in values.select_related("field"):
        found.setdefault(value.activity_id, {})[value.field] = raw(value)
    return found


def header(field) -> str:
    """El títol de la columna del CSV, amb la unitat; un import, en euros."""
    return f"{field.name} ({money.CURRENCY})" if field.kind == K.EUROS else field.label


def cell(field, value) -> str:
    """Un nombre va al CSV sense unitat ni punt dels milers («1234,5»), per poder-lo sumar."""
    if value is None or field.kind not in COLUMNS:
        return display(field, value)
    if field.kind == K.EUROS:
        return number_format(Decimal(value) / 100, decimal_pos=2)
    return number_format(_plain(value))


def initial(activity, shown_in) -> dict:
    """{id del camp: valor} per omplir el formulari."""
    found = {}
    for each in _values(activity, shown_in):
        value = raw(each)
        if each.field.kind == K.NUMBER:
            value = _plain(value)
        elif each.field.kind == K.DATE:
            value = datetime.date.fromisoformat(value)
        found[each.field_id] = value.splitlines() if each.field.kind == K.CHOICES else value
    return found


def copy(original, new) -> None:
    """Duplicar (criteri 7): els de la fitxa que encara es demanen; els dels resultats, no."""
    CustomFieldValue.objects.bulk_create(
        CustomFieldValue(activity=new, field_id=v.field_id, number=v.number, cents=v.cents,
                         text=v.text)
        # Per identificador, com `save`: dues persones alhora no es bloquegen.
        for v in original.custom_values.filter(
            field__in=asked_of(new, ACTIVITY)
        ).order_by("field_id")
    )  # fmt: skip
