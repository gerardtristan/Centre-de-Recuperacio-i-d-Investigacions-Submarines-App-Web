"""L'enllaç de cada xifra al seu llistat, ja filtrat (ENC-129, decisió 134; RN-M08-05).

- **La mateixa xifra:** els filtres reprodueixen el càlcul de l'indicador, i el llistat els resol
  amb la consulta de la xifra. Si aquest compte hi trobaria un altre nombre, no hi ha enllaç.
- **Un altre dia:** una xifra que és l'estat d'un dia (`Indicator.snapshot`) només enllaça si el dia
  és avui, perquè el llistat només sap l'estat d'avui. Els períodes sempre contenen avui (P-641):
  passa amb una xifra desada a la memòria cau abans de mitjanit.
- **Cursos i activitats** (ENC-143) són dos llistats: una xifra que els suma enllaça als dos,
  cadascun amb els seus.
- **Cap dada personal a l'adreça:** només estats, dates i el número d'un departament."""

import datetime
from collections import Counter
from dataclasses import dataclass
from urllib.parse import urlencode

from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext_lazy

from apps.activities import stats as activity_stats
from apps.activities.models import Activity
from apps.core import business_settings
from apps.core.models import Department
from apps.core.permissions import has_perm
from apps.members import roster
from apps.website import contact

DETAIL = _("Veure el detall")


@dataclass(frozen=True)
class Look:
    """Qui mira el panell i de quines dates són les xifres."""

    account: object
    perms: dict
    starts_on: datetime.date
    ends_on: datetime.date
    last_day: datetime.date  # el darrer dia comptat: avui, si el període encara no s'ha acabat

    @property
    def is_today(self) -> bool:
        return self.last_day == timezone.localdate()


# --- Els filtres de cada indicador: un diccionari, o None si el compte veuria una altra xifra ---


def fixed(**filters):
    return lambda look: filters


def joined(look):
    """Sense P4 sencer (el «Cons.» del tresorer) el llistat no filtra per data d'alta."""
    if not roster.visibility_for(look.account, look.perms).full:
        return None
    if not roster.all_joins_listed(look.starts_on, look.last_day):
        return None
    return {"des_de": look.starts_on, "fins_a": look.last_day}


def period(look):
    return {"des_de": look.starts_on, "fins_a": look.ends_on}


def report(look):
    return {**period(look), "agrupacio": "activity"}


def pending(look):
    return {"estat": "new"} if contact.sees_all_pending(look.account) else None


# --- Els dos llistats d'activitats (ENC-143) ---------------------------------------------------

COURSES = {
    "lliures": _("Veure els cursos amb places"),
    "poques": ngettext_lazy("Veure %(n)s curs", "Veure els %(n)s cursos", "n"),
}


def by_kind(places) -> dict:
    """{classe: quantes files té el seu llistat} amb el filtre «places», amb la mateixa consulta."""
    if places == "lliures":
        rows = activity_stats.with_free_places()
    else:
        percent = business_settings.get(activity_stats.LOW_OCCUPANCY)
        rows = activity_stats.low_occupancy(percent)
    return Counter(rows.values_list("kind", flat=True))


# --- L'enllaç ---------------------------------------------------------------------------------


def links(indicator, block, look) -> list[tuple[str, str]]:
    """[(adreça, text)] del bloc per a aquest compte; cap, sense el permís del mòdul."""
    if not indicator.detail_permission or not has_perm(
        look.account, indicator.detail_permission, permissions=look.perms
    ):
        return []
    if indicator.snapshot and not look.is_today:
        return []
    filters = indicator.detail_filters(look) if indicator.detail_filters else {}
    if filters is None:
        return []
    url = reverse(indicator.detail_route)
    if indicator.detail_filters is report:  # un informe per departament del desglossament
        numbers = dict(Department.objects.values_list("name", "pk"))
        return [
            (f"{url}?{urlencode({'departament': numbers[name], **filters})}",
             indicator.detail_label % {"name": name})
            for breakdown in block.breakdowns for name in breakdown.cells if name in numbers
        ]  # fmt: skip
    total = block.breakdowns[0].total if block.breakdowns else block.value
    if filters:
        url += "?" + urlencode(filters)
    if "places" in filters and total is not None:
        rows, found = by_kind(filters["places"]), []
        if courses := rows[Activity.Kind.COURSE]:
            text = COURSES[filters["places"]] % {"n": courses}
            found.append((f"{reverse('administration:courses')}?{urlencode(filters)}", text))
        activities = rows[Activity.Kind.ACTIVITY]
        if activities or not found:
            found.append((url, indicator.detail_label % {"n": activities}))
        return found
    # Sense xifra (no s'ha pogut calcular), l'enllaç no en diu cap.
    return [(url, DETAIL if total is None else indicator.detail_label % {"n": total})]
