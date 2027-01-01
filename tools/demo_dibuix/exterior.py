# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""Fora de l'aigua: cel, mar, costa, pobles, vaixells, ports i platges."""

import math
from functools import cache

from PIL import ImageChops

from .base import (
    Layer,
    S,
    blurred,
    contrast,
    dark,
    ellipse,
    light,
    linear,
    mix,
    noise,
    rect,
    smooth,
)
from .fons import H, W, ground, ridge, rng_of, rock, torch_beam

SKY = {
    "dia": ("#4E9CC4", "#9CCFE0", "#E3F1EC"),
    "mati": ("#5D86A8", "#E8B79A", "#FBE3B4"),
    "tarda": ("#37597B", "#D98E6A", "#F8CF7E"),
    "nit": ("#07111C", "#122A40", "#2C4C62"),
    "gris": ("#7D929C", "#AFBEC2", "#DCE2DF"),
    "serena": ("#6FB2CE", "#BFE0E3", "#F4EFDD"),
}
SEA = {
    "dia": ("#7FBFCB", "#2F87A0", "#134F68"),
    "mati": ("#E9BE9C", "#6C93A3", "#234F66"),
    "tarda": ("#E8A877", "#4D7487", "#173B52"),
    "nit": ("#2C4C62", "#11283B", "#08131E"),
    "gris": ("#A9B9BC", "#5F7D88", "#2F4B58"),
    "serena": ("#A7D8D6", "#3FA0AC", "#156A80"),
}


def sky(palette="dia", horizon=340, sun=None, clouds=0.5, seed=1, w=W, h=H) -> Layer:
    layer, tones = Layer(w, h), SKY[palette]
    layer.fill(rect(-2, -2, w + 4, horizon + 30), linear(*tones))
    if palette == "nit":
        rng = rng_of(f"estels{seed}")
        for _ in range(130):
            layer.dot(rng.uniform(0, w), rng.uniform(0, horizon * 0.9), rng.uniform(0.5, 1.5), "#F4F5F2",
                      rng.uniform(0.3, 0.9))
    if sun:
        glow, tone = Layer(w, h), "#FFF3CF" if palette != "nit" else "#CFE0E8"
        glow.dot(sun[0], sun[1], 190, tone, 0.5, blur=70)
        glow.dot(sun[0], sun[1], 70, tone, 0.6, blur=26)
        layer.screen(glow, 0.9)
        layer.dot(sun[0], sun[1], 30, light(tone, 0.6))
    if clouds:
        size = (layer.im.width, round(horizon * layer.k))
        grain = noise((size[0], size[1] * 3), f"nuvol{seed}", 300 * layer.k, 5).resize(size)
        mask = contrast(grain, 132, 205)
        layer.stamp(blurred(mask, 2 * layer.k), (0, 0), light(tones[2], 0.5), clouds)
        low = ImageChops.multiply(mask, ImageChops.invert(contrast(ImageChops.offset(grain, 0, -24), 130, 200)))
        layer.stamp(blurred(low, 3 * layer.k), (0, 0), mix(tones[0], tones[1], 0.5), clouds * 0.5)
    return layer


def sea(layer, y, palette="dia", sun_x=None, seed=1, calm=1.0, bottom=None):
    """El mar fins a `bottom`, amb ones més grans a prop i el reflex del sol."""
    bottom, w = bottom or layer.h, layer.w
    tones, rng = SEA[palette], rng_of(f"mar{seed}")
    with layer.clip(rect(-4, y, w + 8, bottom - y)) as inner:
        inner.fill(rect(-4, y, w + 8, bottom - y), linear(*tones))
        at = y + 3
        while at < bottom:
            near = (at - y) / max(1, bottom - y)
            for _ in range(int(20 - 11 * near)):
                x, length = rng.uniform(-60, w), (16 + 150 * near) * rng.uniform(0.5, 1.4)
                thick = (0.9 + 7.5 * near) * calm
                wave = smooth([(x, at), (x + length * 0.3, at - thick), (x + length * 0.6, at - thick * 0.3),
                               (x + length, at)], False, 5)
                tone = light(tones[0], 0.15) if rng.random() < 0.55 else dark(tones[2], 0.12)
                inner.line(wave, [0.3, thick * 0.9, 0.3], tone, rng.uniform(0.18, 0.5))
            at += 3 + 16 * near
        if sun_x is not None:
            glow = inner.like()
            for _ in range(330):
                near = rng.random() ** 1.4
                spread = 16 + 130 * near
                x, gy = rng.gauss(sun_x, spread * 0.5), y + 2 + near * (bottom - y)
                glow.fill(ellipse(x, gy, 5 + 26 * near * rng.random(), 0.8 + 2 * near, n=14), "#FFF1C8",
                          rng.uniform(0.25, 0.85))
            inner.over(glow, 0.8)
        inner.fill(rect(-4, y - 1, w + 8, 4), light(tones[0], 0.4), 0.5, blur=1.5)


