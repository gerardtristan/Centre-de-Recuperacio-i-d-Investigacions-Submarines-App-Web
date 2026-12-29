"""Crear i editar activitats (T-M02-03c; P-M02-B, passos 1 i 3; M02-6; RN-M02-05 i RN-M02-06,
precisada per RN-M02-40 i 41 de l'addenda de llocs; CA-M02-01 a 03, CA-M02-26 i la part de dades
de CA-M02-43).

- **Curs** (`create_course`): surt d'una fitxa activa del catàleg (de cursos o d'especialitats).
  Copia les places, si és oberta a no socis, el departament i el **preu vigent el dia que es crea**
  (RN-M02-05) a `price_*` i a la còpia estàndard `standard_price_*` (RN-M02-40). El lloc és
  opcional (és a cada sessió).
- **Sortida** (`create_outing`): amb un tipus, que diu què demana (`traits`; RN-M02-70), i només si
  és de medi ambient, subtipus i projecte (CA-M02-03). De busseig, un lloc actiu; si no, un text.
  Copia el preu estàndard vigent avui del lloc o, si el lloc no en té, el preu base per sortida del
  seu centre habitual (RN-M02-61); si cap dels dos en té, la còpia queda buida i el responsable
  escriu el preu sense nota (RN-M02-40).
- **Preu diferent de l'estàndard** (RN-M02-41, CA-M02-02 i 43): si un preu difereix de la còpia
  estàndard de l'activitat, sense motiu es rebutja; amb motiu, es desa i el registre guarda la
  còpia i el preu. Es compara amb la còpia, mai amb el preu vigent avui (RN-M02-42). S'avisa el
  tresorer, un cop per desat, també en esborrany i en duplicar (`notify_price_override`).
- **Lloc** (RN-M02-40): canviar-lo en esborrany torna a copiar el preu estàndard del lloc nou; en
  una activitat oberta o posterior no toca cap preu.
- **Centre de cost**: opcional, actiu i del mateix departament (com el càrrec de la 00).
- **Permís:** AC7 amb edició (`activities.manage`); sense, «no trobat».
- **Places** (L-M02-03): no baixen per sota de les ocupades, comptades amb la fila de l'activitat
  bloquejada, com en inscriure's.
- **Avís als inscrits** (RN-M02-18; L-M02-04): si canvien les dates, el lloc o el punt de trobada
  d'una activitat oberta o posterior, un sol correu per desat.
- Una activitat neix en esborrany (`draft`). L'estat només el canvia `apps.activities.states`.

Concrecions (diari de la T-M02-03c): una fitxa desactivada no es tria per a un curs nou; la data
límit d'inscripció no passa del dia d'inici; el motiu es demana quan un canvi deixa un preu diferent
de la còpia estàndard; el termini de pagament i el mode de requisits per defecte són ajustos (VC-21
i VC-24), creats a `activities/0004`; la pantalla per editar-los és de la T-M02-28.

**Fora d'aquesta peça:** el cost de material previst (AC23 i C7, T-M02-40), duplicar (T-M02-07), els
camps de l'addenda de la 058 (T-M02-29 i T-M02-32) i les pantalles (T-M02-06).
"""

import datetime

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings
from apps.core.models import Department, Person

from . import (
    catalogue,
    custom_fields,
    enrolment,
    extensions,
    material_cost,
    notifications,
    permissions,
    states,
    traits,
)
from .models import (
    Activity,
    CertificationLevel,
    EnvironmentalProject,
    EnvironmentalSubtype,
    OutingType,
    Place,
    RequirementsMode,
    SpecialitiesRule,
    TrainingCatalogueEntry,
)

ACTIVITY_CREATED = "activities.activity.created"
ACTIVITY_UPDATED = "activities.activity.updated"

# Ajustos del 02 (M02-6, «Valors configurables»; claus creades a `activities/0004`).
PAYMENT_WINDOW_KEY = "activities.default_payment_window_hours"  # VC-21
REQUIREMENTS_MODE_KEY = "activities.default_requirements_mode"  # VC-24

