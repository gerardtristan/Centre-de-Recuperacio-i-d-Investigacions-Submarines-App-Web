# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""Peixos: un cos paramètric (perfil, aletes, cua i ull) i el dibuix de cada espècie.

El cos fa 112 unitats, del morro (x = 10) a la punta de la cua (x = 122), mirant a l'esquerra, dins
d'una capa de 132 x 108. `fish(espècie, llargada)` en torna la capa a la mida demanada.
"""

import math
import random
from functools import cache

from .base import Layer, S, dark, ellipse, light, linear, mix, radial, ribbon, smooth

MOUTH, PEDUNCLE, MID = 10, 98, 54

SPARID = (
    [(0, 0.03), (0.035, 0.26), (0.11, 0.58), (0.24, 0.9), (0.4, 1), (0.6, 0.86), (0.8, 0.46),
     (0.92, 0.22), (1, 0.21)],
    [(0, 0.05), (0.04, 0.24), (0.12, 0.5), (0.28, 0.88), (0.45, 1), (0.64, 0.84), (0.8, 0.46),
     (0.92, 0.24), (1, 0.21)],
)
SLENDER = (
    [(0, 0.05), (0.05, 0.34), (0.14, 0.68), (0.28, 0.94), (0.45, 1), (0.66, 0.88), (0.84, 0.6),
     (0.94, 0.48), (1, 0.48)],
    [(0, 0.08), (0.05, 0.36), (0.14, 0.66), (0.3, 0.94), (0.5, 1), (0.68, 0.86), (0.84, 0.58),
     (0.94, 0.48), (1, 0.48)],
)
GROUPER = (
    [(0, 0.1), (0.04, 0.3), (0.12, 0.58), (0.24, 0.88), (0.38, 1), (0.58, 0.92), (0.78, 0.6),
     (0.92, 0.4), (1, 0.38)],
    [(0, 0.3), (0.05, 0.56), (0.14, 0.8), (0.28, 0.98), (0.45, 1), (0.64, 0.84), (0.8, 0.54),
     (0.92, 0.38), (1, 0.36)],
)

# cos: perfil, altura de dalt i de baix, cua i aletes; colors: llom, flanc, ventre, aletes.
SPECIES = {
    "sard": dict(shape=SPARID, up=24, down=20, tail="fork", back="#7F97A0", flank="#D5DEDF",
                 belly="#F3F5F1", fin="#8FA3A8", eye="#E7DDB0", dorsal=(0.24, 0.84, 8)),
    "variada": dict(shape=SPARID, up=22, down=18, tail="fork", back="#8E9A86", flank="#D9DBC7",
                    belly="#F4F3E8", fin="#8B958B", eye="#E9D98E", dorsal=(0.24, 0.84, 7.5)),
    "oblada": dict(shape=SPARID, up=17, down=15, tail="fork", back="#5E7C8C", flank="#BFD0D6",
                   belly="#F0F4F3", fin="#7F97A1", eye="#E8E3C8", dorsal=(0.27, 0.84, 6.5), er=4.1),
    "salpa": dict(shape=SPARID, up=17, down=15, tail="fork", back="#7C9285", flank="#D7DCC9",
                  belly="#F6F5EA", fin="#93A190", eye="#F2C84B", dorsal=(0.27, 0.85, 6)),
    "castanyola": dict(shape=SPARID, up=22, down=19, tail="deep", back="#1D2733", flank="#3B3A42",
                       belly="#5A5150", fin="#1A222D", eye="#8A7B62", dorsal=(0.22, 0.82, 9), er=4),
    "castanyola-jove": dict(shape=SPARID, up=21, down=18, tail="deep", back="#1F3BC4",
                            flank="#2E62F0", belly="#2746C9", fin="#1E32A8", eye="#2C3E8C",
                            dorsal=(0.22, 0.82, 9), er=4),
    "serra": dict(shape=SLENDER, up=15, down=14, tail="truncate", back="#8C4A2A", flank="#D9935A",
                  belly="#F3E0C4", fin="#D7974E", eye="#E8A94A", dorsal=(0.25, 0.88, 7.5)),
    "tord": dict(shape=SLENDER, up=15, down=14, tail="round", back="#3F6B2E", flank="#7FA746",
                 belly="#E0DFA4", fin="#6F9A45", eye="#E3A338", dorsal=(0.24, 0.9, 6.5), er=3, tall=0.85),
    "mero": dict(shape=GROUPER, up=22, down=20, tail="round", back="#4A3324", flank="#7B5A3C",
                 belly="#C09A62", fin="#54402F", eye="#C98B3A", dorsal=(0.26, 0.9, 8), er=3.4),
    "donzella": dict(shape=SLENDER, up=10, down=9, tail="round", back="#1F5C6B", flank="#2F8A84",
                     belly="#F4F1E3", fin="#E0803A", eye="#D8402B", dorsal=(0.2, 0.92, 5.5), er=2.6, tall=0.62),
    "fadri": dict(shape=SLENDER, up=13, down=12, tail="truncate", back="#3E7C3A", flank="#8DB53C",
                  belly="#C9D46A", fin="#3F9AAE", eye="#E3672B", dorsal=(0.22, 0.9, 6), er=2.7, tall=0.9),
    "reig": dict(shape=SLENDER, up=14, down=13, tail="truncate", back="#6F7F86", flank="#C3CCC9",
                 belly="#F1EFE3", fin="#C99A45", eye="#D9C07A", dorsal=(0.26, 0.92, 7.5), er=3.3),
    "escorpora": dict(shape=GROUPER, up=20, down=19, tail="round", back="#7A2C1E", flank="#B85336",
                      belly="#E3A37E", fin="#A8452C", eye="#E8B14A", dorsal=(0.2, 0.9, 11), er=4),
    "anthias": dict(shape=SPARID, up=15, down=14, tail="deep", back="#D9573B", flank="#F08A55",
                    belly="#F8C9A0", fin="#E2633F", eye="#D9C24A", dorsal=(0.22, 0.85, 7), er=3.6),
    "barracuda": dict(shape=SLENDER, up=7, down=7, tail="deep", back="#5F7A80", flank="#C4D2D0",
                      belly="#EDF2EE", fin="#7C8E8C", eye="#E3D9A0", dorsal=(0.62, 0.82, 6), er=2.3, tall=0.7),
}


class Body:
    """La geometria del cos: dalt i baix a cada punt `t` (0, morro; 1, arrel de la cua)."""

    def __init__(self, spec):
        self.spec = spec
        top, bottom = spec["shape"]
        self.top = smooth([(t, MID - f * spec["up"]) for t, f in top], closed=False)
        self.bottom = smooth([(t, MID + f * spec["down"]) for t, f in bottom], closed=False)

    @staticmethod
    def x(t):
        return MOUTH + (PEDUNCLE - MOUTH) * t

    @staticmethod
    def _at(line, t):
        for (x0, y0), (x1, y1) in zip(line, line[1:], strict=False):
            if t <= x1:
                return y0 + (y1 - y0) * ((t - x0) / ((x1 - x0) or 1))
        return line[-1][1]

    def y(self, t, v):
        """`v` de -1 (dalt) a 1 (baix)."""
        up, down = self._at(self.top, t), self._at(self.bottom, t)
        return (up + down) / 2 + v * (down - up) / 2

    def outline(self):
        top = [(self.x(t), y) for t, y in self.top]
        bottom = [(self.x(t), y) for t, y in self.bottom]
        return top + bottom[::-1]

    def stripe(self, v, t0=0.0, t1=1.0, width=2.0, n=24):
        """Una franja al llarg del cos, a l'altura `v`."""
        points = [(self.x(t0 + (t1 - t0) * i / n), self.y(t0 + (t1 - t0) * i / n, v))
                  for i in range(n + 1)]
        widths = width if isinstance(width, list) else [width, width]
        full, last = self.spec["up"] + self.spec["down"], len(widths) - 1
        scaled = []
        for i in range(n + 1):  # s'aprima amb el cos: si no, a la cua es tocarien
            t, at = t0 + (t1 - t0) * i / n, i / n * last
            low = min(int(at), last - 1)
            base = widths[low] + (widths[low + 1] - widths[low]) * (at - low)
            tall = self._at(self.bottom, t) - self._at(self.top, t)
            scaled.append(base * (0.25 + 0.75 * tall / full))
        return ribbon(points, scaled)

    def bar(self, t, width, v0=-1.1, v1=1.1, bend=0.0, n=12):
        """Una franja vertical, seguint la corba del flanc."""
        points = []
        for i in range(n + 1):
            v = v0 + (v1 - v0) * i / n
            points.append((self.x(t + bend * (1 - v * v)), self.y(t, v)))
        return ribbon(points, width if isinstance(width, list) else [width, width])


