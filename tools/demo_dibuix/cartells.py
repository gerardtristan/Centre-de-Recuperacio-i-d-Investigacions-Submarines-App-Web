# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""Cartells d'activitats (900×1200) i targetes de certificació de mostra."""

import math
from functools import cache

from .base import (
    ABISME,
    CASC,
    GRANA,
    LLAUTO,
    PAPER,
    POSIDONIA,
    Layer,
    S,
    dark,
    ellipse,
    light,
    linear,
    mix,
    radial,
    rect,
    smooth,
    wrap,
)
from .especies import COOL, CORAL, far_rock, near_rock
from .exterior import (
    beach,
    buoy,
    dive_boat,
    hills,
    llagut,
    planks,
    reflection,
    sea,
    sky,
    village,
)
from .fauna import (
    anemone,
    nudibranch,
    octopus,
    starfish,
    urchin,
)
from .fons import (
    bubbles,
    caustics,
    diver,
    gorgonian,
    ground,
    light_rays,
    particles,
    posidonia,
    reef_life,
    ridge,
    rng_of,
    rock,
    sand,
    shoal,
    shoot,
    surface,
    torch_beam,
    water,
)
from .llocs import _steel
from .objectes import (
    RUBBER,
    bcd,
    can,
    computer,
    fins,
    glass_bottle,
    mask,
    metal,
    net,
    pet_bottle,
    regulator,
    rope,
    sack,
    shade,
    snorkel,
    tank,
    torch,
    wetsuit,
)
from .peixos import fish

W, H = 900, 1200
CLUB = "C.R.I.S. · club de busseig"


# --- Text ----------------------------------------------------------------------------------------


def words(layer, kicker, title, when, where, y=None, color=PAPER, accent=LLAUTO, size=96, x=66, width=770, bottom=1130, center=False):
    """El bloc de text: tipus, títol («|» parteix la línia), dia i lloc. Sense `y`, acaba a `bottom`."""
    kicker, title, when, where = (one.replace("'", "’") for one in (kicker, title, when, where))
    lines = [line for part in title.split("|") for line in wrap(part, "title", size, width)]
    tall = 44 + len(lines) * size * 0.96 + 34 + 52 + 40
    y = bottom - tall if y is None else y
    anchor, at = ("ms", x + width / 2) if center else ("ls", x)
    layer.text(at, y + 26, kicker.upper(), 29, accent, "subtitle", anchor)
    y += 44
    for line in lines:
        y += size * 0.96
        layer.text(at, y - size * 0.14, line, size, color, "title", anchor)
    layer.fill(rect(at - 45 if center else at, y + 14, 90, 6), accent)
    layer.text(at, y + 74, when, 42, color, "subtitle", anchor)
    layer.text(at, y + 114, where, 27, color, "text", anchor)
    return y + 114


def signature(layer, color=PAPER, x=834, y=66, anchor="rs"):
    layer.text(x, y, CLUB, 23, color, "strong", anchor)


def veil(layer, y, color=ABISME, a=0.9, blur=90):
    """Un vel que enfosqueix la part de baix perquè el text s'hi llegeixi."""
    layer.fill(rect(-300, y, W + 600, H - y + 400), color, a, blur=blur)


# --- Objectes propis -----------------------------------------------------------------------------


@cache
def helmet(size) -> Layer:
    """Un casc de bus clàssic, de coure, amb tres finestres."""
    layer = Layer(320, 350, k=S * size / 350)
    copper = ("#FFE0BC", "#DE9560", "#A85B32", "#5A2C18")
    collar = smooth([(44, 262), (92, 226), (228, 226), (276, 262), (304, 326), (160, 346), (16, 326)])
    with layer.clip(collar) as inner:
        inner.fill(collar, linear(*copper[1:]))
        inner.texture("coure", 30, 0.18, 4)
        inner.volume(9, up=0.45, down=0.5)
    for x, y in ((40, 312), (62, 276), (96, 250), (224, 250), (258, 276), (280, 312), (92, 328), (160, 334), (228, 328)):
        layer.dot(x + 1, y + 3, 8, "#3A1B0E", 0.5, blur=2)
        layer.dot(x, y, 7, radial("#FBE9A8", "#C9953A", "#7A5A1E", r=0.6))
    dome = ellipse(160, 128, 108, 112)
    with layer.clip(dome) as inner:
        inner.fill(dome, radial(*copper, cx=0.34, cy=0.24, r=0.85))
        inner.texture("casc", 46, 0.16, 4)
        inner.volume(10, up=0.3, down=0.5)
    layer.fill(rect(88, 216, 144, 26, 8), linear("#F5E3A0", "#C9953A", "#7A5A1E"))
    for x in range(96, 232, 17):
        layer.line([(x, 220), (x, 238)], 2, "#6B4A16", 0.6)
    layer.fill(rect(140, 4, 40, 22, 5), linear("#F5E3A0", "#9A6E26"))
    for x, y, rx, ry in ((58, 134, 17, 36), (262, 134, 17, 36), (160, 50, 30, 15)):
        layer.fill(ellipse(x, y, rx + 8, ry + 8), linear("#F5E3A0", "#C9953A", "#6B4A16"))
        layer.fill(ellipse(x, y, rx, ry), linear("#2F6480", "#0A1A24"))
    layer.fill(ellipse(160, 142, 66), linear("#FBE9A8", "#C9953A", "#6B4A16"))
    for i in range(12):
        a = i * math.pi / 6
        layer.dot(160 + 58 * math.cos(a), 142 + 58 * math.sin(a), 4.4, "#7A5A1E")
    layer.fill(ellipse(160, 142, 49), radial("#3F8FA8", "#123A50", "#06121A", cx=0.35, cy=0.3, r=0.8))
    layer.fill(smooth([(128, 124), (140, 108), (158, 100), (146, 118), (134, 140)]), "#FFFFFF", 0.55)
    for d in (-16, 16):
        layer.line([(160 + d, 96), (160 + d, 188)], 5, "#C9953A")
        layer.line([(114, 142 + d), (206, 142 + d)], 5, "#C9953A")
    return layer