def hills(layer, y, points, color, seed=1, trees=True, haze=None, amp=26):
    """Una línia de costa amb pins."""
    line = ridge(f"turo{seed}", points, amp)
    tone = mix(color, *haze) if haze else color
    with layer.clip([*line, (line[-1][0], y), (line[0][0], y)]) as inner:
        inner.fill(rect(-50, 0, layer.w + 100, y), linear((0, light(tone, 0.14)), (1, dark(tone, 0.18))))
        inner.patches(f"bosc{seed}", 30, mix("#3F6B45", tone, 0.35), 120, 165, 0.6)
        inner.texture(f"turo{seed}", 20, 0.3, 4)
    if trees:
        rng = rng_of(f"pins{seed}")
        for x, top in line:
            if 0 <= x <= layer.w and top < y - 12 and rng.random() < 0.6:
                pine(layer, x, top + 3, rng.uniform(12, 24), mix("#2F5236", tone, 0.45 if haze else 0.15), rng)


def pine(layer, x, y, size, color, rng):
    layer.line([(x, y), (x + size * 0.1, y - size * 0.7)], [size * 0.1, size * 0.06], dark(color, 0.35))
    for dx, dy, r in ((-0.32, 0.72, 0.34), (0.3, 0.76, 0.36), (0, 0.95, 0.42)):
        cx, cy = x + dx * size + rng.uniform(-1, 1), y - dy * size
        layer.fill(ellipse(cx, cy, r * size, r * size * 0.52), linear(light(color, 0.18), dark(color, 0.2)))


def rocks_at_sea(layer, points, seed=1, top="#B79C7C", bottom="#4A4038", amp=34, crust=("#8A7B55",)):
    """Roca que surt de l'aigua, amb la franja humida i escuma a la base."""
    line = ridge(f"roc{seed}", points, amp)
    rock(layer, line, top, bottom, seed, cell=80, rough=0.85, crust=crust, r=14, cracks=0.6)
    base = max(p[1] for p in line)
    x0, x1 = min(p[0] for p in line), max(p[0] for p in line)
    rng = rng_of(f"esc{seed}")
    layer.fill(ellipse((x0 + x1) / 2, base + 3, (x1 - x0) / 2, 7), "#1B3440", 0.45, blur=4)
    for _ in range(int((x1 - x0) / 9)):
        x = rng.uniform(x0 - 8, x1 + 8)
        layer.fill(ellipse(x, base + rng.uniform(-2, 5), rng.uniform(5, 22), rng.uniform(1.2, 3.4)), "#F4F8F5",
                   rng.uniform(0.35, 0.85), blur=0.6)
    return line


def house(layer, x, y, w, h, wall="#F4EFE4", roof="#B9603F", lit=False, seed=1):
    rng = rng_of(f"casa{seed}{x}")
    layer.fill(rect(x, y - h, w, h), linear(light(wall, 0.1), dark(wall, 0.12), angle=20))
    if roof:
        layer.fill([(x - 2, y - h), (x + w * 0.5, y - h - w * 0.2), (x + w + 2, y - h), (x + w + 2, y - h + 3),
                    (x - 2, y - h + 3)], linear(light(roof, 0.15), dark(roof, 0.2)))
    cols, rows = max(1, int(w / 15)), max(1, int(h / 20))
    for i in range(cols):
        for j in range(rows):
            if rng.random() < 0.88:
                wx, wy = x + (i + 0.5) * w / cols - 2.6, y - h + 6 + j * (h - 6) / rows
                tone = "#F7C65B" if lit and rng.random() < 0.6 else rng.choice(["#3E5F73", "#2F6B6E", "#5A4A3C"])
                layer.fill(rect(wx, wy, 5.2, 8), tone, 0.95)
    layer.fill(rect(x + w - 3, y - h + 2, 3, h - 2), "#2B3A44", 0.13)