PRICE_FIELDS = ("price_member_cents", "price_non_member_cents")
_TEXT_FIELDS = ("title", "description", "meeting_point", "required_level", "place_text")
STANDARD_FIELDS = ("standard_price_member_cents", "standard_price_non_member_cents")
_COMMON_FIELDS = (
    *_TEXT_FIELDS,
    "starts_on",
    "ends_on",
    "max_places",
    "registration_closes_at",
    "payment_window_hours",
    *PRICE_FIELDS,
    "price_override_note",
    "open_to_non_members",
    "licence_required",
    "requirements_mode",
    "responsible",
    "forecast_url",
    "department",
    "cost_centre",
    "place",
    "min_level",  # requisits de l'addenda de la 058 (T-M02-29 i T-M02-32)
    "specialities_rule",
    "min_age",
)
# Camps que `update_activity` deixa canviar. La classe, la fitxa del catàleg i l'estat, mai.
EDITABLE_FIELDS = {
    Activity.Kind.COURSE: frozenset(_COMMON_FIELDS) - {"place_text"},
    Activity.Kind.ACTIVITY: frozenset((*_COMMON_FIELDS, "outing_type", "subtype", "project")),
}
_FOREIGN_KEYS = {
    "department": Department,
    "responsible": Person,
    "outing_type": OutingType,
    "subtype": EnvironmentalSubtype,
    "project": EnvironmentalProject,
    "place": Place,
    "min_level": CertificationLevel,
    "cost_centre": None,  # de la tresoreria: es comprova pels camps, sense importar-la
}
_MAX_LENGTH = {name: Activity._meta.get_field(name).max_length for name in _TEXT_FIELDS}
_https = URLValidator(schemes=["https"])


def _positive(value, message, minimum=1) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValidationError(message)
    return value


def _clean(data: dict, *, department=None, min_places=1) -> dict:
    """Valida i normalitza els camps comuns que hi hagi a `data` (crear i editar). `department`: el
    que l'activitat ja té, que s'hi queda encara que ara estigui desactivat (MAN-85). `min_places`:
    0 si té un tipus, que és qui diu si en calen (`traits.check`)."""
    out = dict(data)
    for name in _TEXT_FIELDS:
        if name in out:
            out[name] = (out[name] or "").strip()
            if _MAX_LENGTH[name] is not None and len(out[name]) > _MAX_LENGTH[name]:
                raise ValidationError(
                    _("El text és massa llarg (màxim, %(max)s caràcters).")
                    % {"max": _MAX_LENGTH[name]}
                )
    if "title" in out and not out["title"]:
        raise ValidationError(_("Cal un títol."))
    for name in ("starts_on", "ends_on"):
        if name in out and (
            not isinstance(out[name], datetime.date) or isinstance(out[name], datetime.datetime)
        ):
            raise ValidationError(_("Escriu la data d'inici i la de final."))
    if "registration_closes_at" in out:
        closes = out["registration_closes_at"]
        if not isinstance(closes, datetime.datetime) or timezone.is_naive(closes):
            raise ValidationError(_("Escriu la data límit d'inscripció, amb dia i hora."))
    if "max_places" in out:
        _positive(
            out["max_places"], _("Les places han de ser un enter més gran que zero."), min_places
        )
    if "payment_window_hours" in out:
        _positive(
            out["payment_window_hours"],
            _("El termini de pagament ha de ser un nombre d'hores més gran que zero."),
        )
    for name in PRICE_FIELDS:
        if name in out:
            out[name] = catalogue._cents(out[name])
    if "price_override_note" in out:
        out["price_override_note"] = (out["price_override_note"] or "").strip()
    for name in ("open_to_non_members", "licence_required"):
        if name in out:
            out[name] = bool(out[name])
    if "requirements_mode" in out and out["requirements_mode"] not in RequirementsMode.values:
        raise ValidationError(_("El mode de requisits ha de ser «avís» o «bloqueig»."))
    if out.get("min_level") is not None and not isinstance(out["min_level"], CertificationLevel):
        raise ValidationError(_("Tria el nivell mínim de la llista de nivells."))
    if "specialities_rule" in out and out["specialities_rule"] not in SpecialitiesRule.values:
        raise ValidationError(_("Cal dir si calen totes les especialitats o alguna."))
    if "min_age" in out:
        out["min_age"] = catalogue.check_min_age(out["min_age"])
    if "responsible" in out:
        person = out["responsible"]
        if not isinstance(person, Person) or person.status != Person.Status.ACTIVE:
            raise ValidationError(_("Cal triar la persona responsable de l'activitat."))
    if "department" in out:
        chosen = out["department"]
        if not isinstance(chosen, Department) or not (chosen.active or chosen == department):
            raise ValidationError(_("Cal triar un departament actiu."))
    if "forecast_url" in out:
        out["forecast_url"] = (out["forecast_url"] or "").strip()
        if out["forecast_url"]:
            try:
                _https(out["forecast_url"])
            except ValidationError:
                raise ValidationError(
                    _("L'enllaç a la previsió ha de ser una adreça que comenci per https://.")
                ) from None
    return out