@cache
def canvas_suit(size) -> Layer:
    """El vestit de lona, amb el casc i les sabates de plom."""
    layer = Layer(360, 620, k=S * size / 620)
    layer.put(wetsuit(480, "#B39A70", "#9A8158"), 180, 372)
    for x in (146, 214):
        layer.fill(rect(x - 34, 574, 68, 34, 8), linear("#9BA8AB", "#4A555A"))
        layer.line([(x - 26, 580), (x + 24, 580)], 4, "#DCE3E2", 0.6)
    layer.fill(rect(122, 318, 116, 20, 4), "#5A3A22")
    layer.fill(rect(162, 312, 36, 32, 5), linear("#9BA8AB", "#4A555A"))
    layer.put(helmet(210), 180, 118)
    return layer


def plate(layer, x, y, r, rim="#2C6E8F"):
    layer.fill(ellipse(x + 8, y + 16, r, r * 0.98), "#06121A", 0.35, blur=12)
    layer.fill(ellipse(x, y, r), linear("#FFFFFF", "#DDE3E0"))
    layer.line([*ellipse(x, y, r * 0.93), (x + r * 0.93, y)], r * 0.035, rim, 0.85, caps=False)
    layer.fill(ellipse(x, y, r * 0.66), linear("#D5DBD8", "#FAFBF8"))


def cutlery(layer, x, y, size, kind="fork", angle=0):
    one = Layer(60, 300, k=S * size / 300)
    one.line([(30, 130), (30, 290)], [7, 15], metal("#D7DCDB", 0))
    if kind == "fork":
        one.fill(smooth([(10, 70), (12, 112), (30, 138), (48, 112), (50, 70), (42, 92), (18, 92)]), metal("#D7DCDB", 0))
        for dx in (12, 24, 36, 48):
            one.line([(dx, 12), (dx, 92)], 6, metal("#D7DCDB", 0))
    else:
        one.fill(smooth([(24, 138), (22, 20), (34, 6), (44, 40), (40, 138)]), metal("#DCE3E2", 0))
    layer.shadow(one, x + 5, y + 8, 0.35, 5, angle=angle)
    layer.put(one, x, y, angle=angle)


def bulbs(layer, x0, y0, x1, y1, sag, n=11, seed=1):
    """Una garlanda de bombetes."""
    line = [(x0 + (x1 - x0) * t / 30, y0 + (y1 - y0) * t / 30 + sag * math.sin(math.pi * t / 30)) for t in range(31)]
    layer.line(line, 3, "#0A1118", caps=False)
    glow = layer.like()
    for i in range(1, n):
        x, y = line[round(30 * i / n)]
        glow.dot(x, y + 20, 46, "#F5C43A", 0.5, blur=20)
    layer.screen(glow)
    for i in range(1, n):
        x, y = line[round(30 * i / n)]
        layer.fill(rect(x - 5, y, 10, 10, 2), "#22303A")
        layer.fill(ellipse(x, y + 21, 10, 13), radial("#FFFDF0", "#FBD86B", "#F0A52C", r=0.7))


# --- Cartells -------------------------------------------------------------------------------------


def s31():
    layer = sky("mati", 590, (700, 480), 0.9, "s31", W, H)
    hills(layer, 594, [(-60, 510), (200, 490), (420, 594)], "#7C8F74", "s31", haze=("#E8B79A", 0.4))
    sea(layer, 590, "mati", 700, "s31", bottom=800)
    beach(layer, 760, "s31", "#E6CFA4", 30)
    for x, y, size, tone, n in ((250, 760, 250, "#3E7F92", 1), (690, 770, 270, "#2D8276", 2), (460, 800, 320, "#253745", 3)):
        shade(layer, x, y + size * 0.47, size * 0.42, 16, 0.4, "#5A4A2C")
        layer.put(sack(size, tone, seed=n), x, y)
    veil(layer, 1010, "#024032", 0.96, 50)
    words(layer, "Neteja · Litoral net", "Neteja de la platja|de Sant Adrià", "Diumenge 29 de setembre de 2024 · 9.30 h", "Trobada a la seu, Moll de la Vela 1. Oberta a tothom", y=54, color=ABISME, accent=ABISME, size=98)
    layer.text(66, 1130, "Guants i sacs, els posem nosaltres", 34, PAPER, "strong")
    return layer