def village(layer, x0, x1, y, seed=1, height=58, lit=False, church=True, walls=None):
    """Un poble mariner inventat, en dues fileres."""
    rng = rng_of(f"poble{seed}")
    walls = walls or ["#F7F3EA", "#F1E6D2", "#FAF7F0", "#EBD9BE"]
    roofs = ["#B9603F", "#A9583C", None]
    if lit:
        roofs = ["#4A3B40", "#3E3840", None]
        walls = [mix(w, "#22384A", 0.62) for w in walls]
    for row, lift in ((0, height * 0.55), (1, 0)):
        x = x0 + (1 - row) * 20
        if church and row == 1:
            cx, tone = (x0 + x1) / 2 - 20, walls[0]
            base = y - height * 0.5
            house(layer, cx, base, 46, height * 1.1, tone, roofs[1], lit, seed)
            layer.fill(rect(cx - 16, base - height * 2, 19, height * 2), linear(tone, dark(tone, 0.16), angle=0))
            layer.fill([(cx - 18, base - height * 2), (cx - 6.5, base - height * 2.35), (cx + 5, base - height * 2)],
                       roofs[1])
            layer.fill(rect(cx - 10.5, base - height * 1.86, 8, 13, 4), "#F7C65B" if lit else "#3E5F73")
        while x < x1 - (1 - row) * 20:
            w, h = rng.uniform(24, 50), rng.uniform(0.62, 1.1) * height
            house(layer, x, y - lift, w, h, rng.choice(walls), rng.choice(roofs), lit,
                  f"{seed}{row}")
            x += w + rng.choice([0, 0, 3])


def lighthouse(layer, x, y, size, lit=None):
    """Un far blanc amb una franja."""
    u = size / 100
    tower = [(x - 11 * u, y), (x - 7.5 * u, y - 72 * u), (x + 7.5 * u, y - 72 * u), (x + 11 * u, y)]
    layer.fill(rect(x - 26 * u, y - 15 * u, 52 * u, 15 * u), linear("#F4EFE4", "#C9C3B4", angle=0))
    layer.fill(tower, linear("#FFFFFF", "#E9E7DD", "#A8B2B4", angle=0))
    with layer.clip(tower) as inner:
        for top in (50, 24):
            inner.fill(rect(x - 20 * u, y - top * u, 40 * u, 11 * u), linear("#C9483A", "#8E2A22", angle=0))
    layer.fill(rect(x - 11 * u, y - 76 * u, 22 * u, 4.5 * u, 1), "#33454F")
    layer.fill(rect(x - 6 * u, y - 88 * u, 12 * u, 12.5 * u), "#F7D67B" if lit else "#9CC3CC")
    for i in range(4):
        layer.line([(x + (-6 + 4 * i) * u, y - 88 * u), (x + (-6 + 4 * i) * u, y - 76 * u)], 0.9 * u, "#33454F")
    layer.fill(ellipse(x, y - 88 * u, 8 * u, 7 * u, start=180, end=360), "#33454F")
    layer.line([(x, y - 94 * u), (x, y - 101 * u)], u, "#33454F")
    if lit:
        for angle in lit:
            torch_beam(layer, x, y - 82 * u, angle, 720, 6, strength=0.55)


# --- Vaixells --------------------------------------------------------------------------------------


def _tanks(layer, x, y, n, size, colors=("#E3B23A", "#D7DCDB", "#3E7F92")):
    for i in range(n):
        tone = colors[i % len(colors)]
        layer.fill(rect(x + i * size * 0.44, y - size, size * 0.34, size, size * 0.15), linear(light(tone, 0.3), tone, dark(tone, 0.35), angle=0))
        layer.fill(rect(x + i * size * 0.44 + size * 0.11, y - size * 1.14, size * 0.12, size * 0.16), "#4A5A62")