def _fin(layer, base, tip, color, rays, a=0.92):
    """Una aleta entre la línia de la base i la de la punta, amb els radis."""
    layer.fill(base + tip[::-1], linear(light(color, 0.18), color, dark(color, 0.12)), a)
    for i in range(rays):
        f = (i + 0.5) / rays
        b = base[min(len(base) - 1, int(f * len(base)))]
        t = tip[min(len(tip) - 1, int(f * len(tip)))]
        end = (b[0] + (t[0] - b[0]) * 0.96, b[1] + (t[1] - b[1]) * 0.96)
        layer.line([b, end], [0.7, 0.3], dark(color, 0.38), 0.55)


def _dorsal(layer, body, color, t0, t1, height, spines=False, side=-1):
    n = 30
    base, tip = [], []
    for i in range(n + 1):
        f = i / n
        t = t0 + (t1 - t0) * f
        rise = math.sin(min(1, f * 4.5) * math.pi / 2) * (1 - 0.35 * max(0, f - 0.35) / 0.65)
        rise *= 1 if f < 0.94 else (1 - f) / 0.06 * 0.6 + 0.4
        if spines and f < 0.6:
            rise *= 0.72 + 0.28 * abs(math.sin(f * math.pi * 14))
        x, y = body.x(t), body.y(t, side * 0.96)
        base.append((x, y))
        tip.append((x + height * 0.32 * rise + f * 2.5, y + side * height * rise))
    _fin(layer, base, tip, color, 16 if spines else 20)