def s33():
    layer = water("clara", (0.5, -0.04), 0.9, "s33", W, H)
    surface(layer, 130, "clara", "s33")
    layer.put(diver(430, "#0E3F4E", 1), 560, 640, angle=-5)
    bubbles(layer, 372, 620, 7, 66, 8, 2)
    sand(layer, 800, "#DAD9B4", "#8BB09C", "s33", 0.55)
    posidonia(layer, -20, 920, 815, 70, "s33", 0.4, 0.25, depth=("#72CCC6", 0.5))
    for row, (y, size, step) in enumerate(((860, 90, 150), (950, 135, 200), (1080, 200, 270))):
        for i in range(8):
            x = (row % 2) * step / 2 + i * step - 30
            if x < 940:
                layer.fill(ellipse(x + 6, y + 4, size * 0.34, size * 0.07), "#3E5B47", 0.45, blur=4)
                shoot(layer, x, y, size, f"s33{row}{i}", 8)
    veil(layer, 1150, "#0E3F4E", 0.5, 60)
    words(layer, "Restauració · Acció Posidònia", "Plantada|de posidònia", "Diumenge 20 d'octubre de 2024 · 9.00 h", "Palamós. Cal el nivell B1E", y=110, color=ABISME, accent=POSIDONIA, size=128)
    return layer


def x06():
    layer = water("fonda", (0.3, -0.1), 0.5, "x06", W, H)
    line = near_rock(layer, "x061", [(-60, 830), (300, 800), (620, 830), (960, 780)], "#6B5160", "#131F29", CORAL)
    layer.put(gorgonian(330, "#7E1727", 42, "#B2464E"), 800, 640, haze=("#1B5D7F", 0.45))
    layer.put(gorgonian(820, "#A3182A", 41, "#F07A70"), 430, 440)
    reef_life(layer, line, "x06", 14, (50, 110), kinds=("massa", "esponja", "groga"))
    shoal(layer, "anthias", 12, 700, 260, 150, 110, (40, 64), ("#1B5D7F", 0.1), seed="x06")
    veil(layer, 810)
    words(layer, "Xerrada", "La gorgònia vermella, un bosc sota l'aigua", "Dijous 24 d'octubre de 2024 · 19.00 h", "Seu del club, Moll de la Vela 1. Entrada lliure", size=88)
    signature(layer)
    return layer


def s35():
    layer = water("verda", (0.5, -0.05), 0.7, "s35", W, H)
    surface(layer, 110, "verda", "s35")
    sand(layer, 640, "#CBC79C", "#7A9680", "s35", 0.5)
    for piece, x, y, a in ((glass_bottle(420, "#2F6B45"), 300, 790, 76), (can(200, "#A8402E"), 610, 750, -38), (pet_bottle(330), 640, 860, 98)):
        shade(layer, x, y + 52, 150, 16, 0.4, "#35493A")
        layer.put(piece, x, y, angle=a)
    layer.put(diver(440, "#123A30", 1, rim="#BFE9C4"), 520, 470, angle=-10)
    bubbles(layer, 330, 470, 12, 190, 12, 3)
    layer.put(fish("serra", 190), 190, 600, angle=-5, flip=True)
    layer.fill(rect(-5, 940, W + 10, 270), PAPER)
    layer.fill(rect(-5, 940, W + 10, 10), POSIDONIA)
    words(layer, "Neteja · Litoral net", "Neteja de fons a la platja del Fòrum", "Dissabte 16 de novembre de 2024 · 9.00 h", "Trobada a la seu, Moll de la Vela 1. Cal el nivell B1E", y=962, color=ABISME, accent=POSIDONIA, size=60, width=800)
    layer.text(66, 130, "Baixem nets,", 84, "#0E3A2C", "title")
    layer.text(66, 210, "pugem carregats.", 84, "#0E3A2C", "title")
    return layer


def x07():
    layer = Layer(W, H)
    layer.fill(rect(-5, -5, W + 10, H + 10), radial("#F6E0A6", "#E3B65A", "#B97F2C", cy=0.36, r=0.8))
    layer.texture("x07", 70, 0.14, 4)
    for i in range(36):  # un sol de raigs, com un cartell antic
        a, b = math.radians(i * 10), math.radians(i * 10 + 5)
        layer.fill([(450, 430), (450 + 1300 * math.cos(a), 430 + 1300 * math.sin(a)), (450 + 1300 * math.cos(b), 430 + 1300 * math.sin(b))], "#FFF3CF", 0.25)
    layer.fill(ellipse(450, 722, 330, 40), "#3A230C", 0.45, blur=22)
    layer.line([(640, 260), (820, 200), (880, 400), (790, 560), (930, 690)], 34, RUBBER, curve=True)
    layer.line([(640, 252), (818, 192), (874, 396)], 7, "#7F9196", 0.7, curve=True)
    layer.put(helmet(690), 450, 396)
    layer.fill(rect(-5, 762, W + 10, 450), ABISME)
    layer.fill(rect(-5, 762, W + 10, 9), LLAUTO)
    words(layer, "Xerrada", "Els primers bussos|de Barcelona", "Dijous 21 de novembre de 2024 · 19.00 h", "Casa del Mar, carrer Albareda 1-13. Entrada lliure", bottom=1140, size=92)
    return layer