def flag_alpha(layer, x, y, size):
    """La bandera «A»: hi ha bussejadors a l'aigua."""
    layer.line([(x, y), (x, y - size * 1.9)], size * 0.07, "#D7DCDB")
    top = y - size * 1.85
    layer.fill([(x, top), (x + size * 0.5, top + 1.5), (x + size * 0.5, top + size * 0.82), (x, top + size * 0.8)], "#FAFBF8")
    layer.fill([(x + size * 0.5, top + 1.5), (x + size * 1.15, top), (x + size * 0.86, top + size * 0.41),
                (x + size * 1.15, top + size * 0.84), (x + size * 0.5, top + size * 0.82)], "#1F5FA8")


@cache
def dive_boat(length, hull="#F2F4F1", stripe="#01614B", night=False) -> Layer:
    """Un vaixell de busseig inventat, amb la proa a l'esquerra."""
    layer = Layer(320, 190, k=S * length / 320)
    # Tendal i estructura
    for x in (142, 196, 252):
        layer.line([(x, 118), (x, 62)], 2.6, "#B9C3C4")
    layer.fill([(128, 62), (134, 54), (268, 56), (270, 63)], linear("#FFFFFF", "#C6CFCF"))
    layer.line([(150, 54), (150, 18)], 1.6, "#B9C3C4")
    layer.line([(162, 54), (166, 30)], 1, "#B9C3C4")
    flag_alpha(layer, 232, 55, 19)
    # Cabina
    cabin = [(92, 118), (104, 82), (146, 80), (150, 118)]
    layer.fill(cabin, linear("#FFFFFF", "#D3DAD8"))
    glass = "#F7D67B" if night else "#2F5A6C"
    layer.fill([(101, 101), (108, 86), (122, 86), (122, 101)], linear(light(glass, 0.25), glass))
    layer.fill([(126, 101), (126, 86), (143, 86), (144, 101)], linear(light(glass, 0.25), glass))
    _tanks(layer, 168, 118, 9, 21)
    layer.line([(160, 107), (246, 107)], 1.6, "#7F9196")
    # Buc
    hull_line = smooth([(8, 106), (60, 112), (150, 117), (292, 118)], False, 10)
    bottom = smooth([(296, 150), (200, 158), (90, 156), (46, 146), (20, 122)], False, 10)
    body = [*hull_line, (300, 118), (298, 150), *bottom]
    with layer.clip(body) as inner:
        inner.fill(body, linear(light(hull, 0.2), hull, dark(hull, 0.28)))
        inner.line([(x, y + 12) for x, y in hull_line] + [(304, 130)], 6.5, stripe, caps=False)
        inner.line([(x, y + 19) for x, y in hull_line] + [(304, 137)], 1.8, "#F5C43A", caps=False)
        inner.fill(rect(0, 146, 320, 30), "#8C2B24", 0.9)
        for x in (190, 214, 238):
            inner.fill(ellipse(x, 124, 3.6), "#2F5A6C")
    layer.line([(12, 104), (60, 92), (96, 96)], 1.3, "#C7D0D0", curve=True)
    for x in (34, 58, 78):
        layer.line([(x, 109), (x + 2, 95)], 1.1, "#C7D0D0")
    # Escala de popa
    layer.line([(301, 112), (308, 158)], 1.8, "#C7D0D0")
    layer.line([(306, 111), (313, 157)], 1.8, "#C7D0D0")
    for i in range(5):
        layer.line([(302 + i * 1.4, 120 + i * 9), (307 + i * 1.4, 120 + i * 9)], 1.5, "#C7D0D0")
    return layer


@cache
def rib(length, tube="#37474F") -> Layer:
    """Una llanxa pneumàtica amb ampolles."""
    layer = Layer(260, 120, k=S * length / 260)
    layer.fill(rect(226, 46, 20, 30, 5), linear("#3B4A52", "#151E24"))
    layer.fill(rect(230, 74, 9, 30), "#2A363D")
    layer.fill([(120, 66), (126, 36), (146, 34), (150, 66)], linear("#F4F5F2", "#C2CBCB"))
    layer.fill([(127, 36), (134, 22), (147, 22), (146, 34)], "#8FBCC8", 0.75)
    for x in (172, 210):
        layer.line([(x, 62), (x, 16)], 2.2, "#B9C3C4")
    layer.line([(172, 17), (210, 17)], 2.4, "#B9C3C4")
    flag_alpha(layer, 208, 18, 14)
    _tanks(layer, 158, 68, 6, 20)
    _tanks(layer, 84, 66, 3, 19)
    body = smooth([(10, 52), (26, 54), (60, 62), (140, 67), (232, 67), (238, 78), (230, 88), (120, 90), (56, 84),
                   (22, 68)])
    with layer.clip(body) as inner:
        inner.fill(body, linear(light(tube, 0.4), tube, dark(tube, 0.45)))
        for x in (70, 120, 176):
            inner.fill(rect(x, 50, 5, 44), dark(tube, 0.35), 0.8)
        inner.line(smooth([(14, 58), (60, 72), (140, 77), (236, 77)], False), 3.6, "#F5C43A", caps=False)
        inner.volume(5, up=0.35, down=0.3)
    layer.fill([(54, 84), (118, 89), (228, 88), (222, 98), (110, 100), (70, 94)], linear("#E4E8E7", "#8D9A9D"))
    return layer


