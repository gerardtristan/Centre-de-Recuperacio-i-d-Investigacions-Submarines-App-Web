"""Punts d'extensió i senyals del 02 (T-M02-09; M02-8, «Punts d'extensió i senyals»).

Perquè el 03 i altres mòduls s'enganxin al 02 sense que el 02 els importi. Cada mòdul es registra
des del seu `AppConfig.ready()`; el 02 només llegeix el que hi ha registrat.

**Registres**

- `register_enrolment_section(section)`: preguntes que s'afegeixen al formulari d'inscripció (el 03
  hi posarà el material que es porta i el que cal). El formulari és de la T-M02-11.
- `register_closing_check(check)`: motius que impedeixen tancar una activitat (el 03 hi posarà
  «material pendent»). Els motius propis del 02 i `closing_blockers` són de la T-M02-22.
- `register_date_follower(follow)`: qui ha de seguir un canvi de dates d'una activitat o d'horari
  d'una sessió (el 03, les peces del club assignades; ENC-095). Es crida dins la mateixa
  transacció, amb l'activitat bloquejada, i torna els avisos per a qui ha fet el canvi.
- `register_type_follower(follow)`: qui ha de seguir un canvi de tipus d'activitat (el 03, el seu
  material; P-1350). Es crida com l'anterior i també torna els avisos.
- `register_detail_section(section)`: un bloc a «Les meves activitats» i a la fitxa d'administració
  (el 03 hi posarà el material assignat). Les pantalles són de la T-M02-06 i la T-M02-22.
- `register_place_section(section)`: camps d'un altre mòdul al formulari del lloc (el 03 hi posarà
  el centre habitual, RN-M03-23). El formulari és de la T-M02-39.
- `register_material_forecast(calculator)`: qui calcula el cost de material previst d'una activitat
  (el 03, RN-M09-06; ENC-149), per a la fitxa. Sense calculador, no surt. Només n'hi pot haver un.
- `register_base_price_provider(provider)`: qui dona el preu base per sortida del centre habitual
  d'un lloc, tercer nivell del preu estàndard d'una sortida (el 03, RN-M02-61; R18-06). Sense
  proveïdor, el tercer nivell no hi és. Només n'hi pot haver un.
- `register_journey_material(provider)`: l'etapa «Material» de «Com va» d'unes inscripcions (el
  03; ENC-172). Sense proveïdor, l'etapa no hi és. Només n'hi pot haver un.
- `register_calendar_material(material)`: el material que surt i torna un dia i les peces que fan
  falta a dos llocs alhora, per al calendari de l'administració (el 03, ENC-165). Només n'hi pot
  haver un.

**Senyals** (de Django, enviats dins la mateixa transacció que el canvi)

- `activity_done(activity, by)`: l'envia `states.mark_done` (T-M02-03b). Avui no té cap receptor.
- `registration_closed(activity)`: l'envia `states` cada vegada que es tanquen les inscripcions, a
  mà o pel rellotge; el 09 hi mira el marge baix (RN-M09-14). Un avís que no es pot posar a la
  cua no atura el tancament: vegeu l'excepció, més avall.
- `activity_duplicated(original, copy, by)`: l'envia la còpia d'una activitat (T-M02-07).
- `enrolment_confirmed(enrolment)`: l'envia la confirmació d'una inscripció (T-M02-10).
- `first_licence_included(activity, filing, licence_type, by)`: l'envia `filings` quan es crea la
  primera llicència inclosa (T-M02-51b); el 09 hi suma el cost previst (RN-M02-59).

Les cancel·lacions (`enrolment.cancelled` i `activity.cancelled`) no són senyals: són esdeveniments
de la 049 amb registre de lliuraments (RN-M02-36; T-M02-35).

**Concrecions d'implementació** (dins de les regles; al diari de la T-M02-09)

- Cada secció té una clau única. Registrar-ne dues amb la mateixa clau és un error de programació.
- L'ordre és el de registre.
- Un senyal s'envia amb `send`: si un mòdul subscrit falla, el canvi es desfà sencer. Val més no
  marcar una activitat com a feta que deixar el material sense avisar. Una sola excepció (MAN-89):
  qui només avisa d'un canvi es protegeix ell mateix amb un punt de restauració i ho torna a provar
  després (`margins.alerts`). Un error de dades no en queda fora: el canvi es desfà. A les
  passades del rellotge, es desfà només el d'aquella activitat (MAN-92, `batches`).
- Una comprovació de tancament que falla tampoc es calla: l'error puja i l'activitat no es tanca.
- Qui registra una secció de detall respon de no mostrar-hi res que qui mira no pugui veure: rep
  qui mira (`viewer`) i el lloc (`place`), i pot tornar `None` per no mostrar res.
"""

import datetime
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from django.core.exceptions import ImproperlyConfigured
from django.dispatch import Signal

