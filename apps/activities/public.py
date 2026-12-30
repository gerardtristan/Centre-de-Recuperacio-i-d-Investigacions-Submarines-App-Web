"""Dades públiques de les activitats (T-M02-08; M02-8, `get_activity` i `public_list`; AC1;
CA-M02-05; RN-M02-24 i RN-M02-45; CA-M02-48; M02-12, «mínim de dades»).

El que veu qualsevol visitant, i el que consumiran altres mòduls (07, 03 i 09) sense tocar els
models del 02.

- **Què és públic:** una activitat publicada i encara no acabada ni cancel·lada: oberta, tancada
  a inscripcions o en curs. Un esborrany, una de cancel·lada o una d'acabada no ho és: qui en
  demana el detall rep «no trobat», sense saber si existeix (CA-M02-05).
- **Què se'n diu:** només dades de l'activitat. Cap nom de persona: ni inscrits, ni instructors,
  ni la persona responsable. Del programa, la funció de qui se n'encarrega, que mai és un nom.
- **Previsió marítima** (RN-M02-24): només l'enllaç que el responsable ha posat a la sortida.
  Cap giny ni cap script d'un tercer.
- **Lloc** (RN-M02-45, CA-M02-48): només el nom. Mai les notes del lloc, el centre habitual, la
  còpia estàndard del preu ni el cost de material.

**Concrecions d'implementació** (dins de les regles; al diari de la T-M02-08)

- El llistat no mostra una activitat la data de final de la qual ja ha passat, encara que ningú
  l'hagi marcada com a feta.
- Les sessions cancel·lades no surten.

- **Places lliures** (P-M02-A pas 1, HU-M02-06): només el nombre, amb el mateix criteri que la
  inscripció (`enrolment.free_places`: places menys les inscripcions que ocupen plaça). Mai qui hi
  és inscrit.

**Activitats fetes i fotos per a la web** (T-M02-53; RP-M07-02, addenda M07 de la 106; RN-M02-23;
RN-M07-21 i 22):

- `public_past_list(filters)`: les activitats publicades (`published_at`) que ja s'han fet:
  finalitzades, tancades econòmicament o publicades amb la data de final passada. Mai una de
  cancel·lada ni un esborrany. Les mateixes dades sense noms que `public_list`, de la més recent
  a la més antiga. `filters`, com els desa el bloc del 07: `type` (`course` o `activity`) i
  `department` (enter); un valor no vàlid s'ignora.
- `publishable_photos(activity)`: només les fotos de medi ambient actives, marcades com a
  publicables (CA-M02-22) i que encara compleixen autor, permís i, si hi surten persones,
  consentiment (amb menors, el registrat de cada persona que diu la foto; P-1050 B), d'una
  activitat feta i publicada. El permís ha de ser el del text nou (la web del
  club, amb el nom de l'autor de crèdit; P-845, decisió 111): una foto pujada amb el text antic
  no surt, encara que estigui marcada, fins que l'autor ho torna a autoritzar. Amb
  `activities.environment_photos_enabled` apagat (P-41), cap. Mai carnets de titulació (104),
  avatars ni documents: no surten d'aquí.
  Amb l'autor, perquè el 07 hi posi el crèdit (T-M02-57, P-41 i decisió 110; abans, P-690 A),
  i amb un text alternatiu fet amb el títol de l'activitat.
- `publishable_photo(pk)`: una sola foto, si encara és publicable; el 07 la torna a comprovar
  cada vegada que la fa servir (T-M07-30). `publishable_photo_content(pk)`: la mateixa
  comprovació i el contingut desxifrat (`files.open_published`) per a la vista pública del 07.
- **Preu i foto per als blocs del 07** (P-683): cada activitat porta `price_cents` (el preu que
  veu un visitant) i, a `public_past_list`, `photo` (la primera foto
  publicable o `None`). `public_list` també filtra per `department`.

**Fora d'aquesta peça:** el preu «que
et correspon» segons si ets soci i el botó d'inscriure's (T-M02-11 i T-M02-14). Una sortida
sense enllaç propi a la previsió fa servir el de l'ajust `activities.marine_forecast_url`
(VC-25, RN-M02-24; T-M02-28b).
"""

import datetime
from dataclasses import dataclass, field, replace

from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import business_settings, files, money
from apps.core.models import Setting

from . import enrolment, environment_photos, traits
from .apps import CANCELLATION_TEXT
from .models import Activity, EnvironmentalPhoto

S = Activity.Status
PUBLIC_STATUSES = (S.OPEN, S.REGISTRATION_CLOSED, S.IN_PROGRESS)
DONE_STATUSES = (S.DONE, S.CLOSED)
FORECAST_KEY = "activities.marine_forecast_url"  # VC-25


class NotFound(Exception):
    """L'activitat no existeix o no és pública (M02-8). No es diu quin dels dos casos és."""


@dataclass(frozen=True)
class PublicSession:
    kind: str
    starts_at: datetime.datetime
    ends_at: datetime.datetime
    place: str


