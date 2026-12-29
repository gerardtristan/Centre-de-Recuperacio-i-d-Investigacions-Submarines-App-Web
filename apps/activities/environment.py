"""Resultats ambientals i fitxa de projecte (T-M02-20; P-M02-G; M02-6; RN-M02-23; CA-M02-21).

- **Resultats** (`record_results`): després d'una sortida de medi ambient, els quilos de residus
  (es desen en grams), les espècies observades (una per línia) i observacions. Un sol registre per
  sortida, que es pot corregir: cada canvi queda al registre d'activitat amb el valor anterior.
- **Fitxa del projecte** (`project_summary`): les sortides del projecte, la suma de residus i les
  espècies de totes. Les factures i l'ajut del projecte hi apareixeran amb el 09.
- **Permís:** AC14 (`activities.environment.manage`). Amb edició, registrar; amb «Cons.» (la
  Junta, a la configuració inicial), només veure. Sense, «no trobat».
- **Res d'això es publica** des del 02 (RN-M02-23): cap pàgina pública no ho mostra.

**Concrecions d'implementació** (dins de les regles; al diari de la T-M02-20)

- Els resultats es registren quan la sortida ja s'ha fet (`done` o tancada econòmicament): el
  procés diu «després d'una sortida».
- Les espècies es desen netes: sense línies buides ni repetides.
- Les dades que es registren són les del supòsit S-M02-14 (residus, espècies i observacions)
  [A validar: junta].

**Fotos amb permís** (`EnvironmentalPhoto`, CA-M02-22): `environment_photos.py`, darrere d'un
interruptor apagat fins que es respongui la P-41.
"""

from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, F, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit

from . import permissions, traits
from .models import Activity, EnvironmentalProject, EnvironmentalResult

RESULTS_RECORDED = "activities.environment.results_recorded"
RESULTS_UPDATED = "activities.environment.results_updated"
MAX_GRAMS = 100_000_000  # 100 tones: més que això és un error d'escriptura
MAX_TEXT = 2000
RECORDABLE = (Activity.Status.DONE, Activity.Status.CLOSED)
FIELDS = ("waste_grams", "species", "observations")


def is_environmental(activity) -> bool:
    return traits.has(activity, "is_environmental")


def can_record(activity) -> bool:
    """La sortida és de medi ambient i ja s'ha fet."""
    return is_environmental(activity) and activity.status in RECORDABLE


def kilos(grams: int | None) -> str:
    """Els grams com a quilos, amb coma i fins a tres decimals: 24750 → «24,75 kg»."""
    if grams is None:
        return ""
    whole, rest = divmod(grams, 1000)
    decimals = f"{rest:03d}".rstrip("0")
    return f"{whole},{decimals} kg" if decimals else f"{whole} kg"


def clean_species(text) -> str:
    """Una espècie per línia, sense línies buides ni repetides (es conserva l'ordre)."""
    seen, lines = set(), []
    for raw in (text or "").splitlines():
        name = " ".join(raw.split())
        if name and name.casefold() not in seen:
            seen.add(name.casefold())
            lines.append(name)
    return "\n".join(lines)


def results_for(activity) -> EnvironmentalResult | None:
    return EnvironmentalResult.objects.filter(activity=activity).first()