def _tail(layer, body, kind, color, tall=1.0):
    up, down = body.y(1, -1), body.y(1, 1)
    x = PEDUNCLE - 2
    edge = {
        "fork": [(121, MID - 21), (118, MID - 15), (111, MID), (118, MID + 15), (121, MID + 21)],
        "deep": [(124, MID - 24), (116, MID - 15), (106, MID), (116, MID + 15), (124, MID + 24)],
        "truncate": [(119, MID - 15), (119, MID - 7), (118, MID), (119, MID + 7), (119, MID + 15)],
        "round": [(112, MID - 15), (119, MID - 9), (122, MID), (119, MID + 9), (112, MID + 15)],
    }[kind]
    edge = smooth([(x, MID + (y - MID) * tall) for x, y in edge], closed=False, n=8)
    bend = {"fork": 0.5, "deep": 0.55, "truncate": 0.6, "round": 0.95}[kind]
    first, last = edge[0], edge[-1]
    upper = [(x, up), ((x + first[0]) / 2, up + (first[1] - up) * bend), first]
    lower = [last, ((x + last[0]) / 2, down + (last[1] - down) * bend), (x, down)]
    outline = smooth(upper, False, 6) + edge[1:-1] + smooth(lower, False, 6)
    layer.fill(outline, linear(dark(color, 0.15), light(color, 0.15), angle=0), 0.95)
    for i in range(13):
        f = i / 12
        tip = edge[min(len(edge) - 1, int(f * (len(edge) - 1)))]
        base = (x + 3, up + (down - up) * f)
        end = (base[0] + (tip[0] - base[0]) * 0.94, base[1] + (tip[1] - base[1]) * 0.94)
        layer.line([base, end], [0.7, 0.35], dark(color, 0.35), 0.5)


def _eye(layer, x, y, r, iris):
    layer.dot(x, y, r * 1.22, dark(iris, 0.55), 0.55)
    layer.fill(ellipse(x, y, r), radial(light(iris, 0.35), iris, dark(iris, 0.4), r=0.62))
    layer.dot(x, y, r * 0.58, "#0B0F14")
    layer.dot(x - r * 0.24, y - r * 0.28, r * 0.2, "#FFFFFF", 0.95)


