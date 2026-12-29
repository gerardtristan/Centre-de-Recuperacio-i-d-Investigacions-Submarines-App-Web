"""Serveis del catàleg del mòdul 02 (T-M02-02 i T-M02-05a; P-M02-A; RN-M02-01 i 05; VC-20).

Una activitat nova copia el preu vigent el dia que es crea (`price_on`); canviar un preu no toca
cap activitat ja creada. Res no s'esborra: es desactiva. Cada servei que canvia el catàleg demana
AC6 amb edició (els llocs, AC22); sense, «no trobat», també fora d'una vista. Llegir el catàleg no
demana cap permís aquí: ho decideix qui ho mostra. Un canvi de preu avisa el tresorer i la junta
amb la peça comuna (`notify_money_change`, RN-AJ-04; segona part de CA-M02-26). Les pantalles són
de la T-M02-05.

Llocs (T-M02-37; addenda de llocs, RN-M02-38 i 39): crear, editar, desactivar i el preu estàndard
amb versions, que avisa el tresorer i la junta (RN-AJ-04). La pantalla és de la T-M02-39.
"""

import datetime
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings
from apps.core.business_settings import notify_money_change
from apps.core.charges import euros
from apps.core.models import Department

from . import extensions, material_cost, permissions, states, traits
from .models import (
    Activity,
    CertificationAgency,
    CertificationLevel,
    CustomField,
    EnvironmentalProject,
    EnvironmentalSubtype,
    OutingType,
    Place,
    PlacePrice,
    RequirementsMode,
    TrainingCatalogueEntry,
    TrainingCataloguePrice,
)

ENTRY_CREATED = "activities.catalogue.entry_created"
ENTRY_UPDATED = "activities.catalogue.entry_updated"
PRICE_CHANGED = "activities.catalogue.price_changed"
TYPE_CREATED = "activities.catalogue.type_created"
MODE_CHANGED = "activities.catalogue.default_mode_changed"
LEVEL_CREATED = "activities.catalogue.level_created"
ACTIVE_CHANGED = "activities.catalogue.active_changed"
PROJECT_STATUS_CHANGED = "activities.catalogue.project_status_changed"
PLACE_CREATED = "activities.place.created"
PLACE_UPDATED = "activities.place.updated"
PLACE_PRICE_CHANGED = "activities.place.price_changed"
PLACE_NOTES_MAX = 1000
UNCHANGED = object()  # `update_place`: la ubicació no es toca
_MICRODEGREE = Decimal("0.000001")  # 6 decimals: ~0,1 m, el que guarda el model

PRICE_FIELDS = ("price_member_cents", "price_non_member_cents", "reinforcement_price_cents")
VERSION_FIELDS = (*PRICE_FIELDS, "includes_first_licence")  # RN-M02-57
# Camps de la fitxa que `update_entry` deixa canviar. Els preus, mai: tenen el seu servei.
EDITABLE_FIELDS = (
    "name",
    "level",
    "level_note",
    "official_level",
    "description",
    "default_places",
    "open_to_non_members",
    "department",
    "default_requirements_mode",
    "min_age",
    "min_level",
    "licence_required",
    "requirements",
)
INITIAL_PRICE_NOTE = "Preu inicial de la fitxa."


def _cents(value, *, optional=False) -> int | None:
    """Enter de cèntims ≥ 0. `bool` és un `int` a Python: es rebutja a part."""
    if value is None and optional:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValidationError(_("L'import ha de ser un enter de cèntims, zero o més."))
    return value


def _name(value) -> str:
    name = (value or "").strip()
    if not name:
        raise ValidationError(_("Cal un nom."))
    return name


def _note_and_date(note, valid_from, today) -> str:
    """Un canvi de preu porta motiu i una data d'entrada en vigor no passada (RN-AJ-03)."""
    note = (note or "").strip()
    if not note:
        raise ValidationError(_("Cal escriure el motiu del canvi de preu."))
    if not isinstance(valid_from, datetime.date) or isinstance(valid_from, datetime.datetime):
        raise ValidationError(_("Escriu la data d'entrada en vigor."))
    if valid_from < (today or timezone.localdate()):
        raise ValidationError(_("La data d'entrada en vigor no pot ser passada."))
    return note


