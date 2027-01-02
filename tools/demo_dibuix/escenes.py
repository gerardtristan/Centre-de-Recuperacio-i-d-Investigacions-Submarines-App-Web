# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""Escenes: residus i neteges, piscina, aula, material i projectes de medi ambient."""

import math

from .base import (
    ABISME,
    CASC,
    LLAUTO,
    PAPER,
    PISSARRA,
    POSIDONIA,
    Layer,
    blob,
    dark,
    ellipse,
    light,
    linear,
    radial,
    rect,
    smooth,
)
from .especies import COOL, CORAL, WARM, far_rock, near_rock
from .exterior import (
    SKY,
    beach,
    buoy,
    dive_boat,
    hills,
    planks,
    sea,
    sky,
    wake,
)
from .fauna import (
    anemone,
    cuttlefish,
    hermit,
    jellyfish,
    nudibranch,
    octopus,
    starfish,
    urchin,
)
from .fons import (
    H,
    W,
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
    STEEL,
    bcd,
    boots,
    bucket,
    can,
    cigarette,
    compass,
    compressor,
    computer,
    crate,
    cup,
    fins,
    glass_bottle,
    glove,
    knife,
    lift_bag,
    light_cable,
    mask,
    metal,
    net,
    pet_bottle,
    plastic_bag,
    regulator,
    rope,
    sack,
    scale,
    shade,
    snorkel,
    tank,
    torch,
    tyre,
    weights,
    wetsuit,
)
from .peixos import fish

# --- Fons d'estudi --------------------------------------------------------------------------------


def studio(wall="#CFE0DE", floor="#9DB8B8", y=560, seed=1, spot=(0.5, 0.4)) -> Layer:
    """Una paret llisa i una taula, amb la llum d'un focus."""
    layer = Layer(W, H)
    layer.fill(rect(-2, -2, W + 4, y + 4), radial((0, light(wall, 0.45)), (0.55, wall), (1, dark(wall, 0.3)), cx=spot[0], cy=spot[1], r=0.72))
    layer.fill(rect(-2, y, W + 4, H - y + 4), linear(dark(floor, 0.12), light(floor, 0.16)))
    layer.fill(rect(-2, y - 1, W + 4, 26), dark(floor, 0.4), 0.3, blur=9)
    layer.texture(f"estudi{seed}", 90, 0.1, 3)
    return layer


def workbench(wall="#3A4B56", tone="#A57F58", y=540, seed=1) -> Layer:
    """Un banc de taller de fusta contra una paret fosca."""
    layer = Layer(W, H)
    layer.fill(rect(-2, -2, W + 4, y + 4), radial((0, light(wall, 0.28)), (1, dark(wall, 0.45)), cy=0.3, r=0.75))
    layer.texture(f"paret{seed}", 60, 0.14, 4)
    planks(layer, y, tone=tone, seed=seed)
    layer.fill(rect(-2, y - 2, W + 4, 20), "#06121A", 0.4, blur=8)
    return layer


def pegboard(tone="#DAD2BF", seed=1, x=70, y=40, w=1060, h=620) -> Layer:
    """Un plafó foradat per penjar-hi el material."""
    layer = studio("#8FA6AC", "#6D868C", 720, seed)
    layer.fill(rect(x + 10, y + 16, w, h, 12), "#06121A", 0.35, blur=12)
    layer.fill(rect(x, y, w, h, 12), linear(light(tone, 0.25), dark(tone, 0.08)))
    layer.line([*rect(x + 5, y + 5, w - 10, h - 10, 9), (x + w - 14, y + 5)], 5, dark(tone, 0.35), 0.6, caps=False)
    for i in range(int(w / 34)):
        for j in range(int(h / 34)):
            layer.dot(x + 26 + i * 34, y + 26 + j * 34, 3.1, dark(tone, 0.55), 0.75)
    return layer


def hook(layer, x, y):
    layer.line([(x, y - 12), (x, y), (x + 7, y + 7), (x + 13, y)], 5, "#5B6C75", curve=True)


def paper(layer, x, y, w, h, angle=0, lines=0, title=None, tone=PAPER, ink=CASC, r=4):
    """Un full, amb ombra, títol i ratlles."""
    page = Layer(w + 20, h + 20, k=layer.k)
    page.fill(rect(10, 10, w, h, r), linear(light(tone, 0.3), tone, dark(tone, 0.06)))
    if title:
        page.text(10 + w * 0.08, 10 + h * 0.11, title, h * 0.062, ink, "title")
        page.fill(rect(10 + w * 0.08, 10 + h * 0.135, w * 0.84, 1.6), POSIDONIA)
    rng = rng_of(f"{title}{x}")
    for i in range(lines):
        page.fill(rect(10 + w * 0.08, 10 + h * (0.2 + i * 0.72 / max(1, lines)), w * 0.84 * rng.uniform(0.6, 1), h * 0.011, 1), "#7F9196", 0.75)
    layer.shadow(page, x + 7, y + 10, 0.4, 8, angle=angle)
    layer.put(page, x, y, angle=angle)


# --- Residus i neteges ---------------------------------------------------------------------------


def quay(seed="moll", palette="serena", y=440) -> Layer:
    """El moll de la seu, amb el mar al darrere."""
    layer = sky(palette, 300, (960, 90), 0.7, seed)
    hills(layer, 304, [(-60, 262), (220, 236), (480, 304)], "#7C8F74", seed, haze=(SKY[palette][1], 0.5))
    sea(layer, 300, palette, 960, seed, bottom=y + 10)
    layer.fill(rect(-5, y, W + 10, H - y + 5), linear("#B7B3A6", "#99958A", "#7D7A72"))
    with layer.clip(rect(-5, y, W + 10, H - y + 5)) as inner:
        inner.texture(f"{seed}terra", 9, 0.25, 3)
    layer.fill(rect(-5, y, W + 10, 26), linear("#DCD8CB", "#B7B3A6"))
    for x in (-60, 260, 590, 930):
        layer.line([(x + 60, y + 26), (x - 20 + (x - 600) * 0.35, H)], 2.4, "#5B5952", 0.5)
    layer.line([(-5, 590), (W + 5, 590)], 2, "#5B5952", 0.4)
    return layer


def residus_balanca():
    layer = quay("bal")
    shade(layer, 610, 718, 290, 22)
    layer.put(scale(620, "46,50"), 620, 470)
    layer.put(sack(330, "#3E7F92", seed=1), 590, 470)
    layer.put(sack(260, "#2D8276", seed=2), 480, 510, angle=9)
    for x, y, piece, a in ((170, 640, crate(270, "#F0A52C"), 0), (1040, 660, bucket(220), 0)):
        shade(layer, x, y + 80, 120, 12)
        layer.put(piece, x, y, angle=a)
    layer.put(pet_bottle(150), 130, 540, angle=-22)
    layer.put(pet_bottle(140, "#9CC9B0", "#C9483A"), 210, 545, angle=18)
    near = crate(270, "#F0A52C")
    layer.put(near, 170, 640)
    return layer


def residus_ampolles():
    layer = workbench("#6F8F92", "#C09A6E", 590, "amp")
    tones = (("#8FC4CF", "#2C6E8F"), ("#A7D3BE", "#01614B"), ("#C9DDE2", "#C9483A"), ("#8FB6D6", "#F5C43A"),
             ("#B6D9D2", "#33454F"), ("#CFE3D0", "#2C6E8F"), ("#9CC9D6", "#D9662F"))
    for i, (tone, cap) in enumerate(tones):
        size = (430, 360, 470, 390, 440, 350, 410)[i]
        x = 130 + i * 157
        shade(layer, x, 662, 74, 12, 0.4)
        layer.put(pet_bottle(size, tone, cap), x, 662 - size * 0.47, angle=(0, 2, 0, -2, 0, 1, 0)[i])
    return layer


def residus_bossa():
    """Una bossa a la deriva, tan semblant a una medusa."""
    layer = water("blava", (0.6, -0.08), 0.75, "bossa")
    surface(layer, 150, "blava", "bossa")
    layer.put(plastic_bag(470, seed=2), 770, 390, angle=-14)
    layer.put(jellyfish(300), 300, 470, angle=10, haze=("#3391AE", 0.15))
    layer.put(jellyfish(160), 130, 210, angle=-12, haze=("#3391AE", 0.5))
    layer.put(plastic_bag(150, seed=5), 1080, 660, angle=40, haze=("#155A7A", 0.45))
    shoal(layer, "oblada", 12, 500, 680, 260, 50, (40, 66), ("#155A7A", 0.25), seed="bossa")
    particles(layer, "bossa", 120)
    return layer


def residus_xarxa():
    layer = water("fonda", (0.3, -0.1), 0.5, "xar")
    line = near_rock(layer, "xar1", [(-60, 560), (260, 470), (560, 400), (860, 480), (1260, 600)], "#7C6A5E", "#14222C", CORAL)
    reef_life(layer, line, "xar", 16, (50, 110), kinds=("massa", "esponja", "alga"))
    layer.put(gorgonian(260, "#A3182A", 91, "#E4605A"), 960, 420, angle=8)
    drape = smooth([(250, 440), (400, 350), (580, 340), (760, 390), (860, 480), (900, 640), (800, 770), (620, 740), (430, 790), (270, 700), (210, 560)])
    net(layer, drape, "xar", 32, "#4F9A7E", 2.8)
    rope(layer, [(232, 470), (400, 346), (590, 334), (770, 384), (872, 480), (930, 560)], 12, "#D9A441")
    for x, y in ((330, 388), (470, 338), (610, 334), (750, 374), (850, 452)):  # suros
        layer.fill(ellipse(x, y, 19, 13, -18 if x < 560 else 24), linear("#E8875A", "#A8402E"))
    layer.put(fish("serra", 190), 520, 600, angle=-12, haze=("#0E3853", 0.1))
    net(layer, smooth([(380, 540), (520, 500), (680, 550), (660, 680), (500, 700), (390, 650)]), "xar2", 30, "#4F9A7E", 2.4)
    layer.put(diver(300, "#0A2434", 1), 820, 180)
    bubbles(layer, 688, 165, 12, 150, 9, 3)
    particles(layer, "xar", 110)
    return layer


def residus_pneumatic():
    layer = water("verda", (0.4, -0.08), 0.5, "pneu")
    sand(layer, 500, "#CBC79C", "#7A9680", "pneu", 0.4)
    far_rock(layer, "verda", "pneu", [(-60, 480), (160, 460), (340, 560), (440, 860)], 0.5)
    shade(layer, 650, 740, 330, 24, 0.5)
    layer.put(tyre(700), 650, 520, angle=-3)
    layer.put(octopus(300, "#B4562F", 5), 690, 440)
    for x, y, size, a in ((370, 360, 170, 8), (1010, 300, 150, -6)):
        layer.put(fish("serra" if x < 600 else "fadri", size), x, y, angle=a, flip=x < 600)
    posidonia(layer, -20, 240, 840, 210, "pneu", 0.35, 0.3)
    particles(layer, "pneu", 90)
    return layer


