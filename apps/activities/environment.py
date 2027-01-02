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
- Si els resultats han canviat des que algú va obrir el formulari (`version`), no es desa res
  (P-1346 B, decisió 140; RN-M02-68).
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

from . import custom_fields, permissions, traits
from .models import Activity, EnvironmentalProject, EnvironmentalResult

RESULTS_RECORDED = "activities.environment.results_recorded"
RESULTS_UPDATED = "activities.environment.results_updated"
MAX_GRAMS = 100_000_000  # 100 tones: més que això és un error d'escriptura
MAX_TEXT = 2000
RECORDABLE = (Activity.Status.DONE, Activity.Status.CLOSED)
PENDING = "pendents"  # MAN-91: el filtre de `without_results`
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


def version(activity, result=None) -> str:
    """Empremta dels resultats, amb les dades pròpies: el formulari porta la del que ha ensenyat."""
    result = result or results_for(activity)
    main = [getattr(result, name) for name in FIELDS] if result else []
    return custom_fields.version(activity, custom_fields.RESULTS, *main)


@transaction.atomic
def record_results(
    activity, *, by, waste_grams=None, species="", observations="", custom=None, now=None,
    seen=None, request=None,
) -> EnvironmentalResult:  # fmt: skip
    """Desa els resultats de la sortida, o els corregeix si ja n'hi havia. `custom`: les dades
    pròpies (`custom_fields.save`). `seen`: la versió que ha vist qui desa (`version`)."""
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
    stale = seen is not None and seen != version(locked, result)
    changed = custom_fields.save(
        locked, custom_fields.RESULTS, custom or {}, by=by, request=request,
        action=RESULTS_RECORDED if result is None else RESULTS_UPDATED,
    )  # fmt: skip
    if stale and (changed or any(getattr(result, name, None) != new[name] for name in FIELDS)):
        raise ValidationError(  # desfà també les dades pròpies
            _(
                "Algú ha canviat els resultats mentrestant i no s'ha desat res. A «Resultats» hi "
                "ha el que hi ha ara; al formulari, el que has escrit. Compara-ho i torna a desar."
            ),
            code=custom_fields.CHANGED,
        )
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
    changed |= bool(
        audit.record_changes(
            RESULTS_UPDATED, actor=by, target=result, changes=changes, request=request
        )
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


def distinct_species(texts) -> tuple[str, ...]:
    """Les espècies de tots els resultats (una per línia a cada un), sense repetir."""
    seen = {}
    for text in texts:
        for name in (text or "").splitlines():
            seen.setdefault(name.casefold(), name)
    return tuple(sorted(seen.values(), key=str.casefold))


def project_summary(project) -> ProjectSummary:
    """Les sortides del projecte (de la més recent a la més antiga), amb la suma de residus en grams
    i les espècies de totes."""
    activities = project.activities.select_related("outing_type", "environmental_result")
    rows = tuple(
        (activity, getattr(activity, "environmental_result", None))
        for activity in activities.order_by("-starts_on", "-pk")
    )
    results = [result for _activity, result in rows if result is not None]
    return ProjectSummary(
        rows,
        sum(result.waste_grams or 0 for result in results),
        distinct_species(result.species for result in results),
        len(results),
    )


# --- ENC-147 (RN-M02-60 i 68): les pestanyes de «Medi ambient» ------------------------------------

_TOTALS = {
    "total": Count("pk"),
    "with_results": Count("environmental_result"),
    "grams": Sum("environmental_result__waste_grams"),
}


def overview_rows():
    """Les activitats de medi ambient que no són esborrany ni cancel·lades. Cap persona."""
    return Activity.objects.filter(traits.having("is_environmental")).exclude(
        status__in=(Activity.Status.DRAFT, Activity.Status.CANCELLED)
    )


def without_results(rows):
    """De `rows`, les que ja s'han fet i encara no tenen cap resultat registrat."""
    return rows.filter(status__in=RECORDABLE, environmental_result__isnull=True)


def without_results_count(account) -> int:
    """Cua de feina de l'Inici (MAN-91): les files de «Resultats ambientals» amb el filtre «Fetes i
    sense resultats». Sense AC14 amb edició, 0: qui només mira no els pot registrar."""
    if not permissions.can(account, permissions.ENVIRONMENT):
        return 0
    return without_results(overview_rows()).count()


def totals(rows) -> dict:
    """Les xifres de les files que es passen (les que ha deixat el filtre)."""
    rows = rows.order_by()
    found = rows.aggregate(**_TOTALS)
    species = distinct_species(rows.values_list("environmental_result__species", flat=True))
    held = custom_fields.sums(rows).get("", {})
    return {**found, "kilos": kilos(found["grams"] or 0), "species": len(species),
            "custom": custom_fields.row(held, held)}  # fmt: skip


def totals_by(rows, field) -> list[dict]:
    """Les mateixes files, sumades per «project» o per «subtype». Les que no en tenen, en una fila
    sense nom al final: així tots dos repartiments sumen el mateix."""
    name = f"{field}__name"
    groups = rows.order_by().values(name).annotate(**_TOTALS)
    sums = custom_fields.sums(rows.order_by(), name)
    fields = {f for held in sums.values() for f in held}  # els mateixos que `totals`
    return [
        {
            **group,
            "name": group[name],
            "kilos": kilos(group["grams"] or 0),
            "custom": custom_fields.row(fields, sums.get(group[name], {})),
        }
        for group in groups.order_by(F(name).asc(nulls_last=True))
    ]


def projects():
    """Els projectes amb les mateixes xifres que la seva fitxa (`project_summary`)."""
    return EnvironmentalProject.objects.annotate(
        activity_count=Count("activities"),
        result_count=Count("activities__environmental_result"),
        grams=Sum("activities__environmental_result__waste_grams"),
    )