def _mode(value) -> str:
    """Mode de requisits per defecte d'una fitxa o d'un tipus: avís, bloqueig o buit (val l'ajust
    general, RN-M02-29)."""
    value = value or ""
    if value not in ("", *RequirementsMode.values):
        raise ValidationError(_("El mode de requisits ha de ser «avís», «bloqueig» o cap."))
    return value


def check_min_age(value) -> int | None:
    """Edat mínima en anys, d'1 a 99, o cap (RN-M02-33)."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 99:
        raise ValidationError(_("L'edat mínima ha de ser un nombre d'anys entre 1 i 99."))
    return value


def _level(value, current=None):
    """Un nivell de la llista de nivells, actiu (o el que la fitxa ja tenia), o cap (RN-M02-64)."""
    if value is None:
        return None
    if not isinstance(value, CertificationLevel):
        raise ValidationError(_("Tria un nivell de la llista de nivells."))
    if not value.active and value != current:
        raise ValidationError(_("Aquest nivell està desactivat."))
    return value


def official_levels():
    """Els nivells que es poden tramitar: els actius de l'agència de destinació (VC-55). Els
    altres no es podrien marcar mai com a fets (`filings.mark_done`)."""
    target = target_agency()
    levels = CertificationLevel.objects.filter(active=True)
    return levels.filter(agency=target) if target else levels.none()


def _official_level(value, current=None):
    """RN-M02-52: el nivell que es tramita quan l'alumne queda apte (o el que la fitxa ja tenia)."""
    value = _level(value, current)
    if value is not None and value != current and value not in official_levels():
        raise ValidationError(
            _("El nivell oficial ha de ser de l'agència de destinació de les homologacions.")
        )
    return value