def residus_cordes():
    layer = workbench("#2F4450", "#8F6E4C", 250, "cor")
    rng = rng_of("cordes")
    for i, (tone, w) in enumerate((("#3E7F92", 20), ("#F0A52C", 17), ("#4F9A7E", 15), ("#D9D2BD", 18), ("#C9483A", 13))):
        points, cx, cy = [], 400 + i * 100, 510 + (i % 2) * 50
        for j in range(19):
            a, r = j * 1.05 + i, 190 - j * 6.5
            points.append((cx + r * 1.35 * math.cos(a) + rng.uniform(-24, 24), cy + r * 0.72 * math.sin(a) + rng.uniform(-18, 18)))
        points.insert(0, (cx - 470 + i * 90, 760 if i % 2 else 330))
        rope(layer, points, w, tone)
    layer.put(knife(300), 1010, 700, angle=14)
    return layer


def residus_platja():
    layer = sky("serena", 300, (240, 90), 0.8, "pla")
    sea(layer, 296, "serena", 240, "pla", bottom=480)
    beach(layer, 460, "pla", slope=24)
    for i, (x, y, size, tone) in enumerate(((300, 560, 220, "#3E7F92"), (470, 580, 240, "#2D8276"), (640, 560, 220, "#3E7F92"),
                                            (390, 650, 260, "#253745"), (570, 660, 270, "#2D8276"), (770, 640, 260, "#3E7F92"))):
        shade(layer, x + 8, y + size * 0.47, size * 0.42, 15, 0.4, "#5A4A2C")
        layer.put(sack(size, tone, seed=i), x, y, flip=i % 2 == 0)
    shade(layer, 1010, 726, 150, 14, 0.4, "#5A4A2C")
    layer.put(tyre(290), 1010, 640, angle=6)
    shade(layer, 120, 730, 70, 10, 0.4, "#5A4A2C")
    layer.put(bucket(170, "#F0A52C"), 120, 655)
    return layer


def residus_classificacio():
    """Quatre caixes, una per material."""
    layer = quay("cla", "dia", 380)
    data = (("PLÀSTIC", "#F0A52C"), ("METALL", "#8D9A9D"), ("VIDRE", "#2D8276"), ("XARXES", "#2C6E8F"))
    for i, (_name, tone) in enumerate(data):
        x = 165 + i * 290
        shade(layer, x, 718, 140, 16)
        if i == 0:
            for dx, a, t in ((-70, -14, "#8FC4CF"), (-20, 4, "#A7D3BE"), (34, 14, "#C9DDE2"), (76, 26, "#8FB6D6")):
                layer.put(pet_bottle(230, t, "#2C6E8F" if dx % 3 else "#C9483A"), x + dx, 500, angle=-a)
        elif i == 1:
            for dx, a, t in ((-68, -18, "#A8402E"), (-8, 6, "#8D9A9D"), (54, 24, "#2C6E8F"), (20, -40, "#C9953A")):
                layer.put(can(150, t), x + dx, 528, angle=-a)
        elif i == 2:
            for dx, a, t in ((-64, -12, "#2F6B45"), (-10, 3, "#7A4A2E"), (46, 12, "#3F7F6B"), (84, 24, "#9CC9B0")):
                layer.put(glass_bottle(240, t), x + dx, 490, angle=-a)
        else:
            pile = smooth([(x - 104, 560), (x - 70, 476), (x, 448), (x + 72, 480), (x + 108, 560), (x, 600)])
            layer.fill(pile, "#1E4A44", 0.8)
            net(layer, pile, "cla", 20, "#4F9A7E", 2.6)
            rope(layer, [(x - 90, 560), (x - 40, 480), (x + 40, 530), (x + 84, 490)], 10, "#D9A441")
        layer.put(crate(290, tone), x, 620)
        layer.fill(rect(x - 62, 640, 124, 38, 5), PAPER)
        layer.text(x, 667, data[i][0], 25, ABISME, "title", "ms")
    return layer


def residus_vidre():
    layer = water("turquesa", (0.3, -0.05), 0.6, "vid")
    surface(layer, 120, "turquesa", "vid")
    sand(layer, 430, "#DAD9B4", "#8BB09C", "vid", 0.65)
    for x, y, size, a, t in ((330, 620, 380, 78, "#2F6B45"), (640, 560, 300, -62, "#7A4A2E"), (900, 660, 400, 97, "#4F9A7E"),
                             (1080, 520, 220, 40, "#2F6B45")):
        shade(layer, x, y + 42, size * 0.42, 15, 0.4, "#35594E")
        layer.put(glass_bottle(size, t), x, y, angle=a)
    layer.put(hermit(170), 560, 690)
    layer.put(fish("donzella", 200), 250, 360, angle=-5, flip=True)
    layer.put(starfish(110, seed=12), 760, 720)
    particles(layer, "vid", 50)
    return layer


def residus_llaunes():
    layer = water("verda", (0.7, -0.08), 0.45, "lln")
    sand(layer, 420, "#CBC79C", "#7A9680", "lln", 0.35)
    line = near_rock(layer, "lln1", [(-60, 430), (160, 480), (320, 620), (420, 860)], "#8A8068", "#20403F", COOL)
    reef_life(layer, line, "lln", 9, (50, 110), kinds=("alga", "massa", "groga"))
    for x, y, size, a, t in ((640, 600, 330, 74, "#A8402E"), (940, 540, 250, -58, "#2C6E8F"), (1040, 700, 270, 88, "#8D9A9D"), (480, 470, 150, 30, "#C9953A")):
        shade(layer, x, y + size * 0.27, size * 0.42, 14, 0.45, "#35493A")
        layer.put(can(size, t), x, y, angle=a)
    layer.put(hermit(230), 800, 700, flip=True)
    particles(layer, "lln", 100)
    return layer


def residus_filtres():
    """Un pot ple de filtres de cigarreta."""
    layer = studio("#D6DDD3", "#B9AE93", 560, "fil")
    shade(layer, 560, 708, 220, 20)
    jar = [(400, 236), (720, 236), (736, 290), (736, 660), (712, 704), (408, 704), (384, 660), (384, 290)]
    with layer.clip(smooth(jar, n=5)) as inner:
        inner.fill(rect(370, 220, 380, 500), "#DCE9E7", 0.55)
        rng = rng_of("filtres")
        for i in range(330):
            y = 700 - i * 1.05 + rng.uniform(-9, 9)
            inner.put(cigarette(rng.choice([74, 82, 90]), i % 7), rng.uniform(392, 728), y, angle=rng.uniform(0, 360))
    glass = layer.like()
    glass.fill(smooth(jar, n=5), linear((0, "#9CC3CC"), (0.1, "#FFFFFF"), (0.25, "#CFE3E2"), (0.85, "#FFFFFF"), (1, "#8FB0B3"), angle=0), 0.24)
    glass.fill(rect(414, 300, 15, 360, 8), "#FFFFFF", 0.7, blur=2)
    glass.volume(8, up=0.3, down=0.3)
    layer.over(glass)
    layer.fill(rect(392, 180, 336, 62, 10), metal("#B9C3C4"))
    for x in range(404, 722, 15):
        layer.line([(x, 186), (x, 238)], 2, "#6D7C80", 0.5)
    layer.fill(rect(450, 430, 220, 92, 6), PAPER)
    layer.text(560, 470, "Filtres", 34, ABISME, "title", "ms")
    layer.text(560, 504, "una matinal de neteja", 18, CASC, "text", "ms")
    for x, y, a, n in ((830, 660, 24, 1), (930, 700, -12, 2), (880, 610, 70, 3), (220, 690, 18, 4), (290, 640, -40, 5), (1010, 640, 8, 6)):
        shade(layer, x, y + 12, 44, 5, 0.3)
        layer.put(cigarette(112, n), x, y, angle=a)
    return layer


def residus_gots():
    layer = Layer(W, H)
    layer.im.alpha_composite(beach_ground("got").im)
    rng = rng_of("gots")
    for x, y, size, a, t in ((330, 420, 330, 62, "#F4F5F2"), (700, 330, 300, -35, "#E8DCC4"), (880, 590, 340, 98, "#F4F5F2")):
        shade(layer, x + 10, y + size * 0.3, size * 0.42, 20, 0.4, "#5A4A2C")
        layer.put(cup(size, t), x, y, angle=a)
    for x, y, r, t in ((560, 610, 52, "#FAFBF8"), (190, 650, 46, "#33454F"), (1040, 300, 48, "#FAFBF8")):  # tapes
        shade(layer, x + 5, y + 10, r, 12, 0.35, "#5A4A2C")
        layer.fill(ellipse(x, y, r, r * 0.78), linear(light(t, 0.2), dark(t, 0.15)))
        layer.line(ellipse(x, y, r * 0.8, r * 0.6) + [(x + r * 0.8, y)], 3, dark(t, 0.35), 0.6, caps=False)
        layer.fill(ellipse(x - r * 0.3, y, 8, 4), dark(t, 0.6))
    for _ in range(7):  # palletes
        x, y, a = rng.uniform(90, 1110), rng.uniform(140, 740), rng.uniform(0, math.pi)
        d = (64 * math.cos(a), 64 * math.sin(a))
        layer.line([(x - d[0] + 4, y - d[1] + 7), (x + d[0] + 4, y + d[1] + 7)], 9, "#5A4A2C", 0.35, blur=3)
        layer.line([(x - d[0], y - d[1]), (x + d[0], y + d[1])], 9, rng.choice(["#C9483A", "#2C6E8F", "#F5C43A", "#FAFBF8"]))
    return layer


def beach_ground(seed, tone="#E4D3A8") -> Layer:
    """Sorra vista de dalt, amb petxines i pedretes."""
    layer, rng = Layer(W, H), rng_of(f"sorra{seed}")
    layer.fill(rect(-2, -2, W + 4, H + 4), linear(light(tone, 0.12), tone, dark(tone, 0.1), angle=60))
    layer.texture(f"{seed}a", 60, 0.45, 4)
    layer.texture(f"{seed}b", 5, 0.3, 2)
    for _ in range(60):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(3, 11)
        layer.fill(ellipse(x + 2, y + 3, r, r * 0.7), "#5A4A2C", 0.3, blur=1.5)
        layer.fill(blob(rng, x, y, r, r * 0.72, 0.12, 7), rng.choice(["#C7B48A", "#F6EDD8", "#A38D6D", "#8B8674", "#D9A892"]))
    return layer


def residus_fil():
    """Fil de pescar enredat a una gorgònia."""
    layer = water("fonda", (0.25, -0.1), 0.5, "fil")
    line = near_rock(layer, "fil1", [(-60, 660), (400, 700), (800, 680), (1260, 560)], "#6B5B55", "#13212B", CORAL)
    layer.put(gorgonian(660, "#E0A52C", 93, "#FBE9A8"), 560, 390, angle=3)
    for path in ([(200, -20), (380, 260), (560, 230), (720, 330), (610, 430), (430, 370), (520, 540), (760, 520), (900, 640)],
                 [(1000, -20), (820, 190), (660, 200), (500, 320), (640, 500), (780, 400), (700, 260)]):
        layer.line(smooth(path, False, 16), 2.6, "#E9F6F1", 0.85, caps=False)
    layer.fill(ellipse(905, 656, 15, 24), linear("#B4BEC0", "#4A555A"))
    layer.line([(700, 262), (706, 300), (722, 314), (738, 300), (734, 286)], 4, "#DCE3E2", curve=True)
    layer.put(diver(340, "#0A2434", 1), 1000, 400, angle=-8)
    bubbles(layer, 852, 384, 13, 220, 9, 6)
    reef_life(layer, line, "fil", 14, (50, 110), kinds=("massa", "esponja", "alga"))
    particles(layer, "fil", 110)
    return layer