def t03():
    """Un arbre de Nadal fet de peixos."""
    layer = Layer(W, H)
    layer.fill(rect(-5, -5, W + 10, H + 10), radial("#02785D", "#01513E", "#012B21", cy=0.45, r=0.8))
    light_rays(layer, 450, -200, "#CFFAE6", 0.35, "t03", 50)
    names, rng = ("sard", "donzella", "oblada", "fadri", "salpa", "variada", "anthias", "serra"), rng_of("arbre")
    layer.line([(450, 720), (450, 806)], 30, "#7A4E2E", caps=False)
    for row in range(8):
        y, half = 236 + row * 64, 34 + row * 41
        count = row + 1
        for i in range(count):
            x = 450 + (i - (count - 1) / 2) * (2 * half / max(1, count)) * 1.06
            size = 104 + rng.uniform(-8, 12)
            layer.put(fish(names[(i * 3 + row) % len(names)], size), x, y + rng.uniform(-5, 5), angle=rng.uniform(-8, 8), flip=(row + i) % 2 == 0)
    layer.put(starfish(150, seed=3), 450, 146)
    for i, (x, y) in enumerate(((330, 406), (560, 470), (270, 598), (650, 660), (450, 530), (400, 290))):
        layer.put(urchin(52) if i % 2 else anemone(60), x, y)
    for _ in range(70):
        layer.dot(rng.uniform(0, W), rng.uniform(0, 860), rng.uniform(1.5, 4), "#FFFFFF", rng.uniform(0.3, 0.8))
    words(layer, "Trobada", "Dinar de Nadal 2024", "Diumenge 15 de desembre · 14.00 h", "Barcelona. Places limitades: apunta-t'hi", y=880, size=100, center=True, x=40, width=820)
    return layer


def s40():
    layer = Layer(W, H)
    layer.fill(rect(-5, -5, W + 10, H + 10), linear("#F4F5F2", "#DDE7E3"))
    scene = water("clara", (0.5, -0.1), 0.7, "s40", 780, 780)
    sand(scene, 430, "#DAD9B4", "#8BB09C", "s40", 0.6)
    scene.put(diver(330, "#0E3F4E", 1), 470, 260, angle=-8)
    bubbles(scene, 326, 250, 10, 150, 8, 2)
    frame = [(190, 520), (560, 520), (640, 690), (110, 690)]
    for d, tone, t in ((7, "#3E5B47", 14), (0, "#FAFBF8", 14)):
        scene.line([(x + d, y + d) for x, y in [*frame, frame[0], frame[1]]], t, tone, 0.45 if d else 1)
    scene.line([(375, 520), (375, 690)], 4, "#FAFBF8")
    scene.line([(150, 605), (600, 605)], 4, "#FAFBF8")
    scene.put(starfish(110, seed=5), 270, 570)
    scene.put(urchin(100), 490, 650)
    scene.put(nudibranch(130), 250, 655)
    layer.fill(ellipse(460, 826, 344), "#9DB8B8", 0.5, blur=24)
    with layer.clip(ellipse(450, 806, 344, n=200)) as inner:
        inner.put(scene, 450, 806, size=0.93)
    layer.line([*ellipse(450, 806, 344, n=200), (794, 806)], 14, POSIDONIA, caps=False)
    words(layer, "Cens de biodiversitat", "Cens ANERIS|a Platja d'Aro", "Diumenge 16 de març de 2025 · 8.30 h", "Trobada a Platja d'Aro. Cal el nivell B1E", y=44, color=ABISME, accent=POSIDONIA, size=98)
    return layer


def s67():
    layer = sky("tarda", 640, (250, 430), 1, "s67", W, H)
    hills(layer, 644, [(-60, 560), (220, 500), (520, 430), (760, 470), (960, 400)], "#6E6A58", "s67", haze=("#D98E6A", 0.35))
    sea(layer, 640, "tarda", 250, "s67")
    village(layer, 250, 860, 640, "s67", 84)
    layer.fill(rect(230, 636, 680, 12), "#8D7F7A")
    for x, y, size, flip in ((420, 786, 270, 0), (720, 716, 180, 1)):
        boat = llagut(size, sail=x < 500)
        layer.put(boat, x, y - (size * 0.3 if x < 500 else 0), flip=bool(flip))
    veil(layer, 870)
    words(layer, "Immersió", "Setmana Santa|a Cadaqués", "Dissabte 19 d'abril de 2025 · 9.30 h", "Trobada a Cadaqués. Cal el nivell B1E", size=96)
    signature(layer)
    return layer


def x11():
    layer = water("fonda", (0.7, -0.1), 0.45, "x11", W, H)
    line = near_rock(layer, "x111", [(-60, 800), (400, 860), (960, 780)], "#6B5B55", "#101C25", COOL)
    drape = smooth([(-40, 130), (260, 210), (500, 180), (940, 90), (960, 700), (740, 800), (520, 690), (300, 820), (60, 740), (-60, 760)])
    layer.put(fish("mero", 420), 470, 520, angle=-6)
    layer.put(fish("sard", 210), 220, 380, angle=14)
    layer.put(fish("sard", 180), 720, 330, angle=-18, flip=True)
    net(layer, drape, "x11", 52, "#6FBF9E", 3.6)
    rope(layer, [(-30, 120), (260, 200), (500, 172), (930, 80)], 17, "#D9A441")
    for x, y in ((110, 160), (300, 204), (520, 172), (730, 130)):
        layer.fill(ellipse(x, y, 30, 20, -6), linear("#E8875A", "#A8402E"))
    reef_life(layer, line, "x11", 12, (50, 100), kinds=("massa", "esponja", "alga"))
    particles(layer, "x11", 130)
    veil(layer, 750, blur=60)
    words(layer, "Xerrada", "El que les xarxes deixen al fons", "Dijous 22 de maig de 2025 · 19.00 h", "Seu del club, Moll de la Vela 1. Entrada lliure", size=100)
    return layer