def _check_place(place) -> None:
    if place is None:
        return
    if not isinstance(place, Place):
        raise ValidationError(_("El lloc no és vàlid."))
    if not place.active:  # RN-M02-38: un lloc desactivat no es tria per a res nou
        raise ValidationError(_("Aquest lloc està desactivat."))


def _check_cost_centre(centre, department) -> None:
    if centre is None:
        return
    if getattr(centre, "department_id", None) != department.pk or not centre.active:
        raise ValidationError(_("El centre de cost ha de ser actiu i del departament triat."))


def _standard(price) -> dict:
    """La còpia estàndard d'un preu del catàleg o d'un lloc (RN-M02-40); buida si no n'hi ha."""
    if price is None:
        return dict.fromkeys(STANDARD_FIELDS)
    return {
        "standard_price_member_cents": price.price_member_cents,
        "standard_price_non_member_cents": price.price_non_member_cents,
    }


def _lock_type(outing_type):
    """El tipus tal com és ara i bloquejat: ningú no el pot canviar fins que acabem (RN-M02-70).
    Sempre després de l'activitat, com `catalogue.set_outing_type_traits`."""
    return outing_type and OutingType.objects.select_for_update().get(pk=outing_type.pk)


def _place_standard(outing_type, place, today) -> dict:
    """La còpia estàndard d'una sortida: la del seu lloc; buida si no en té o si és gratuïta."""
    if place is None or not outing_type.has_price:
        return _standard(None)
    return _standard(catalogue.standard_price_on(place, today or timezone.localdate()))


def _no_deadline(starts_on):
    """Sense inscripció ningú no tria cap data límit, però la fila en porta una: el dia d'inici a
    les 00:00. El rellotge no la mira (`states`)."""
    return starts_on and states.start_of(starts_on)


def _check_dates(starts_on, ends_on, registration_closes_at) -> None:
    if ends_on < starts_on:
        raise ValidationError(_("La data de final no pot ser anterior a la d'inici."))
    if timezone.localdate(registration_closes_at) > starts_on:
        raise ValidationError(_("La data límit d'inscripció no pot passar del dia d'inici."))


def _differs(data: dict) -> bool:
    """RN-M02-41: algun preu difereix de la seva còpia estàndard (sense còpia, no hi ha res a
    comparar)."""
    return any(
        data[standard] is not None and data[price] != data[standard]
        for price, standard in zip(PRICE_FIELDS, STANDARD_FIELDS, strict=True)
    )


def _require_note(data: dict) -> None:
    if _differs(data) and not data.get("price_override_note"):
        raise ValidationError(_("El preu és diferent de l'estàndard: cal escriure'n el motiu."))


def notify_price_override(activity, *, by, previous=None) -> None:
    """RN-M02-06, 41 i 44: si el preu difereix de l'estàndard, el mateix avís que els preus del
    catàleg i dels llocs (RN-AJ-04). Es crida un cop per desat, dins la mateixa transacció, i en
    editar només si el preu o l'estàndard canvien. `previous`: els preus d'abans, si n'hi havia."""
    prices = {name: getattr(activity, name) for name in (*PRICE_FIELDS, *STANDARD_FIELDS)}
    if not _differs(prices):
        return
    standard = {
        price: prices[copy] for price, copy in zip(PRICE_FIELDS, STANDARD_FIELDS, strict=True)
    }
    business_settings.notify_money_change(
        what=_("Preu de l'activitat «%(title)s» (soci / no soci; estàndard, %(standard)s)")
        % {"title": activity.title, "standard": catalogue._show(standard)},
        previous=catalogue._show(previous),
        new=catalogue._show(prices),
        changed_by=by,
        note=activity.price_override_note,
        effective_from=None,
    )


def _create(*, by, request, details: bool, **fields) -> Activity:
    activity = material_cost.copy_standard(Activity.objects.create(**fields))  # RN-M02-43
    audit.record(
        ACTIVITY_CREATED,
        actor=by,
        target=activity,
        reason=activity.price_override_note,
        details={
            "kind": activity.kind,
            "price_member_cents": activity.price_member_cents,
            "price_non_member_cents": activity.price_non_member_cents,
            **({name: getattr(activity, name) for name in STANDARD_FIELDS} if details else {}),
        },
        request=request,
    )
    notify_price_override(activity, by=by)
    return activity