def residus_globus():
    """Un globus d'elevació puja una xarxa plena."""
    layer = water("blava", (0.5, -0.05), 0.85, "glo")
    surface(layer, 150, "blava", "glo")
    far_rock(layer, "blava", "glo", [(-60, 640), (200, 600), (500, 700), (800, 690), (1260, 600)], 0.5)
    layer.put(lift_bag(360), 600, 230)
    load = smooth([(600, 410), (690, 470), (730, 560), (690, 650), (600, 680), (510, 650), (470, 560), (512, 470)])
    with layer.clip(load) as inner:
        inner.fill(load, linear("#33535A", "#12272F"))
        inner.put(tyre(190), 590, 610, angle=20)
        inner.put(pet_bottle(130), 560, 520, angle=40)
        inner.put(can(90), 650, 540, angle=-30)
    net(layer, load, "glo", 24, "#D9A441", 2.8)
    for d in (-60, 0, 60):
        layer.line([(600, 396), (600 + d, 470)], 4, "#D9A441")
    for x, y, pose, flip in ((280, 480, 1, 1), (930, 430, 0, 0)):
        layer.put(diver(330, "#0B3145", pose), x, y, flip=flip, angle=10 if flip else -10)
        bubbles(layer, x + (140 if flip else -148), y - 40, 12, 230, 9, x)
    particles(layer, "glo", 80)
    return layer


def residus_eines():
    layer = quay("ein", "mati", 360)
    shade(layer, 330, 700, 170, 20)
    layer.put(bucket(390), 330, 510)
    layer.put(glove(290, "#F0A52C"), 640, 610, angle=-24)
    layer.put(glove(290, "#F0A52C"), 790, 640, angle=18, flip=True)
    # Pinces recollidores
    layer.line([(880, 740), (1090, 300)], 15, "#06121A", 0.3, blur=8, caps=False)
    layer.line([(870, 720), (1080, 280)], 13, "#2C6E8F")
    layer.line([(874, 712), (1076, 284)], 3, "#8FC4CF", 0.8)
    layer.line([(870, 720), (846, 742), (840, 776)], 9, "#33454F", curve=True)
    layer.line([(870, 720), (880, 750), (864, 780)], 9, "#33454F", curve=True)
    layer.fill(smooth([(1066, 290), (1078, 244), (1120, 226), (1130, 252), (1104, 300)]), linear("#F5C43A", "#C98A35"))
    layer.put(sack(260, "#2D8276", seed=8), 1040, 620)
    return layer


def residus_full():
    """El full de recompte d'una neteja, amb les barres de cada material."""
    layer = workbench("#3A4B56", "#B58E63", -10, "ful")
    rows = (("Plàstic", 2.21, "#F0A52C"), ("Metall", 0.67, "#8D9A9D"), ("Vidre", 0.58, "#2D8276"), ("Xarxes i cordes", 0.50, "#2C6E8F"), ("Altres", 0.25, "#A3454B"))
    board = Layer(760, 820)
    board.fill(rect(20, 20, 720, 780, 14), linear("#7C5A3C", "#5E4128"))
    board.fill(rect(50, 70, 660, 710, 4), PAPER)
    board.fill(rect(290, 6, 180, 74, 10), metal(STEEL, 90))
    board.text(90, 138, "Neteja de fons", 46, ABISME, "title")
    board.text(90, 176, "Platja del Fòrum · 17 de maig de 2025", 24, CASC, "text")
    board.fill(rect(90, 196, 580, 3), POSIDONIA)
    for i, (name, kilos, tone) in enumerate(rows):
        y = 246 + i * 78
        board.text(90, y, name, 25, ABISME, "strong")
        board.fill(rect(90, y + 12, 460, 24, 4), "#DDE2DF")
        board.fill(rect(90, y + 12, 460 * kilos / 2.4, 24, 4), tone)
        board.text(670, y + 33, f"{kilos:.2f}".replace(".", ",") + " kg", 25, ABISME, "mono", "rs")
    board.fill(rect(90, 642, 580, 2), PISSARRA)
    board.text(90, 690, "Total", 34, ABISME, "title")
    board.text(670, 692, "4,21 kg", 36, POSIDONIA, "mono", "rs")
    board.text(90, 740, "Pesat a la seu en acabar la neteja", 21, CASC, "text")
    layer.shadow(board, 520, 420, 0.5, 14, angle=4)
    layer.put(board, 505, 402, angle=4)
    for d in (0, 1):
        layer.line([(960 + d * 2, 250 + d), (1060 + d * 2, 560 + d)], 17 - d * 11, ("#F5C43A", "#FBE9A8")[d])
    layer.fill([(1052, 556), (1068, 552), (1070, 590)], "#E8D5AE")
    layer.put(glove(250, "#2C6E8F"), 1060, 690, angle=70)
    layer.put(can(120, "#A8402E"), 1010, 130, angle=40)
    return layer


def residus_micro():
    """Microplàstics en un sedàs."""
    layer = beach_ground("mic", "#DCCBA0")
    rng = rng_of("micro")
    layer.fill(ellipse(612, 440, 344, 330), "#5A4A2C", 0.5, blur=22)
    layer.fill(ellipse(600, 410, 336, 322), linear("#DCE3E2", "#8D9A9D"))
    layer.fill(ellipse(600, 410, 306, 293), "#F1EEE2")
    with layer.clip(ellipse(600, 410, 304, 291)) as inner:
        for i in range(-22, 23):
            inner.line([(600 + i * 14, 100), (600 + i * 14, 720)], 1.3, "#8D9A9D", 0.55)
            inner.line([(280, 410 + i * 14), (920, 410 + i * 14)], 1.3, "#8D9A9D", 0.55)
        for _ in range(250):
            a, d = rng.uniform(0, 6.3), 292 * math.sqrt(rng.random())
            x, y, r = 600 + d * math.cos(a), 410 + d * 0.95 * math.sin(a), rng.uniform(4, 15)
            tone = rng.choice(["#C9483A", "#2C6E8F", "#F5C43A", "#2D8276", "#FAFBF8", "#63B4C2", "#E8875A", "#7C3B63"])
            bit = Layer(r * 3, r * 3)
            if rng.random() < 0.35:
                bit.fill(ellipse(r * 1.5, r * 1.5, r * 0.62), tone)
            else:
                bit.fill([(r * 1.5 + r * f * math.cos(t), r * 1.5 + r * f * math.sin(t)) for t, f in
                          ((0.2, rng.uniform(0.6, 1)), (1.9, rng.uniform(0.6, 1)), (3.3, rng.uniform(0.6, 1)), (4.9, rng.uniform(0.5, 1)))], tone)
            bit.volume(3, up=0.45, down=0.4)
            inner.shadow(bit, x + 2, y + 4, 0.35, 2)
            inner.put(bit, x, y)
    layer.line(ellipse(600, 410, 320, 307) + [(920, 410)], 24, "#B9C3C4", caps=False)
    layer.line(ellipse(600, 406, 328, 314, start=190, end=330), 7, "#FFFFFF", 0.7, blur=2)
    layer.line([(1000, 700), (1130, 560)], 11, "#5B6C75")
    layer.line([(1000, 700), (1118, 548)], 4, "#DCE3E2", 0.8)
    return layer


def residus_abans_despres():
    """El mateix fons, abans i després de la neteja."""
    def half(clean):
        layer = water("turquesa" if clean else "verda", (0.5, -0.05), 0.6, "ad")
        sand(layer, 470, "#DAD9B4" if clean else "#BDB88F", "#8BB09C" if clean else "#6F8872", "ad", 0.55 if clean else 0.15)
        posidonia(layer, -20, 1220, lambda x: 520 + 10 * math.sin(x / 70), 110, "ad", 0.5, 0.25, depth=("#3FB9BB" if clean else "#5FAE95", 0.3))
        return layer

    dirty, layer = half(False), half(True)
    for piece, x, y, a in ((tyre(260), 180, 640, -6), (pet_bottle(190), 380, 720, 76), (can(110), 470, 610, 40),
                           (plastic_bag(210), 320, 380, 24), (glass_bottle(190, "#7A4A2E"), 90, 480, -64), (cup(130), 520, 740, 80)):
        dirty.put(piece, x, y, angle=a)
    layer.put(starfish(120, seed=3), 800, 690)
    layer.put(octopus(260, seed=9), 1020, 600)
    shoal(layer, "sard", 7, 900, 290, 210, 90, (100, 150), ("#8FE0D2", 0.1), seed="ad")
    layer.put(fish("donzella", 170), 740, 480, angle=-6)
    edge = [(590, -10), (600, 260), (612, 520), (604, 810)]
    with layer.clip([(-10, -10), *edge, (-10, 810)]) as inner:
        inner.im.alpha_composite(dirty.im)
    layer.line(edge, 9, PAPER, caps=False)
    particles(layer, "ad", 60)
    for x, word, anchor in ((40, "Abans", "ls"), (1160, "Després", "rs")):
        layer.text(x, 76, word, 52, ABISME, "title", anchor)
    return layer


# --- Piscina ------------------------------------------------------------------------------------


def pool_room(seed="pis", wall="#DCEBEA", night=False) -> Layer:
    """La paret del recinte, amb els finestrals."""
    layer = Layer(W, H)
    layer.fill(rect(-2, -2, W + 4, 400), linear(light(wall, 0.3), wall, dark(wall, 0.1)))
    for i in range(6):
        x = 50 + i * 190
        pane = rect(x, 50, 150, 190, 4)
        layer.fill(rect(x - 7, 43, 164, 204, 6), "#8FA6AC")
        layer.fill(pane, linear(*(("#0A1826", "#1B3A52") if night else ("#9CCFE0", "#E3F1EC"))))
        layer.line([(x + 75, 50), (x + 75, 240)], 5, "#8FA6AC")
        if not night:
            layer.fill([(x + 12, 240), (x + 62, 50), (x + 92, 50), (x + 42, 240)], "#FFFFFF", 0.3)
    return layer


def lane_floats(layer, x0, y0, x1, y1, n=34):
    """Una surera en perspectiva."""
    for i in range(n):
        f = (i / (n - 1)) ** 1.55
        x, y, size = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, 2.6 + 15 * f
        tone = "#C9483A" if i % 6 < 3 else "#FAFBF8"
        layer.fill(ellipse(x + size * 0.1, y + size * 0.5, size, size * 0.5), "#0B3A4A", 0.3, blur=2)
        layer.fill(ellipse(x, y, size, size * 0.66), linear(light(tone, 0.3), tone, dark(tone, 0.35)))


def pool_water(layer, y, seed="aigua", tones=("#BFEAF0", "#5CC3D6", "#1E8FB0"), bottom=H):
    with layer.clip(rect(-5, y, W + 10, bottom - y + 5)) as inner:
        inner.fill(rect(-5, y, W + 10, bottom - y + 5), linear(*tones))
        caustics(inner, y, 0.55, seed, "#F4FFFF")
        rng = rng_of(seed)
        for _ in range(150):
            f = rng.random() ** 0.8
            wy = y + f * (bottom - y)
            inner.line(smooth([(x := rng.uniform(-60, W), wy), (x + 20 + 60 * f, wy - 1 - 5 * f), (x + 50 + 130 * f, wy)], False, 5),
                       [0.4, 0.8 + 3.5 * f, 0.4], rng.choice(["#FFFFFF", "#15738F"]), 0.35)