PLACE_PERSONAL = "personal"  # «Les meves activitats» (compte personal o enllaç de convidat)
PLACE_ADMIN = "admin"  # fitxa de l'activitat a l'administració
PLACES = (PLACE_PERSONAL, PLACE_ADMIN)

activity_done = Signal()  # activity, by
registration_closed = Signal()  # activity (ENC-181)
activity_duplicated = Signal()  # original, copy, by
enrolment_confirmed = Signal()  # enrolment
first_licence_included = Signal()  # activity, filing, licence_type, by (T-M02-51b, RN-M02-59)


@dataclass(frozen=True)
class EnrolmentSection:
    """Preguntes d'un altre mòdul al formulari d'inscripció.

    - `fields(activity, person)`: camps de formulari de Django, per nom. Buit = no hi afegeix res.
    - `save(enrolment, data)`: comprova i desa les respostes, dins la transacció de la inscripció.
      Es crida sempre que s'ha preguntat, encara que `data` sigui buit: les preguntes poden haver
      canviat mentre s'omplia el formulari.
    """

    key: str
    label: str
    fields: Callable[..., Mapping]
    save: Callable[..., None]


@dataclass(frozen=True)
class DetailSection:
    """Un bloc d'un altre mòdul a la fitxa d'una activitat.

    - `context(activity, place=…, viewer=…, person=…)`: dades per a `template_name`, o `None` si
      aquí no ha de sortir res. `person` és el participant a «Les meves activitats».
    """

    key: str
    label: str
    template_name: str
    context: Callable[..., Mapping | None]


@dataclass(frozen=True)
class PlaceSection:
    """Camps d'un altre mòdul al formulari del lloc.

    - `fields(place, viewer)`: camps de formulari de Django, per nom (`place` és `None` en un lloc
      nou). Buit = no hi afegeix res; el mòdul hi comprova els seus permisos.
    - `save(place, data, by)`: desa les respostes validades, dins la transacció del lloc.
    """

    key: str
    label: str
    fields: Callable[..., Mapping]
    save: Callable[..., None]


@dataclass(frozen=True)
class MaterialClash:
    """Una peça que fa falta a dos llocs del `first` al `last`; cada costat, `(activitat, sessió)`,
    amb la sessió buida si el material és de tota l'activitat."""

    name: str
    first: datetime.date
    last: datetime.date
    sides: tuple


@dataclass(frozen=True)
class CalendarMaterial:
    """El material al calendari de l'administració (ENC-165).

    - `day(account, day, permissions=…)`: `{"surt": […], "torna": […]}` amb el que el compte pot
      veure, sense cap nom de persona, o `None` sense permís.
    - `clashes(account, start, end, permissions=…)`: els xocs (`MaterialClash`) que el compte pot
      veure, o `None` sense permís.
    - `reserved(account, activity, permissions=…)`: el que té reservat («Jaquet × 2»), igual.
    """

    day: Callable[..., Mapping | None]
    reserved: Callable[..., list | None]
    clashes: Callable[..., list]


_enrolment_sections: dict[str, EnrolmentSection] = {}
_detail_sections: dict[str, DetailSection] = {}
_place_sections: dict[str, PlaceSection] = {}
_closing_checks: list[Callable[..., list[str]]] = []
_date_followers: list[Callable[..., list[str]]] = []
_type_followers: list[Callable[..., list[str]]] = []
_material_forecast: list[Callable[..., object]] = []
_base_price: list[Callable[..., object]] = []
_journey_material: list[Callable[..., dict]] = []
_calendar_material: list[CalendarMaterial] = []


def _is_a(section, kind) -> None:
    if not isinstance(section, kind):
        raise ImproperlyConfigured(f"S'esperava un {kind.__name__}.")


def _add(registry: dict, section) -> None:
    if not section.key or not str(section.label):
        raise ImproperlyConfigured("Una secció necessita clau i títol.")
    if section.key in registry:
        raise ImproperlyConfigured(f"Ja hi ha una secció amb la clau «{section.key}».")
    registry[section.key] = section


def register_enrolment_section(section: EnrolmentSection) -> None:
    _is_a(section, EnrolmentSection)
    if not callable(section.fields) or not callable(section.save):
        raise ImproperlyConfigured("Una secció d'inscripció necessita `fields` i `save`.")
    _add(_enrolment_sections, section)


def enrolment_sections() -> list[EnrolmentSection]:
    return list(_enrolment_sections.values())


def register_detail_section(section: DetailSection) -> None:
    _is_a(section, DetailSection)
    if not callable(section.context) or not section.template_name:
        raise ImproperlyConfigured("Una secció de detall necessita plantilla i `context`.")
    _add(_detail_sections, section)


def detail_sections(activity, *, place, viewer=None, person=None) -> list[tuple]:
    """(secció, context) de cada secció que té alguna cosa a mostrar en aquest lloc."""
    if place not in PLACES:
        raise ImproperlyConfigured(f"Lloc desconegut: {place}")
    shown = []
    for section in _detail_sections.values():
        context = section.context(activity, place=place, viewer=viewer, person=person)
        if context is not None:
            shown.append((section, context))
    return shown