def _scales(layer, body, color, a=0.16, step=3.6):
    for row in range(-5, 6):
        v = row / 6
        t = 0.27 + (row % 2) * step / 176
        while t < 0.97:
            x, y = body.x(t), body.y(t, v)
            layer.line(ellipse(x, y, step * 0.62, step * 0.72, start=-70, end=70, n=6), 0.38, color,
                       a, caps=False)
            t += step / 88


# --- El dibuix de cada espècie ------------------------------------------------------------------


def _sard(inner, body, rng):
    for i in range(8):
        inner.fill(body.bar(0.25 + i * 0.072, [1.6, 2.2, 0.4], -1.1, 0.55, 0.012), "#3A4A52",
                   0.5 if i % 2 else 0.32)
    inner.fill(body.bar(0.93, [6, 7, 5.5], -1.2, 0.75, 0), "#14202A", 0.95)


def _variada(inner, body, rng):
    for i in range(12):
        inner.fill(body.stripe(-0.72 + i * 0.13, 0.24, 0.86, 0.7), "#C6A93E", 0.5)
    inner.fill(body.bar(0.235, [6, 8, 5, 1.5], -1.15, 0.5, 0.01), "#161D22", 0.95)
    inner.fill(body.bar(0.87, [8, 9, 8], -1.2, 1.2, 0), "#161D22", 0.95)


def _oblada(inner, body, rng):
    for i in range(13):
        inner.fill(body.stripe(-0.8 + i * 0.12, 0.25, 0.9, 0.55), "#3F5A68", 0.42)
    x, y = body.x(0.93), body.y(0.93, 0)
    inner.fill(ellipse(x, y, 6.6, 7), "#F4F7F5", 0.95)
    inner.fill(ellipse(x + 0.4, y, 4, 5.6), "#10181E")


def _salpa(inner, body, rng):
    for i in range(10):
        v = -0.8 + i * 0.17
        inner.fill(body.stripe(v, 0.17, 0.98, [0.8, 1.9, 1.5]), "#D8A42B", 0.92)
    inner.dot(body.x(0.3), body.y(0.3, 0.1), 2, "#2A2F2C", 0.75)


def _castanyola(inner, body, rng):
    _scales(inner, body, "#9A8B7C", 0.4)


def _castanyola_jove(inner, body, rng):
    for v in (-0.6, -0.25, 0.1):
        inner.fill(body.stripe(v, 0.05, 0.9, [0.5, 1.6, 0.4]), "#7FB4FF", 0.75)


def _serra(inner, body, rng):
    for i, t in enumerate((0.28, 0.4, 0.52, 0.64, 0.76, 0.88)):
        inner.fill(body.bar(t, [5.5, 6.5, 3.5], -1.1, 0.72, 0.01), "#6A2C1B", 0.62 - i % 2 * 0.1)
    inner.fill(ellipse(body.x(0.5), body.y(0.5, 0.78), 9, 4.4), "#8FB8E8", 0.75, blur=1.1)
    for v in (-0.05, 0.3, 0.58):
        inner.fill(body.stripe(v, 0.0, 0.25, 0.9), "#F3B85B", 0.8)


def _tord(inner, body, rng):
    inner.fill(body.stripe(0.12, 0.13, 0.97, [1.2, 2.8, 2, 1]), "#E6F2D9", 0.92)
    inner.fill(body.stripe(0.3, 0.13, 0.95, [0.6, 1.1, 0.5]), "#4F97B8", 0.75)
    _scales(inner, body, "#2F4E1C", 0.24)


def _mero(inner, body, rng):
    inner.patches(31, 15, "#E0C78E", 138, 168, 0.75)
    inner.patches(32, 6, "#3A281C", 150, 175, 0.55)
    for i in range(3):
        y = body.y(0.15, 0.1 + i * 0.24)
        inner.line([(body.x(0.14), y), (body.x(0.28), y + 4 + i)], [0.9, 0.4], "#33231A", 0.6)