def piscina_carrils():
    layer = pool_room("car")
    layer.fill(rect(-5, 330, W + 10, 60), linear("#F4F5F2", "#C9D6D6"))
    pool_water(layer, 380, "car")
    for x in range(-500, 1800, 260):  # línies del fons
        layer.line([(600 + (x - 600) * 0.34, 384), (x, 830)], [7, 34], "#0F5670", 0.42, blur=2)
    for x0, x1 in ((330, -420), (510, 290), (690, 910), (870, 1620)):
        lane_floats(layer, x0, 388, x1, 830)
    for i in range(5):  # pòdiums
        x = 300 + i * 150
        layer.fill([(x - 24, 344), (x + 24, 344), (x + 30, 376), (x - 30, 376)], linear("#FFFFFF", "#9DB8BC"))
        layer.fill(rect(x - 27, 336, 54, 10, 2), "#01614B")
        layer.text(x, 369, str(i + 1), 21, ABISME, "title", "ms")
    return layer


def pool_under(seed="sub", deep=560) -> Layer:
    """Dins de la piscina: paret de rajoles, terra i carrils."""
    layer = Layer(W, H)
    layer.fill(rect(-2, -2, W + 4, H + 4), linear("#D5F3F5", "#7FD0DE", "#3FA6C2"))
    for x in range(-40, W + 60, 40):
        layer.line([(x, 60), (x, deep)], 1.5, "#FFFFFF", 0.4)
    for y in range(80, deep, 40):
        layer.line([(0, y), (W, y)], 1.5, "#FFFFFF", 0.4)
    layer.fill(rect(-2, deep, W + 4, H - deep + 4), linear("#8FD6E0", "#4FB0C8"))
    for i in range(-16, 17):
        layer.line([(600 + i * 62, deep), (600 + i * 190, H + 10)], 1.6, "#FFFFFF", 0.5)
    y, step = deep, 16
    while y < H:
        layer.line([(0, y), (W, y)], 1.6, "#FFFFFF", 0.5)
        y, step = y + step, step * 1.45
    for i in (-2, 0, 2):
        layer.fill([(600 + i * 180 - 15, deep), (600 + i * 180 + 15, deep), (600 + i * 520 + 44, H + 5), (600 + i * 520 - 44, H + 5)], "#14506B", 0.75)
        layer.fill([(600 + i * 180 - 15, 300), (600 + i * 180 + 15, 300), (600 + i * 180 + 15, deep), (600 + i * 180 - 15, deep)], "#14506B", 0.55)
    caustics(layer, 300, 0.5, seed, "#FFFFFF")
    light_rays(layer, 620, -240, "#FFFFFF", 0.35, seed, 40)
    surface(layer, 130, "turquesa", seed)
    return layer


def piscina_submarina():
    layer = pool_under("sub")
    for x, y, pose, flip, size in ((400, 330, 0, 0, 360), (830, 440, 1, 0, 400)):
        layer.fill(ellipse(x, 690, size * 0.4, 16), "#14506B", 0.35, blur=10)
        layer.put(diver(size, "#123A4C", pose, rim="#CFF3F5"), x, y, flip=flip)
        bubbles(layer, x - size * 0.44, y - 20, 14, 270, 10, x)
    return layer


def piscina_anelles():
    """L'exercici d'equilibri: passar per dins de les anelles."""
    layer = pool_under("ane", 600)
    spots = ((330, 380, "#F5C43A"), (640, 420, "#D9482E"), (950, 370, "#2D8276"))
    for x, y, tone in spots:
        layer.line([(x, y + 118), (x, 690)], 3, "#33454F")
        layer.fill(rect(x - 24, 682, 48, 24, 4), linear("#5B6C75", "#26323A"))
        layer.line(ellipse(x, y, 56, 120, start=90, end=270), 15, dark(tone, 0.3), caps=False)
    layer.put(diver(360, "#123A4C", 0, rim="#CFF3F5"), 650, 420)
    bubbles(layer, 494, 400, 14, 280, 10, 2)
    for x, y, tone in spots:
        layer.line(ellipse(x, y, 56, 120, start=-90, end=90), 15, tone, caps=False)
        layer.line(ellipse(x - 3, y, 54, 117, start=-80, end=70), 4, light(tone, 0.5), 0.7, caps=False)
    return layer


def piscina_vora():
    layer = Layer(W, H)
    pool_water(layer, -5, "vor")
    edge = 430
    layer.fill(rect(-5, edge, W + 10, H - edge + 5), linear("#F7F5EC", "#DDD8C9"))
    for x in range(-700, 1900, 108):
        layer.line([(600 + (x - 600) * 0.72, edge + 44), (x, H)], 2.4, "#B9B3A2", 0.8)
    for y in (edge + 44, 550, 640, 752):
        layer.line([(0, y), (W, y)], 2.4, "#B9B3A2", 0.8)
    layer.fill(rect(-5, edge, W + 10, 44), linear("#2E8FA8", "#1B6A80"))
    for x in range(0, W, 58):
        layer.line([(x, edge), (x, edge + 44)], 2, "#8FD6E0", 0.7)
    layer.fill(rect(-5, edge - 26, W + 10, 28), "#0F5670", 0.35, blur=9)
    for piece, x, y, a, rx in ((tank(410), 210, 520, 0, 80), (fins(330, "#F0A52C"), 470, 610, 62, 140), (mask(250), 740, 660, -6, 110), (snorkel(290), 930, 570, -18, 60), (weights(290), 1050, 700, 0, 130)):
        shade(layer, x + 6, y + (200 if rx == 80 else 64 if rx > 100 else 120), rx, 13, 0.3)
        layer.put(piece, x, y, angle=a)
    return layer


def piscina_nit():
    layer = pool_room("nit", "#24404F", night=True)
    layer.fill(rect(-5, 330, W + 10, 60), linear("#4A6672", "#2A424D"))
    pool_water(layer, 380, "nit", ("#3FD0D8", "#1687A6", "#0A3A55"))
    for x in (180, 460, 740, 1020):
        glow = Layer(W, H)
        glow.fill(ellipse(x, 430, 130, 60), "#CFFAF2", 0.7, blur=34)
        glow.fill(ellipse(x, 412, 26, 11), "#FFFFFF", 1, blur=3)
        layer.screen(glow)
    for x0, x1 in ((360, -260), (600, 600), (840, 1460)):
        lane_floats(layer, x0, 388, x1, 830)
    for x, y, pose in ((390, 600, 0), (800, 690, 2)):
        layer.put(diver(260, "#062638", pose, rim="#3FD0D8"), x, y, a=0.72, blur=1.4)
    return layer


def piscina_escala():
    layer = Layer(W, H)
    pool_water(layer, -5, "esg", ("#8FDCE6", "#3FB3CC", "#14789A"))
    layer.fill([(-5, 610), (W + 5, 610), (W + 5, H + 5), (-5, H + 5)], linear("#F7F5EC", "#DDD8C9"))
    layer.fill(rect(-5, 610, W + 10, 40), linear("#2E8FA8", "#1B6A80"))
    for x in range(0, W, 58):
        layer.line([(x, 610), (x, 650)], 2, "#8FD6E0", 0.7)
    layer.fill(rect(-5, 582, W + 10, 30), "#0F5670", 0.35, blur=9)
    for x in (300, 470):  # baranes
        rail = smooth([(x, 380), (x, 560), (x, 640), (x, 712)], False)
        layer.line([(x + 12, 200), (x + 12, 600)], 16, "#0F5670", 0.25, blur=6)
        layer.line([(x, 150), *rail], 17, STEEL)
        layer.line([(x - 4, 156), (x - 4, 640)], 4, "#FFFFFF", 0.7)
    for y in (250, 340, 430, 520):
        layer.fill(rect(304, y, 166, 20, 4), linear("#F4F7F6", "#8D9A9D"), 0.85 if y < 400 else 1)
    layer.put(fins(330, "#D9482E"), 800, 690, angle=72)
    layer.put(mask(210, "#F0A52C"), 1060, 700, angle=10)
    for x, y, r in ((760, 260, 74), (930, 380, 60), (640, 420, 52)):
        layer.line(ellipse(x + 8, y + 14, r, r * 0.6) + [(x + 8 + r, y + 14)], 13, "#0F5670", 0.25, blur=5, caps=False)
        layer.line(ellipse(x, y, r, r * 0.6) + [(x + r, y)], 15, ("#F5C43A", "#D9482E", "#2D8276")[r % 3], caps=False)
    return layer


def piscina_zenital():
    """Vista de dalt: dos carrils i dos bussejadors al fons."""
    layer = Layer(W, H)
    pool_water(layer, -5, "zen", ("#A7E3EA", "#6FCEDC", "#4DB9CF"))
    for y in (150, 400, 650):
        layer.fill(rect(60, y - 17, 1080, 34), "#14506B", 0.5, blur=2)
        for x in (60, 1140):
            layer.fill(rect(x - 17, y - 60, 34, 120), "#14506B", 0.5, blur=2)
    for x, y, flip in ((430, 145, 0), (800, 398, 1)):
        layer.fill(ellipse(x + 30, y + 46, 150, 30), "#0F4A60", 0.35, blur=16)
        layer.put(diver(370, "#123A4C", 1 if flip else 2, rim="#CFF3F5"), x, y, flip=bool(flip), a=0.9)
    for y in (26, 275, 525, 774):
        for i in range(52):
            tone = "#C9483A" if i % 8 < 4 else "#FAFBF8"
            layer.fill(ellipse(i * 24, y + 5, 11, 7), "#0F5670", 0.25, blur=2)
            layer.fill(rect(i * 24 - 10, y - 7, 20, 14, 6), linear(light(tone, 0.3), dark(tone, 0.15)))
    return layer


def piscina_bateig():
    """Un bateig: qui comença i qui l'acompanya, al costat de la corda."""
    layer = pool_under("bat", 590)
    layer.line([(600, -10), (600, 640)], 5, "#F5C43A")
    layer.fill(rect(574, 630, 52, 34, 5), linear("#5B6C75", "#26323A"))
    for x, y, pose, flip, a in ((395, 400, 2, 1, 14), (840, 380, 1, 0, -12)):
        layer.put(diver(400, "#123A4C", pose, rim="#CFF3F5"), x, y, flip=bool(flip), angle=a)
        bubbles(layer, x + (176 if flip else -176), y - 50, 14, 260, 11, x)
    return layer


# --- Aula i cursos --------------------------------------------------------------------------------


def classroom(wall="#E6E2D4", floor="#A98B68", y=560, seed="aula") -> Layer:
    layer = studio(wall, floor, y, seed, (0.3, 0.2))
    layer.fill(rect(-2, y - 16, W + 4, 18), "#F4F1E7")
    return layer


def table_top(layer, y, tone="#B58E63"):
    layer.fill([(70, y), (1130, y), (1230, H + 10), (-30, H + 10)], linear(light(tone, 0.25), tone, dark(tone, 0.08)))
    for i in range(9):
        layer.line([(140 + i * 118, y), (60 + i * 140, H)], 1.2, dark(tone, 0.3), 0.3)
    layer.fill(rect(-5, y - 14, W + 10, 20), "#06121A", 0.16, blur=8)