def _save_custom(activity, custom, by, action, request) -> bool:
    """Les dades pròpies de la fitxa (RN-M02-71): {id del camp: valor}."""
    return bool(custom) and custom_fields.save(
        activity, custom_fields.ACTIVITY, custom, by=by, action=action, request=request
    )


def _defaults(data: dict, source_mode: str = "") -> dict:
    """El mode de requisits és el de la fitxa o del tipus i, si no en té, l'ajust general
    (RN-M02-29; CA-M02-34)."""
    data.setdefault("payment_window_hours", business_settings.get(PAYMENT_WINDOW_KEY))
    data.setdefault(
        "requirements_mode", source_mode or business_settings.get(REQUIREMENTS_MODE_KEY)
    )
    return data


def _check_new_level(level) -> None:
    if level is not None and not level.active:
        raise ValidationError(_("Aquest nivell està desactivat."))


def _specialities(entries, keep=()) -> list:
    """Especialitats exigides: fitxes del catàleg d'especialitats. Una de desactivada només s'hi
    pot quedar si l'activitat ja la demanava."""
    entries = list(entries or ())
    for entry in entries:
        if not isinstance(entry, TrainingCatalogueEntry) or entry.kind != "speciality":
            raise ValidationError(_("Tria les especialitats del catàleg d'especialitats."))
        if not entry.active and entry.pk not in keep:
            raise ValidationError(_("Una de les especialitats està desactivada."))
    return entries


_REQUIRED = ("title", "starts_on", "ends_on", "registration_closes_at", "responsible")


def _require_fields(data: dict, names) -> None:
    missing = [name for name in names if data.get(name) is None]
    if missing:
        raise ValidationError(
            _("Falten dades obligatòries: %(fields)s.") % {"fields": ", ".join(missing)}
        )


def _reject_unknown(data: dict, allowed) -> None:
    unknown = set(data) - set(allowed)
    if unknown:
        raise ValidationError(
            _("Aquests camps no es canvien aquí: %(fields)s.")
            % {"fields": ", ".join(sorted(unknown))}
        )


@transaction.atomic
def create_course(
    *, by, catalogue_entry, today=None, request=None, required_specialities=(), custom=None, **data
) -> Activity:
    """Crea un curs en esborrany a partir d'una fitxa del catàleg. El que no es doni es copia de
    la fitxa: places, preus vigents avui, si és oberta a no socis, departament i els requisits
    estructurats (edat mínima, nivell mínim i llicència; RN-M02-64)."""
    permissions.require(by, permissions.MANAGE)
    _reject_unknown(data, EDITABLE_FIELDS[Activity.Kind.COURSE])
    if catalogue_entry is None:
        raise ValidationError(_("Cal triar la fitxa del catàleg."))
    if not catalogue_entry.active:
        raise ValidationError(_("Aquesta fitxa del catàleg està desactivada."))
    today = today or timezone.localdate()
    version = catalogue.price_on(catalogue_entry, today)
    standard = _standard(version)
    data.setdefault("max_places", catalogue_entry.default_places)
    data.setdefault("price_member_cents", standard["standard_price_member_cents"])
    data.setdefault("price_non_member_cents", standard["standard_price_non_member_cents"])
    data.setdefault("open_to_non_members", catalogue_entry.open_to_non_members)
    data.setdefault("department", catalogue_entry.department)
    data.setdefault("min_age", catalogue_entry.min_age)
    data.setdefault("licence_required", catalogue_entry.licence_required)
    if data.get("min_level") is None and catalogue_entry.min_level_id:  # RN-M02-64
        if not catalogue_entry.min_level.active:
            raise ValidationError(
                _("El nivell que demana la fitxa del catàleg («%(level)s») està desactivat.")
                % {"level": catalogue_entry.min_level}
            )
        data["min_level"] = catalogue_entry.min_level
    _require_fields(data, _REQUIRED)
    data = _clean(_defaults(data, catalogue_entry.default_requirements_mode)) | standard
    # RN-M02-57: la còpia de «Inclou la primera llicència» de la versió vigent (la fitxa sola, no)
    data["includes_first_licence"] = getattr(version, "includes_first_licence", False)
    _check_dates(data["starts_on"], data["ends_on"], data["registration_closes_at"])
    _check_place(data.get("place"))
    _check_cost_centre(data.get("cost_centre"), data["department"])
    _check_new_level(data.get("min_level"))
    _require_note(data)
    specialities = _specialities(required_specialities)
    activity = _create(
        by=by,
        request=request,
        details=_differs(data),
        kind=Activity.Kind.COURSE,
        catalogue_entry=catalogue_entry,
        **data,
    )
    activity.required_specialities.set(specialities)
    _save_custom(activity, custom, by, ACTIVITY_CREATED, request)
    return activity