def register_closing_check(check: Callable[..., list[str]]) -> None:
    """`check(activity)` torna els motius (text) que impedeixen tancar; llista buida = cap."""
    if not callable(check):
        raise ImproperlyConfigured("Una comprovació de tancament ha de ser una funció.")
    if check not in _closing_checks:
        _closing_checks.append(check)


def closing_reasons(activity) -> list[str]:
    """Motius dels altres mòduls que impedeixen tancar l'activitat, en l'ordre de registre."""
    reasons = []
    for check in _closing_checks:
        reasons.extend(str(reason) for reason in check(activity))
    return reasons


def register_date_follower(follow: Callable[..., list[str]]) -> None:
    """`follow(activity, by=…, session=…, request=…)` torna avisos, sense cap dada personal."""
    if not callable(follow):
        raise ImproperlyConfigured("Qui segueix les dates ha de ser una funció.")
    if follow not in _date_followers:
        _date_followers.append(follow)


def follow_dates(activity, *, by, session=None, request=None) -> list[str]:
    """Els altres mòduls segueixen les dates noves de l'activitat o, amb `session`, de la sessió."""
    return [
        str(notice)
        for follow in _date_followers
        for notice in follow(activity, by=by, session=session, request=request)
    ]


def register_type_follower(follow: Callable[..., list[str]]) -> None:
    """`follow(activity, by=…)` torna avisos, sense cap dada personal; poden portar un enllaç."""
    if not callable(follow):
        raise ImproperlyConfigured("Qui segueix el tipus d'activitat ha de ser una funció.")
    if follow not in _type_followers:
        _type_followers.append(follow)


def follow_type(activity, *, by) -> list[str]:
    """Els altres mòduls segueixen el tipus nou de l'activitat, que ja és desat."""
    return [str(notice) for follow in _type_followers for notice in follow(activity, by=by)]


def register_place_section(section: PlaceSection) -> None:
    _is_a(section, PlaceSection)
    if not callable(section.fields) or not callable(section.save):
        raise ImproperlyConfigured("Una secció del lloc necessita `fields` i `save`.")
    _add(_place_sections, section)


def place_sections() -> list[PlaceSection]:
    return list(_place_sections.values())


def register_material_forecast(calculator: Callable[..., object]) -> None:
    """`calculator(activity)` torna un `equipment.costs.MaterialForecast`."""
    if not callable(calculator):
        raise ImproperlyConfigured("El calculador del cost de material ha de ser una funció.")
    if _material_forecast and _material_forecast[0] is not calculator:
        raise ImproperlyConfigured("Ja hi ha un calculador del cost de material.")
    _material_forecast[:] = [calculator]


def material_forecast(activity):
    """RN-M09-06: el cost de material previst de l'activitat, o `None` sense calculador."""
    return _material_forecast[0](activity) if _material_forecast else None


def register_base_price_provider(provider: Callable[..., object]) -> None:
    """`provider(place, on)` torna el preu base vigent en `on` (amb `price_member_cents` i
    `price_non_member_cents`), o `None` si el lloc no en té."""
    if not callable(provider):
        raise ImproperlyConfigured("El proveïdor del preu base ha de ser una funció.")
    if _base_price and _base_price[0] is not provider:
        raise ImproperlyConfigured("Ja hi ha un proveïdor del preu base.")
    _base_price[:] = [provider]


def base_price(place, on):
    """RN-M02-61, nivell 3: el preu base del centre habitual del lloc, o `None` sense proveïdor."""
    return _base_price[0](place, on) if _base_price else None


def register_journey_material(provider: Callable[..., dict]) -> None:
    """`provider(enrolments, viewer, permissions)` torna, per clau d'inscripció, (tot lliurat,
    quan). Les que no en necessiten o que `viewer` no pot veure no hi són (`viewer` és `None` si
    qui mira és la mateixa persona)."""
    if not callable(provider):
        raise ImproperlyConfigured("El proveïdor del material ha de ser una funció.")
    if _journey_material and _journey_material[0] is not provider:
        raise ImproperlyConfigured("Ja hi ha un proveïdor del material de «Com va».")
    _journey_material[:] = [provider]


def journey_material(enrolments, *, viewer=None, permissions=None) -> dict:
    """ENC-172: (tot lliurat, quan) del material, per clau d'inscripció."""
    if not _journey_material:
        return {}
    return _journey_material[0](enrolments, viewer=viewer, permissions=permissions)


def register_calendar_material(material: CalendarMaterial) -> None:
    _is_a(material, CalendarMaterial)
    if _calendar_material and _calendar_material[0] is not material:
        raise ImproperlyConfigured("Ja hi ha qui dona el material del calendari.")
    _calendar_material[:] = [material]


def calendar_material() -> CalendarMaterial | None:
    return _calendar_material[0] if _calendar_material else None