def book(layer, x, y, w, h, color, title, angle=0, sub="Material del curs"):
    one = Layer(w + 24, h + 24, k=layer.k)
    one.fill(rect(17, 18, w, h, 4), "#E9E4D4")
    one.fill(rect(12, 12, w, h, 5), linear(light(color, 0.16), color, dark(color, 0.18), angle=30))
    one.fill(rect(12, 12, w * 0.07, h, 3), dark(color, 0.35), 0.6)
    with one.clip(rect(12 + w * 0.07, 12 + h * 0.46, w * 0.93, h * 0.54, 4)) as inner:
        for i in range(4):
            wave = [(12 + t * w / 12, 12 + h * (0.62 + i * 0.1) + h * 0.022 * math.sin(t * 1.1 + i)) for t in range(14)]
            inner.fill(ground(wave, h + 30), light(color, 0.12 + i * 0.09), 0.5)
    size = w * 0.105
    for i, part in enumerate(title.split("|")):
        one.text(12 + w * 0.14, 12 + h * 0.16 + i * size * 1.12, part, size, PAPER, "title")
    one.text(12 + w * 0.14, 12 + h * 0.4, sub, w * 0.055, LLAUTO, "strong")
    layer.shadow(one, x + 8, y + 12, 0.45, 9, angle=angle)
    layer.put(one, x, y, angle=angle)


def aula_pissarra():
    """El perfil d'una immersió, a la pissarra."""
    layer = classroom(y=650)
    layer.fill(rect(112, 62, 976, 530, 8), "#06121A", 0.35, blur=12)
    layer.fill(rect(100, 48, 1000, 532, 8), linear("#B58E63", "#8A6844"))
    board = rect(122, 70, 956, 488, 3)
    with layer.clip(board) as inner:
        inner.fill(board, radial("#2F5A50", "#1F4038", r=0.7))
        inner.patches("guix", 190, "#5B8074", 120, 210, 0.35)
        chalk = "#F1F4EC"
        inner.text(168, 132, "Perfil de la immersió", 46, chalk, "subtitle")
        inner.line([(190, 170), (190, 500), (800, 500)], 4, chalk, 0.9)
        for i, d in enumerate(("0 m", "5 m", "10 m", "18 m")):
            y = 190 + (0, 62, 130, 240)[i]
            inner.text(180, y + 7, d, 21, chalk, "text", "rs")
            inner.line([(190, y), (780, y)], 1.4, chalk, 0.25)
        for i, t in enumerate((10, 20, 30, 40)):
            inner.text(310 + i * 130, 530, f"{t} min", 21, chalk, "text", "ms")
        path = [(190, 190), (246, 430), (440, 422), (560, 320), (640, 252), (710, 252), (742, 190)]
        for d in (0, 1.6):
            inner.line([(x, y + d) for x, y in path], 5, LLAUTO, 0.85)
        inner.text(726, 288, "parada de 3 min", 24, "#9CD3E0", "strong", "ms")
        inner.text(330, 468, "fons: 18 m", 24, "#9CD3E0", "strong", "ms")
        for i, words in enumerate(("Pujar a poc a poc", "Mirar el manòmetre", "Sempre en parella")):
            inner.text(846, 262 + i * 52, words, 25, chalk, "text")
            inner.line([(828, 254 + i * 52), (834, 262 + i * 52), (842, 242 + i * 52)], 3, "#F2A08F")
        inner.texture("guix", 50, 0.1, 4, bump=False)
    layer.fill(rect(130, 572, 940, 15, 3), "#8A6844")
    for x, t in ((220, "#FAFBF8"), (290, LLAUTO), (350, "#9CD3E0")):
        layer.fill(rect(x, 564, 46, 9, 3), t)
    layer.fill(rect(900, 552, 110, 24, 4), linear("#33454F", "#1B242A"))
    for x in (110, 480, 850):
        layer.fill(rect(x, 700, 250, 22, 4), linear("#D9B98C", "#A57F58"))
        for d in (16, 226):
            layer.fill(rect(x + d, 722, 9, 90), "#5B6C75")
    return layer


def aula_manuals():
    layer = classroom("#CBD8D4")
    table_top(layer, 330)
    book(layer, 330, 500, 300, 400, "#01614B", "Bussejador|1 estrella", 8)
    book(layer, 640, 520, 300, 400, "#1F5C7A", "Bussejador|2 estrelles", -4)
    paper(layer, 940, 480, 280, 370, -12, 11, "Exercicis")
    for d, t in ((0, "#2C6E8F"), (5, "#8FC4CF")):
        layer.line([(830, 690 - d), (1060, 640 - d)], 14 - d * 2.2, t)
    layer.fill([(826, 682), (832, 698), (800, 698)], "#E8D5AE")
    layer.put(compass(190), 1100, 660, angle=18)
    return layer


def aula_projeccio():
    """La classe d'espècies, a les fosques."""
    layer = Layer(W, H)
    layer.fill(rect(-2, -2, W + 4, H + 4), radial("#3B4B57", "#1A2732", "#0B141B", cy=0.35, r=0.75))
    glow = Layer(W, H)
    glow.fill(rect(190, 60, 820, 470), "#9CCFD6", 0.6, blur=60)
    layer.screen(glow, 0.7)
    slide = Layer(820, 462)
    slide.fill(rect(0, 0, 820, 462), linear("#F4F8F5", "#DDE8E5"))
    slide.fill(rect(0, 0, 820, 74), POSIDONIA)
    slide.text(34, 50, "Quina espècie és?", 38, PAPER, "title")
    slide.fill(rect(34, 98, 470, 330, 8), linear("#7FD0D6", "#2B98A3", "#13667A"))
    slide.put(fish("variada", 400), 270, 262)
    for i, (name, good) in enumerate((("Sard", 0), ("Variada", 1), ("Oblada", 0), ("Salpa", 0))):
        y = 108 + i * 80
        slide.fill(rect(532, y, 254, 62, 10), "#B9D1C7" if good else "#FFFFFF")
        slide.text(590, y + 41, name, 29, "#024032" if good else CASC, "strong")
        slide.line([*ellipse(560, y + 31, 13), (573, y + 31)], 3, POSIDONIA if good else PISSARRA, caps=False)
        if good:
            slide.dot(560, y + 31, 7, POSIDONIA)
    layer.put(slide, 600, 290)
    for i, x in enumerate((90, 300, 510, 720, 930)):  # respatllers de les cadires
        layer.fill(rect(x, 690 + (i % 2) * 12, 160, 130, 26), linear("#33454F", "#0E171E"))
        layer.line([(x + 22, 694 + (i % 2) * 12), (x + 138, 694 + (i % 2) * 12)], 4, "#7FA8B0", 0.5)
    return layer


def aula_svb():
    """El maniquí i el desfibril·lador d'entrenament."""
    layer = classroom("#DCE3DC", "#7F9A98", 430, "svb")
    layer.fill([(60, 480), (1140, 480), (1220, 790), (-20, 790)], linear("#2E6E86", "#1C4A5C"))
    layer.line([(80, 496), (1122, 496)], 3, "#8FC4CF", 0.5)
    shade(layer, 480, 700, 400, 28, 0.45)
    torso = smooth([(250, 560), (330, 520), (470, 500), (640, 510), (770, 530), (800, 600), (770, 680), (620, 706), (440, 706), (310, 690), (250, 640)])
    with layer.clip(torso) as inner:
        inner.fill(torso, linear("#4F8FB0", "#2F6480", "#1D4358"))
        inner.line([(520, 500), (530, 600), (520, 710)], 4, "#8FC4CF", 0.7, curve=True)
        inner.fill(ellipse(540, 596, 40, 30), "#F5C43A", 0.9)
        inner.fill(ellipse(540, 596, 26, 19), "#2F6480")
        inner.texture("maniqui", 30, 0.2)
        inner.volume(18, up=0.35, down=0.45)
    head = smooth([(110, 606), (122, 552), (170, 528), (226, 542), (256, 584), (250, 634), (206, 668), (146, 660)])
    with layer.clip(head) as inner:
        inner.fill(head, linear("#E9D8C2", "#C9AE92"))
        inner.volume(13, up=0.4, down=0.4)
    layer.line([(222, 546), (236, 600), (222, 656)], 3, "#9A7D62", 0.8, curve=True)  # la junta del coll
    for x, y, a in ((420, 560, -14), (690, 640, 10)):  # pegats i cables
        layer.put(_pad(), x, y, angle=a)
    light_cable(layer, [(440, 548), (620, 430), (900, 470), (970, 560)], "#F0F2EE", 5)
    light_cable(layer, [(720, 636), (840, 640), (930, 600), (980, 580)], "#F0F2EE", 5)
    shade(layer, 1010, 704, 140, 18, 0.45)
    box = Layer(290, 250)
    box.fill(rect(10, 20, 270, 210, 26), linear("#F5D262", "#F0A52C", "#B9781C"))
    box.volume(8, up=0.4, down=0.4)
    box.fill(rect(36, 44, 218, 92, 12), "#22303A")
    box.line([(50, 92), (92, 92), (104, 66), (120, 116), (134, 82), (144, 92), (240, 92)], 4, "#59D8B0")
    box.dot(145, 182, 27, "#C9483A")
    box.fill([(150, 160), (134, 186), (146, 186), (140, 205), (157, 178), (145, 178)], PAPER)
    box.text(64, 194, "Pràctiques", 15, ABISME, "strong", "ms")
    layer.put(box, 1010, 590)
    return layer


def _pad() -> Layer:
    layer = Layer(110, 80)
    layer.fill(rect(6, 6, 98, 68, 18), linear("#FFFFFF", "#D9DEDA"))
    layer.fill(rect(22, 20, 66, 40, 10), "#9CC3CC", 0.7)
    return layer


def aula_oxigen():
    """La maleta d'oxigen, oberta."""
    layer = classroom("#CBD3CF", "#8A9A96", 420, "oxi")
    shade(layer, 600, 730, 480, 26, 0.45)
    layer.fill(rect(130, 90, 940, 320, 26), linear("#2D8276", "#01614B"))
    layer.fill(rect(156, 116, 888, 272, 16), linear("#26323A", "#36424A"))
    layer.fill(rect(130, 410, 940, 310, 26), linear("#02785D", "#01614B", "#013F31"))
    layer.fill(rect(156, 426, 888, 262, 14), linear("#141C22", "#2A363D"))
    for x in (330, 850):
        layer.fill(rect(x - 30, 398, 60, 24, 5), metal(STEEL, 90))
    layer.text(600, 250, "Oxigen", 74, PAPER, "title", "ms")
    layer.text(600, 306, "Equip de pràctiques", 32, LLAUTO, "strong", "ms")
    green = tank(520, "#E9EDEA", ("#2D8276", "#E9EDEA"))
    layer.put(green, 450, 556, angle=90)
    light_cable(layer, [(640, 540), (760, 470), (880, 480), (930, 560)], "#BFE6EA", 9)
    cup_shape = smooth([(900, 560), (940, 528), (990, 540), (1010, 600), (980, 656), (920, 660), (888, 614)])
    with layer.clip(cup_shape) as inner:
        inner.fill(cup_shape, linear("#E9F6F5", "#9CC9D0"), 0.85)
        inner.volume(9, lit="#FFFFFF", up=0.5, down=0.35)
    layer.line([*cup_shape, cup_shape[0]], 5, "#63B4C2", caps=False)
    layer.fill(rect(716, 590, 110, 66, 9), linear("#F5D262", "#C98A35"))
    layer.fill(ellipse(771, 622, 25), PAPER)
    layer.line([(771, 622), (786, 608)], 3, "#C9483A")
    return layer