@transaction.atomic
def create_outing(
    *, by, outing_type, subtype=None, project=None, today=None, request=None,
    required_specialities=(), custom=None, **data,
) -> Activity:  # fmt: skip
    """Crea una sortida en esborrany. El subtipus i el projecte, només si el tipus és de medi
    ambient (CA-M02-03). El departament, si no es dona, és el del tipus. Sense inscripció no calen
    places i sense preu és gratuïta (RN-M02-70)."""
    permissions.require(by, permissions.MANAGE)
    _reject_unknown(data, _COMMON_FIELDS)
    outing_type = _lock_type(outing_type)
    catalogue.check_outing_classification(outing_type, subtype, project)
    catalogue.check_new_project(project)
    _check_place(data.get("place"))
    standard = _place_standard(outing_type, data.get("place"), today)
    data.setdefault("department", outing_type.default_department)
    if not outing_type.has_enrolment:
        data.setdefault("max_places", 0)
        data["registration_closes_at"] = _no_deadline(data.get("starts_on"))
    for price, copy in zip(PRICE_FIELDS, STANDARD_FIELDS, strict=True):
        data.setdefault(price, standard[copy] if outing_type.has_price else 0)
    traits.check_place(outing_type, data.get("place"), (data.get("place_text") or "").strip())
    _require_fields(data, (*_REQUIRED, "max_places", *PRICE_FIELDS))
    data = _clean(_defaults(data, outing_type.default_requirements_mode), min_places=0) | standard
    specialities = _specialities(required_specialities)
    traits.check(outing_type, data, specialities)
    _check_dates(data["starts_on"], data["ends_on"], data["registration_closes_at"])
    _check_cost_centre(data.get("cost_centre"), data["department"])
    _check_new_level(data.get("min_level"))
    _require_note(data)
    activity = _create(
        by=by,
        request=request,
        details=_differs(data),
        kind=Activity.Kind.ACTIVITY,
        outing_type=outing_type,
        subtype=subtype,
        project=project,
        **data,
    )
    activity.required_specialities.set(specialities)
    _save_custom(activity, custom, by, ACTIVITY_CREATED, request)
    return activity


def _logged(name, value):
    return value.pk if name in _FOREIGN_KEYS and value is not None else value