def _donzella(inner, body, rng):
    points = [(body.x(0.16 + 0.8 * i / 22), body.y(0.16 + 0.8 * i / 22, 0.02)
               + (1.9 if i % 2 else -1.9)) for i in range(23)]
    inner.fill(body.stripe(0.68, 0, 1, [4, 7.5, 5]), "#FBF8EE", 0.95)
    inner.line(points, [3.4, 4.6, 3], "#F0762B")
    inner.fill(body.stripe(0.28, 0.24, 0.66, [2.6, 3.4, 0.4]), "#12323F", 0.92)
    inner.fill(body.stripe(0.05, 0.0, 0.18, 1.6), "#F0762B", 0.9)


def _fadri(inner, body, rng):
    for i in range(8):
        inner.fill(body.bar(0.3 + i * 0.083, [2.2, 3, 1.6], -1.1, 0.85, 0.014), "#2B6FB3", 0.82)
        inner.fill(body.bar(0.335 + i * 0.083, [0.7, 1, 0.5], -1.1, 0.7, 0.014), "#B5372A", 0.7)
    edge = body.bar(0.2, 1, bend=0.05)[:13]
    inner.fill([(0, 0), *edge, (0, 108)], "#B9492E", 0.92)
    for v, bend in ((-0.5, 2), (-0.1, -2), (0.35, 2), (0.72, -1)):
        points = [(body.x(t / 100), body.y(t / 100, v) + bend * math.sin(t / 5))
                  for t in range(1, 26, 2)]
        inner.line(points, 1.25, "#43B6C9", 0.95)


def _reig(inner, body, rng):
    for i in range(16):
        t = 0.24 + i * 0.045
        inner.line([(body.x(t), body.y(t, -0.95)), (body.x(t + 0.05), body.y(t + 0.05, 0.3))],
                   0.45, "#5B6C72", 0.35)
    inner.fill(body.stripe(-0.16, 0.24, 1, 0.9), "#4B5B61", 0.65)
    for i in range(15):
        t = 0.27 + i * 0.049
        inner.dot(body.x(t), body.y(t, -0.16), 0.8, "#F5E3A0", 0.95)
    inner.fill(ellipse(body.x(0.03), body.y(0.03, 0.5), 7, 1.8, 20), "#F2B93B", 0.85)
    _scales(inner, body, "#55666C", 0.25)


def _escorpora(inner, body, rng):
    inner.patches(41, 13, "#4D1710", 138, 160, 0.8)
    inner.patches(42, 10, "#F0C09A", 146, 170, 0.8)
    inner.patches(43, 4, "#D9785A", 145, 165, 0.7)
    for i in range(4):
        y = body.y(0.2, 0.05 + i * 0.22)
        inner.line([(body.x(0.12), y), (body.x(0.3), y + 2)], [1.2, 0.3], "#4D1710", 0.6)


def _anthias(inner, body, rng):
    inner.fill(body.stripe(-0.05, 0, 0.26, 1.3), "#F5D24E", 0.9)
    inner.fill(body.stripe(0.35, 0, 0.26, 1.1), "#F5D24E", 0.9)


def _barracuda(inner, body, rng):
    for i in range(18):
        inner.fill(body.bar(0.24 + i * 0.041, [2, 1.3, 0.3], -1.1, 0.2, 0.012), "#3E545A", 0.6)


PATTERNS = {
    "sard": _sard, "variada": _variada, "oblada": _oblada, "salpa": _salpa,
    "castanyola": _castanyola, "castanyola-jove": _castanyola_jove, "serra": _serra,
    "tord": _tord, "mero": _mero, "donzella": _donzella, "fadri": _fadri, "reig": _reig,
    "escorpora": _escorpora, "anthias": _anthias, "barracuda": _barracuda,
}