@dataclass(frozen=True)
class PublicBlock:
    starts_at: datetime.time
    ends_at: datetime.time | None
    label: str
    place: str
    responsible_label: str


@dataclass(frozen=True)
class PublicPhoto:
    """Una foto que el 07 pot posar a la web (RN-M07-22). Cap nom de qui hi surt; l'autor, sí,
    perquè el 07 hi posi el crèdit (T-M02-57, P-41, decisió 110)."""

    pk: int
    activity: int
    content_type: str
    alt_text: str
    author: str = ""


@dataclass(frozen=True)
class PublicActivity:
    """Tot el que es pot ensenyar d'una activitat a qui no ha entrat. Cap dada personal."""

    pk: int
    kind: str
    kind_label: str
    title: str
    description: str
    type_label: str
    starts_on: datetime.date
    ends_on: datetime.date
    place: str
    meeting_point: str
    max_places: int
    free_places: int
    price_member: str
    price_non_member: str
    open_to_non_members: bool
    required_level: str
    min_level: str
    specialities: tuple[str, ...]
    any_speciality: bool
    min_age: int | None
    licence_required: bool
    registration_open: bool
    registration_closes_at: datetime.datetime
    forecast_url: str
    sessions: tuple[PublicSession, ...] = field(default=())
    blocks: tuple[PublicBlock, ...] = field(default=())
    # P-683 A (blocs del 07): el preu que veu un visitant, en cèntims (el de no soci si és oberta a
    # no socis; si no, el de soci), i la primera foto publicable.
    price_cents: int | None = None
    photo: PublicPhoto | None = None
    # P-988 A (P1-5b): la política de cancel·lació del tipus (un ajust); buida, no surt.
    cancellation_text: str = ""
    # RN-M02-70: si no en té, cap pàgina pública no parla de places i inscripcions, ni de preu.
    has_enrolment: bool = True
    has_price: bool = True


def _public(today):
    return Activity.objects.filter(
        traits.having("on_web"), status__in=PUBLIC_STATUSES, ends_on__gte=today
    )


def _name(place) -> str:
    return place.name if place is not None else ""


def _data(activity, *, detail: bool) -> PublicActivity:
    sessions, blocks = (), ()
    if detail:
        sessions = tuple(
            PublicSession(s.get_kind_display(), s.starts_at, s.ends_at, _name(s.place))
            for s in activity.sessions.filter(cancelled=False).select_related("place")
        )
        blocks = tuple(
            PublicBlock(b.starts_at, b.ends_at, b.label, _name(b.shown_place), b.responsible_label)
            for b in activity.programme_blocks.select_related("place")
        )
    if activity.kind == Activity.Kind.COURSE:
        type_label = activity.catalogue_entry.get_kind_display()
    else:  # `kind_label` ja en diu el tipus
        type_label = activity.subtype.name if activity.subtype_id else ""
    price_member, price_non_member = traits.prices(activity)
    has = traits.of(activity)
    return PublicActivity(
        pk=activity.pk,
        kind=activity.kind,
        kind_label=traits.label(activity),
        title=activity.title,
        description=activity.description,
        type_label=type_label,
        starts_on=activity.starts_on,
        ends_on=activity.ends_on,
        place=activity.place_name,
        meeting_point=activity.meeting_point,
        max_places=activity.max_places,
        free_places=enrolment.free_places(activity),
        price_member=money.price(price_member),
        price_non_member=money.price(price_non_member),
        open_to_non_members=activity.open_to_non_members,
        required_level=activity.required_level,
        min_level=activity.min_level.name if has["is_diving"] and activity.min_level_id else "",
        specialities=tuple(
            e.name for e in activity.required_specialities.all() if has["is_diving"]
        ),
        any_speciality=activity.specialities_rule == "any",
        min_age=activity.min_age,
        licence_required=activity.licence_required,
        registration_open=enrolment.is_open(activity),  # P0-4: també la data límit
        registration_closes_at=activity.registration_closes_at,
        forecast_url=_forecast_url(activity),
        sessions=sessions,
        blocks=blocks,
        price_cents=(price_non_member if activity.open_to_non_members else price_member)
        if has["has_price"]
        else None,
        cancellation_text=_cancellation_text(activity.kind)
        if detail and has["has_enrolment"]
        else "",
        has_enrolment=has["has_enrolment"],
        has_price=has["has_price"],
    )


def _cancellation_text(kind: str) -> str:
    if kind == Activity.Kind.ACTIVITY:
        kind = "outing"  # la clau de l'ajust, amb el seu historial, és la d'abans de l'ENC-142
    try:
        return business_settings.get(f"{CANCELLATION_TEXT}.{kind}").strip()
    except Setting.DoesNotExist:  # un tipus sense ajust (encara) no té text
        return ""


def _valid_department(value) -> int | None:
    """Un identificador de departament enter i positiu; qualsevol altra cosa s'ignora (mai un
    error a la web pública)."""
    return value if type(value) is int and 0 < value < 2**63 else None