@transaction.atomic
def update_activity(
    activity, *, by, today=None, request=None, required_specialities=None, custom=None, reason="",
    **fields,
) -> list[str]:  # fmt: skip
    """Canvia dades d'una activitat que encara no s'ha fet ni cancel·lat. Torna els camps que han
    canviat; el registre en guarda el valor anterior. Si canvien les dates, deixa a
    `activity.date_notices` els avisos dels altres mòduls (`extensions.follow_dates`). `reason` va
    al registre; si canvia el preu, hi va el del preu."""
    permissions.require(by, permissions.MANAGE)
    _reject_unknown(fields, EDITABLE_FIELDS[activity.kind])
    activity.date_notices = []
    activity.type_notices = []
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    if not states.is_editable(locked):
        raise ValidationError(
            _("Una activitat «%(status)s» ja no es pot editar.")
            % {"status": locked.get_status_display()}
        )
    for name in ("subtype", "project"):
        value = fields.get(name)
        if value is not None and not isinstance(value, _FOREIGN_KEYS[name]):
            raise ValidationError(_("El subtipus o el projecte no és vàlid."))
    typed = locked.kind == Activity.Kind.ACTIVITY
    fields = _clean(fields, department=locked.department, min_places=0 if typed else 1)
    if fields.get("outing_type"):
        fields["outing_type"] = _lock_type(fields["outing_type"])
    places = fields.get("max_places", locked.max_places)
    if places < locked.max_places and places < (taken := enrolment.occupied(locked)):  # L-M02-03
        raise ValidationError(
            _(
                "Les places no poden baixar a %(places)s: n'hi ha %(taken)s d'ocupades. Abans has "
                "de cancel·lar inscripcions."
            )
            % {"places": places, "taken": taken}
        )
    if "min_level" in fields and fields["min_level"] != locked.min_level:
        _check_new_level(fields["min_level"])
    if "project" in fields and fields["project"] != locked.project:
        catalogue.check_new_project(fields["project"])
    held = sorted(locked.required_specialities.values_list("pk", flat=True))
    wanted = held
    new_type = fields.get("outing_type") or locked.outing_type
    if required_specialities is not None:
        wanted = sorted(e.pk for e in _specialities(required_specialities, keep=held))
    if "place" in fields and fields["place"] != locked.place:
        _check_place(fields["place"])
        if typed and locked.status == Activity.Status.DRAFT:
            # RN-M02-40: en esborrany, el lloc nou porta el seu preu estàndard.
            standard = _place_standard(new_type, fields["place"], today)
            fields |= standard
            if standard["standard_price_member_cents"] is not None:
                fields.setdefault("price_member_cents", standard["standard_price_member_cents"])
                fields.setdefault(
                    "price_non_member_cents", standard["standard_price_non_member_cents"]
                )
    if typed and not new_type.has_price:  # gratuïta: cap preu estàndard per comparar
        fields |= _standard(None)
    if typed and not new_type.has_enrolment:
        fields["registration_closes_at"] = _no_deadline(fields.get("starts_on", locked.starts_on))
    merged = {
        name: fields.get(name, getattr(locked, name))
        for name in (*EDITABLE_FIELDS[locked.kind], *STANDARD_FIELDS)
    }
    _check_dates(merged["starts_on"], merged["ends_on"], merged["registration_closes_at"])
    if any(merged[name] != getattr(locked, name) for name in ("cost_centre", "department")):
        _check_cost_centre(merged["cost_centre"], merged["department"])
    if typed:  # RN-M02-70
        place, text = merged["place"], merged["place_text"]
        if (place, text) != (locked.place, locked.place_text) or (
            new_type.is_diving != locked.outing_type.is_diving
        ):
            traits.check_place(new_type, place, text)
        traits.check(new_type, merged, wanted)
        traits.check_new_type(locked, new_type)
    if typed and {"outing_type", "subtype", "project"} & set(fields):
        catalogue.check_outing_classification(
            merged["outing_type"], merged["subtype"], merged["project"],
            keep=(locked.outing_type, locked.subtype),
        )  # fmt: skip
    changes = {
        name: (_logged(name, getattr(locked, name)), _logged(name, value))
        for name, value in fields.items()
        if getattr(locked, name) != value
    }
    price_changed = any(name in changes for name in (*PRICE_FIELDS, *STANDARD_FIELDS))
    if price_changed:
        _require_note(merged)
    moved = bool({"starts_on", "ends_on", "place"} & set(changes))
    cost_before = extensions.standard_material_cost(locked) if moved else None
    prices_before = {name: getattr(locked, name) for name in PRICE_FIELDS}
    for name in changes:
        setattr(locked, name, fields[name])
        setattr(activity, name, fields[name])
    if moved and extensions.standard_material_cost(locked) != cost_before:  # RN-M02-43 (P-1231 B)
        locked.material_cost_moved = activity.material_cost_moved = True
    if changes:
        locked.save(update_fields=[*changes, "material_cost_moved", "updated_at"])
        audit.record_changes(
            ACTIVITY_UPDATED,
            actor=by,
            target=locked,
            changes=changes,
            reason=merged["price_override_note"] if price_changed else reason,
            request=request,
        )
    states.open_without_enrolment(locked, by=by, request=request)
    activity.status = locked.status
    if price_changed:
        notify_price_override(locked, by=by, previous=prices_before)
    if wanted != held:
        locked.required_specialities.set(wanted)
        changes["required_specialities"] = (held, wanted)
        audit.record(
            ACTIVITY_UPDATED,
            actor=by,
            target=locked,
            field="required_specialities",
            old=held,
            new=wanted,
            request=request,
        )
    if _save_custom(locked, custom, by, ACTIVITY_UPDATED, request):
        changes["custom"] = None
    if {"starts_on", "ends_on"} & set(changes):  # RN-M03-02 (ENC-095)
        activity.date_notices = extensions.follow_dates(locked, by=by, request=request)
    if "outing_type" in changes:  # P-1350
        activity.type_notices = extensions.follow_type(locked, by=by)
    if moved or {"meeting_point", "place_text"} & set(changes):
        notifications.notify_activity_change(locked)  # RN-M02-18, L-M02-04
    return sorted(changes)