def aula_nitrox():
    """Anàlisi d'una ampolla de nitrox."""
    layer = workbench("#35505A", "#A57F58", 640, "nit")
    shade(layer, 340, 738, 150, 18, 0.5)
    layer.put(tank(690, "#E3E7E4", ("#3E9A4B", "#F5C43A")), 340, 405)
    layer.text(338, 356, "NITROX", 37, PAPER, "title", "ms")
    light_cable(layer, [(346, 90), (480, 40), (640, 130), (700, 290)], "#22303A", 8)
    shade(layer, 820, 716, 210, 16, 0.5)
    layer.fill(rect(620, 290, 400, 420, 34), linear("#F5D262", "#F0A52C", "#B9781C"))
    layer.volume(1, up=0, down=0)
    layer.fill(rect(660, 336, 320, 160, 14), "#22303A")
    layer.fill(rect(674, 350, 292, 132, 8), linear("#CFE0CE", "#A9C2AE"))
    layer.text(954, 440, "32,0", 88, "#16241E", "mono", "rs")
    layer.text(954, 474, "% d'oxigen", 20, "#16241E", "strong", "rs")
    for i, (word, tone) in enumerate((("CAL", "#33454F"), ("ON", "#01614B"))):
        layer.fill(ellipse(730 + i * 180, 590, 48), dark(tone, 0.4))
        layer.fill(ellipse(730 + i * 180, 585, 44), linear(light(tone, 0.3), tone))
        layer.text(730 + i * 180, 595, word, 26, PAPER, "title", "ms")
    paper(layer, 1110, 640, 170, 210, -10, 0, None)
    for i, words in enumerate(("EAN 32", "Màx. 33 m", "Nom i data")):
        layer.text(1044 + i * 4, 590 + i * 44, words, 27, ABISME, "title" if not i else "text")
    return layer


def aula_carta():
    """Una carta nàutica inventada, amb rumb i compàs."""
    layer = workbench("#3A4B56", "#8F6E4C", -10, "car")
    chart = Layer(1080, 700)
    chart.fill(rect(10, 10, 1060, 680, 3), "#DCEBEA")
    with chart.clip(rect(10, 10, 1060, 680, 3)) as inner:
        coast = ridge("carta", [(-20, 250), (180, 190), (330, 260), (480, 170), (640, 110), (760, 150), (900, 60), (1100, 20)], 40)
        for i, tone in ((3, "#CFE4E6"), (2, "#BBD9DF"), (1, "#A3CBD6")):
            inner.fill([(x, y + 34 * i + 12 * math.sin(x / 70)) for x, y in coast] + [(1100, -10), (-20, -10)], tone)
        inner.fill([*coast, (1100, -10), (-20, -10)], linear("#EAD9A8", "#DCC488"))
        inner.line(coast, 3, "#7A6238", caps=False)
        for i in range(1, 11):
            inner.line([(i * 100, 10), (i * 100, 690)], 1, "#5B7F92", 0.35)
            inner.line([(10, i * 100), (1070, i * 100)], 1, "#5B7F92", 0.35)
        rng = rng_of("sondes")
        placed = [(250, 300), (340, 360), (420, 420), (490, 440), (565, 455), (640, 470)]
        for _ in range(900):
            x, y = rng.uniform(40, 1040), rng.uniform(300, 680)
            on_ruler = abs((x - 420) * 0.6 - (y - 510) * 0.8) < 62 and math.dist((x, y), (420, 510)) < 285
            on_label = 490 < x < 710 and 480 < y < 540
            if on_ruler or on_label or math.dist((x, y), (860, 510)) < 150 or any(math.dist((x, y), other) < 46 for other in placed):
                continue
            placed.append((x, y))
            inner.text(x, y, str(int(8 + (y - 220) / 12 + rng.uniform(-2, 3))), 14, "#3B5F74", "text", a=0.8)
        for i in range(32):
            a, r = math.radians(i * 11.25), 108 if i % 4 == 0 else 98
            inner.line([(860 + 84 * math.cos(a), 520 + 84 * math.sin(a)), (860 + r * math.cos(a), 520 + r * math.sin(a))], 2, "#8E2A62")
        inner.line([*ellipse(860, 520, 84), (944, 520)], 2, "#8E2A62", caps=False)
        for i in range(4):
            a = math.radians(i * 90 - 90)
            for side in (-1, 1):
                inner.fill([(860, 520), (860 + 18 * math.cos(a + side * 0.78), 520 + 18 * math.sin(a + side * 0.78)), (860 + 80 * math.cos(a), 520 + 80 * math.sin(a))], "#8E2A62" if side < 0 else "#E3BFD3")
        inner.text(860, 404, "N", 26, "#8E2A62", "title", "ms")
        route = [(250, 300), (420, 420), (640, 470)]
        inner.line(route, 4, "#C9483A")
        for x, y in route:
            inner.line([*ellipse(x, y, 11), (x + 11, y)], 4, "#C9483A", caps=False)
        inner.text(600, 512, "Punt d'immersió", 22, "#8E2A22", "strong", "ms")
        inner.text(60, 60, "Carta de pràctiques", 32, "#5A4520", "title")
    layer.shadow(chart, 600, 410, 0.5, 12, angle=2)
    layer.put(chart, 590, 400, angle=2)
    ruler = Layer(520, 74)
    ruler.fill(rect(6, 6, 508, 58, 5), "#F5D98A", 0.72)
    for i in range(49):
        ruler.line([(18 + i * 10, 6), (18 + i * 10, 24 if i % 5 == 0 else 15)], 1.3, "#5A4520")
    layer.put(ruler, 470, 560, angle=-37, a=0.95)
    for x, y in ((846, 300), (1016, 330)):  # compàs de puntes
        layer.line([(960, 90), (x, y + 60)], [15, 3], "#C9953A")
    layer.fill(ellipse(960, 86, 21), radial("#F5E3A0", "#C9953A", "#7A5A1E", r=0.6))
    return layer


def aula_quadern():
    """El quadern d'immersions, obert."""
    layer = workbench("#3A4B56", "#A57F58", -10, "qua")
    layer.fill(rect(160, 110, 900, 600, 14), "#06121A", 0.5, blur=16)
    layer.fill(rect(150, 90, 900, 600, 14), linear("#1F5C7A", "#123A50"))
    for side in (0, 1):
        x = 172 + side * 430
        layer.fill(rect(x, 108, 426, 564, 5), linear("#FBFAF3", "#ECE8DA", angle=180 * (1 - side)))
    layer.fill(rect(580, 108, 40, 564), "#8D8672", 0.35, blur=11)
    layer.text(210, 168, "Immersió núm. 42", 36, ABISME, "title")
    data = (("Lloc", "Llosa de Palamós"), ("Data", "24/05/2026"), ("Fondària", "18,4 m"), ("Temps", "42 min"), ("Aigua", "17 °C"), ("Visibilitat", "15 m"))
    for i, (key, value) in enumerate(data):
        y = 226 + i * 50
        layer.text(210, y, key, 21, "#5B6C75", "text")
        layer.text(330, y, value, 25, "#1F4F8A", "strong")
        layer.line([(210, y + 12), (566, y + 12)], 1.2, "#B9B3A2")
    layer.line([(222, 560), (244, 628), (330, 634), (420, 600), (480, 596), (540, 560)], 4, "#1F4F8A")
    layer.line([(214, 558), (562, 558)], 2, "#5B6C75", 0.6)
    layer.text(650, 168, "Què hem vist", 36, ABISME, "title")
    layer.put(octopus(170), 740, 262)
    layer.put(nudibranch(150), 930, 270)
    layer.put(fish("serra", 190), 750, 390)
    layer.put(starfish(110), 930, 390)
    for i, words in enumerate(("Un pop a la primera escletxa.", "Molts nudibranquis.", "Corrent fluix, mar plana.")):
        layer.text(650, 496 + i * 38, words, 23, "#1F4F8A", "text")
    stamp = Layer(150, 150)
    stamp.line([*ellipse(75, 75, 62), (137, 75)], 5, "#88241D", caps=False)
    stamp.line([*ellipse(75, 75, 52), (127, 75)], 2, "#88241D", caps=False)
    stamp.text(75, 72, "VIST I", 24, "#88241D", "title", "ms")
    stamp.text(75, 97, "PLAU", 24, "#88241D", "title", "ms")
    layer.put(stamp, 960, 600, angle=14, a=0.75)
    layer.line([(1096, 250), (1130, 640)], 17, "#06121A", 0.35, blur=7)
    layer.line([(1086, 230), (1120, 620)], 16, "#22303A")
    layer.line([(1083, 230), (1116, 610)], 4, "#7F9196", 0.8)
    layer.fill([(1111, 620), (1128, 618), (1124, 656)], "#F5C43A")
    return layer


def aula_vestit_sec():
    layer = pegboard("#CBD3CF", "sec")
    layer.line([(100, 118), (1100, 118)], 11, metal(STEEL, 90))
    for x, y, suit in ((380, 380, wetsuit(560, "#1F3F58", "#F0A52C")), (820, 366, wetsuit(530, "#5B6C75", "#33454F"))):
        layer.shadow(suit, x + 14, y + 16, 0.35, 12)
        layer.put(suit, x, y)
    for x, y in ((380, 300), (470, 340)):  # vàlvules
        layer.fill(ellipse(x, y, 17), linear("#8D9A9D", "#26323A"))
        layer.fill(ellipse(x, y - 1, 10), RUBBER)
        layer.dot(x, y - 1, 4, "#C9483A")
    light_cable(layer, [(470, 340), (560, 400), (600, 500), (560, 590), (500, 560)], RUBBER, 9)
    layer.put(boots(230, "#1F3F58", "#26323A"), 600, 732)
    layer.text(820, 690, "roba interior tèrmica", 24, ABISME, "strong", "ms")
    layer.text(380, 690, "vestit sec", 24, ABISME, "strong", "ms")
    return layer


def aula_nocturn():
    layer = water("nit", None, 0, "noc")
    line = near_rock(layer, "noc1", [(-60, 600), (300, 650), (620, 690), (900, 620), (1260, 560)], "#5E5560", "#0A0F16", CORAL)
    layer.put(cuttlefish(330, 4), 560, 560, angle=-4)
    reef_life(layer, line, "noc", 14, (50, 110), kinds=("massa", "esponja", "groga"))
    for x, y, pose, a, beam, size in ((860, 260, 1, -6, 128, 330), (330, 210, 0, -4, 62, 260)):
        flip = x < 600
        layer.put(diver(size, "#0A1C28", pose, True, rim="#7FB9C6"), x, y, angle=-a if flip else a, flip=flip)
        torch_beam(layer, x + (size * 0.42 if flip else -size * 0.42), y + size * 0.07, beam, 470, 15, strength=0.8)
        bubbles(layer, x + (size * 0.36 if flip else -size * 0.36), y - 24, 12, 190, 8, x)
    particles(layer, "noc", 160)
    return layer


# --- Material -------------------------------------------------------------------------------------