@transaction.atomic
def record_results(
    activity, *, by, waste_grams=None, species="", observations="", now=None, request=None
) -> EnvironmentalResult:
    """Desa els resultats de la sortida, o els corregeix si ja n'hi havia."""
    permissions.require(by, permissions.ENVIRONMENT)
    locked = (
        Activity.objects.select_for_update(of=("self",))
        .select_related("outing_type")
        .get(pk=activity.pk)
    )
    if not is_environmental(locked):
        raise ValidationError(_("Només les sortides de medi ambient tenen resultats ambientals."))
    if locked.status not in RECORDABLE:
        raise ValidationError(_("Els resultats es registren quan la sortida ja s'ha fet."))
    if waste_grams is not None and (
        isinstance(waste_grams, bool)
        or not isinstance(waste_grams, int)
        or not 0 <= waste_grams <= MAX_GRAMS
    ):
        raise ValidationError(_("Els residus han de ser una quantitat de quilos, zero o més."))
    new = {
        "waste_grams": waste_grams,
        "species": clean_species(species),
        "observations": (observations or "").strip(),
    }
    if len(new["species"]) > MAX_TEXT or len(new["observations"]) > MAX_TEXT:
        raise ValidationError(
            _("El text és massa llarg (màxim, %(max)s caràcters).") % {"max": MAX_TEXT}
        )
    result = EnvironmentalResult.objects.select_for_update().filter(activity=locked).first()
    if result is None:
        result = EnvironmentalResult.objects.create(
            activity=locked, recorded_by=by, recorded_at=now or timezone.now(), **new
        )
        audit.record(
            RESULTS_RECORDED,
            actor=by,
            target=result,
            details={"activity": locked.pk, "waste_grams": waste_grams},
            request=request,
        )
        return result
    changes = {name: (getattr(result, name), new[name]) for name in FIELDS}
    changed = audit.record_changes(
        RESULTS_UPDATED, actor=by, target=result, changes=changes, request=request
    )
    if changed:
        for name in FIELDS:
            setattr(result, name, new[name])
        result.recorded_by, result.recorded_at = by, now or timezone.now()
        result.save(update_fields=[*FIELDS, "recorded_by", "recorded_at"])
    return result


@dataclass(frozen=True)
class ProjectSummary:
    """El que acumula un projecte: les seves sortides i els resultats de totes."""

    outings: tuple  # (activitat, resultat o None)
    total_grams: int
    species: tuple[str, ...]
    with_results: int

    @property
    def total_kilos(self) -> str:
        return kilos(self.total_grams)


# R18-15 (P-1111, RN-M02-68): l'ordre de la pàgina agregada. «data» és el de sempre.
OVERVIEW_ORDERS = {
    "data": ("-starts_on", "-pk"),
    "residus": (F("environmental_result__waste_grams").desc(nulls_last=True), "-starts_on", "-pk"),
    "projecte": (F("project__name").asc(nulls_last=True), "-starts_on", "-pk"),
}


def _summarise(activities, order=OVERVIEW_ORDERS["data"]) -> ProjectSummary:
    """Les sortides (per defecte, de la més recent a la més antiga), amb la suma de residus en
    grams i totes les espècies observades, sense repetir."""
    activities = activities.select_related(
        "outing_type", "subtype", "project", "environmental_result"
    ).order_by(*order)
    rows, total, with_results, seen, species = [], 0, 0, set(), []
    for activity in activities:
        result = getattr(activity, "environmental_result", None)
        rows.append((activity, result))
        if result is None:
            continue
        with_results += 1
        total += result.waste_grams or 0
        for name in result.species.splitlines():
            if name.casefold() not in seen:
                seen.add(name.casefold())
                species.append(name)
    return ProjectSummary(
        tuple(rows), total, tuple(sorted(species, key=str.casefold)), with_results
    )


def project_summary(project) -> ProjectSummary:
    return _summarise(project.activities.all())


def _overview_scope():
    return Activity.objects.filter(traits.having("is_environmental")).exclude(
        status__in=(Activity.Status.DRAFT, Activity.Status.CANCELLED)
    )


def overview(*, project=None, year=None, order="data") -> ProjectSummary:
    """P-545 (decisió 115; T-M02-64): totes les sortides de medi ambient que no són esborrany ni
    cancel·lades, per a la consulta de la junta. Cap persona. R18-15 (RN-M02-68): amb filtre per
    projecte (pk) i any, i amb ordre; els totals són els de les sortides que es veuen."""
    scope = _overview_scope()
    if project is not None:
        scope = scope.filter(project=project)
    if year is not None:
        scope = scope.filter(starts_on__year=year)
    return _summarise(scope, OVERVIEW_ORDERS[order])


def overview_years() -> list[int]:
    """Els anys que tenen alguna sortida a la consulta, el més recent primer (el filtre per any)."""
    return [day.year for day in _overview_scope().dates("starts_on", "year", order="DESC")]


def projects():
    """Els projectes amb les mateixes xifres que la seva fitxa (`project_summary`)."""
    return EnvironmentalProject.objects.annotate(
        activity_count=Count("activities"),
        result_count=Count("activities__environmental_result"),
        grams=Sum("activities__environmental_result__waste_grams"),
    )