@cache
def fish(name: str, length: float, seed: int = 1) -> Layer:
    spec, rng = SPECIES[name], random.Random(f"{name}{seed}")  # noqa: S311
    body, layer = Body(spec), Layer(132, 108, k=S * length / 112)
    fin, spiny = spec["fin"], name in ("escorpora", "mero", "serra")
    t0, t1, height = spec["dorsal"]
    _tail(layer, body, spec["tail"], fin, spec.get("tall", 1))
    _dorsal(layer, body, fin, t0, t1, height, spines=spiny)
    _dorsal(layer, body, fin, 0.62, 0.86, height * 0.85, side=1)
    # Aleta pelviana
    px, py = body.x(0.34), body.y(0.34, 0.92)
    _fin(layer, [(px, py), (px + 6, py)], [(px + 9, py + height * 1.1), (px + 15, py + height * 0.5)],
         fin, 5)
    with layer.clip(body.outline()) as inner:
        inner.fill([(0, 0), (132, 0), (132, 108), (0, 108)], linear(
            (0.0, spec["back"]), ((MID - spec["up"]) / 108, dark(spec["back"], 0.1)),
            ((MID - spec["up"] * 0.35) / 108, mix(spec["back"], spec["flank"], 0.6)),
            ((MID + spec["down"] * 0.25) / 108, spec["flank"]),
            ((MID + spec["down"] * 0.85) / 108, spec["belly"]), (1.0, spec["belly"]),
        ))
        if name in ("sard", "variada", "oblada", "salpa"):
            _scales(inner, body, dark(spec["flank"], 0.5), 0.2)
        PATTERNS[name](inner, body, rng)
        # Línia lateral, ombra de l'opercle i boca
        gill = ellipse(body.x(0.135), body.y(0.2, 0.05), 11, (spec["up"] + spec["down"]) * 0.36,
                       start=-72, end=72, n=20)
        inner.line(gill, [0.4, 1.3, 0.4], dark(spec["back"], 0.4), 0.55)
        inner.line([(x + 1.3, y) for x, y in gill], [0.3, 1, 0.3], "#FFFFFF", 0.22)
        big = 0.1 if spec["shape"] is GROUPER else 0.055
        mouth = [(MOUTH - 1, body.y(0.01, 0.2)), (body.x(big * 0.6), body.y(big, 0.34)),
                 (body.x(big), body.y(big, 0.52))]
        inner.line(smooth(mouth, False, 6), [1.1, 0.9, 0.4], dark(spec["back"], 0.55), 0.85)
        inner.volume(7, up=0.34, down=0.42)
    er = spec.get("er", 3.5)
    _eye(layer, body.x(0.115), body.y(0.115, -0.24), er, spec["eye"])
    # Aleta pectoral
    wide = 1.5 if name == "escorpora" else 1
    x, y = body.x(0.27), body.y(0.27, 0.28)
    tip = [(x + 17, y - 2 * wide), (x + 20, y + 4 * wide), (x + 16, y + 9 * wide),
           (x + 9, y + 9 * wide)]
    outline = smooth([(x, y - 2), (x + 9, y - 3.5 * wide), *tip, (x + 2, y + 3)], n=6)
    layer.fill(outline, linear(light(fin, 0.3), fin, angle=0), 0.8)
    for i in range(8):
        f = i / 7
        layer.line([(x + 1, y), (x + 18 - 7 * f, y - 2.5 * wide + 11 * f * wide)], [0.7, 0.25],
                   dark(fin, 0.35), 0.55)
    if name == "escorpora":  # apèndixs de la pell
        for _ in range(16):
            t, v = rng.uniform(0, 0.3), rng.choice([-1, 1, 1])
            x, y = body.x(t), body.y(t, v * 0.97)
            layer.line([(x, y), (x - 2 + rng.uniform(-2, 3), y + v * rng.uniform(2, 5))], [1.4, 0.4],
                       rng.choice(["#B85336", "#E3A37E"]))
    return layer


def _eel(layer, path, widths, paint, decorate, seam, eye, volume=8):
    """Un cos llarg (morena, congre) que acaba en el cap: l'última part s'aprima fins al morro.
    `seam` és la boca, de la comissura al morro; `eye`, (x, y, radi, color)."""
    spine = smooth(path, closed=False, n=14)
    outline = ribbon(spine, widths)
    with layer.clip(outline) as inner:
        inner.fill(outline, paint)
        decorate(inner, spine)
        inner.volume(volume, up=0.32, down=0.5)
        upper, lower = smooth(seam[0], False, 8), smooth(seam[1], False, 8)
        inner.fill(upper + lower[::-1], "#2A1512")
        inner.fill([(x, y + 1.2) for x, y in upper] + lower[::-1], "#E9CFC0", 0.85, blur=0.4)
        inner.line(upper, [0.6, 1.1, 1.1], "#1B100D", caps=False)
        for i in range(3, len(upper) - 1, 3):  # dents
            x, y = upper[i]
            inner.fill([(x - 0.7, y), (x + 0.7, y), (x, y + 2.1)], "#FBF8EE")
    _eye(layer, *eye)


