"""Supressió de grups petits (T-M08-03; RN-M08-02; CA-M08-03; P-487, decisió 105).

En un desglossament de persones (per tipus, per estat, per activitat...), una cel·la amb menys
de `dashboard.min_group_size` persones es mostra «menys de N». Si les cel·les petites sumen més
de 0 i menys de N, també s'amaga la visible més petita, perquè restant del total no se'n pugui
saber la suma (P-649); una cel·la a zero surt «menys de N» però no obliga a amagar res. El total es
mostra sempre, tret que ell mateix sigui per sota del mínim (P-648; també quan el desglossament
té una sola cel·la petita, perquè llavors el total és la cel·la).
Si el desglossament té cap cel·la que no es veu («menys de N» o «amagat»), el total surt
arrodonit al múltiple de `dashboard.total_rounding_step` més proper, amb «≈» (P-847, decisió
111): restant els totals de dos períodes ja no es dedueix el grup amagat. Mig cap amunt. Un total
per sota del pas (o del mínim, si és més gran) surt «menys de» aquest nombre, com un grup petit:
d'1 a 4, «menys de 5», i mai «≈ 0» (P-870 B, decisió 112).
No s'aplica als imports: només als indicadors de tipus «persones» (`indicators.KINDS`).
"""

from dataclasses import dataclass

from django.utils.translation import gettext as _

from apps.core import business_settings

MIN_GROUP_SIZE = "dashboard.min_group_size"
TOTAL_ROUNDING_STEP = "dashboard.total_rounding_step"  # P-847

SHOWN, BELOW, HIDDEN, ROUNDED = "shown", "below", "hidden", "rounded"


@dataclass(frozen=True)
class Cell:
    value: int
    state: str  # SHOWN, BELOW (menys de N), HIDDEN (perquè no es dedueixi) o ROUNDED (un total)
    # ROUNDED: el que es mostra en lloc de `value` (P-847); un total BELOW: la N de «menys de N»
    # quan no és el mínim (P-870).
    rounded: int | None = None

    def label(self, min_size: int) -> str:
        if self.state == SHOWN:
            return str(self.value)
        if self.state == ROUNDED:
            return _("≈ %(n)s") % {"n": self.rounded}
        if self.state == BELOW:
            return _("menys de %(n)s") % {"n": self.rounded or min_size}
        return _("amagat")


def round_total(value: int, step: int) -> int:
    """Al múltiple de `step` més proper, mig cap amunt (12,5 → 15; sense mínim, P-870)."""
    return (2 * value + step) // (2 * step) * step


def suppress(counts: dict, min_size: int, step: int) -> tuple[dict, Cell]:
    """{clau: recompte} → ({clau: Cell}, total), en el mateix ordre. Funció pura."""
    below = {key for key, value in counts.items() if value < min_size}
    hidden = set()
    rest = [key for key in counts if key not in below]
    # P-649: n'hi ha prou amb una: una cel·la visible ja té N o més, i la suma amagada hi arriba.
    if 0 < sum(counts[key] for key in below) < min_size and rest:
        # La visible més petita; amb empat, la primera del desglossament.
        hidden.add(min(rest, key=lambda key: counts[key]))
    cells = {
        key: Cell(value, BELOW if key in below else HIDDEN if key in hidden else SHOWN)
        for key, value in counts.items()
    }
    total = sum(counts.values())
    if all(cell.state == SHOWN for cell in cells.values()):
        return cells, Cell(total, SHOWN)  # també el buit: no hi ha cap grup
    # Un total per sota del mínim també és un grup petit (P-648); per sota del pas, també, perquè
    # no surti «≈ 0» ni un «≈» més gran que la xifra (P-870). Per sota del mínim, sempre hi ha cap
    # cel·la que no es veu.
    bound = max(min_size, step)
    if total < bound:
        return cells, Cell(total, BELOW, bound)
    return cells, Cell(total, ROUNDED, round_total(total, step))


def min_group_size(at=None) -> int:
    return business_settings.get(MIN_GROUP_SIZE, at)


def total_rounding_step(at=None) -> int:
    return business_settings.get(TOTAL_ROUNDING_STEP, at)