def _places(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(_("Les places han de ser un enter més gran que zero."))
    return value


@transaction.atomic
def create_entry(
    *,
    by,
    kind,
    name,
    default_places,
    price_member_cents,
    price_non_member_cents,
    department,
    reinforcement_price_cents=None,
    level=None,
    level_note="",
    official_level=None,
    description="",
    requirements="",
    open_to_non_members=False,
    default_requirements_mode="",
    min_age=None,
    min_level=None,
    licence_required=False,
    today=None,
    request=None,
) -> TrainingCatalogueEntry:
    """Crea una fitxa i la primera versió dels seus preus, vigent des d'avui."""
    permissions.require(by, permissions.CATALOGUE)
    if kind not in TrainingCatalogueEntry.Kind.values:
        raise ValidationError(_("El catàleg ha de ser el de cursos o el d'especialitats."))
    name = _name(name)
    if TrainingCatalogueEntry.objects.filter(kind=kind, name=name).exists():
        raise ValidationError(_("Ja hi ha una fitxa amb aquest nom en aquest catàleg."))
    entry = TrainingCatalogueEntry.objects.create(
        kind=kind,
        name=name,
        level=_level(level),
        level_note=(level_note or "").strip(),
        official_level=_official_level(official_level),
        description=description or "",
        requirements=requirements or "",
        default_places=_places(default_places),
        price_member_cents=_cents(price_member_cents),
        price_non_member_cents=_cents(price_non_member_cents),
        reinforcement_price_cents=_cents(reinforcement_price_cents, optional=True),
        open_to_non_members=bool(open_to_non_members),
        default_requirements_mode=_mode(default_requirements_mode),
        min_age=check_min_age(min_age),
        min_level=_level(min_level),
        licence_required=bool(licence_required),
        department=department,
    )
    TrainingCataloguePrice.objects.create(
        entry=entry,
        price_member_cents=entry.price_member_cents,
        price_non_member_cents=entry.price_non_member_cents,
        reinforcement_price_cents=entry.reinforcement_price_cents,
        valid_from=today or timezone.localdate(),
        changed_by=by,
        note=INITIAL_PRICE_NOTE,
    )
    audit.record(
        ENTRY_CREATED,
        actor=by,
        target=entry,
        details={
            "kind": entry.kind,
            "price_member_cents": entry.price_member_cents,
            "price_non_member_cents": entry.price_non_member_cents,
        },
        request=request,
    )
    return entry


@transaction.atomic
def update_entry(entry, *, by, request=None, **fields) -> list[str]:
    """Canvia dades de la fitxa que no són preus. Torna els camps que han canviat; el registre
    en guarda el valor anterior (P-M02-A, pas 2)."""
    permissions.require(by, permissions.CATALOGUE)
    unknown = set(fields) - set(EDITABLE_FIELDS)
    if unknown:
        raise ValidationError(
            _("Aquests camps no es canvien aquí: %(fields)s.")
            % {"fields": ", ".join(sorted(unknown))}
        )
    locked = TrainingCatalogueEntry.objects.select_for_update().get(pk=entry.pk)
    if "name" in fields:
        fields["name"] = _name(fields["name"])
        clash = TrainingCatalogueEntry.objects.filter(kind=locked.kind, name=fields["name"])
        if clash.exclude(pk=locked.pk).exists():
            raise ValidationError(_("Ja hi ha una fitxa amb aquest nom en aquest catàleg."))
    if "default_places" in fields:
        fields["default_places"] = _places(fields["default_places"])
    if "default_requirements_mode" in fields:
        fields["default_requirements_mode"] = _mode(fields["default_requirements_mode"])
    if "min_age" in fields:
        fields["min_age"] = check_min_age(fields["min_age"])
    for name in ("level", "min_level"):
        if name in fields:
            fields[name] = _level(fields[name], getattr(locked, name))
    if "official_level" in fields:
        fields["official_level"] = _official_level(fields["official_level"], locked.official_level)
    if "licence_required" in fields:
        fields["licence_required"] = bool(fields["licence_required"])
    if "department" in fields and not getattr(fields["department"], "active", False):
        raise ValidationError(_("Cal triar un departament actiu."))
    changes = {}
    for name, value in fields.items():
        old = getattr(locked, name)
        if old != value:
            changes[name] = (getattr(old, "pk", old), getattr(value, "pk", value))
            setattr(locked, name, value)
    if changes:
        locked.save(update_fields=[*changes, "updated_at"])
        audit.record_changes(
            ENTRY_UPDATED, actor=by, target=locked, changes=changes, request=request
        )
    return sorted(changes)


def set_active(obj, active: bool, *, by, request=None) -> bool:
    """Activa o desactiva una fitxa, un tipus, un subtipus, un nivell, una agència, un lloc o una
    dada pròpia. Torna si ha canviat."""
    if isinstance(obj, Place):
        permissions.require(by, permissions.PLACES_MANAGE)
    else:
        permissions.require(by, permissions.CATALOGUE)
    kinds = (
        TrainingCatalogueEntry | OutingType | EnvironmentalSubtype | CertificationLevel | Place
        | CertificationAgency | CustomField
    )  # fmt: skip
    if not isinstance(obj, kinds):
        raise ValidationError(_("Això no es pot activar ni desactivar."))
    if (  # VC-55: la destinació és una agència activa
        not active
        and isinstance(obj, CertificationAgency)
        and obj.name == business_settings.get(TARGET_AGENCY_KEY)
    ):
        raise ValidationError(
            _("És l'agència de destinació de les homologacions: canvia-la abans a «Ajustos».")
        )
    with transaction.atomic():
        locked = type(obj).objects.select_for_update().get(pk=obj.pk)
        if locked.active == bool(active):
            return False
        locked.active = bool(active)
        locked.save(update_fields=["active"])
        audit.record(
            ACTIVE_CHANGED,
            actor=by,
            target=locked,
            field="active",
            old=not locked.active,
            new=locked.active,
            request=request,
        )
    obj.active = locked.active
    return True


def price_on(entry, on: datetime.date):
    """Preus vigents de la fitxa en una data (RN-M02-05): la versió més recent que ja ha entrat en
    vigor o, abans de la primera, la fitxa. Tots dos tenen els tres camps de `PRICE_FIELDS`."""
    return (
        TrainingCataloguePrice.objects.filter(entry=entry, valid_from__lte=on)
        .order_by("-valid_from", "-pk")
        .first()
    ) or entry


@transaction.atomic
def change_prices(
    entry,
    *,
    by,
    price_member_cents,
    price_non_member_cents,
    valid_from,
    note,
    reinforcement_price_cents=None,
    includes_first_licence=None,
    today=None,
    request=None,
) -> TrainingCataloguePrice:
    """Afegeix una versió dels preus, vigent des de `valid_from` (avui o més endavant). El motiu
    és obligatori. No toca cap activitat ja creada (RN-M02-05). `includes_first_licence`
    (RN-M02-57): `None` conserva el de la versió anterior; canviar-lo demana AC28."""
    permissions.require(by, permissions.CATALOGUE)
    note = _note_and_date(note, valid_from, today)
    TrainingCatalogueEntry.objects.select_for_update().get(pk=entry.pk)
    current = price_on(entry, valid_from)
    old = {name: getattr(current, name, False) for name in VERSION_FIELDS}
    new = {
        "price_member_cents": _cents(price_member_cents),
        "price_non_member_cents": _cents(price_non_member_cents),
        "reinforcement_price_cents": _cents(reinforcement_price_cents, optional=True),
        "includes_first_licence": old["includes_first_licence"]
        if includes_first_licence is None
        else bool(includes_first_licence),
    }
    if new["includes_first_licence"] != old["includes_first_licence"]:
        permissions.require(by, permissions.FIRST_LICENCE_MANAGE, request=request)
    if new == old:
        raise ValidationError(_("El preu és el mateix que ja hi haurà en aquella data."))
    version = TrainingCataloguePrice.objects.create(
        entry=entry, valid_from=valid_from, changed_by=by, note=note, **new
    )
    audit.record_changes(
        PRICE_CHANGED,
        actor=by,
        target=entry,
        changes={name: (old[name], new[name]) for name in VERSION_FIELDS},
        reason=note,
        request=request,
    )
    notify_money_change(
        what=_("Preu del catàleg: %(name)s") % {"name": entry.name},
        previous=describe_prices(old),
        new=describe_prices(new),
        changed_by=by,
        note=note,
        effective_from=valid_from,
    )
    return version


def describe_prices(prices: dict) -> str:
    """Els preus en una línia, per al correu de l'avís i per a les pantalles."""
    text = _("soci %(member)s; no soci %(non_member)s") % {
        "member": euros(prices["price_member_cents"]),
        "non_member": euros(prices["price_non_member_cents"]),
    }
    if prices.get("reinforcement_price_cents") is not None:
        text += _("; reforç %(amount)s") % {"amount": euros(prices["reinforcement_price_cents"])}
    if prices.get("includes_first_licence"):
        text += _("; inclou la primera llicència")
    return text


def _create_named(model, *, by, name, request, **fields):
    permissions.require(by, permissions.CATALOGUE)
    name = _name(name)
    if model.objects.filter(name=name).exists():
        raise ValidationError(_("Ja n'hi ha un amb aquest nom."))
    try:
        with transaction.atomic():
            obj = model.objects.create(name=name, **fields)
    except IntegrityError as error:  # dues peticions alhora amb el mateix nom
        raise ValidationError(_("Ja n'hi ha un amb aquest nom.")) from error
    audit.record(TYPE_CREATED, actor=by, target=obj, request=request)
    return obj


def create_outing_type(
    *, by, name, default_department, is_environmental=False, default_requirements_mode="",
    is_diving=True, has_enrolment=True, has_price=True, on_web=True, request=None,
) -> OutingType:  # fmt: skip
    return _create_named(
        OutingType,
        by=by,
        name=name,
        request=request,
        default_department=default_department,
        is_environmental=bool(is_environmental),
        is_diving=bool(is_diving),
        has_enrolment=bool(has_enrolment),
        has_price=bool(has_price),
        on_web=bool(on_web),
        default_requirements_mode=_mode(default_requirements_mode),
    )


@transaction.atomic
def set_outing_type_mode(outing_type, mode, *, by, request=None) -> bool:
    """El mode que copien les sortides noves d'aquest tipus (RN-M02-29; CA-M02-34). Les ja creades
    no canvien. Torna si ha canviat."""
    permissions.require(by, permissions.CATALOGUE)
    mode = _mode(mode)
    locked = OutingType.objects.select_for_update().get(pk=outing_type.pk)
    if locked.default_requirements_mode == mode:
        return False
    old, locked.default_requirements_mode = locked.default_requirements_mode, mode
    locked.save(update_fields=["default_requirements_mode"])
    outing_type.default_requirements_mode = mode
    audit.record(
        MODE_CHANGED,
        actor=by,
        target=locked,
        field="default_requirements_mode",
        old=old,
        new=mode,
        request=request,
    )
    return True


@transaction.atomic
def set_outing_type_traits(outing_type, *, by, request=None, **values) -> list[str]:
    """Canvia característiques d'un tipus (RN-M02-70; AC6). Es rebutja si alguna activitat seva té
    inscripcions, si una de publicada no hi encaixaria, si sortirien de cop a la web o si amagaria
    dades de medi ambient. Bloqueja les activitats i després el tipus, en el mateix ordre que qui
    les edita: ningú no s'hi pot inscriure ni en pot publicar cap mentrestant. Torna les que han
    canviat."""
    permissions.require(by, permissions.CATALOGUE)
    if set(values) - set(traits.NAMES):
        raise ValidationError(_("Aquesta característica no existeix."))
    activities = Activity.objects.filter(outing_type=outing_type).order_by("pk")
    held = set(activities.select_for_update(of=("self",)).values_list("pk", flat=True))
    locked = OutingType.objects.select_for_update().get(pk=outing_type.pk)
    changes = {
        name: (getattr(locked, name), bool(value))
        for name, value in values.items()
        if getattr(locked, name) != bool(value)
    }
    if not changes:
        return []
    if set(activities.values_list("pk", flat=True)) != held:  # una de nova, sense bloquejar
        raise ValidationError(
            _("Algú acaba de canviar una activitat d'aquest tipus: torna-ho a provar.")
        )
    traits.check_unused(activities.order_by())
    if "is_environmental" in changes and not values["is_environmental"]:
        traits.check_no_environmental_data(activities)
    if "on_web" in changes and values["on_web"]:
        traits.check_not_published(activities)
    for name, (_old, new) in changes.items():
        setattr(locked, name, new)
    for activity in activities:
        if states.is_editable(activity) and activity.status != Activity.Status.DRAFT:
            activity.outing_type = locked
            _check_still_fits(activity)
    for name, (_old, new) in changes.items():
        setattr(outing_type, name, new)
    locked.save(update_fields=list(changes))
    audit.record_changes(ENTRY_UPDATED, actor=by, target=locked, changes=changes, request=request)
    for activity in activities:
        states.open_without_enrolment(activity, by=by, request=request)
    if "is_diving" in changes:  # el material hi compta o deixa de comptar (RN-M02-43)
        material_cost.mark_outdated(activities.order_by().values("pk"))
    return sorted(changes)


def _check_still_fits(activity) -> None:
    try:
        traits.check_activity(activity)
    except ValidationError as error:
        raise ValidationError(
            _("«%(title)s» ja és publicada i no encaixaria amb el canvi: %(reason)s")
            % {"title": activity.title, "reason": " ".join(error.messages)}
        ) from error


@transaction.atomic
def create_agency(*, by, name, request=None) -> CertificationAgency:
    """Afegeix una agència (VC-55, AC6). Es desactiva amb `set_active`."""
    return _create_named(CertificationAgency, by=by, name=name, request=request)


def create_level(*, by, name, rank, agency=None, request=None) -> CertificationLevel:
    """Afegeix un nivell a la llista (RN-M02-27). L'ordre (`rank`) diu quin és més alt."""
    permissions.require(by, permissions.CATALOGUE)
    name = _name(name)
    if isinstance(rank, bool) or not isinstance(rank, int) or not 1 <= rank <= 999:
        raise ValidationError(_("L'ordre del nivell ha de ser un nombre entre 1 i 999."))
    if CertificationLevel.objects.filter(name=name).exists():
        raise ValidationError(_("Ja n'hi ha un amb aquest nom."))
    if CertificationLevel.objects.filter(rank=rank).exists():
        raise ValidationError(_("Ja hi ha un nivell amb aquest ordre."))
    level = CertificationLevel.objects.create(name=name, rank=rank, agency=agency)
    audit.record(LEVEL_CREATED, actor=by, target=level, details={"rank": rank}, request=request)
    return level


def create_subtype(*, by, name, request=None) -> EnvironmentalSubtype:
    return _create_named(EnvironmentalSubtype, by=by, name=name, request=request)


def create_project(*, by, name, objective, department, request=None) -> EnvironmentalProject:
    objective = (objective or "").strip()
    if not objective:
        raise ValidationError(_("Cal escriure l'objectiu del projecte."))
    return _create_named(
        EnvironmentalProject,
        by=by,
        name=name,
        request=request,
        objective=objective,
        department=department,
    )


@transaction.atomic
def set_project_finished(project, finished: bool, *, by, request=None) -> bool:
    """Dona per acabat un projecte o el torna a obrir (decisió 132): acabat, no es tria per a cap
    sortida més (`check_new_project`); les que ja el tenen no canvien. Torna si ha canviat."""
    permissions.require(by, permissions.CATALOGUE)
    status = (
        EnvironmentalProject.Status.FINISHED if finished else EnvironmentalProject.Status.ACTIVE
    )
    locked = EnvironmentalProject.objects.select_for_update().get(pk=project.pk)
    if locked.status == status:
        return False
    old, locked.status = locked.status, status
    locked.save(update_fields=["status"])
    project.status = status
    audit.record(
        PROJECT_STATUS_CHANGED,
        actor=by,
        target=locked,
        field="status",
        old=old,
        new=status,
        request=request,
    )
    return True


def check_new_project(project) -> None:
    """Un projecte acabat no es tria per a una sortida que no el tenia (M02-6, decisió 132)."""
    if project is not None and project.status == EnvironmentalProject.Status.FINISHED:
        raise ValidationError(_("Aquest projecte ja és acabat."))


def check_outing_classification(outing_type, subtype=None, project=None, *, keep=()) -> None:
    """CA-M02-03: una sortida de medi ambient ha de tenir subtipus; una altra, ni subtipus ni
    projecte. Un tipus o subtipus desactivat no es pot triar (P-M02-A pas 3), però una sortida
    conserva els que ja té: `keep` (MAN-66). El projecte acabat, igual, a `check_new_project`."""
    if outing_type is None:
        raise ValidationError(_("Cal triar el tipus d'activitat."))
    if not outing_type.active and outing_type not in keep:
        raise ValidationError(_("Aquest tipus d'activitat està desactivat."))
    if outing_type.is_environmental:
        if subtype is None:
            raise ValidationError(_("Una sortida de medi ambient ha de tenir subtipus."))
        if not subtype.active and subtype not in keep:
            raise ValidationError(_("Aquest subtipus està desactivat."))
        return
    if subtype is not None or project is not None:
        raise ValidationError(_("Només les sortides de medi ambient tenen subtipus i projecte."))


def _coordinate(value, limit, label):
    """RN-M02-63: una coordenada decimal entre `-limit` i `limit`, arrodonida a 6 decimals."""
    if value is None or str(value).strip() == "":
        return None
    try:
        number = Decimal(str(value).strip().replace(",", "."))
    except InvalidOperation:
        number = None
    if number is None or not number.is_finite() or abs(number) > limit:
        raise ValidationError(
            _("La %(name)s ha de ser un nombre entre -%(limit)s i %(limit)s.")
            % {"name": label, "limit": limit}
        )
    return number.quantize(_MICRODEGREE)


def _location(latitude, longitude) -> dict:
    """La ubicació d'un lloc: tots dos camps o cap (RN-M02-63)."""
    lat, lon = _coordinate(latitude, 90, _("latitud")), _coordinate(longitude, 180, _("longitud"))
    if (lat is None) != (lon is None):
        raise ValidationError(_("Posa la latitud i la longitud, o cap de les dues."))
    return {"latitude": lat, "longitude": lon}


def _place_fields(name, notes, *, exclude=None) -> dict:
    name = _name(name)
    if Place.objects.filter(name__iexact=name).exclude(pk=exclude).exists():
        raise ValidationError(_("Ja hi ha un lloc amb aquest nom."))
    notes = (notes or "").strip()
    if len(notes) > PLACE_NOTES_MAX:
        raise ValidationError(_("Les notes no poden passar de 1000 caràcters."))
    return {"name": name, "notes": notes}


def _logged(value):
    """Les coordenades van al registre com a text («41.385064»): el JSON no té decimals."""
    return None if value is None else format(value, "f")


def create_place(*, by, name, notes="", latitude=None, longitude=None, request=None) -> Place:
    """RN-M02-38: un lloc nou, actiu, sense preu estàndard fins que se n'hi posa un. La ubicació
    és opcional (RN-M02-63)."""
    permissions.require(by, permissions.PLACES_MANAGE)
    fields = {**_place_fields(name, notes), **_location(latitude, longitude)}
    with transaction.atomic():
        place = Place.objects.create(created_by=by, **fields)
        audit.record(PLACE_CREATED, actor=by, target=place, request=request)
    return place


@transaction.atomic
def update_place(
    place, *, by, name, notes="", latitude=UNCHANGED, longitude=UNCHANGED, request=None
) -> list[str]:
    """Canvia el nom, les notes o la ubicació; el registre guarda el valor anterior (RN-M02-38 i
    63). Sense `latitude` ni `longitude`, la ubicació es queda com és."""
    permissions.require(by, permissions.PLACES_MANAGE)
    locked = Place.objects.select_for_update().get(pk=place.pk)
    new = _place_fields(name, notes, exclude=locked.pk)
    if latitude is not UNCHANGED or longitude is not UNCHANGED:
        keep = {"latitude": locked.latitude, "longitude": locked.longitude}
        asked = {"latitude": latitude, "longitude": longitude}
        new |= _location(**{k: keep[k] if v is UNCHANGED else v for k, v in asked.items()})
    changes = {k: (getattr(locked, k), v) for k, v in new.items() if getattr(locked, k) != v}
    if changes:
        Place.objects.filter(pk=locked.pk).update(**new)
        logged = {
            k: tuple(_logged(x) if k in ("latitude", "longitude") else x for x in values)
            for k, values in changes.items()
        }
        audit.record_changes(
            PLACE_UPDATED, actor=by, target=locked, changes=logged, request=request
        )
    return sorted(changes)


def place_price_on(place, on: datetime.date) -> PlacePrice | None:
    """Preu estàndard vigent del lloc en una data (RN-M02-39), o `None` si no en té."""
    return (
        PlacePrice.objects.filter(place=place, valid_from__lte=on)
        .order_by("-valid_from", "-pk")
        .first()
    )


def standard_price_on(place, on: datetime.date):
    """RN-M02-61: el preu estàndard que es copia en crear una sortida, del primer nivell que en
    té després del de l'activitat: el del lloc (RN-M02-39) i, si no, el preu base per sortida del
    centre habitual del lloc (el 03). Sense cap, `None`."""
    return place_price_on(place, on) or extensions.base_price(place, on)


def _show(price) -> str:
    if price is None:
        return "—"
    return f"{euros(price['price_member_cents'])} / {euros(price['price_non_member_cents'])}"


@transaction.atomic
def change_place_price(
    place,
    *,
    by,
    price_member_cents,
    price_non_member_cents,
    valid_from,
    note,
    today=None,
    request=None,
) -> PlacePrice:
    """RN-M02-39: una fila nova de preu estàndard, vigent des de `valid_from` (avui o més
    endavant), amb nota. No toca cap activitat ja creada (RN-M02-42). Un sol avís (RN-AJ-04)."""
    permissions.require(by, permissions.PLACES_MANAGE)
    note = _note_and_date(note, valid_from, today)
    new = {
        "price_member_cents": _cents(price_member_cents),
        "price_non_member_cents": _cents(price_non_member_cents),
    }
    Place.objects.select_for_update().get(pk=place.pk)
    current = place_price_on(place, valid_from)
    old = {name: getattr(current, name) for name in new} if current else None
    if new == old:
        raise ValidationError(_("El preu és el mateix que ja hi haurà en aquella data."))
    version = PlacePrice.objects.create(
        place=place, valid_from=valid_from, changed_by=by, note=note, **new
    )
    audit.record_changes(
        PLACE_PRICE_CHANGED,
        actor=by,
        target=place,
        changes={name: ((old or {}).get(name), new[name]) for name in new},
        reason=note,
        request=request,
    )
    notify_money_change(
        what=_("Preu estàndard del lloc «%(place)s» (soci / no soci)") % {"place": place.name},
        previous=_show(old),
        new=_show(new),
        changed_by=by,
        note=note,
        effective_from=valid_from,
    )
    return version


# --- Agència de destinació de les homologacions (VC-55; addenda de la 104) ----------------------

TARGET_AGENCY_KEY = "activities.homologation_target_agency"


def check_target_agency(value) -> None:
    """La comprovació de l'ajust (la registra `ActivitiesConfig.ready`): una agència activa."""
    if not CertificationAgency.objects.filter(name=value, active=True).exists():
        raise ValidationError(_("Ha de ser el nom d'una agència activa."))


MAP_SERVICE_KEY = "activities.map_service_url"  # VC-76 (P-1119 B)
MAP_MARKERS = ("{latitud}", "{longitud}")


def check_map_service(value) -> None:
    """VC-76 (RN-M02-63): els dos marcadors i cap altre. Que sigui `https:` ho mira el tipus."""
    rest = value
    for marker in MAP_MARKERS:
        rest = rest.replace(marker, "")
    if any(marker not in value for marker in MAP_MARKERS) or "{" in rest or "}" in rest:
        raise ValidationError(
            _("L'adreça ha de portar els marcadors {latitud} i {longitud}, i cap altre.")
        )


LICENCE_CATEGORY_KEY = "activities.included_licence_expense_category"  # VC-60
HOMOLOGATION_DEPARTMENT_KEY = "activities.homologation_department"  # VC-61


def check_licence_category(value) -> None:
    """VC-60 (RN-M02-59): buit fins que el tresorer en triï una, o una categoria activa del 09."""
    from django.apps import apps

    category = apps.get_model("expenses", "ExpenseCategory")
    if value and not category.objects.filter(name=value, active=True).exists():
        raise ValidationError(_("Ha de ser el nom d'una categoria de despesa activa."))


def check_homologation_department(value) -> None:
    """VC-61 (RN-M02-55): buit (el dels cursos, P-427 provisional) o un departament actiu."""
    if value and not Department.objects.filter(name=value, active=True).exists():
        raise ValidationError(_("Ha de ser el nom d'un departament actiu."))


def target_agency() -> CertificationAgency | None:
    """L'agència de destinació vigent, o `None` si l'ajust no en nomena cap d'activa."""
    name = business_settings.get(TARGET_AGENCY_KEY)
    return CertificationAgency.objects.filter(name=name, active=True).first()
