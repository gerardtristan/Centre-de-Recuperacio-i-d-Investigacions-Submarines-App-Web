# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""El medi: aigua, llum, roca, sorra, posidònia, gorgònies, bombolles i bussejadors llunyans."""

import math
import random
from functools import cache

from PIL import Image, ImageChops

from .base import (
    Layer,
    S,
    blob,
    blurred,
    contrast,
    dark,
    ellipse,
    light,
    linear,
    mix,
    noise,
    radial,
    rect,
    ribbon,
    smooth,
)
from .peixos import fish

W, H = 1200, 800
WATER = {
    "clara": ("#C9EFE4", "#72CCC6", "#2B98A3", "#13667A"),
    "blava": ("#86CDD6", "#3391AE", "#155A7A", "#0B3049"),
    "fonda": ("#3F8FAE", "#1B5D7F", "#0E3853", "#081E30"),
    "verda": ("#BFE0BD", "#5FAE95", "#23766F", "#0E4248"),
    "nit": ("#12293B", "#0D2030", "#091826", "#060F18"),
    "capvespre": ("#F2C79A", "#8FA9A3", "#2F6E7E", "#123C50"),
    "turquesa": ("#E2F7EC", "#8FE0D2", "#3FB9BB", "#1C8296"),
}


def rng_of(seed) -> random.Random:
    return random.Random(str(seed))  # noqa: S311 (dibuix)


def water(palette="blava", sun=(0.5, -0.1), rays=0.5, seed=1, w=W, h=H) -> Layer:
    """Aigua amb la claror de la superfície i els rajos de llum."""
    layer, tones = Layer(w, h), WATER[palette]
    layer.fill(rect(-2, -2, w + 4, h + 4), linear(*tones))
    layer.texture(f"aigua{seed}", 260, 0.1, 2, bump=False)
    if sun:
        x, y = sun[0] * w, sun[1] * h
        glow = Layer(w, h)
        glow.fill(ellipse(x, y, w * 0.42, h * 0.5), light(tones[0], 0.25), 0.75, blur=h * 0.13)
        glow.fill(ellipse(x, y, w * 0.16, h * 0.2), "#FFFFFF", 0.7, blur=h * 0.07)
        layer.screen(glow, 0.75)
        if rays:
            light_rays(layer, x, y - h * 0.25, tones[0], rays, seed)
    return layer


def light_rays(layer, x, y, color, strength=0.5, seed=1, spread=55, n=15):
    rng, glow = rng_of(f"raigs{seed}"), Layer(layer.w, layer.h)
    far = math.hypot(layer.w, layer.h) * 1.3
    for _ in range(n):
        a, wide = math.radians(90 + rng.uniform(-spread, spread)), math.radians(rng.uniform(0.5, 2.8))
        ends = [(x + far * math.cos(a + d), y + far * math.sin(a + d)) for d in (-wide, wide)]
        glow.fill([(x, y), *ends], light(color, 0.3), rng.uniform(0.12, 0.42), blur=5)
    fade = linear((0, "#FFFFFF"), (0.35, "#9A9A9A"), (0.95, "#000000"))(glow.im.size).convert("L")
    glow.im.putalpha(ImageChops.multiply(glow.im.getchannel("A"), fade))
    layer.screen(glow, strength)