def s50():
    """Mig fora i mig dins de l'aigua."""
    layer = sky("dia", 420, (180, 120), 0.8, "s50", W, H)
    sea(layer, 400, "dia", 180, "s50", bottom=520)
    edge = [(x, 480 + 11 * math.sin(x / 90)) for x in range(-20, 940, 20)]
    under = water("turquesa", (0.4, 0.34), 0.7, "s50", W, H)
    with layer.clip(ground(edge, H + 10)) as inner:
        inner.put(under, W / 2, H / 2)
    for x, pts in ((610, [(430, 1250), (470, 900), (500, 620), (540, 400), (640, 290), (760, 300), (860, 420), (900, 640), (960, 900), (980, 1250)]),
                   (0, [(-80, 1250), (-80, 560), (60, 430), (130, 520), (190, 760), (230, 1250)])):
        rock(layer, ridge(f"s50{x}", pts, 26), "#B79C7C", "#2A4A50", f"s50{x}", crust=CORAL, r=30)
    for color, t in (("#FFFFFF", 9), ("#BFEAF0", 3)):
        layer.line(edge, t, color, 0.95, caps=False)
    shoal(layer, "salpa", 10, 330, 590, 130, 50, (70, 100), ("#3FB0B2", 0.15), seed="s50")
    for x, y, size, n in ((500, 640, 180, 1), (470, 810, 200, 2)):
        layer.put(gorgonian(size, "#A3182A", 20 + n, "#E4605A"), x, y, angle=40)
    layer.put(diver(250, "#0E3F4E", 1), 350, 715)
    bubbles(layer, 240, 700, 9, 130, 8, 3)
    layer.put(dive_boat(210), 250, 378)
    veil(layer, 760, "#0A2C36", 0.93, 60)
    words(layer, "Cens de biodiversitat", "Cens a les|Illes Formigues", "Dissabte 28 de juny de 2025 · 8.15 h", "Trobada a Palamós. Cal el nivell B1E", size=100)
    return layer


def t04():
    """Sopar a la fresca, sota les bombetes."""
    layer = sky("nit", 520, (640, 190), 0.5, "t04", W, H)
    hills(layer, 524, [(-60, 460), (180, 430), (380, 524)], "#22323C", "t04")
    sea(layer, 520, "nit", 640, "t04", bottom=760)
    boat = llagut(230)
    reflection(layer, boat, 250, 640, a=0.2)
    layer.put(boat, 250, 540)
    bulbs(layer, -20, 90, 920, 150, 190, 12)
    bulbs(layer, -20, 300, 920, 250, 130, 11)
    planks(layer, 690, x1=W, tone="#8F6E4C", seed="t04", bottom=H)
    for x, y, r in ((220, 790, 110), (680, 790, 110)):
        layer.fill(ellipse(x + 6, y + 10, r, r * 0.42), "#06121A", 0.4, blur=9)
        layer.fill(ellipse(x, y, r, r * 0.4), linear("#DDE3E0", "#FFFFFF"))
        layer.fill(ellipse(x, y + 2, r * 0.66, r * 0.25), linear("#C5CDCA", "#F4F5F2"))
    for x, tone in ((400, "#D9482E"), (500, "#F5D262")):
        layer.line([(x, 750), (x, 796)], 6, "#DCEBEA", 0.9)
        layer.fill(ellipse(x, 800, 34, 9), "#DCEBEA", 0.8)
        bowl = smooth([(x - 40, 614), (x + 40, 614), (x + 36, 704), (x, 754), (x - 36, 704)], n=6)
        layer.fill(bowl, "#DCEBEA", 0.35)
        layer.fill(smooth([(x - 37, 670), (x + 37, 670), (x + 34, 708), (x, 748), (x - 34, 708)], n=6), tone, 0.85)
        layer.line([(x - 26, 630), (x - 24, 696)], 6, "#FFFFFF", 0.7, blur=1)
    veil(layer, 890, "#0B0F16", 0.94, 40)
    words(layer, "Trobada", "Sopar d'estiu 2025", "Dissabte 5 de juliol · 21.00 h", "Barcelona. Places limitades: apunta-t'hi", size=100, center=True, x=40, width=820)
    return layer


def s55():
    layer = water("fonda", (0.85, -0.05), 0.55, "s55", W, H)
    wall = [(-60, 1300), (-60, 60), *ridge("s55", [(70, 60), (200, 260), (290, 480), (330, 720), (420, 960), (470, 1300)], 50)]
    rock(layer, wall, "#7C6A5E", "#14222C", "s55", crust=CORAL, r=34)
    for x, y, size, n, a in ((210, 190, 260, 1, 34), (310, 400, 290, 2, 46), (330, 620, 280, 3, 50), (110, 480, 220, 4, 20), (120, 730, 230, 5, 24)):
        layer.put(gorgonian(size, ("#A3182A", "#CFCDBF")[n % 3 == 0], 130 + n, ("#F07A70", "#FFFFFF")[n % 3 == 0]), x, y, angle=a)
    tape = [(470 + 14 * math.sin(y / 120), y) for y in range(-10, 800, 24)]
    layer.line(tape, 17, LLAUTO, caps=False)
    for i, (x, y) in enumerate(tape[1:]):
        layer.line([(x - 8, y), (x + (8 if i % 5 == 0 else 0), y)], 3, "#2B2410")
        if i % 5 == 0:
            layer.text(x + 18, y + 9, f"{i // 5 * 5} m", 23, PAPER, "strong", a=0.85)
    layer.put(diver(330, "#0A2434", 1), 710, 430, angle=-14)
    bubbles(layer, 568, 410, 14, 260, 10, 2)
    layer.put(diver(220, "#0C2C40", 0), 720, 690)
    particles(layer, "s55", 120)
    veil(layer, 800, blur=60)
    words(layer, "Seguiment científic", "Seguiment SEBIOSUB|a les Illes Formigues", "Diumenge 5 d'octubre de 2025 · 8.15 h", "Trobada a Palamós. 7 places", size=86)
    return layer