def _hero(piece, back, x=600, y=400, shadow=(0, 24), angle=0, base=None):
    """Una peça sola, ben il·luminada, damunt del seu fons."""
    layer = back
    if base:
        shade(layer, x, base[0], base[1], 20, 0.45)
    else:
        layer.shadow(piece, x + shadow[0] + 16, y + shadow[1], 0.38, 14, angle=angle)
    layer.put(piece, x, y, angle=angle)
    return layer


def material_aletes():
    layer = _hero(fins(640, "#1F7F97"), pegboard("#E4DCC8", "ale"), 420, 375)
    small = fins(480, "#D9482E")
    layer.shadow(small, 872, 400, 0.38, 12)
    layer.put(small, 860, 376)
    for x in (360, 480, 815, 905):
        hook(layer, x, 88 if x < 600 else 160)
    return layer


def material_ampolla():
    layer = workbench("#587880", "#9C7650", 660, "amp")
    for x, size, tone in ((300, 560, "#D7DCDB"), (600, 690, "#E3B23A"), (900, 560, "#3E7F92")):
        shade(layer, x, 742, size * 0.2, 17, 0.5)
        layer.put(tank(size, tone), x + 10, 752 - size * 0.5)
    return layer


def material_boia():
    layer = sky("serena", 330, (240, 90), 0.8, "mbo")
    sea(layer, 326, "serena", 240, "mbo", calm=1.3)
    layer.put(buoy(600, "#F0A52C"), 600, 400, angle=-5)
    wake(layer, 610, 616, 330, "mbo")
    return layer


def material_bruixola():
    return _hero(compass(690), studio("#D8CFB8", "#B7A98A", 820, "bru", (0.45, 0.4)), 600, 400, angle=-16)


def material_escarpins():
    return _hero(boots(700), studio("#BFD3D2", "#8FAAA9", 590, "esc"), 590, 430, base=(636, 330))


def material_ganivet():
    return _hero(knife(900), workbench("#3A4B56", "#B58E63", -10, "gan"), 600, 410, angle=9)


def material_jaquet():
    layer = _hero(bcd(660), pegboard("#CFD6D0", "jaq"), 600, 372)
    hook(layer, 600, 62)
    return layer


def material_llanterna():
    layer = Layer(W, H)
    layer.fill(rect(-2, -2, W + 4, H + 4), radial("#2B3F4B", "#101C25", "#060C11", cx=0.6, r=0.7))
    layer.fill(rect(-2, 600, W + 4, 210), linear("#16252F", "#0A1319"))
    torch_beam(layer, 590, 400, 180, 900, 20, strength=0.95)
    shade(layer, 740, 646, 330, 22, 0.7)
    layer.put(torch(780), 740, 420)
    return layer


def material_mascara():
    return _hero(mask(780), studio("#F0D9A0", "#D9B45E", 620, "mas"), 600, 400, base=(584, 300))


def material_neopre():
    layer = _hero(wetsuit(700), pegboard("#DAD2BF", "neo"), 400, 400)
    other = wetsuit(640, "#2B2F3A", "#C9483A")
    layer.shadow(other, 826, 410, 0.35, 14)
    layer.put(other, 810, 384)
    return layer


def material_ordinador():
    return _hero(computer(720), studio("#9FC2C6", "#6F979D", 820, "ord"), 600, 400, angle=10)


def material_ploms():
    return _hero(weights(900), workbench("#2F4450", "#9C7650", -10, "plo"), 600, 400)


def material_regulador():
    return _hero(regulator(800), studio("#D5DEDA", "#AFC0BC", 820, "reg"), 600, 400)


def material_tub():
    layer = pegboard("#CFDAD8", "tub")
    for x, tone, a in ((380, "#F0A52C", 0), (620, "#2D8276", 0), (850, "#D9482E", 0)):
        piece = snorkel(560, tone)
        layer.shadow(piece, x + 16, 392, 0.35, 12, angle=a)
        layer.put(piece, x, 372, angle=a)
    return layer


def material_compressor():
    layer = workbench("#46606A", "#7F8F92", 610, "com")
    layer.put(compressor(900), 600, 390)
    layer.put(tank(300, "#E3B23A"), 110, 590)
    return layer


def material_taller():
    """El banc del taller, amb una primera etapa desmuntada."""
    layer = workbench("#3A4B56", "#B58E63", -10, "tal")
    mat = rect(190, 150, 820, 520, 18)
    layer.fill([(x + 8, y + 12) for x, y in mat], "#06121A", 0.4, blur=9)
    layer.fill(mat, linear("#2F6E62", "#1C4A42"))
    for x in range(230, 1000, 40):
        layer.line([(x, 158), (x, 662)], 1, "#59A08F", 0.35)
    for y in range(190, 660, 40):
        layer.line([(198, y), (1002, y)], 1, "#59A08F", 0.35)
    layer.put(regulator(430), 420, 390, angle=-8)
    for x, y, r, tone in ((690, 240, 30, "#22303A"), (770, 240, 22, "#22303A"), (834, 240, 16, "#22303A"), (890, 242, 12, "#C9483A")):
        layer.line([*ellipse(x, y, r), (x + r, y)], 7, tone, caps=False)  # juntes
    for x, y, h in ((700, 330, 86), (770, 340, 66), (830, 336, 76)):
        layer.fill(rect(x - 18, y, 36, h, 5), metal("#C9953A" if h == 66 else STEEL))
        for i in range(4):
            layer.line([(x - 18, y + 14 + i * 12), (x + 18, y + 14 + i * 12)], 1.6, "#5B6C75", 0.8)
    coil = [(890 + 16 * math.cos(t * 0.9), 330 + t * 2) for t in range(44)]
    layer.line(coil, 4, "#8D9A9D", caps=False)
    for i, (x, tone) in enumerate(((650, "#F0A52C"), (730, "#C9483A"), (810, "#2C6E8F"))):  # tornavisos
        layer.line([(x + 7, 512), (x + 130, 618)], 14, "#06121A", 0.35, blur=6)
        layer.line([(x + 40, 540), (x + 126, 612)], 7, STEEL)
        layer.line([(x - 10, 498), (x + 46, 545)], 24 - i * 2, tone)
        layer.line([(x - 8, 492), (x + 44, 536)], 5, light(tone, 0.5), 0.7)
    wrench = Layer(400, 90)
    wrench.fill(rect(50, 34, 300, 22, 6), metal(STEEL, 90))
    for x in (44, 356):
        wrench.fill(ellipse(x, 45, 38), metal(STEEL, 90))
        wrench.fill(rect(x - 52 if x < 200 else x + 2, 32, 50, 26, 4), "#26584E")
    layer.put(wrench, 420, 620, angle=4)
    paper(layer, 1100, 300, 160, 220, -7, 8, "Revisió")
    layer.put(mask(170, "#D9482E"), 1090, 620, angle=14)
    return layer


def material_penjador():
    """Els neoprens, endreçats per talles."""
    layer = studio("#C7D3CF", "#8FA39F", 710, "pen", (0.5, 0.3))
    layer.line([(40, 82), (1160, 82)], 17, metal(STEEL, 90))
    for x in (60, 1140):
        layer.fill(rect(x - 9, 82, 18, 680, 3), metal("#8D9A9D"))
    suits = (("#22303A", "#1F7F97"), ("#2B2F3A", "#C9483A"), ("#22303A", "#F0A52C"), ("#1F3F58", "#8FC4CF"), ("#26323A", "#2D8276"), ("#2B2F3A", "#9BA8AB"))
    for i, (tone, accent) in enumerate(suits):
        x = 165 + i * 174
        suit = wetsuit(570 - (i % 3) * 26, tone, accent)
        layer.shadow(suit, x + 18, 376, 0.3, 14)
        layer.put(suit, x, 360 - (i % 3) * 13)
        layer.fill(rect(x - 27, 118 + 0, 54, 34, 6), PAPER)
        layer.text(x, 143, ("S", "S", "M", "M", "L", "XL")[i], 25, ABISME, "title", "ms")
    return layer


def material_equip():
    """Tot l'equip d'una persona, estès a terra."""
    layer = planked = Layer(W, H)
    planks(layer, -10, tone="#C7AE8B", seed="equ")
    items = ((wetsuit(700), 190, 400, 0), (bcd(390), 480, 260, 0), (tank(470), 690, 290, 0), (regulator(330), 900, 180, 0),
             (fins(360, "#1F7F97"), 480, 620, 0), (mask(240), 720, 620, 0), (snorkel(240), 850, 440, 0), (computer(210), 980, 440, 0),
             (boots(230), 920, 690, 0), (torch(200), 1090, 560, 0), (compass(170), 1100, 400, 0), (weights(210), 1085, 690, 0))
    for piece, x, y, a in items:
        layer.shadow(piece, x + 8, y + 10, 0.4, 8, angle=a)
        layer.put(piece, x, y, angle=a)
    return planked


# --- Projectes de medi ambient -------------------------------------------------------------------