def surface(layer, y, palette="blava", seed=1):
    """La superfície vista des de sota: llum trencada per les ones."""
    tones, size = WATER[palette], (layer.im.width, max(2, round(y * layer.k)))
    grain = noise((size[0] // 4, size[1]), f"sup{seed}", 26 * layer.k, 3).resize(size)
    mask = contrast(grain, 118, 158)
    fade = Image.linear_gradient("L").rotate(180).resize(size)
    layer.stamp(ImageChops.multiply(mask, fade), (0, 0), light(tones[0], 0.65), 0.85)


def ridge(seed, points, amp, steps=5):
    """Un perfil de roca que passa per `points`: desplaçament del punt mitjà."""
    rng = rng_of(f"cresta{seed}")
    for _ in range(steps):
        out = [points[0]]
        for a, b in zip(points, points[1:], strict=False):
            reach = amp * min(1.0, math.dist(a, b) / 160)
            out += [((a[0] + b[0]) / 2 + rng.uniform(-reach, reach) * 0.4,
                     (a[1] + b[1]) / 2 + rng.uniform(-reach, reach)), b]
        points, amp = out, amp * 0.8
    return points


def rock(layer, outline, top, bottom, seed=1, cell=90, rough=0.75, crust=(), shade=0.45, r=26,
         cracks=0.4):
    """Una massa de roca: estrats, esquerdes, llum a dalt i taques d'algues incrustants."""
    with layer.clip(outline) as inner:
        inner.fill(outline, linear(top, mix(top, bottom, 0.6), bottom))
        for i, color in enumerate(crust):
            inner.patches(f"{seed}c{i}", 46, color, 138, 190, 0.45)
        inner.texture(seed, cell, rough, 5, stretch=1.9)
        inner.texture(f"{seed}b", cell / 7, rough * 0.55, 3)
        if cracks:
            size = inner.im.size
            grain = noise((size[0], size[1] * 2), f"{seed}e", cell * 1.1 * layer.k, 4).resize(size)
            net = grain.point([max(0, 255 - abs(v - 128) * 60) for v in range(256)])
            inner.stamp(ImageChops.multiply(net, inner.im.getchannel("A")), (0, 0),
                        dark(bottom, 0.5), cracks)
        inner.volume(r, lit=light(top, 0.45), up=0.55, down=shade)


def ground(contour, depth=2000):
    """El polígon de sota un perfil."""
    return [*contour, (contour[-1][0], depth), (contour[0][0], depth)]


def sand(layer, y, top="#CFC9A6", bottom="#8C9A86", seed=1, caustic=0.4, waves=True, slope=0):
    w, h = layer.w, layer.h
    edge = [(x, y + slope * x / w + 7 * math.sin(x / 130 + len(str(seed)))) for x in range(-10, w + 40, 30)]
    with layer.clip(ground(edge, h + 10)) as inner:
        inner.fill(rect(0, y - 20, w, h - y + 40), linear(top, bottom))
        inner.texture(f"sorra{seed}", 14, 0.28, 3)
        if waves:
            rng, at = rng_of(f"ones{seed}"), y + 14
            while at < h + 20:
                near = (at - y) / (h - y)
                phase = rng.random() * 6
                line = [(x, at + slope * x / w + (3 + 10 * near) * math.sin(x / (60 + 130 * near) + phase)
                         + 3 * math.sin(x / 23 + phase * 2)) for x in range(-10, w + 30, 24)]
                inner.line(line, 2 + 8 * near, dark(bottom, 0.3), 0.3, blur=1 + 2.5 * near)
                inner.line([(a, b - 3 - 5 * near) for a, b in line], 1.5 + 5 * near, light(top, 0.5),
                           0.35, blur=1 + 2 * near)
                at += 11 + 46 * near + rng.uniform(0, 8)
        if caustic:
            caustics(inner, y - 20, caustic, seed)


def caustics(layer, y, strength=0.4, seed=1, color="#F4FFF4"):
    """La xarxa de llum que el sol dibuixa al fons."""
    w = layer.im.width
    top = max(0, round(y * layer.k))
    h = layer.im.height - top
    if h < 4:
        return
    lines = None
    for i in range(2):
        grain = noise((w // 3, h), f"caus{seed}{i}", 30 * layer.k, 2).resize((w, h))
        net = grain.point([max(0, 255 - abs(v - 128) * 26) for v in range(256)])
        lines = net if lines is None else ImageChops.lighter(lines, net)
    lines = blurred(lines, 1.2 * layer.k)
    whole = Image.new("L", layer.im.size)
    whole.paste(lines, (0, top))
    layer.stamp(ImageChops.multiply(whole, layer.im.getchannel("A")), (0, 0), color, strength)


def particles(layer, seed=1, n=90, color="#E9F6F1", y0=0, y1=None):
    rng = rng_of(f"neu{seed}")
    for _ in range(n):
        r = rng.choice([0.7, 0.9, 1.2, 1.8, 3.6])
        layer.dot(rng.uniform(0, layer.w), rng.uniform(y0, y1 or layer.h), r, color,
                  0.14 if r > 3 else rng.uniform(0.15, 0.5), blur=1.6 if r > 3 else 0)


def bubbles(layer, x, y, n=16, rise=260, size=9, seed=1, drift=18):
    rng = rng_of(f"bomb{seed}")
    for i in range(n):
        f = (i + rng.random()) / n
        r = size * (0.25 + 0.9 * f) * rng.uniform(0.5, 1.1)
        bx, by = x + drift * math.sin(f * 7 + seed) * f + rng.uniform(-drift, drift) * f, y - rise * f
        layer.fill(ellipse(bx, by, r, r * 0.86), radial((0, "#CFEFF0"), (0.7, "#BFE6EA"), (1, "#FFFFFF"),
                   r=0.5), 0.3)
        layer.line(ellipse(bx, by, r, r * 0.86, n=24) + [(bx + r, by)], max(0.6, r * 0.13), "#F1FBFA",
                   0.8, caps=False)
        layer.fill(ellipse(bx - r * 0.38, by - r * 0.36, r * 0.24, r * 0.15, -35), "#FFFFFF", 0.95)


# --- Plantes i animals fixos ----------------------------------------------------------------------


@cache
def gorgonian(size, color="#A3182A", seed=1, tips="#E4605A", levels=6) -> Layer:
    """Gorgònia: un ventall de branques en un sol pla, amb els pòlips a les puntes."""
    layer, rng = Layer(120, 120, k=S * size / 120), rng_of(f"gorg{seed}")
    segments = []

    def grow(x, y, angle, length, width, level):
        bend = rng.uniform(-0.16, 0.16)
        x1, y1 = x + length * math.cos(angle + bend), y + length * math.sin(angle + bend)
        mid = ((x + x1) / 2 + rng.uniform(-1, 1), (y + y1) / 2 + rng.uniform(-1, 1))
        segments.append(([(x, y), mid, (x1, y1)], width, level))
        if level == 0 or not 4 < x1 < 116 or y1 < 4:
            return
        for side in (-1, 1) if level > 1 or rng.random() < 0.75 else (rng.choice((-1, 1)),):
            turn = side * rng.uniform(0.2, 0.5)
            aim = (angle + turn) * 0.88 + (-math.pi / 2) * 0.12
            grow(x1, y1, aim, length * rng.uniform(0.74, 0.96), width * 0.74, level - 1)

    for start in (-0.55, -0.1, 0.4):
        grow(60, 117, -math.pi / 2 + start, 20, 4.6, levels)
    layer.fill(ellipse(60, 117, 8, 4), dark(color, 0.35))
    for path, width, level in sorted(segments, key=lambda s: -s[2]):
        tone = mix(dark(color, 0.28), light(color, 0.12), 1 - level / levels)
        layer.line(path, [width * 1.1, width * 0.85], tone)
    for path, _width, level in segments:
        if level <= 2:
            for px, py in path[1:]:
                for _ in range(3):
                    layer.dot(px + rng.uniform(-1.2, 1.2), py + rng.uniform(-1.2, 1.2),
                              rng.uniform(0.3, 0.6), tips, 0.85)
    layer.volume(1.6, up=0.25, down=0.2)
    return layer


def posidonia(layer, x0, x1, y, height, seed=1, density=0.5, sway=0.3, tones=None, depth=None):
    """Una franja de prat; `y` és el peu de les fulles (un número o una funció de x)."""
    rng = rng_of(f"posi{seed}")
    tones = tones or ("#0E3B2A", "#2F7D46", "#8FBF5A")
    foot = y if callable(y) else lambda _x: y
    for _ in range(int((x1 - x0) * density)):
        x = rng.uniform(x0, x1)
        edge = min(x - x0 if x0 > 0 else W, x1 - x if x1 < layer.w else W)
        tall = height * rng.uniform(0.55, 1.08) * min(1, 0.3 + edge / (height * 0.7))
        lean = rng.gauss(sway, 0.2)
        base = foot(x) + rng.uniform(-3, 6)
        path = smooth([(x, base), (x + lean * tall * 0.18, base - tall * 0.42),
                       (x + lean * tall * 0.5, base - tall * 0.78),
                       (x + lean * tall * 0.95, base - tall)], False, 5)
        tone = rng.uniform(0, 0.35)
        wide = max(1.6, height * 0.042) * rng.uniform(0.75, 1.2)
        colors = [light(c, tone * 0.5) if rng.random() < 0.5 else dark(c, tone) for c in tones]
        if depth:
            colors = [mix(c, *depth) for c in colors]
        layer.fill(ribbon(path, [wide * 0.8, wide, wide, wide * 0.55]),
                   linear(colors[2], colors[1], colors[0]))


def shoot(layer, x, y, height, seed=1, n=6):
    """Un feix de posidònia acabat de plantar, amb la seva estaca."""
    layer.fill(ellipse(x, y + 2, height * 0.3, height * 0.07), "#0B2530", 0.35, blur=2)
    rng = rng_of(f"feix{seed}")
    for i in range(n):
        lean = (i - (n - 1) / 2) * 0.24 + rng.uniform(-0.05, 0.05)
        tall = height * rng.uniform(0.7, 1)
        path = smooth([(x, y), (x + lean * tall * 0.25, y - tall * 0.5),
                       (x + lean * tall, y - tall)], False, 7)
        layer.fill(ribbon(path, [height * 0.045, height * 0.06, height * 0.03]),
                   linear("#9CC75F", "#3A8A4B", "#15502F"))
    layer.line([(x - height * 0.07, y + 3), (x - height * 0.05, y - height * 0.2)], height * 0.035,
               "#E0A83A")


@cache
def sponge(size, color="#F2B632", seed=1, kind="tubs") -> Layer:
    layer, rng = Layer(100, 100, k=S * size / 100), rng_of(f"esp{seed}{kind}")
    if kind == "tubs":
        for i in sorted(range(7), key=lambda _i: rng.random()):
            x, tall = 18 + i * 10.5, rng.uniform(34, 76)
            wide, lean = rng.uniform(11, 16), (i - 3) * 2.6
            path = smooth([(50 + (x - 50) * 0.5, 97), (x, 97 - tall * 0.5), (x + lean, 97 - tall)], False)
            body = layer.like()
            body.fill(ribbon(path, [wide * 0.75, wide * 0.95, wide]), linear(light(color, 0.2), color,
                      dark(color, 0.35)))
            body.fill(ellipse(x + lean, 97 - tall, wide / 2, wide * 0.27), light(color, 0.35))
            body.texture(seed + i, 5, 0.4, 2)
            body.fill(ellipse(x + lean, 97 - tall + 0.4, wide * 0.33, wide * 0.17), dark(color, 0.62))
            body.volume(4, up=0.35, down=0.4, dx=-0.9, dy=-0.3)
            layer.im.alpha_composite(body.im)
    else:  # massissa, amb òsculs
        body = blob(rng, 50, 66, 42, 28, 0.16, 10)
        layer.fill(body, linear(light(color, 0.2), color, dark(color, 0.3)))
        layer.texture(seed, 7, 0.55, 3)
        layer.volume(9, up=0.4, down=0.45)
        for _ in range(11):
            x, y = rng.gauss(50, 15), rng.gauss(60, 8)
            layer.fill(ellipse(x, y + 0.5, 3.3, 2.3), light(color, 0.4))
            layer.fill(ellipse(x, y + 0.9, 2.1, 1.4), dark(color, 0.6))
    return layer


@cache
def algae(size, color="#8A6B2E", seed=1) -> Layer:
    """Un plomall d'alga bruna."""
    layer, rng = Layer(100, 100, k=S * size / 100), rng_of(f"alga{seed}")
    for _ in range(22):
        lean, tall = rng.uniform(-0.75, 0.75), rng.uniform(40, 90)
        tone = mix(dark(color, 0.3), light(color, 0.25), rng.random())
        path = smooth([(50 + lean * 8, 98), (50 + lean * tall * 0.4, 98 - tall * 0.5),
                       (50 + lean * tall * 0.75, 98 - tall * 0.9)], False, 5)
        layer.line(path, [3, 2.4, 1], tone)
        for x, y in path[3:]:
            layer.dot(x + rng.uniform(-3, 3), y + rng.uniform(-2, 2), rng.uniform(1, 2.3), tone, 0.95)
    return layer


def reef_life(layer, contour, seed=1, n=26, size=(34, 90), haze=None, kinds=None):
    """Vida fixa repartida per un perfil de roca: esponges, algues i gorgònies petites."""
    rng = rng_of(f"vida{seed}")
    kinds = kinds or ("alga", "esponja", "massa", "gorgonia", "alga", "groga")
    spots = [  # on la roca és prou plana: en un tall, la vida fixa semblaria que sura
        p for p, after in zip(contour, contour[3:], strict=False)
        if 0 <= p[0] <= layer.w and p[1] < layer.h + 20 and abs(after[1] - p[1]) < after[0] - p[0]
    ]
    for x, y in sorted(rng.sample(spots, min(n, len(spots))), key=lambda p: p[1]):
        kind, px = rng.choice(kinds), rng.uniform(*size)
        version = rng.randrange(4)
        if kind == "alga":
            piece = algae(size[1], rng.choice(["#7D6A2B", "#5E6B2C", "#9A6A35"]), version)
        elif kind == "esponja":
            piece = sponge(size[1], rng.choice(["#E8A92F", "#D9662F"]), version)
        elif kind == "massa":
            piece = sponge(size[1], rng.choice(["#C2452F", "#E39A2C", "#7C3B63"]), version, "massa")
        elif kind == "groga":
            piece = gorgonian(size[1], "#E0A52C", version, "#FBE9A8", 5)
        elif kind == "blanca":
            piece = gorgonian(size[1], "#D9D6C8", version, "#FFFFFF", 5)
        else:
            piece = gorgonian(size[1], "#A3182A", version, "#E4605A", 5)
        f = px / size[1]
        layer.put(piece, x, y - px * 0.42, angle=rng.uniform(-14, 14), flip=rng.random() < 0.5,
                  haze=haze, size=f)


def shoal(layer, name, n, cx, cy, rx, ry, size=(20, 34), haze=None, flip=False, seed=1, tilt=0,
          blur=0):
    """Un banc de peixos, els petits darrere."""
    rng = rng_of(f"banc{seed}{name}")
    base = fish(name, size[1])
    for f in sorted(rng.random() for _ in range(n)):
        a, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
        far = (haze[0], haze[1] + (1 - f) * 0.25) if haze else None
        layer.put(base, cx + rx * d * math.cos(a), cy + ry * d * math.sin(a), flip=flip,
                  angle=tilt + rng.uniform(-9, 9), haze=far, blur=blur,
                  size=(size[0] + (size[1] - size[0]) * f) / size[1])


# --- Bussejadors: només siluetes llunyanes ------------------------------------------------------


@cache
def diver(length, color="#0B2233", pose=0, torch=False, rim="#7FB9C6") -> Layer:
    """Un bussejador de perfil, nedant cap a l'esquerra, en silueta."""
    layer = Layer(200, 110, k=S * length / 200)
    kick = (0, 9, -7)[pose]
    lit, far = light(color, 0.1), light(color, 0.05)
    # Cama i aleta de darrere
    layer.line([(112, 56), (136, 60 - kick), (158, 55 - kick)], [15, 11, 8], far, curve=True)
    layer.fill(smooth([(154, 51 - kick), (172, 44 - kick * 1.5), (193, 36 - kick * 2.2),
                       (194, 43 - kick * 2.2), (174, 55 - kick * 1.5), (157, 60 - kick)]), far)
    # Ampolla
    layer.fill(rect(66, 24, 46, 15, 7), color)
    layer.fill(rect(59, 28, 9, 7, 2), color)
    # Tors, cap i braç
    layer.fill(smooth([(52, 46), (62, 37), (84, 36), (108, 42), (122, 50), (118, 61), (98, 64),
                       (70, 62), (55, 56)]), color)
    layer.fill(smooth([(34, 44), (38, 35), (48, 33), (56, 38), (57, 49), (49, 54), (39, 53)]), color)
    layer.fill(rect(32, 39, 9, 10, 3), lit)
    layer.line([(40, 51), (46, 58), (60, 46), (61, 33)], 2.2, color, curve=True)
    layer.line([(68, 55), (52, 68), (33, 71)], [10, 8, 6], lit, curve=True)
    layer.dot(31, 71, 4.2, lit)
    # Cama i aleta de davant
    layer.line([(114, 57), (138, 66 + kick), (160, 68 + kick)], [16, 12, 8], color, curve=True)
    layer.fill(smooth([(156, 63 + kick), (176, 64 + kick * 1.5), (198, 72 + kick * 2),
                       (196, 79 + kick * 2), (174, 77 + kick * 1.5), (157, 73 + kick)]), color)
    # Manòmetre que penja
    layer.line([(84, 60), (80, 74), (90, 80)], 1.6, color, curve=True)
    layer.dot(91, 81, 3, color)
    layer.volume(3, lit=rim, up=0.55, down=0)
    if torch:
        layer.fill(rect(17, 68, 13, 6, 2), light(color, 0.25))
    return layer


def torch_beam(layer, x, y, angle, length, spread=13, color="#FFF2C4", strength=0.7):
    glow = Layer(layer.w, layer.h)
    for wide, a in ((1.15, 0.3), (0.85, 0.35), (0.5, 0.35)):
        fan = [(x, y), *ellipse(x, y, length, start=angle - spread * wide, end=angle + spread * wide, n=12)]
        x0, x1 = max(0, min(p[0] for p in fan)), min(layer.w, max(p[0] for p in fan))
        y0, y1 = max(0, min(p[1] for p in fan)), min(layer.h, max(p[1] for p in fan))
        wide_px = max(1, x1 - x0)
        fade = radial((0, color), (0.45, mix(color, "#000000", 0.35)), (1, "#000000"),
                      cx=(x - x0) / wide_px, cy=(y - y0) / max(1, y1 - y0), r=length / wide_px)
        glow.fill(fan, fade, a * 1.3, blur=6)
    glow.dot(x, y, 9, "#FFFFFF", 0.9, blur=5)
    layer.screen(glow, strength)


def haze(layer, color, a=0.3, y0=0, y1=None):
    """Un vel d'aigua sobre tot el que ja hi ha: separa els plans."""
    layer.fill(rect(0, y0, layer.w, (y1 or layer.h) - y0), color, a)