def x12():
    """Del vestit de lona al vestit sec."""
    layer = Layer(W, H)
    layer.fill(rect(-5, -5, W + 10, 800), linear("#EDE4CE", "#DCCBA0"))
    layer.texture("x12", 60, 0.14, 4)
    layer.fill(rect(-5, 760, W + 10, 460), linear("#8E3B30", GRANA, dark(GRANA, 0.35)))
    layer.fill(rect(-5, 752, W + 10, 14), LLAUTO)
    for x, piece, y, label in ((170, canvas_suit(620), 440, "1900"), (455, wetsuit(570, "#2B2F3A", "#F0A52C"), 462, "1960"), (725, wetsuit(590, "#1F3F58", "#8FC4CF"), 452, "Avui")):
        layer.fill(ellipse(x, 752, 110, 15), "#3A230C", 0.45, blur=8)
        layer.shadow(piece, x + 16, y + 10, 0.25, 14)
        layer.put(piece, x, y)
        layer.fill(rect(x - 52, 774, 104, 40, 5), PAPER)
        layer.text(x, 805, label, 31, ABISME, "title", "ms")
    words(layer, "Xerrada", "La història|dels vestits de bus", "Dijous 23 d'octubre de 2025 · 19.00 h", "Casa del Mar, carrer Albareda 1-13. Entrada lliure", size=84, bottom=1156)
    layer.text(834, 60, CLUB, 23, CASC, "strong", "rs")
    return layer


def x01():
    """La proa d'un derelicte s'alça des del fons."""
    layer = water("fonda", (0.25, -0.08), 0.6, "x01", W, H)
    sand(layer, 800, "#4A7480", "#16323E", "x01", 0.05)
    stem = smooth([(150, 150), (190, 330), (270, 540), (400, 760), (520, 880)], False, 10)
    deck = smooth([(960, 400), (640, 318), (380, 226), (150, 150)], False, 10)
    _steel(layer, [*stem, (960, 900), *deck], "x01")
    layer.fill([(560, 360), (960, 420), (960, 900), (700, 900)], linear("#1B5D7F", "#0E3853"), 0.35, blur=70)
    for i in range(5):
        x, y = 330 + i * 124, 356 + i * 36
        layer.dot(x, y, 21, "#8A6A52")
        layer.dot(x, y, 15, "#0A1A24")
    layer.line([(x, y - 62) for x, y in deck], 6, "#5E6D6C", caps=False)
    for x, y in deck[::4]:
        layer.line([(x, y), (x, y - 62)], 6, "#5E6D6C")
    for i in range(9):  # la cadena de l'àncora
        x, y = 262 - i * 3, 330 + i * 46
        layer.line([*ellipse(x, y, 11, 21), (x + 11, y)], 8, "#8A5A42", caps=False)
    line = [(x, y) for x, y in deck if x < 900][::-1]
    reef_life(layer, line, "x01", 15, (70, 150), kinds=("blanca", "gorgonia", "esponja", "groga"))
    for x, y, size, n, a in ((400, 640, 230, 1, 58), (560, 720, 190, 2, 30)):
        layer.put(gorgonian(size, ("#A3182A", "#CFCDBF")[n % 2], 150 + n, ("#F07A70", "#FFFFFF")[n % 2]), x, y, angle=a)
    layer.put(diver(300, "#0A2434", 1, True), 150, 640, flip=True, angle=12)
    torch_beam(layer, 272, 650, 10, 300, 14, strength=0.6)
    bubbles(layer, 262, 600, 12, 250, 10, 2)
    shoal(layer, "castanyola", 30, 640, 130, 210, 80, (24, 42), ("#1B5D7F", 0.35), seed="x01")
    particles(layer, "x01", 120)
    veil(layer, 850)
    words(layer, "Xerrada", "Els derelictes|de la Costa Brava", "Dijous 27 de novembre de 2025 · 19.00 h", "Seu del club, Moll de la Vela 1. Entrada lliure", size=98)
    return layer


def j03():
    """Mirar la piscina des de sota."""
    layer = Layer(W, H)
    layer.fill(rect(-5, -5, W + 10, H + 10), linear("#E3F8F8", "#8FD9E4", "#3FA6C2", "#1E7FA0"))
    caustics(layer, 120, 0.5, "j03", "#FFFFFF")
    light_rays(layer, 450, -220, "#FFFFFF", 0.5, "j03", 46)
    surface(layer, 120, "turquesa", "j03")
    for i in range(5):  # una espiral d'anelles que porta a dalt
        x, y = 450 + 150 * math.sin(i * 1.05), 690 - i * 84
        tone, r = ("#F5C43A", "#D9482E", "#2D8276")[i % 3], 104 - i * 12
        layer.line(ellipse(x, y, r, r * 0.36, start=180, end=360), 15 - i * 1.4, dark(tone, 0.3), caps=False)
        layer.line(ellipse(x, y, r, r * 0.36, start=0, end=180), 15 - i * 1.4, tone, caps=False)
    layer.put(diver(340, "#123A4C", 1, rim="#CFF3F5"), 230, 540, angle=14, flip=True)
    layer.put(diver(290, "#123A4C", 2, rim="#CFF3F5"), 700, 480, angle=-12)
    bubbles(layer, 384, 510, 13, 200, 11, 1)
    bubbles(layer, 570, 450, 11, 180, 9, 2)
    layer.fill(rect(-5, 768, W + 10, 440), ABISME)
    layer.fill(rect(-5, 768, W + 10, 10), "#F5C43A")
    words(layer, "Entrada lliure", "Jornada de|portes obertes", "Dissabte 5 d'octubre de 2024 · 10.30 h", "Piscina de Sant Adrià. Porta el banyador", size=92, bottom=1150)
    return layer