def projecte_minka():
    """Fotografiar per censar: el visor emmarca l'espècie."""
    layer = water("blava", (0.2, -0.08), 0.6, "min")
    line = near_rock(layer, "min1", [(-60, 640), (300, 660), (640, 620), (940, 640), (1260, 580)], "#7E6E5E", "#1C2E38", WARM)
    reef_life(layer, line, "min", 20, (50, 120))
    layer.put(diver(430, "#0B3145", 1), 940, 260, angle=-4)
    bubbles(layer, 752, 236, 13, 200, 10, 4)
    cam = Layer(160, 120)
    cam.fill(rect(26, 30, 100, 66, 12), linear("#F5D262", "#F0A52C", "#B9781C"))
    cam.fill(ellipse(36, 63, 25, 28), "#22303A")
    cam.fill(ellipse(32, 63, 17, 20), radial("#9CD3E0", "#1E5A6A", r=0.6))
    cam.line([(126, 46), (146, 30), (150, 64)], 7, "#33454F", curve=True)
    layer.put(cam, 708, 318)
    layer.put(nudibranch(330, "flabellina", 2), 360, 560)
    frame = (160, 440, 420, 266)
    x, y, w, h = frame
    for cx, cy, dx, dy in ((x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
        layer.line([(cx + 54 * dx, cy), (cx, cy), (cx, cy + 54 * dy)], 8, PAPER)
    layer.line([(x + w / 2 - 16, y + h / 2 - 60), (x + w / 2 + 16, y + h / 2 - 60)], 3, LLAUTO)
    layer.line([(x + w / 2, y + h / 2 - 76), (x + w / 2, y + h / 2 - 44)], 3, LLAUTO)
    particles(layer, "min", 80)
    return layer


def projecte_aneris():
    """Un mosaic d'espècies."""
    layer = Layer(W, H)
    layer.fill(rect(-2, -2, W + 4, H + 4), linear("#0E3B4C", "#11212D"))
    makers = (lambda: fish("donzella", 210), lambda: starfish(190), lambda: octopus(210), lambda: fish("sard", 200),
              lambda: gorgonian(210, "#A3182A", 5, "#E4605A"), lambda: nudibranch(220), lambda: fish("fadri", 210), lambda: jellyfish(190),
              lambda: urchin(200), lambda: fish("escorpora", 200), lambda: anemone(210), lambda: cuttlefish(215))
    for i, maker in enumerate(makers):
        col, row = i % 4, i // 4
        x, y = 165 + col * 290, 145 + row * 255
        tones = (("#BFE9E2", "#3FA6B0"), ("#8FCBD8", "#1F6E8C"), ("#F3E3B4", "#D9A95A"), ("#B7D9B8", "#3F8F78"))[(col + row) % 4]
        layer.fill(ellipse(x + 5, y + 9, 117), "#040B10", 0.5, blur=9)
        layer.fill(ellipse(x, y, 115), PAPER)
        with layer.clip(ellipse(x, y, 106)) as inner:
            inner.fill(ellipse(x, y, 106), radial(tones[0], tones[1], dark(tones[1], 0.3), cy=0.3, r=0.8))
            inner.put(maker(), x, y + 4)
    return layer


def projecte_sebiosub():
    layer = water("fonda", (0.75, -0.1), 0.6, "seb")
    wall = [(-60, 900), (-60, 220), *ridge("seb1", [(60, 200), (300, 300), (480, 480), (620, 640), (700, 900)], 50)]
    rock(layer, wall, "#7C6A5E", "#14222C", "seb1", crust=CORAL, r=34)
    for x, y, size, n, a in ((150, 300, 260, 1, -30), (330, 390, 250, 2, -38), (480, 540, 240, 3, -40), (200, 560, 230, 4, -20), (380, 660, 200, 6, -30)):
        layer.put(gorgonian(size, ("#A3182A", "#CFCDBF")[n % 3 == 0], 100 + n, ("#E4605A", "#FFFFFF")[n % 3 == 0]), x, y, angle=a)
    tape = smooth([(70, 130), (330, 250), (540, 440), (700, 640), (760, 820)], False, 14)
    layer.line(tape, 13, LLAUTO, caps=False)
    for i in range(1, len(tape) - 1, 2):
        (x0, y0), (x1, y1) = tape[i - 1], tape[i + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        layer.line([(tape[i][0] - (y1 - y0) / d * 6, tape[i][1] + (x1 - x0) / d * 6), (tape[i][0] + (y1 - y0) / d * 6, tape[i][1] - (x1 - x0) / d * 6)], 2.4, "#2B2410")
    for x, y, pose, a in ((800, 260, 1, -14), (960, 510, 0, -8)):
        layer.put(diver(340, "#0A2434", pose), x, y, angle=a)
        bubbles(layer, x - 148, y + 10, 13, 210, 9, x)
    layer.fill(rect(606, 196, 62, 44, 4), PAPER)  # tauleta per escriure
    for i in range(4):
        layer.line([(614, 205 + i * 8), (658 - i * 6, 205 + i * 8)], 2, "#5B6C75")
    shoal(layer, "anthias", 16, 560, 210, 180, 90, (34, 56), ("#1B5D7F", 0.15), seed="seb")
    particles(layer, "seb", 110)
    return layer


def projecte_posidonia():
    """Un tall del prat: fulles, rizomes i sediment."""
    layer = water("clara", (0.6, -0.06), 0.8, "ppo")
    surface(layer, 120, "clara", "ppo")
    posidonia(layer, -20, 1220, 480, 130, "ppo0", 0.5, 0.25, depth=("#72CCC6", 0.45))
    layer.fill(rect(-5, 440, W + 10, 100), "#1E5A3C")
    posidonia(layer, -20, 1220, 530, 290, "ppo1", 0.34, 0.25)
    soil = ridge("ppo2", [(-60, 520), (300, 508), (700, 524), (1260, 510)], 12)
    with layer.clip(ground(soil)) as inner:
        inner.fill(rect(-10, 480, W + 20, 340), linear("#B79E72", "#7C6446", "#4A3A2C"))
        inner.texture("ppo", 30, 0.5, 4, stretch=2.4)
        rng = rng_of("rizoma")
        for _ in range(46):
            x, y = rng.uniform(-20, W), rng.uniform(530, 720)
            path = [(x, y), (x + rng.uniform(40, 90), y + rng.uniform(-22, 22)), (x + rng.uniform(110, 210), y + rng.uniform(-30, 30))]
            inner.line(path, [10, 13, 8], rng.choice(["#5E3A24", "#7A4E2E", "#8F6238"]), curve=True)
            for _i in range(6):
                rx, ry = x + rng.uniform(0, 180), y + rng.uniform(-8, 8)
                inner.line([(rx, ry), (rx + rng.uniform(-12, 12), ry + 30), (rx + rng.uniform(-22, 22), ry + rng.uniform(50, 100))], [2.6, 1.8, 0.7], "#C9A679", 0.8, curve=True)
        for _ in range(60):
            inner.fill(blob(rng, rng.uniform(0, W), rng.uniform(540, 800), rng.uniform(3, 9)), rng.choice(["#D9C69A", "#F0E6CC", "#9A8562"]), 0.8)
    posidonia(layer, -20, 1220, 540, 120, "ppo3", 0.2, 0.25)
    shoal(layer, "salpa", 9, 360, 200, 210, 60, (70, 110), ("#72CCC6", 0.15), seed="ppo", flip=True)
    layer.put(diver(260, "#0E3F4E", 2), 930, 180)
    bubbles(layer, 814, 166, 11, 130, 7, 2)
    shoot(layer, 1100, 524, 120, "ppo")
    particles(layer, "ppo", 40)
    return layer


def projecte_litoral():
    """La platja, neta, amb els sacs a punt de marxar."""
    layer = sky("mati", 340, (860, 260), 0.8, "lit")
    hills(layer, 344, [(-60, 260), (180, 230), (420, 344)], "#7C8F74", "lit", haze=("#E8B79A", 0.35))
    sea(layer, 340, "mati", 860, "lit", bottom=560)
    layer.put(dive_boat(190), 560, 372)
    wake(layer, 560, 402, 170, "lit")
    beach(layer, 540, "lit", "#E6CFA4", 30)
    rng = rng_of("llit")
    for _ in range(26):  # petxines i fulles de posidònia
        x, y = rng.uniform(40, 1160), rng.uniform(610, 790)
        layer.line([(x, y), (x + rng.uniform(20, 60), y + rng.uniform(-9, 9))], 3, "#7A5E3A", 0.55)
    for x, y, size, tone, n in ((220, 640, 250, "#2D8276", 1), (390, 670, 260, "#3E7F92", 2)):
        shade(layer, x, y + size * 0.47, size * 0.42, 14, 0.4, "#5A4A2C")
        layer.put(sack(size, tone, seed=n), x, y)
    shade(layer, 620, 748, 90, 12, 0.4, "#5A4A2C")
    layer.put(bucket(190, "#F0A52C"), 620, 664)
    layer.put(glove(170, "#2C6E8F"), 800, 720, angle=68)
    # Un cartell de fusta
    for x in (930, 1090):
        layer.fill(rect(x, 480, 16, 260, 3), linear("#9A6B42", "#6B4630", angle=0))
    layer.fill(rect(896, 440, 246, 130, 6), linear("#C79A66", "#9A6B42"))
    layer.text(1019, 498, "Platja neta", 42, PAPER, "title", "ms")
    layer.text(1019, 540, "gràcies a tothom", 24, PAPER, "strong", "ms")
    return layer


def projecte_xarxes():
    """Retirar una xarxa enganxada a un derelicte."""
    layer = water("fonda", (0.4, -0.1), 0.6, "pxa")
    sand(layer, 690, "#5E8790", "#1C3E4C", "pxa", 0.1)
    hull = smooth([(1260, 260), (900, 330), (620, 420), (470, 540), (440, 690), (700, 730), (1260, 740)], False, 10)
    _steel(layer, hull, "pxa1")
    for i in range(6):
        layer.dot(700 + i * 86, 480 - i * 16, 13, "#0A1A24", 0.9)
    drape = smooth([(560, 420), (760, 360), (960, 330), (980, 470), (900, 620), (760, 700), (600, 640), (540, 520)])
    net(layer, drape, "pxa", 34, "#4F9A7E", 3)
    for x, y in ((420, 300), (760, 190)):
        layer.put(lift_bag(210), x, y)
    layer.line([(420, 400), (560, 430)], 4, LLAUTO)
    layer.line([(760, 290), (800, 360)], 4, LLAUTO)
    net(layer, smooth([(380, 400), (560, 420), (560, 520), (420, 500)]), "pxb", 28, "#4F9A7E", 2.6)
    for x, y, pose, flip, a in ((220, 480, 1, 1, 8), (1000, 240, 2, 0, -8)):
        layer.put(diver(330, "#0A2434", pose), x, y, flip=bool(flip), angle=a)
        bubbles(layer, x + (144 if flip else -146), y - 30, 13, 210, 9, x)
    line = near_rock(layer, "pxa2", [(-60, 720), (400, 750), (800, 760), (1260, 740)], "#58656A", "#101F29", COOL)
    reef_life(layer, line, "pxa", 12, (40, 90), kinds=("blanca", "esponja", "massa"))
    particles(layer, "pxa", 120)
    return layer


WASTE = {
    "residus-balanca": residus_balanca, "residus-ampolles": residus_ampolles,
    "residus-bossa-deriva": residus_bossa, "residus-xarxa-roca": residus_xarxa,
    "residus-pneumatic": residus_pneumatic, "residus-cordes": residus_cordes,
    "residus-sacs-platja": residus_platja, "residus-classificacio": residus_classificacio,
    "residus-vidre-fons": residus_vidre, "residus-llaunes": residus_llaunes,
    "residus-filtres": residus_filtres, "residus-gots": residus_gots,
    "residus-fil-pescar": residus_fil, "residus-globus": residus_globus,
    "residus-eines": residus_eines, "residus-full-recompte": residus_full,
    "residus-microplastics": residus_micro, "residus-abans-despres": residus_abans_despres,
}
POOL = {
    "piscina-carrils": piscina_carrils, "piscina-submarina": piscina_submarina,
    "piscina-anelles": piscina_anelles, "piscina-vora": piscina_vora, "piscina-nit": piscina_nit,
    "piscina-escala": piscina_escala, "piscina-zenital": piscina_zenital,
    "piscina-bateig": piscina_bateig,
}
CLASSROOM = {
    "aula-pissarra": aula_pissarra, "aula-manuals": aula_manuals, "aula-especies": aula_projeccio,
    "aula-suport-vital": aula_svb, "aula-oxigen": aula_oxigen, "aula-nitrox": aula_nitrox,
    "aula-carta-nautica": aula_carta, "aula-quadern": aula_quadern,
    "curs-vestit-sec": aula_vestit_sec, "curs-nocturn": aula_nocturn,
}
GEAR = {
    "material-aletes": material_aletes, "material-ampolla": material_ampolla,
    "material-boia": material_boia, "material-bruixola": material_bruixola,
    "material-escarpins": material_escarpins, "material-ganivet": material_ganivet,
    "material-jaquet": material_jaquet, "material-llanterna": material_llanterna,
    "material-mascara": material_mascara, "material-neopre": material_neopre,
    "material-ordinador": material_ordinador, "material-ploms": material_ploms,
    "material-regulador": material_regulador, "material-tub": material_tub,
    "material-compressor": material_compressor, "material-taller": material_taller,
    "material-penjador": material_penjador, "material-equip-complet": material_equip,
}
PROJECTS = {
    "projecte-minka": projecte_minka, "projecte-aneris": projecte_aneris,
    "projecte-sebiosub": projecte_sebiosub, "projecte-accio-posidonia": projecte_posidonia,
    "projecte-litoral-net": projecte_litoral, "projecte-fons-sense-xarxes": projecte_xarxes,
}