@cache
def llagut(length, hull="#F4EFE0", stripe="#2C6E8F", sail=True) -> Layer:
    """Un llagut de vela llatina."""
    layer = Layer(240, 260, k=S * length / 240)
    if sail:
        layer.line([(118, 212), (112, 50)], [5, 3], "#7C5636")
        yard = smooth([(36, 168), (100, 78), (196, 10)], False, 12)
        canvas = [*yard, *smooth([(196, 10), (186, 100), (196, 186), (110, 190), (36, 168)], False, 12)]
        with layer.clip(canvas) as inner:
            inner.fill(canvas, linear("#FFFDF4", "#F1E7CF", "#CDBE9F", angle=30))
            for i in range(8):
                x = 60 + i * 20
                inner.line([(x, 200), (x + 34, 0)], 1, "#B7A684", 0.55)
            inner.volume(10, up=0.2, down=0.3)
        layer.line(yard, [2.4, 4, 2], "#8D6440")
        layer.line([(196, 186), (206, 210)], 1, "#5B4A3A")
    deck = smooth([(14, 190), (50, 206), (120, 212), (190, 206), (226, 188)], False, 10)
    keel = smooth([(224, 200), (200, 230), (120, 238), (42, 230), (17, 202)], False, 10)
    with layer.clip([*deck, *keel]) as inner:
        inner.fill([*deck, *keel], linear(light(hull, 0.2), hull, dark(hull, 0.3)))
        inner.line([(x, y + 6) for x, y in deck], 6, stripe, caps=False)
        for d in (15, 22, 29):
            inner.line([(x, y + d) for x, y in deck], 0.8, "#8D7B5C", 0.6, caps=False)
    layer.line([(x, y - 1) for x, y in deck], 3, "#9A6B42", caps=False)
    for x, lean in ((15, -3), (225, 3)):
        layer.line([(x, 204), (x + lean, 178)], [6, 5], "#9A6B42")
    return layer


@cache
def sailboat(length) -> Layer:
    layer = Layer(160, 200, k=S * length / 160)
    layer.line([(84, 166), (84, 8)], 1.8, "#C7D0D0")
    layer.fill(smooth([(88, 14), (132, 92), (146, 152), (88, 154)], n=2), linear("#FFFFFF", "#D9DEDA", angle=20))
    layer.fill([(80, 20), (80, 152), (20, 154)], linear("#F4F5F2", "#C9D2D0", angle=160))
    layer.fill(smooth([(8, 160), (80, 166), (150, 161), (140, 180), (76, 184), (26, 178)]), linear("#FAFBF8", "#A9B5B8"))
    return layer


def reflection(layer, piece, x, y, size=1.0, a=0.3, flip=False):
    """El reflex trencat d'una peça a l'aigua."""
    down = piece.like()
    down.im = piece.im.transpose(1).resize((piece.im.width, round(piece.im.height * 0.5)))
    layer.put(down, x, y, a=a, blur=2.4, size=size, flip=flip)


def wake(layer, x, y, length, seed=1, a=0.8):
    """Escuma a la línia de flotació."""
    rng = rng_of(f"solc{seed}")
    for _ in range(int(length / 5)):
        dx = rng.uniform(-length / 2, length / 2)
        layer.fill(ellipse(x + dx, y + rng.uniform(-2, 7), rng.uniform(4, 22), rng.uniform(1, 3.2)), "#FBFDFB",
                   rng.uniform(0.25, a), blur=0.7)