def f12():
    """L'equip, en rotllana al voltant del títol."""
    layer = Layer(W, H)
    layer.fill(rect(-5, -5, W + 10, H + 10), radial("#F7F5EC", "#EDE6D2", "#D9CDAE", r=0.8))
    layer.texture("f12", 80, 0.1, 3)
    items = ((wetsuit(330), 150, 210, -14), (tank(330), 356, 196, 6), (bcd(280), 560, 180, -5), (fins(330, "#D9482E"), 764, 226, 16),
             (mask(210, "#F0A52C"), 132, 480, -12), (regulator(260), 770, 500, 8),
             (snorkel(270), 110, 760, 14), (torch(240), 790, 730, -24),
             (computer(190), 160, 1010, -16), (starfish(190, seed=4), 380, 1060, 10), (octopus(260), 600, 1030, 0), (buoy(260), 794, 980, 8))
    for piece, x, y, a in items:
        layer.shadow(piece, x + 9, y + 12, 0.3, 9, angle=a)
        layer.put(piece, x, y, angle=a)
    layer.text(450, 450, "JORNADA OBERTA", 30, POSIDONIA, "subtitle", "ms")
    for i, line in enumerate(("Vine a", "conèixer", "el club")):
        layer.text(450, 560 + i * 106, line, 122, ABISME, "title", "ms")
    layer.fill(rect(405, 800, 90, 6), GRANA)
    layer.text(450, 856, "Dissabte, 9.00 h", 42, GRANA, "title", "ms")
    layer.text(450, 896, "Seu del club. Oberta a tothom", 27, CASC, "text", "ms")
    return layer


def f25():
    """Un pop que para taula."""
    layer = Layer(W, H)
    layer.fill(rect(-5, -5, W + 10, H + 10), radial("#F9D9CC", "#F0B49E", "#D98670", cy=0.4, r=0.85))
    layer.texture("f25", 80, 0.1, 3)
    rng = rng_of("flors")
    for _ in range(26):  # flors de primavera
        x, y, r = rng.uniform(0, W), rng.uniform(0, 760), rng.uniform(9, 20)
        tone = rng.choice(["#FFF6EE", "#F5C43A", "#FBE3DC", "#E4605A"])
        for i in range(5):
            layer.fill(ellipse(x + r * math.cos(i * 1.257), y + r * math.sin(i * 1.257), r * 0.72, r * 0.5, math.degrees(i * 1.257)), tone, 0.85)
        layer.dot(x, y, r * 0.42, "#C98A35")
    for x, y, r in ((170, 590, 120), (740, 610, 120)):
        plate(layer, x, y, r, ("#2C6E8F", "#2D8276")[x > 400])
    layer.put(octopus(720, "#B4462F", 7), 450, 430)
    cutlery(layer, 92, 330, 300, "fork", -12)
    cutlery(layer, 812, 350, 300, "knife", 14)
    layer.put(nudibranch(140), 170, 592)
    layer.put(starfish(120, seed=8), 742, 612)
    layer.fill(rect(-5, 800, W + 10, 410), PAPER)
    layer.fill(rect(-5, 800, W + 10, 9), GRANA)
    words(layer, "Trobada", "Sopar de primavera", "Divendres, 21.00 h", "Barcelona. Hi ha 60 places", color=ABISME, accent=GRANA, size=104, y=856, center=True, x=40, width=820)
    return layer


def f11():
    layer = water("nit", None, 0, "f11", W, H)
    far_rock(layer, "nit", "f110", [(-60, 560), (240, 620), (600, 560), (960, 460)], 0.5)
    line = near_rock(layer, "f111", [(-60, 640), (300, 710), (620, 720), (960, 620)], "#6B5468", "#0A0F16", CORAL)
    layer.put(octopus(420, "#C2512F", 11), 430, 560)
    reef_life(layer, line, "f11", 16, (60, 130), kinds=("massa", "esponja", "groga", "gorgonia"))
    layer.put(diver(400, "#0A1C28", 1, True, rim="#8FD0DE"), 620, 260, angle=-12)
    torch_beam(layer, 456, 306, 103, 430, 17, strength=0.85)
    bubbles(layer, 462, 232, 14, 220, 11, 3)
    particles(layer, "f11", 220)
    veil(layer, 800, "#04080C", 0.95)
    words(layer, "Especialitat", "Busseig nocturn", "Divendres, 20.00 h", "Teoria i immersió. Cal el nivell B1E", size=124)
    signature(layer)
    return layer