@cache
def moray(length: float, seed: int = 3) -> Layer:
    """Morena: bruna fosca amb taques grogues, traient el cap d'una escletxa."""
    layer, rng = Layer(150, 120, k=S * length / 150), random.Random(seed)  # noqa: S311

    def leopard(inner, spine):
        inner.patches(seed, 7, "#D9B252", 142, 165, 0.9)
        inner.patches(seed + 1, 3.4, "#F1DC94", 150, 168, 0.85)
        for _ in range(160):
            x, y = rng.choice(spine)
            inner.dot(x + rng.uniform(-17, 17), y + rng.uniform(-17, 17), rng.uniform(0.4, 1.1),
                      "#F3DE9B", 0.9)

    path = [(140, 124), (122, 106), (101, 92), (93, 72), (82, 52), (62, 38), (40, 34), (20, 36),
            (10, 39)]
    layer.line(smooth([(x + 10, y - 12) for x, y in path[:6]], False, 14), [9, 14, 15, 12, 3],
               "#3A2719", caps=False)
    _eel(layer, path, [36, 37, 36, 35, 35, 35, 32, 25, 9], linear("#4B3422", "#2F2118"), leopard,
         ([(38, 40), (26, 39), (9, 38)], [(38, 41), (26, 44.5), (9, 46)]), (29, 30, 2.9, "#F0E6C0"))
    layer.line([(13, 33), (10, 30)], [1.7, 1], "#E8C667")
    return layer


@cache
def conger(length: float) -> Layer:
    """Congre: gris blavós, llis, amb l'aleta vorejada de negre."""
    layer = Layer(170, 120, k=S * length / 170)
    path = [(150, 132), (144, 112), (126, 96), (102, 80), (84, 58), (64, 44), (42, 40), (22, 43),
            (11, 46)]
    for color, d in (("#1F2B33", 0), ("#8C9BA3", 2.4)):
        layer.line(smooth([(x + 6 - d, y - 13 + d) for x, y in path[:6]], False, 14),
                   [6, 9, 12, 10, 2], color, caps=False)

    def belly(inner, spine):
        inner.line([(x - 5, y + 13) for x, y in spine], 11, "#DDE2DF", 0.8, blur=3)
        for x, y in spine[10:-26:5]:
            inner.dot(x, y, 0.75, "#F4F5F2", 0.85)

    _eel(layer, path, [12, 24, 31, 32, 31, 30, 28, 20, 7], linear("#566771", "#7C8D96"), belly,
         ([(38, 47), (26, 46), (10, 45)], [(38, 47.6), (26, 48.8), (10, 49.5)]),
         (29, 38, 3.4, "#DCE4E6"))
    layer.line([(14, 40), (11, 37)], [1.6, 0.9], "#7C8D96")
    return layer


@cache
def sunfish(length: float) -> Layer:
    """Peix lluna."""
    layer = Layer(120, 150, k=S * length / 120)
    for side in (-1, 1):
        fin = smooth([(70, 75 + side * 30), (80, 75 + side * 66), (92, 75 + side * 70),
                      (98, 75 + side * 30)])
        layer.fill(fin, linear("#6C7F88", "#8FA1A8", angle=0))
    body = smooth([(10, 74), (20, 50), (45, 36), (75, 36), (98, 46), (106, 62), (109, 75), (106, 88),
                   (98, 104), (75, 114), (45, 114), (20, 98)])
    with layer.clip(body) as inner:
        inner.fill(body, linear("#7B8E97", "#B5C2C4", "#E4E9E6"))
        inner.texture(5, 9, 0.35)
        inner.line(smooth([(99, 44), (95, 60), (99, 75), (95, 90), (99, 106)], False), 1.2, "#5B6E77",
                   0.7)
        inner.volume(9, up=0.3, down=0.4)
    _eye(layer, 30, 68, 4, "#D5DCD8")
    layer.line([(10, 76), (17, 79)], [2, 0.8], "#4A5A62")
    layer.fill(smooth([(52, 72), (64, 68), (66, 78), (54, 82)]), "#7F929A", 0.9)
    return layer