def _forecast_url(activity) -> str:
    """RN-M02-24: només per a les sortides de busseig; la seva o, si no en té, la de l'ajust."""
    if activity.kind == Activity.Kind.COURSE or not traits.has(activity, "is_diving"):
        return ""
    return activity.forecast_url or business_settings.get(FORECAST_KEY)


def public_pks(pks, *, today=None) -> set[int]:
    """Quines de `pks` són públiques ara mateix; les altres, com si no existissin."""
    found = _public(today or timezone.localdate()).filter(pk__in=pks)
    return set(found.values_list("pk", flat=True))


def public_list(*, kind: str = "", department=None, today=None) -> list[PublicActivity]:
    """Les activitats publicades, de la més propera a la més llunyana. `kind`: `course`,
    `activity` (abans, `outing`) o buit per a totes; `department`: un enter (si no és vàlid,
    s'ignora)."""
    activities = _public(today or timezone.localdate())
    if kind := Activity.Kind.read(kind):
        activities = activities.filter(kind=kind)
    if _valid_department(department):
        activities = activities.filter(department_id=department)
    activities = activities.select_related(
        "catalogue_entry", "outing_type", "subtype", "place", "min_level"
    )
    return [_data(a, detail=False) for a in activities.order_by("starts_on", "pk")]


def get_activity(pk, *, today=None) -> PublicActivity:
    """Les dades públiques d'una activitat. `NotFound` si no existeix o no és pública."""
    activity = (
        _public(today or timezone.localdate())
        .select_related("catalogue_entry", "outing_type", "subtype", "place", "min_level")
        .filter(pk=pk)
        .first()
    )
    if activity is None:
        raise NotFound
    return _data(activity, detail=True)


_SELECT = ("catalogue_entry", "outing_type", "subtype", "place", "min_level")


def _past(today):
    return Activity.objects.filter(traits.having("on_web"), published_at__isnull=False).filter(
        Q(status__in=DONE_STATUSES) | Q(status__in=PUBLIC_STATUSES, ends_on__lt=today)
    )


def on_web(pks) -> dict[int, str]:
    """De les activitats demanades, les que ara són a la web (també fetes), amb el títol."""
    today = timezone.localdate()
    shown = _public(today) | _past(today)
    return dict(shown.filter(pk__in=pks).values_list("pk", "title"))


def public_past_list(filters=None, *, today=None) -> list[PublicActivity]:
    """Les activitats fetes i publicades (RP-M07-02), de la més recent a la més antiga."""
    filters = filters or {}
    activities = _past(today or timezone.localdate())
    if kind := Activity.Kind.read(filters.get("type")):
        activities = activities.filter(kind=kind)
    department = _valid_department(filters.get("department"))
    if department:
        activities = activities.filter(department_id=department)
    activities = activities.select_related(*_SELECT).order_by("-ends_on", "-pk")
    today = today or timezone.localdate()
    items = []
    for activity in activities:
        photos = publishable_photos(activity, today=today)
        items.append(replace(_data(activity, detail=False), photo=photos[0] if photos else None))
    return items


def publishable_photos(activity, *, today=None) -> list[PublicPhoto]:
    """Les fotos publicables d'una activitat feta i publicada (RP-M07-02; RN-M02-23)."""
    if not environment_photos.enabled():  # P-41: apagat, cap foto
        return []
    pk = getattr(activity, "pk", activity)
    found = _past(today or timezone.localdate()).filter(pk=pk).first()
    if found is None:
        return []
    photos = EnvironmentalPhoto.objects.filter(
        result__activity=found,
        status=EnvironmentalPhoto.Status.ACTIVE,
        publishable=True,
        usage_permission=True,
        web_permission_at__isnull=False,  # P-845: el permís amb el text nou
    ).exclude(author__regex=r"^\s*$")  # fmt: skip
    alt = _("Foto de l'activitat «%(title)s»") % {"title": found.title}
    return [
        PublicPhoto(p.pk, found.pk, p.content_type, alt, p.author)
        for p in photos
        if environment_photos.people_ok(p)
    ]


def publishable_photo(pk, *, today=None) -> PublicPhoto | None:
    """Una foto publicable (T-M07-30), o `None` si no existeix o ja no ho és."""
    activity = (
        EnvironmentalPhoto.objects.filter(pk=pk).values_list("result__activity", flat=True).first()
    )
    if activity is None:
        return None
    return next((p for p in publishable_photos(activity, today=today) if p.pk == pk), None)


def publishable_photo_content(pk) -> tuple[PublicPhoto, bytes] | None:
    """La foto i el seu contingut desxifrat per a la web pública (T-M07-05), només si encara és
    publicable en aquell moment (`publishable_photo`); si no, `None`. Cap memòria cau."""
    photo = publishable_photo(pk)
    if photo is None:
        return None
    file = EnvironmentalPhoto.objects.select_related("file").get(pk=photo.pk).file
    return photo, files.open_published(file)