POSTERS = {
    "cartell-neteja-sant-adria": s31, "cartell-plantada-posidonia": s33, "cartell-gorgonia-vermella": x06,
    "cartell-neteja-forum": s35, "cartell-primers-bussos": x07, "cartell-dinar-nadal": t03,
    "cartell-aneris-platja-aro": s40, "cartell-cadaques": s67, "cartell-xarxes": x11,
    "cartell-illes-formigues": s50, "cartell-sopar-estiu": t04, "cartell-sebiosub": s55,
    "cartell-vestits-bus": x12, "cartell-derelictes": x01, "cartell-portes-obertes": j03,
    "cartell-jornada-oberta": f12, "cartell-sopar-primavera": f25, "cartell-nocturn": f11,
}


# --- Targetes de certificació de mostra -----------------------------------------------------------

CARD_W, CARD_H = 1012, 638
HOLDERS = {
    "farran": ("Bernat Farran Quer", "Busseig en aigües obertes", "2024", "MOSTRA-0156", ("#1F5C7A", "#0E3853")),
    "carbonell": ("Sònia Carbonell Pla", "Busseig en aigües obertes", "2023", "MOSTRA-0170", ("#2D8276", "#024032")),
    "pons": ("Eduard Pons Abella", "Busseig avançat", "2024", "MOSTRA-0147", ("#8E3B30", "#4F1A15")),
    "jimenez": ("Sara Jiménez Costa", "Busseig en aigües obertes", "2024", "MOSTRA-0148", ("#7C5A2C", "#3A2A12")),
}


def _card(tones, seed) -> tuple[Layer, Layer]:
    """La taula i la targeta buida, que es munta a part."""
    table = Layer(1200, 800)
    table.fill(rect(-5, -5, 1210, 810), radial("#E8E3D4", "#CFC7B0", "#A79D84", r=0.8))
    table.texture(f"taula{seed}", 60, 0.16, 4)
    card = Layer(CARD_W, CARD_H)
    card.fill(rect(4, 4, CARD_W - 8, CARD_H - 8, 38), linear(light(tones[0], 0.12), tones[0], tones[1], angle=28))
    with card.clip(rect(4, 4, CARD_W - 8, CARD_H - 8, 38)) as inner:
        for i in range(6):
            wave = [(x, 400 + i * 44 + 20 * math.sin(x / 120 + i * 0.8)) for x in range(-10, CARD_W + 30, 20)]
            inner.fill(ground(wave, CARD_H + 20), light(tones[0], 0.1 + i * 0.05), 0.3)
    return table, card


def _stamp(card):
    """«MOSTRA» de banda a banda."""
    words_layer = Layer(900, 260)
    words_layer.text(450, 200, "MOSTRA", 236, PAPER, "title", "ms", spacing=10)
    card.put(words_layer, CARD_W / 2, CARD_H / 2 + 24, angle=-16, a=0.3)


def _laid(table, card, angle) -> Layer:
    table.shadow(card, 612, 418, 0.45, 15, angle=angle)
    table.put(card, 600, 400, angle=angle)
    return table


def card_front(key):
    name, level, year, number, tones = HOLDERS[key]
    table, card = _card(tones, key)
    card.text(60, 92, "Agència de prova", 46, PAPER, "title")
    card.text(60, 126, "Targeta de certificació inventada", 24, LLAUTO, "strong")
    card.fill(rect(742, 60, 210, 250, 14), light(tones[0], 0.7), 0.9)  # on aniria la foto, una màscara
    card.put(mask(170, mix(tones[0], "#63B4C2", 0.4)), 847, 176)
    card.text(847, 286, "sense foto", 22, tones[1], "strong", "ms")
    _stamp(card)
    card.text(60, 292, level, 50, PAPER, "title")
    for i, (key_word, value) in enumerate((("Nom", name), ("Any", year), ("Número", number))):
        x = 60 + (0, 430, 590)[i]
        card.text(x, 486, key_word, 23, light(tones[0], 0.75), "text")
        card.text(x, 528, value, 36 if i < 2 else 31, PAPER, "strong" if i < 2 else "mono")
    card.text(60, 588, "MOSTRA · no acredita cap titulació", 24, LLAUTO, "strong")
    return _laid(table, card, -3)


def card_back(key):
    name, _level, _year, number, tones = HOLDERS[key]
    table, card = _card(tones, f"{key}b")
    card.fill(rect(4, 62, CARD_W - 8, 92), "#0A0F14")
    card.fill(rect(60, 196, 560, 78, 5), PAPER)
    for i in range(7):
        card.line([(64, 204 + i * 11), (616, 204 + i * 11)], 2, "#C5CDCA")
    _stamp(card)
    card.text(78, 250, name, 34, "#1F4F8A", "text")
    for i, line in enumerate(("Centre: centre de prova", "Instrucció: instructor de prova", "Targeta feta per a la demostració de la plataforma.", "Cap agència no l’ha emesa i no serveix per bussejar.")):
        card.text(60, 340 + i * 42, line, 27, PAPER, "strong" if i > 1 else "text")
    card.text(60, 582, number, 30, LLAUTO, "mono")
    for i in range(44):  # un codi de barres que no diu res
        width = (2, 4, 7, 3)[(i * 7 + len(name)) % 4]
        card.fill(rect(660 + i * 6.6, 510, width, 74), PAPER, 0.9)
    return _laid(table, card, 2)


CARDS = {
    f"carnet-{key}-{side}": (lambda key=key, draw=draw: draw(key))
    for key in HOLDERS
    for side, draw in (("davant", card_front), ("darrere", card_back))
}