@cache
def buoy(size, color="#D9482E", flag=True) -> Layer:
    """Una boia amb la bandera de busseig."""
    layer = Layer(120, 190, k=S * size / 190)
    if flag:
        layer.line([(60, 110), (60, 14)], 2.6, "#D7DCDB")
        layer.fill(smooth([(61, 16), (82, 20), (106, 15), (106, 52), (82, 57), (61, 52)], n=3), linear("#E2513A", "#A8301F"))
        layer.fill([(61, 16), (71, 17.5), (106, 46), (106, 52), (97, 53), (61, 24)], "#FAFBF8")
    body = ellipse(60, 132, 40, 36)
    with layer.clip(body) as inner:
        inner.fill(body, linear(light(color, 0.35), color, dark(color, 0.4)))
        inner.fill(rect(0, 124, 120, 13), "#FAFBF8", 0.92)
        inner.volume(10, up=0.4, down=0.4)
    layer.fill(rect(52, 92, 16, 9, 3), "#33454F")
    return layer


def pier(layer, y, x0, x1, depth=46, seed=1, tone="#A9A79C"):
    """Un moll de pedra."""
    layer.fill(rect(x0, y, x1 - x0, depth), linear(light(tone, 0.15), dark(tone, 0.35)))
    layer.fill(rect(x0, y, x1 - x0, 7), light(tone, 0.4))
    rng = rng_of(f"moll{seed}")
    for row in range(3):
        at, x = y + 9 + row * 13, x0 + rng.uniform(0, 30)
        layer.line([(x0, at + 11), (x1, at + 11)], 1, dark(tone, 0.5), 0.5)
        while x < x1:
            layer.line([(x, at - 1), (x, at + 11)], 1, dark(tone, 0.5), 0.45)
            x += rng.uniform(32, 64)


def planks(layer, y, x0=0, x1=W, tone="#A57F58", seed=1, bottom=H):
    """Un pantalà de fusta en perspectiva."""
    with layer.clip(rect(x0, y, x1 - x0, bottom - y)) as inner:
        inner.fill(rect(x0, y, x1 - x0, bottom - y), linear(light(tone, 0.2), tone, dark(tone, 0.25)))
        at, rng = y, rng_of(f"fusta{seed}")
        while at < bottom:
            gap = 13 + (at - y) * 0.16
            shade = mix(light(tone, 0.14), dark(tone, 0.14), rng.random())
            inner.fill(rect(x0, at, x1 - x0, gap - 2.5), shade, 0.55)
            inner.fill(rect(x0, at + gap - 2.8, x1 - x0, 2.8), dark(tone, 0.68))
            for _ in range(7):
                x = rng.uniform(x0, x1)
                inner.line([(x, at + gap * 0.5), (x + rng.uniform(40, 200), at + gap * rng.uniform(0.3, 0.7))],
                           [0.4, 1.3, 0.3], dark(tone, 0.4), 0.45)
            at += gap


def beach(layer, y, seed=1, tone="#E4D3A8", slope=24, wet=True):
    """Sorra seca en primer terme, amb la vora humida i l'escuma."""
    w = layer.w
    shore = [(x, y + slope * math.sin(x / 260 + len(str(seed))) * 0.5 + 5 * math.sin(x / 57))
             for x in range(-20, w + 40, 24)]
    if wet:
        layer.fill(ground([(x, b - 20) for x, b in shore]), dark(tone, 0.3), 0.7, blur=5)
        layer.line([(x, b - 17) for x, b in shore], 9, "#FBFDFB", 0.9, blur=1.6)
        layer.line([(x, b - 5 + 4 * math.sin(x / 31)) for x, b in shore], 3, "#FBFDFB", 0.6, blur=1)
    with layer.clip(ground(shore)) as inner:
        inner.fill(rect(-5, y - 40, w + 10, layer.h - y + 60), linear(dark(tone, 0.12), tone, light(tone, 0.12)))
        inner.texture(f"platja{seed}", 30, 0.35, 4, stretch=2.2)
        inner.texture(f"platja{seed}b", 5, 0.25, 2)
    return shore


def framed(layer, outline, width=10, color="#F4F5F2"):
    layer.line([*outline, outline[0]], width, color, caps=False)
