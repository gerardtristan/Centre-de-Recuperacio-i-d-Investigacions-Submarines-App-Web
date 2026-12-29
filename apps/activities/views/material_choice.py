"""La tria del material en inscriure's (ENC-148; RN-M03-17): la mateixa peça
(`core/inscripcio/_material_tria.html`) i les mateixes comprovacions per al soci, per al no soci amb
compte i a la inscripció presencial. Les preguntes són del 03 (`apps/equipment/needs.py`) i arriben
per `extensions`, amb el nom prefixat; la peça envia `need_<id>`, `size_<id>`, `litres_<id>` i
`opcional`, i aquí es tornen a prefixar. El servei del 03 ho torna a comprovar tot en desar."""

from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

PREFIX = "equipment_needs__"
CHANGED = gettext_lazy(
    "El material que demana aquesta activitat ha canviat mentre feies la inscripció. Revisa'l."
)


MISSING = gettext_lazy("Falta dir si el portes o el necessites.")


def posted(fields, post) -> dict:
    """El que ha enviat la peça, amb els noms de `fields`. També el que ja no es demana, perquè
    `is_stale` ho vegi: qui ha demanat una peça ha de saber que ja no hi és."""
    raw = {
        name: post.get(name.removeprefix(PREFIX), "").strip()
        for name in fields
        if name.startswith(PREFIX)
    }
    raw |= {f"{PREFIX}{name}": value for name, value in post.items() if name.startswith("need_")}
    return raw | {f"{PREFIX}want_{pk}": "1" for pk in post.getlist("opcional")}


def is_stale(fields, raw) -> bool:
    """Si s'ha respost a un material que l'activitat ja no demana, o no de la mateixa manera."""
    asked = (f"{PREFIX}need_", f"{PREFIX}want_")
    return any(value and name.startswith(asked) and name not in fields
               for name, value in raw.items())  # fmt: skip


def _row(form, name, field) -> dict:
    pk = name.rpartition("_")[2]
    kind = next((k for k in ("size", "litres") if f"{PREFIX}{k}_{pk}" in form.fields), "")
    measure, answer = f"{PREFIX}{kind}_{pk}", form.data.get(name, "")
    size = form.data.get(measure, "") if kind else ""
    needed = answer == "need" or (answer and name.startswith(f"{PREFIX}want_"))
    errors = [*form.errors.get(name, []), *form.errors.get(measure, [])]
    if needed and kind and not size:
        errors.append(_("Escriu la talla.") if kind == "size" else _("Escriu els litres."))
    row = {"id": pk, "nom": field.material, "mida_tipus": kind, "mida": size, "preu_centims": None}
    row |= {"tria": answer} if name.startswith(f"{PREFIX}need_") else {"triat": bool(answer)}
    return row | {"error": errors[0] if errors and form.data else ""}


def rows(form, *, speaking=False) -> dict:
    """El context de la peça. `speaking`: s'inscriu la mateixa persona, i se li parla de tu.
    Sense preu: inscriure's només crea el càrrec de la inscripció, i el d'un lloguer neix quan es
    confirma (RN-M03-11)."""
    found = {"obligatori": [], "opcional": [], "sense_preu": True}
    for name, field in form.fields.items():
        for prefix, key in (("need_", "obligatori"), ("want_", "opcional")):
            if name.startswith(PREFIX + prefix):
                row = _row(form, name, field)
                if speaking and key == "obligatori" and row["error"] and not row["tria"]:
                    row["error"] = MISSING
                found[key].append(row)
    return found


def has_errors(material) -> bool:
    return any(row["error"] for row in material["obligatori"] + material["opcional"])


def take_out(form) -> None:
    """Treu de `form` les preguntes que ja pinta la peça, amb els seus errors."""
    for name in [name for name in form.fields if name.startswith(PREFIX)]:
        form.errors.pop(name, None)
        del form.fields[name]
