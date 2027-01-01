# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""Paisatges dels llocs de la guia (taula 3.3) i vaixells i ports."""

import math

from .base import (
    Layer,
    ellipse,
    light,
    linear,
    mix,
    radial,
    rect,
    smooth,
)
from .especies import COOL, CORAL, WARM, cover, far_rock, near_rock
from .exterior import (
    beach,
    buoy,
    dive_boat,
    hills,
    house,
    lighthouse,
    llagut,
    pier,
    planks,
    reflection,
    rib,
    rocks_at_sea,
    sailboat,
    sea,
    sky,
    village,
    wake,
)
from .fauna import nacra, octopus, starfish, urchin
from .fons import (
    H,
    W,
    algae,
    bubbles,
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
    sponge,
    surface,
    torch_beam,
    water,
)
from .peixos import conger, fish, sunfish


def settle(layer, x, y, r, tone="#B9CDB4"):
    """Sorra amuntegada al peu d'una roca: sense això, semblaria que està enganxada."""
    rng = rng_of(f"peu{x}{y}")
    for _ in range(26):
        layer.fill(ellipse(x + rng.uniform(-r, r), y + rng.uniform(-5, 9), rng.uniform(18, 48), rng.uniform(5, 11)),
                   mix(tone, "#8FB0A0", rng.random()), 0.85, blur=3)


# --- Ullastres -----------------------------------------------------------------------------------


def ullastres_paret():
    layer, c = water("blava", (0.35, -0.05), 0.6, 1), "#1F6E8C"
    far_rock(layer, "blava", "ull1", [(430, 860), (560, 520), (760, 430), (980, 470), (1260, 380)])
    shoal(layer, "castanyola", 60, 420, 230, 300, 120, (14, 26), ("#2F85A3", 0.45), seed=2)
    layer.put(diver(190, "#103A50", 1), 730, 250, haze=("#2F85A3", 0.3))
    bubbles(layer, 642, 242, 14, 190, 6, 3)
    mid = near_rock(layer, "ull2", [(-60, 600), (200, 640), (420, 620), (640, 740), (800, 860)], "#5A7468", "#163645", COOL)
    reef_life(layer, mid, 3, 22, (40, 80), haze=(c, 0.25))
    line = near_rock(layer, "ull3", [(560, 880), (640, 660), (800, 590), (960, 540), (1080, 500), (1260, 470)])
    for x, y, size, n, tone, tips in ((1060, 330, 420, 1, "#A3182A", "#E4605A"), (810, 460, 320, 2, "#A3182A", "#E4605A"),
                                      (1170, 500, 250, 3, "#E0A52C", "#FBE9A8")):
        layer.put(gorgonian(size, tone, n, tips), x, y, angle=-8 if n == 1 else 6)
    reef_life(layer, line, 7, 14, (50, 100), kinds=("alga", "esponja", "massa"))
    shoal(layer, "anthias", 16, 800, 300, 170, 110, (34, 52), ("#2F85A3", 0.12), seed=4)
    particles(layer, 1)
    return layer


def ullastres_cim():
    layer = water("turquesa", (0.55, -0.05), 0.8, "cim")
    surface(layer, 170, "turquesa", "cim")
    far_rock(layer, "turquesa", "cim1", [(-60, 640), (140, 560), (330, 690), (460, 860)], 0.72)
    far_rock(layer, "turquesa", "cim2", [(860, 860), (1000, 580), (1120, 520), (1260, 600)], 0.66)
    line = near_rock(layer, "cim3", [(150, 880), (300, 700), (430, 520), (590, 420), (720, 440), (850, 580), (980, 740), (1080, 880)], "#8A8068", "#1F4450", COOL)
    reef_life(layer, line, "cim", 26, (30, 74), kinds=("groga", "alga", "gorgonia", "massa"))
    shoal(layer, "castanyola", 70, 600, 290, 420, 130, (18, 38), ("#2B98A3", 0.35), seed="cim")
    for x, y, pose, size in ((250, 300, 0, 170), (390, 370, 2, 150), (960, 400, 1, 180)):
        layer.put(diver(size, "#0E3A4B", pose), x, y, flip=x < 500, haze=("#3FB9BB", 0.18))
        bubbles(layer, x + (72 if x < 500 else -82), y - 12, 11, 190, 5.5, x)
    particles(layer, "cim", 50)
    return layer


def ullastres_fons():
    layer = water("fonda", (0.7, -0.25), 0.35, "ulf")
    far_rock(layer, "fonda", "ulf1", [(-60, 260), (200, 330), (420, 560), (560, 860)])
    line = near_rock(layer, "ulf2", [(-60, 700), (300, 640), (620, 700), (900, 640), (1260, 600)], "#62565A", "#101C27", CORAL)
    rng = rng_of("ulf")
    for i, x in enumerate((70, 210, 370, 540, 700, 880, 1040, 1160)):
        size = rng.uniform(190, 340)
        white = i % 3 == 1
        layer.put(gorgonian(round(size), "#CFCDBF" if white else "#8E1D3A", 50 + i, "#FFFFFF" if white else "#D9607A"),
                  x, 690 - size * 0.42 + rng.uniform(-10, 24), flip=i % 2 == 0, angle=rng.uniform(-9, 9))
    reef_life(layer, line, "ulf", 18, (40, 90), kinds=("massa", "esponja"))
    layer.put(fish("serra", 170), 560, 330, angle=-4)
    layer.put(diver(260, "#071C2A", 2, True), 830, 200)
    torch_beam(layer, 712, 217, 158, 430, 14)
    bubbles(layer, 722, 178, 12, 160, 8, 9)
    particles(layer, "ulf", 130)
    return layer


# --- Llosa de Palamós ----------------------------------------------------------------------------


def llosa_replans():
    layer = water("blava", (0.5, -0.08), 0.65, "llosa")
    for i, (y, a) in enumerate(((430, 0.7), (540, 0.45))):
        far_rock(layer, "blava", f"llo{i}", [(-60, y), (300, y + 20), (700, y - 10), (1260, y + 40)], a)
    for i, (x, y, w) in enumerate(((900, 640, 620), (230, 700, 600))):  # lloses planes
        slab = [*ridge(f"lla{i}", [(x - w / 2, y), (x - w / 3, y - 50), (x + w / 3, y - 46), (x + w / 2, y + 6)], 14),
                (x + w * 0.42, y + 60), (x - w * 0.4, y + 66)]
        layer.fill(ellipse(x, y + 72, w * 0.46, 30), "#061722", 0.75, blur=10)
        rock(layer, slab, "#86786A", "#24343D", f"llb{i}", crust=WARM, cell=80)
        reef_life(layer, slab[:30], f"llc{i}", 11, (44, 100))
    near_rock(layer, "llo9", [(-60, 790), (500, 770), (1260, 750)], "#6E6258", "#15242E", WARM)
    shoal(layer, "sard", 11, 560, 350, 330, 120, (90, 150), ("#3391AE", 0.25), seed="llosa")
    shoal(layer, "castanyola", 40, 840, 180, 300, 90, (14, 28), ("#3391AE", 0.5), seed="llosb")
    particles(layer, "llosa")
    return layer


def llosa_vida():
    layer = water("fonda", (0.2, -0.1), 0.5, "llv")
    line = near_rock(layer, "llv1", [(-60, 420), (240, 470), (520, 610), (820, 650), (1260, 560)], "#7C6A5E", "#14222C", CORAL)
    reef_life(layer, line, "llv", 40, (54, 150))
    shoal(layer, "anthias", 30, 760, 340, 360, 170, (40, 76), ("#1B5D7F", 0.18), seed="llv", flip=True)
    layer.put(fish("mero", 320), 930, 540, angle=-5, flip=True)
    near = near_rock(layer, "llv2", [(-60, 720), (600, 740), (1260, 700)], "#7C6A5E", "#101B24", CORAL)
    reef_life(layer, near, "llw", 18, (60, 110), kinds=("massa", "esponja", "groga"))
    particles(layer, "llv")
    return layer


def llosa_lluna():
    layer = water("turquesa", (0.65, -0.05), 0.85, "lln")
    surface(layer, 260, "turquesa", "lln")
    layer.put(sunfish(400), 640, 380, angle=-7)
    shoal(layer, "barracuda", 15, 300, 590, 260, 90, (110, 170), ("#2B98A3", 0.4), seed="lln")
    layer.put(diver(150, "#0E4152", 1), 1020, 560, haze=("#2B98A3", 0.3))
    bubbles(layer, 952, 552, 10, 160, 5, 7)
    far_rock(layer, "turquesa", "lln", [(-60, 760), (400, 720), (800, 750), (1260, 690)], 0.7)
    particles(layer, "lln", 70)
    return layer


# --- El derelicte Boreas -------------------------------------------------------------------------


def _steel(layer, outline, seed, top="#5C6A66", bottom="#1B2A32", lit="#9DB3AE", rust=True):
    """Planxa vella: rovell i incrustacions."""
    with layer.clip(outline) as inner:
        inner.fill(outline, linear(top, bottom))
        if rust:
            inner.patches(f"{seed}r", 46, "#8A4B2C", 130, 180, 0.6)
            inner.patches(f"{seed}g", 24, "#7C8A4C", 150, 185, 0.4)
            inner.patches(f"{seed}m", 16, "#A3454B", 156, 188, 0.5)
        inner.texture(seed, 34, 0.55, 5)
        inner.volume(12, lit=lit, up=0.55, down=0.5)


def boreas_proa():
    layer = water("fonda", (0.3, -0.1), 0.55, "bor")
    sand(layer, 660, "#5E8790", "#1C3E4C", "bor", 0.1)
    hull = smooth([(250, 250), (270, 420), (330, 600), (390, 700), (700, 730), (1260, 740)], False, 8)
    deck = smooth([(1260, 420), (900, 372), (560, 322), (250, 250)], False, 8)
    _steel(layer, [*hull, *deck], "bor1")
    layer.fill([(620, 300), (1260, 380), (1260, 760), (760, 760)], linear("#1B5D7F", "#0E3853"), 0.3, blur=60)
    for i in range(7):
        layer.dot(430 + i * 74, 420 + i * 8, 11, "#0A1A24", 0.9)
        layer.line(ellipse(430 + i * 74, 420 + i * 8, 13, n=20), 2.5, "#8FA39F", 0.5)
    layer.line([(x, y - 42) for x, y in deck], 4, "#4A5B5A", caps=False)
    for x, y in deck[::5]:
        layer.line([(x, y), (x, y - 42)], 4, "#4A5B5A")
    layer.line([(300, 330), (200, 470), (150, 690)], 7, "#3E4D4E", curve=True)
    line = [(x, y) for x, y in deck if x < 1100][::-1]
    reef_life(layer, line, "bor", 24, (44, 110), kinds=("blanca", "gorgonia", "esponja", "groga", "massa"))
    layer.put(gorgonian(190, "#CFCDBF", 61, "#FFFFFF"), 300, 590, angle=70)
    layer.put(diver(210, "#0A2434", 1, True), 520, 170)
    torch_beam(layer, 427, 183, 165, 260, 12, strength=0.5)
    bubbles(layer, 428, 150, 11, 130, 7, 5)
    shoal(layer, "castanyola", 46, 880, 200, 290, 110, (16, 32), ("#1B5D7F", 0.45), seed="bor")
    layer.put(conger(210), 255, 735, flip=True, haze=("#1B5D7F", 0.2))
    particles(layer, "bor", 120)
    return layer


def boreas_pont():
    layer = water("fonda", (0.55, -0.15), 0.6, "pon")
    shoal(layer, "castanyola", 40, 300, 180, 260, 120, (16, 30), ("#1B5D7F", 0.5), seed="pon")
    _steel(layer, [(440, 250), (860, 262), (890, 600), (410, 600)], "pon1")
    _steel(layer, [(400, 232), (880, 244), (896, 276), (392, 268)], "pon2")
    for i in range(4):  # finestres amb el blau a l'altra banda
        x = 470 + i * 96
        pane = rect(x, 312 + i * 2, 68, 84, 12)
        layer.fill([(a - 6, b - 6) if b < 350 else (a + 2, b + 6) for a, b in pane], "#0B1A22")
        layer.fill(pane, linear("#3F8FAE", "#123F58"))
        layer.fill([(x + 10, 396), (x + 40, 312), (x + 58, 312), (x + 26, 396)], "#BFE0E4", 0.16)
    layer.fill(rect(560, 450, 96, 152, 6), "#061018")
    _steel(layer, [(690, 240), (700, 40), (716, 40), (728, 242)], "pon3")
    layer.line([(708, 60), (420, 236)], 2.5, "#31444A")
    layer.line([(708, 60), (1040, 560)], 2.5, "#31444A")
    line = near_rock(layer, "pon4", [(-60, 640), (300, 600), (700, 594), (1000, 590), (1260, 560)], "#58656A", "#101F29", ("#8A4B2C", "#7C8A4C", "#A3454B"))
    reef_life(layer, line, "pon", 26, (50, 130), kinds=("blanca", "gorgonia", "esponja", "groga", "massa"))
    layer.put(gorgonian(230, "#A3182A", 62, "#E4605A"), 905, 420, angle=-64)
    layer.put(sponge(110, "#E8A92F", 2), 470, 190)
    layer.put(sponge(90, "#D9662F", 1), 820, 206)
    layer.put(fish("escorpora", 130), 320, 585)
    shoal(layer, "anthias", 18, 640, 210, 220, 70, (36, 60), ("#1B5D7F", 0.1), seed="pon5")
    layer.put(diver(230, "#0A2434", 2), 1010, 250, flip=False)
    bubbles(layer, 905, 236, 12, 170, 8, 15)
    particles(layer, "pon", 120)
    return layer


def boreas_interior():
    """Des de dins de la bodega, mirant a fora."""
    layer = water("blava", (0.5, 0.1), 0.6, "int")
    shoal(layer, "castanyola", 46, 610, 330, 300, 150, (26, 54), ("#3391AE", 0.3), seed="int")
    layer.put(diver(300, "#0B3145", 1), 640, 430)
    bubbles(layer, 506, 412, 13, 230, 9, 3)
    opening = smooth([(300, 180), (520, 130), (820, 150), (960, 270), (940, 520), (820, 620), (420, 630), (280, 500)])
    wall = [(-10, -10), (W + 10, -10), (W + 10, H + 10), (-10, H + 10), (-10, -10), *opening, opening[0]]
    layer.fill(wall, linear("#0E1A20", "#060C11"))
    shade = Layer(W, H)
    _steel(shade, wall, "int1", "#4E5A56", "#0D161B")
    layer.over(shade, 0.72)
    for i in range(7):  # quadernes
        x = 40 + i * 190
        path = smooth([(x, -20), (x + (600 - x) * 0.1, 60), (x + (600 - x) * 0.16, 130)], False)
        layer.line(path, 15, "#26343A", caps=False)
        layer.line([(a - 4, b) for a, b in path], 3, "#61736F", 0.6, caps=False)
    layer.line([*opening, opening[0]], 7, "#93A79F", 0.6, caps=False, blur=1)
    for x, y, a, size in ((300, 560, 50, 170), (945, 300, -100, 190), (520, 640, 0, 150), (700, 126, 180, 160)):
        layer.put(gorgonian(size, "#8E1D3A", size, "#D9607A"), x, y, angle=a)
    floor = near_rock(layer, "int2", [(-60, 690), (400, 720), (1260, 680)], "#47514F", "#070D12", ("#8A4B2C", "#A3454B"))
    reef_life(layer, floor, "int", 14, (40, 100), kinds=("esponja", "massa", "blanca"))
    light_rays(layer, 620, -150, "#86CDD6", 0.4, "int", 30)
    particles(layer, "int", 110)
    return layer


# --- Illes Formigues -----------------------------------------------------------------------------


def formigues_illots():
    layer = sky("mati", 400, (300, 320), 0.7, "for")
    hills(layer, 404, [(820, 404), (980, 340), (1230, 300)], "#7C8A78", "for", haze=("#E8B79A", 0.45))
    sea(layer, 400, "mati", 300, "for")
    rocks_at_sea(layer, [(560, 482), (640, 400), (760, 350), (900, 380), (1010, 430), (1090, 486)], "for1", "#C7A37C", "#5B4A40")
    lighthouse(layer, 790, 364, 150)
    rocks_at_sea(layer, [(300, 560), (350, 520), (430, 508), (500, 530), (540, 562)], "for2", "#C7A37C", "#5B4A40", 18)
    rocks_at_sea(layer, [(1030, 640), (1090, 596), (1190, 570), (1260, 590), (1270, 650)], "for3", "#B8946E", "#4E4038", 22)
    layer.put(dive_boat(230), 200, 470)
    wake(layer, 200, 508, 210, "for")
    return layer


def formigues_canal():
    layer = water("turquesa", (0.5, -0.02), 1.0, "can")
    surface(layer, 210, "turquesa", "can")
    far_rock(layer, "turquesa", "can0", [(250, 860), (440, 640), (620, 600), (800, 650), (960, 860)], 0.68)
    left = ridge("can1", [(430, 900), (330, 640), (390, 420), (300, 210), (340, -40)], 60)
    right = ridge("can2", [(850, -40), (900, 190), (800, 400), (880, 620), (790, 900)], 60)
    rock(layer, [(-60, 900), *left, (-60, -40)], "#8A8068", "#173039", "can1", crust=WARM, r=40)
    rock(layer, [(1260, -40), *right, (1260, 900)], "#8A8068", "#173039", "can2", crust=WARM, r=40)
    cover(layer, "can", 24, 60, 800, CORAL, (12, 40), 0, 290)
    cover(layer, "cam", 24, 60, 800, CORAL, (12, 40), 900, 1200)
    for x, y, a, size, n in ((380, 470, -72, 230, 71), (350, 690, -80, 200, 72), (840, 420, 74, 240, 73), (845, 640, 70, 190, 74)):
        layer.put(gorgonian(size, "#A3182A", n, "#E4605A"), x + (54 if a < 0 else -54), y, angle=a)
    for x, y, pose, size in ((610, 360, 1, 210), (700, 520, 0, 150)):
        layer.put(diver(size, "#0B3A4A", pose), x, y)
        bubbles(layer, x - size * 0.44, y - 10, 12, 220, size / 28, x)
    shoal(layer, "oblada", 20, 600, 200, 190, 70, (40, 66), ("#2B98A3", 0.3), seed="can")
    particles(layer, "can", 60)
    return layer


def _split(above, below, y, seed):
    """Mig dins i mig fora: la línia de l'aigua travessa la imatge."""
    layer = Layer(W, H)
    layer.im.alpha_composite(above.im)
    edge = [(x, y + 16 * math.sin(x / 190 + 1) + 6 * math.sin(x / 61)) for x in range(-10, W + 30, 12)]
    with layer.clip(ground(edge, H + 10)) as inner:
        inner.im.alpha_composite(below.im)
    layer.line([(x, b + 9) for x, b in edge], 20, "#DDF3EE", 0.4, blur=6)
    layer.line(edge, 7, "#F4FBF8", 0.9, blur=0.8)
    layer.line([(x, b + 6) for x, b in edge], 2.5, "#0F4C5C", 0.5, blur=0.8)
    return layer


def formigues_dues_aigues():
    above = sky("dia", 330, (980, 80), 0.9, "due")
    hills(above, 330, [(-60, 260), (160, 230), (340, 330)], "#7C8F74", "due", haze=("#9CCFE0", 0.45))
    sea(above, 326, "dia", None, "due", bottom=460)
    rocks_at_sea(above, [(520, 400), (600, 260), (740, 170), (900, 210), (1040, 300), (1130, 400)], "due1", "#CDA980", "#5B4A40")
    below = water("turquesa", (0.3, 0.3), 0.7, "duf")
    far_rock(below, "turquesa", "due2", [(-60, 660), (200, 700), (420, 860)], 0.7)
    line = near_rock(below, "due3", [(380, 880), (470, 700), (540, 520), (560, 300), (1100, 300), (1160, 540), (1260, 640)], "#8D8064", "#1F4650", COOL)
    cover(below, "due", 26, 430, 780, CORAL, (12, 36), 600, 1100)
    reef_life(below, line, "due", 12, (40, 90), kinds=("alga", "massa", "groga"))
    shoal(below, "salpa", 14, 250, 540, 200, 90, (50, 86), ("#2B98A3", 0.25), seed="due", flip=True)
    return _split(above, below, 395, "due")


# --- Cova del Dofí -------------------------------------------------------------------------------


def _cave(layer, opening, seed, top="#2B2E33", bottom="#070C11", crust=("#7C3B63", "#8C4A55")):
    wall = [(-10, -10), (W + 10, -10), (W + 10, H + 10), (-10, H + 10), (-10, -10), *opening, opening[0]]
    layer.fill(wall, bottom)
    shade = Layer(W, H)
    with shade.clip(wall) as inner:
        inner.fill(wall, radial((0, light(top, 0.3)), (0.45, top), (1, bottom), r=0.62))
        for i, color in enumerate(crust):
            inner.patches(f"{seed}{i}", 50, color, 140, 190, 0.5)
        inner.texture(seed, 120, 0.9, 5)
        inner.texture(f"{seed}b", 20, 0.5, 3)
    layer.over(shade)
    layer.line([*opening, opening[0]], 9, "#9CCFD6", 0.45, caps=False, blur=5)


def dofi_boca():
    layer = water("blava", (0.5, 0.05), 0.9, "dof")
    sand(layer, 600, "#9CC4B4", "#3B7C88", "dof", 0.4)
    shoal(layer, "oblada", 18, 640, 290, 200, 80, (34, 58), ("#3391AE", 0.3), seed="dof")
    layer.put(diver(250, "#0B3145", 0), 660, 420)
    bubbles(layer, 550, 405, 12, 200, 8, 4)
    opening = smooth(ridge("dof1", [(330, 620), (300, 430), (390, 250), (560, 160), (760, 170), (900, 290), (930, 470), (880, 640), (620, 690)], 34, 2), n=3)
    _cave(layer, opening, "dof")
    for x, y, r, n in ((420, 210, 90, 1), (880, 250, 100, 2), (650, 128, 80, 3)):
        layer.put(sponge(r, ("#C2452F", "#E39A2C", "#7C3B63")[n - 1], n, "massa"), x, y, angle=180)
    light_rays(layer, 620, -60, "#86CDD6", 0.35, "dof", 34)
    particles(layer, "dof", 100)
    return layer


def dofi_sostre():
    layer = water("nit", None, 0, "sos")
    layer.fill(ellipse(1100, 560, 260, 210), "#2A86A3", 0.85, blur=60)
    roof = ridge("sos1", [(-60, 330), (200, 380), (520, 300), (800, 360), (1000, 260), (1260, 330)], 50)
    rock(layer, [(-60, -60), (1260, -60), *roof[::-1]], "#3A3038", "#6B4A52", "sos1", crust=CORAL, cell=120)
    from .fauna import red_coral

    for i, (x, size) in enumerate(((110, 190), (290, 250), (500, 210), (690, 240), (860, 170))):
        layer.put(red_coral(size, 10 + i), x, 330 + size * 0.27 + (i % 2) * 16, angle=180 + (i - 2) * 5)
    line = near_rock(layer, "sos2", [(-60, 720), (480, 740), (900, 690), (1260, 600)], "#3E3A42", "#05090E", CORAL)
    reef_life(layer, line, "sos", 12, (40, 90), kinds=("massa", "esponja"))
    layer.put(diver(330, "#0A1E2B", 0, True, rim="#9CCFD6"), 800, 590, angle=-10)
    torch_beam(layer, 653, 630, -128, 560, 17, strength=0.75)
    bubbles(layer, 660, 560, 11, 190, 9, 8)
    particles(layer, "sos", 130)
    return layer


def dofi_entrada():
    layer = sky("serena", 250, (980, 70), 0.6, "ent")
    sea(layer, 246, "serena", None, "ent")
    cliff = ridge("ent1", [(-60, 30), (240, 60), (430, 120), (600, 230), (640, 420), (700, 560)], 44)
    rock(layer, [*cliff, (560, 580), (-60, 620)], "#C79B72", "#5A4438", "ent1", crust=("#8A7B55", "#A9704F"), cell=130, r=34)
    rng = rng_of("pinsent")
    from .exterior import pine

    for x, y in cliff[2:60:5]:
        pine(layer, x, y + 4, rng.uniform(34, 62), "#35593B", rng)
    mouth = smooth([(150, 604), (170, 470), (260, 390), (370, 400), (440, 490), (470, 590)], False)
    layer.fill([*mouth, (470, 620), (150, 625)], linear("#0A1218", "#123B47"))
    layer.fill(ellipse(310, 602, 150, 16), "#3FA0AC", 0.7, blur=6)
    wake(layer, 320, 608, 720, "ent", 0.9)
    layer.put(rib(330), 900, 520)
    wake(layer, 900, 562, 300, "enu")
    layer.put(buoy(120), 640, 660)
    wake(layer, 640, 690, 60, "env")
    return layer


# --- Platja d'Aro --------------------------------------------------------------------------------


def aro_transsecte():
    """Un cens: la cinta mètrica estesa i el quadrat de mostreig."""
    layer = water("clara", (0.4, -0.08), 0.6, "aro")
    sand(layer, 430, "#DCDDB9", "#8FB0A0", "aro", 0.55)
    far_rock(layer, "clara", "aro1", [(900, 880), (1000, 660), (1100, 520), (1260, 440)], 0.18)
    posidonia(layer, -20, 420, 510, 90, "aro1", 0.5, 0.3, depth=("#72CCC6", 0.45))
    tape = smooth([(60, 800), (420, 640), (760, 520), (1010, 450)], False, 12)
    layer.line([(x + 4, y + 7) for x, y in tape], [16, 6], "#3E5A4E", 0.4, blur=3, caps=False)
    layer.line(tape, [15, 5], "#F5C43A", caps=False)
    for i, (x, y) in enumerate(tape[1:-1]):
        near = 1 - i / len(tape)
        layer.line([(x - 3 * near, y - 6 * near), (x + 2 * near, y + 6 * near)], 1 + 1.4 * near, "#2B2410")
    quad = [(430, 560), (720, 560), (790, 720), (400, 720)]  # el quadrat, en perspectiva
    layer.line([(x + 5, y + 9) for x, y in [*quad, quad[0]]], 11, "#3E5A4E", 0.4, blur=4, caps=False)
    layer.line([*quad, quad[0]], 11, "#F4F5F2")
    for f in (1 / 3, 2 / 3):
        layer.line([(430 + 290 * f, 560), (400 + 390 * f, 720)], 2, "#F4F5F2", 0.9)
        y = 560 + 160 * (f**1.15)
        layer.line([(430 - 30 * f, y), (720 + 70 * f, y)], 2, "#F4F5F2", 0.9)
    layer.put(starfish(84, seed=8), 520, 610, angle=20)
    layer.put(urchin(80, seed=9), 680, 680)
    layer.put(algae(90, "#5E6B2C", 1), 610, 580)
    layer.put(diver(330, "#0E3F4E", 0), 900, 250, angle=8)
    bubbles(layer, 752, 262, 13, 210, 9, 4)
    layer.put(fish("donzella", 130), 250, 420, angle=-5)
    particles(layer, "aro", 40)
    return layer


def aro_platja():
    layer = sky("serena", 330, (220, 90), 0.7, "arp")
    hills(layer, 334, [(560, 334), (760, 250), (980, 200), (1230, 170)], "#7C8F74", "arp", haze=("#BFE0E3", 0.35))
    village(layer, 720, 1010, 332, "arp", 30, church=False)
    sea(layer, 330, "serena", None, "arp", bottom=620)
    rocks_at_sea(layer, [(930, 520), (1000, 420), (1100, 380), (1190, 400), (1270, 520)], "arp1", "#CFA67E", "#6A5344")
    layer.put(rib(210), 420, 420)
    wake(layer, 420, 448, 190, "arp")
    beach(layer, 590, "arp", slope=40)
    from .objectes import crate, fins, tank

    for i in range(4):  # l'equip, a punt a la sorra
        layer.fill(ellipse(192 + i * 84, 742, 54, 9), "#6B5B38", 0.45, blur=5)
        layer.put(tank(230, ("#E3B23A", "#D7DCDB")[i % 2]), 180 + i * 84, 632, angle=3 - i * 2)
    layer.fill(ellipse(660, 762, 130, 12), "#6B5B38", 0.45, blur=6)
    layer.put(fins(210, "#D9482E"), 690, 626, angle=-10)
    layer.put(crate(230), 655, 690)
    return layer


def aro_roques():
    layer = water("clara", (0.75, -0.08), 0.7, "arr")
    surface(layer, 140, "clara", "arr")
    sand(layer, 560, "#DDE0BE", "#94B8A6", "arr", 0.65)
    for i, (x, y, r) in enumerate(((240, 690, 230), (980, 680, 300), (600, 620, 120))):
        outline = ridge(f"arr{i}", [(x - r, y + 40), (x - r * 0.7, y - r * 0.4), (x - r * 0.1, y - r * 0.66), (x + r * 0.6, y - r * 0.46), (x + r, y + 40)], 24)
        layer.fill(ellipse(x, y + 40, r * 1.05, 20), "#35594E", 0.45, blur=9)
        rock(layer, outline, "#A3957A", "#3B5654", f"arr{i}", crust=COOL, cell=80)
        settle(layer, x, y + 42, r)
        reef_life(layer, outline[6:-6], f"ars{i}", 9, (40, 96), kinds=("alga", "alga", "massa", "groga"))
    shoal(layer, "variada", 10, 590, 380, 270, 110, (80, 140), ("#72CCC6", 0.18), seed="arr")
    layer.put(fish("fadri", 170), 780, 560, angle=7, flip=True)
    layer.put(octopus(190, seed=4), 590, 585)
    particles(layer, "arr", 40)
    return layer


# --- Cadaqués ------------------------------------------------------------------------------------


def cadaques_poble():
    layer = sky("tarda", 400, (210, 260), 0.8, "cad")
    hills(layer, 410, [(-60, 330), (200, 250), (520, 190), (860, 230), (1230, 160)], "#6F7A66", "cad", haze=("#D98E6A", 0.35))
    village(layer, 300, 1010, 414, "cad", 62, walls=["#FDF8EE", "#F8EFE0", "#FFFFFF"])
    sea(layer, 410, "tarda", 210, "cad")
    pier(layer, 408, 250, 1060, 16, "cad", "#9C8C7C")
    for x, y, size, flip in ((760, 560, 250, 0), (420, 610, 210, 1), (1040, 660, 290, 1)):
        boat = llagut(size, ("#F4EFE0", "#E8EEF0", "#F3E3C8")[size % 3], ("#2C6E8F", "#A8402E", "#01614B")[size % 3], False)
        layer.put(boat, x, y - size * 0.34, flip=flip)
        layer.fill(ellipse(x, y + size * 0.05, size * 0.42, size * 0.05), "#14303F", 0.45, blur=5)
        wake(layer, x, y, size * 0.9, size, 0.4)
    return layer


def cadaques_cala():
    layer = water("turquesa", (0.45, -0.04), 0.9, "cal")
    surface(layer, 200, "turquesa", "cal")
    far_rock(layer, "turquesa", "cal1", [(-60, 300), (160, 420), (330, 620), (470, 860)], 0.5)
    far_rock(layer, "turquesa", "cal2", [(760, 860), (940, 560), (1100, 420), (1260, 340)], 0.5)
    sand(layer, 640, "#D5E0C2", "#86B5A8", "cal", 0.7)
    near_line = near_rock(layer, "cal3", [(880, 900), (980, 700), (1120, 640), (1260, 600)], "#A3957A", "#34504F", COOL)
    reef_life(layer, near_line, "cal", 10, (60, 120), kinds=("alga", "massa", "groga"))
    hull = smooth([(520, 62), (600, 104), (720, 116), (840, 104), (900, 60)], False, 10)
    layer.fill([*hull, (910, -20), (510, -20)], linear("#3B7280", "#12333F"), 0.95)  # el buc, vist des de sota
    layer.line([(880, 90), (910, 230), (890, 560), (840, 700)], 2.4, "#E9F2EC", 0.8, curve=True)
    for x, y, pose, flip in ((430, 330, 0, 0), (560, 430, 1, 0), (330, 480, 2, 0)):
        layer.put(diver(210, "#0C4150", pose), x, y, flip=flip, haze=("#3FB9BB", 0.14))
        bubbles(layer, x - 92, y - 12, 11, 210, 6, x)
    shoal(layer, "salpa", 14, 720, 590, 180, 60, (50, 84), ("#3FB9BB", 0.2), seed="cal", flip=True)
    particles(layer, "cal", 40)
    return layer


def cadaques_nacres():
    layer = water("verda", (0.3, -0.05), 0.6, "nacs")
    sand(layer, 520, "#CBD2AC", "#6F9482", "nacs", 0.35)
    for i, (y, h, d) in enumerate(((540, 90, 0.5), (620, 130, 0.28))):
        posidonia(layer, -20, 1220, lambda x, y=y: y + 16 * math.sin(x / 120 + y), h, f"nacs{i}", 0.45, 0.3, depth=("#5FAE95", d))
    for x, y, size, a, n, mist in ((250, 510, 210, -5, 3, 0.25), (980, 500, 230, 6, 4, 0.22), (660, 540, 320, -3, 5, 0)):
        layer.put(nacra(size, n), x, y, angle=a, haze=("#5FAE95", mist))
    layer.put(octopus(230, seed=3), 420, 660)
    posidonia(layer, -20, 1220, 850, 190, "nacs9", 0.34, 0.3)
    layer.put(diver(210, "#0E3F3E", 2), 850, 230, haze=("#5FAE95", 0.2))
    bubbles(layer, 756, 218, 11, 170, 6, 6)
    particles(layer, "nacs", 80)
    return layer


# --- Blanes --------------------------------------------------------------------------------------


def blanes_prat():
    layer = water("clara", (0.3, -0.05), 0.7, "bla")
    surface(layer, 150, "clara", "bla")
    sand(layer, 520, "#DDE0BE", "#8FB5A2", "bla", 0.6)
    for i, (x0, x1, y, h, d) in enumerate(((-20, 760, 560, 90, 0.5), (420, 1220, 600, 120, 0.3), (-20, 520, 690, 180, 0.1), (800, 1220, 760, 200, 0))):
        posidonia(layer, x0, x1, lambda x, y=y: y + 12 * math.sin(x / 90), h, f"bla{i}", 0.5, 0.3, depth=("#72CCC6", d))
    outline = ridge("bla5", [(540, 760), (600, 660), (700, 620), (800, 660), (850, 760)], 20)
    rock(layer, outline, "#9C8D72", "#3E5854", "bla5", crust=COOL, cell=70)
    settle(layer, 695, 762, 158)
    layer.put(starfish(110, seed=6), 690, 690, angle=10)
    shoal(layer, "sard", 8, 800, 330, 250, 110, (110, 180), ("#72CCC6", 0.2), seed="bla")
    layer.put(fish("tord", 190), 330, 470, angle=-4, flip=True)
    posidonia(layer, -20, 300, 860, 250, "bla9", 0.34, 0.3)
    particles(layer, "bla", 40)
    return layer


def blanes_roca():
    layer = sky("tarda", 420, (860, 330), 0.9, "blr")
    hills(layer, 424, [(-60, 340), (200, 320), (420, 424)], "#5D6660", "blr", haze=("#D98E6A", 0.35))
    sea(layer, 420, "tarda", 860, "blr", bottom=640)
    rocks_at_sea(layer, [(330, 560), (420, 380), (540, 260), (640, 300), (720, 420), (800, 562)], "blr1", "#A87C5C", "#3A2E30", 40)
    rocks_at_sea(layer, [(780, 570), (830, 520), (900, 510), (960, 572)], "blr2", "#A87C5C", "#3A2E30", 18)
    layer.put(sailboat(70), 1050, 392)
    beach(layer, 620, "blr", "#C9A684", 36)
    return layer


def blanes_pop():
    layer = water("verda", (0.7, -0.08), 0.55, "blp")
    line = near_rock(layer, "blp1", [(-60, 380), (200, 440), (420, 560), (700, 640), (1260, 690)], "#8A8068", "#20403F", COOL)
    reef_life(layer, line, "blp", 24, (50, 130), kinds=("alga", "alga", "massa", "groga"))
    sand(layer, 700, "#CBD2AC", "#7E9F8A", "blp", 0.35)
    layer.put(octopus(360, "#9C5A3A", 7), 640, 560)
    posidonia(layer, 860, 1220, 810, 210, "blp", 0.4, 0.25)
    shoal(layer, "oblada", 22, 800, 250, 320, 120, (50, 90), ("#5FAE95", 0.3), seed="blp")
    particles(layer, "blp", 70)
    return layer


# --- Palamós -------------------------------------------------------------------------------------


def palamos_plantada():
    layer = water("clara", (0.55, -0.06), 0.65, "pla")
    sand(layer, 400, "#DDE0BE", "#8FB5A2", "pla", 0.6)
    posidonia(layer, -20, 1220, lambda x: 425 + 8 * math.sin(x / 80), 60, "pla0", 0.5, 0.25, depth=("#72CCC6", 0.55))
    for row in range(5):  # la quadrícula de feixos, en perspectiva
        y, size = 470 + row * row * 17, 40 + row * 24
        for col in range(-4, 5):
            x = 600 + col * (92 + row * 42) + (row % 2) * 30
            if -40 < x < W + 40:
                shoot(layer, x, y, size, f"{row}{col}")
    layer.line([(60, 480), (-20, 760)], 3, "#F4F5F2", 0.7)
    layer.line([(1130, 480), (1230, 760)], 3, "#F4F5F2", 0.7)
    for x, y in ((66, 470), (1126, 470)):
        layer.put(buoy(64, "#F0A52C", False), x, y - 60)
        layer.line([(x, y - 48), (x, y + 8)], 1.6, "#F4F5F2")
    layer.put(diver(340, "#0E3F4E", 2), 760, 270, angle=12)
    bubbles(layer, 610, 292, 13, 230, 9, 2)
    layer.put(diver(190, "#14505C", 0), 300, 290, haze=("#72CCC6", 0.25), flip=True)
    particles(layer, "pla", 40)
    return layer


def palamos_practiques():
    """La plataforma i el cap de descens de les pràctiques de mar."""
    layer = water("turquesa", (0.45, -0.05), 0.8, "pra")
    surface(layer, 190, "turquesa", "pra")
    sand(layer, 600, "#D5DCBE", "#84AFA2", "pra", 0.65)
    layer.put(buoy(120, flag=False), 600, 20)
    layer.line([(600, 60), (604, 640)], 3, "#F4F5F2")
    layer.fill(ellipse(604, 664, 60, 12), "#35594E", 0.5, blur=6)
    layer.fill(rect(572, 626, 64, 36, 5), linear("#B8BDB8", "#6F7B7B"))
    frame = [(200, 640), (440, 640), (490, 720), (150, 720)]
    layer.line([(x + 6, y + 12) for x, y in [*frame, frame[0]]], 10, "#35594E", 0.4, blur=5, caps=False)
    layer.line([*frame, frame[0]], 10, "#E0A83A")
    for x, y, pose, flip, size in ((440, 420, 0, 1, 260), (780, 350, 1, 0, 270), (850, 510, 2, 0, 240)):
        layer.put(diver(size, "#0C4150", pose), x, y, flip=flip, angle=6 if flip else -5)
        bubbles(layer, x + (110 if flip else -118), y - 16, 12, 230, 8, x)
    shoal(layer, "castanyola", 24, 1030, 210, 130, 80, (18, 32), ("#3FB9BB", 0.4), seed="pra")
    particles(layer, "pra", 50)
    return layer


def palamos_badia():
    layer = sky("mati", 380, (620, 330), 0.8, "bad")
    hills(layer, 384, [(-60, 300), (200, 250), (420, 384)], "#7C8A78", "bad", haze=("#E8B79A", 0.45))
    hills(layer, 384, [(760, 384), (960, 290), (1230, 240)], "#7C8A78", "bae", haze=("#E8B79A", 0.45))
    village(layer, 850, 1190, 386, "bad", 44)
    sea(layer, 380, "mati", 620, "bad")
    # La proa des d'on es mira
    bow = smooth([(-40, 900), (160, 700), (420, 560), (600, 520), (780, 560), (1040, 700), (1240, 900)], False, 10)
    layer.fill(bow, linear("#F7F8F5", "#C5CDCB", "#98A4A5"))
    layer.line(bow, 9, "#01614B", caps=False)
    inner = smooth([(80, 900), (260, 730), (460, 620), (600, 592), (740, 620), (940, 730), (1120, 900)], False, 10)
    layer.fill(inner, linear("#DADFDB", "#A9B3B2"))
    layer.line([(600, 522), (600, 440)], 6, "#C7D0D0")
    rail = smooth([(60, 740), (300, 560), (600, 462), (900, 560), (1140, 740)], False, 10)
    layer.line(rail, 7, "#DCE3E2", caps=False)
    for x in (300, 900):
        layer.line([(x, 562), (x + (18 if x < 600 else -18), 650)], 6, "#C7D0D0")
    from .objectes import fins, mask

    layer.line(rect(520, 742, 160, 90, 14) + [(534, 742)], 3, "#8D9A9D", 0.8, caps=False)
    layer.put(fins(210, "#1F7F97"), 380, 742, angle=64)
    layer.put(mask(130, "#D9482E"), 800, 742, angle=-8)
    layer.fill(ellipse(600, 690, 70, 26), linear("#A98B5E", "#6B5436"))
    for i in range(4):
        layer.line(ellipse(600, 690, 62 - i * 14, 22 - i * 5, n=30), 4, ("#D9BE8C", "#8D7040")[i % 2], caps=False)
    return layer


# --- Platges de la seu ---------------------------------------------------------------------------


def forum_platja():
    layer = sky("dia", 400, (210, 110), 0.7, "fum")
    sea(layer, 396, "dia", 210, "fum", bottom=640)
    for x, y, r in ((120, 470, 70), (270, 480, 60), (1060, 462, 90)):  # escullera
        rocks_at_sea(layer, [(x - r, y), (x - r * 0.5, y - r * 0.5), (x + r * 0.4, y - r * 0.55), (x + r, y)], f"fum{x}", "#A9A79C", "#4E5558", 14)
    layer.fill([(640, 236), (1240, 120), (1240, 150), (660, 262)], linear("#4E6C86", "#22384C"))  # pèrgola
    for i in range(12):
        x = 660 + i * 50
        layer.line([(x, 232 - (x - 640) * 0.193), (x + 14, 258 - (x - 640) * 0.187)], 2, "#9DB7C4", 0.7)
    for x, y in ((760, 232), (980, 190), (1170, 156)):
        layer.line([(x, y), (x - 26, 560)], 10, "#DDE2DF")
        layer.line([(x, y), (x + 30, 560)], 10, "#B9C3C4")
    beach(layer, 600, "fum", "#D9C9A0", 30)
    layer.put(buoy(90), 560, 520)
    return layer


def sant_adria_platja():
    layer = sky("tarda", 400, (300, 300), 0.9, "adr")
    hills(layer, 404, [(-60, 360), (160, 340), (360, 404)], "#5D6660", "adr", trees=False, haze=("#D98E6A", 0.5))
    for x in (780, 870, 960):  # les tres xemeneies
        layer.fill([(x - 17, 404), (x - 11, 90), (x + 11, 90), (x + 17, 404)], linear("#C9B6A4", "#8D7F7A", "#4E4E58", angle=0))
        for y in (100, 126):
            layer.fill(rect(x - 12, y, 24, 9), "#9C4A3A", 0.8)
    layer.fill(rect(730, 330, 290, 76), linear("#8F8079", "#55535C"))
    for i in range(11):
        layer.fill(rect(744 + i * 25, 346, 14, 36), "#3A3F4A", 0.7)
    sea(layer, 400, "tarda", 300, "adr", bottom=640)
    beach(layer, 610, "adr", "#CDAE88", 34)
    for x, y, a in ((520, 712, 8), (570, 704, -6)):  # petjades
        layer.fill(ellipse(x, y, 7, 15, a), "#7A6248", 0.5, blur=1.5)
    for x in range(620, 1000, 62):
        layer.fill(ellipse(x, 700 - (x - 620) * 0.07 + (x // 62 % 2) * 16, 6.5, 13, 76), "#7A6248", 0.45, blur=1.5)
    return layer


def forum_fons():
    layer = water("verda", (0.5, -0.08), 0.5, "fof")
    surface(layer, 120, "verda", "fof")
    sand(layer, 480, "#C9C79C", "#73937E", "fof", 0.45)
    from .objectes import can, glass_bottle, pet_bottle, tyre

    layer.put(tyre(250), 890, 610, angle=-6)
    layer.put(fish("serra", 130), 760, 520, angle=-4)
    for piece, x, y, a in ((pet_bottle(150), 330, 640, 74), (can(80, "#A8402E"), 520, 570, 60),
                           (glass_bottle(130), 620, 700, -70), (can(64, "#2C6E8F"), 200, 560, -40)):
        layer.fill(ellipse(x, y + 22, 64, 9), "#2E4A3C", 0.45, blur=5)
        layer.put(piece, x, y, angle=a)
    for x, y, pose, flip in ((390, 300, 1, 1), (800, 260, 0, 0)):
        layer.put(diver(300, "#0E3F3E", pose), x, y, flip=flip, angle=8 if flip else -6)
        bubbles(layer, x + (128 if flip else -134), y - 14, 11, 170, 8, x)
    posidonia(layer, -20, 200, 830, 130, "fof", 0.35, 0.3)
    particles(layer, "fof", 120)
    return layer


# --- Vaixells i ports ----------------------------------------------------------------------------


def sortida_vaixell():
    layer = sky("dia", 400, (930, 110), 0.8, 1)
    hills(layer, 404, [(-20, 300), (200, 250), (420, 330), (560, 404)], "#6F7F5A", 1, haze=("#9CCFE0", 0.35))
    sea(layer, 400, "dia", 930, 1)
    village(layer, 250, 520, 402, 1, 40)
    layer.put(dive_boat(700), 620, 480)
    wake(layer, 620, 590, 660, 1)
    layer.put(buoy(150), 1080, 640)
    wake(layer, 1080, 672, 70, 3)
    return layer


def llanxa():
    layer = sky("serena", 350, (250, 90), 0.8, "lla")
    hills(layer, 354, [(500, 354), (760, 260), (1230, 190)], "#7C8F74", "lla", haze=("#BFE0E3", 0.4))
    sea(layer, 350, "serena", 250, "lla", calm=1.3)
    rng = rng_of("esquitx")
    for _ in range(90):  # l'estela
        f = rng.random()
        layer.fill(ellipse(840 + f * 400, 600 + f * 40 + rng.uniform(-16, 16) * (1 + f), rng.uniform(8, 40), rng.uniform(2, 7)),
                   "#FBFDFB", rng.uniform(0.3, 0.85), blur=1.2)
    layer.put(rib(760), 540, 510, angle=5)
    wake(layer, 560, 622, 640, "lla", 0.95)
    return layer


def port_alba():
    layer = sky("mati", 360, (340, 300), 0.8, "por")
    village(layer, 560, 1210, 366, "por", 66)
    sea(layer, 360, "mati", 340, "por")
    pier(layer, 362, 480, 1210, 30, "por", "#B5A594")
    lighthouse(layer, 180, 376, 170)
    pier(layer, 374, 60, 330, 34, "pos", "#B5A594")
    for x, y, size, n in ((880, 440, 330, 0), (420, 560, 430, 1)):
        boat = dive_boat(size, stripe=("#A8402E", "#01614B")[n])
        reflection(layer, boat, x, y + size * 0.27, a=0.22)
        layer.put(boat, x, y)
        wake(layer, x, y + size * 0.19, size * 0.85, size, 0.4)
    boat = llagut(260, sail=False)
    layer.put(boat, 980, 520)
    wake(layer, 980, 610, 220, "pot", 0.4)
    return layer


def port_nit():
    layer = sky("nit", 380, (230, 110), 0.3, 3)
    hills(layer, 384, [(500, 384), (800, 300), (1230, 260)], "#22384A", 3, trees=False)
    sea(layer, 380, "nit", 230, 3)
    village(layer, 560, 1200, 386, 5, 60, lit=True)
    rng = rng_of("llums")
    for _ in range(150):  # els llums del poble a l'aigua
        x, y = rng.uniform(560, 1200), 392 + 170 * rng.random() ** 1.6
        layer.fill(ellipse(x, y, rng.uniform(4, 16), 1.5), "#F7C65B", rng.uniform(0.15, 0.6))
    pier(layer, 384, 150, 520, tone="#56636B")
    lighthouse(layer, 330, 384, 190, lit=(-9, 172))
    layer.put(dive_boat(420, "#8FA0A6", "#0B3A33", night=True), 760, 560)
    wake(layer, 760, 636, 380, "nit", 0.3)
    return layer


def boia_senyal():
    layer = sky("gris", 330, None, 0.9, "boi")
    sea(layer, 330, "gris", None, "boi", calm=1.6)
    layer.put(dive_boat(190), 260, 345)
    wake(layer, 260, 376, 170, "boi", 0.5)
    layer.put(buoy(560), 690, 430, angle=-7)
    wake(layer, 700, 640, 320, "boj", 0.9)
    layer.line([(620, 640), (420, 720), (300, 810)], [4, 7], "#F0A52C", curve=True)
    return layer


def coberta_ampolles():
    """La coberta, a punt: ampolles, caixes i aletes."""
    from .objectes import fins, mask, tank

    layer = sky("dia", 260, (980, 80), 0.7, "cob")
    hills(layer, 264, [(-60, 200), (260, 170), (560, 264)], "#7C8F74", "cob", haze=("#9CCFE0", 0.4))
    sea(layer, 260, "dia", 980, "cob", bottom=470)
    layer.line([(-10, 330), (1210, 330)], 9, "#DCE3E2")
    for x in range(60, 1240, 220):
        layer.line([(x, 330), (x, 480)], 8, "#C7D0D0")
    planks(layer, 470, tone="#B58E63", seed="cob")
    layer.fill(rect(-10, 452, 1220, 26), linear("#FFFFFF", "#B9C3C4"))
    for i in range(6):
        tone = ("#E3B23A", "#D7DCDB", "#3E7F92")[i % 3]
        layer.fill(ellipse(250 + i * 120, 662, 62, 12), "#3A2A1C", 0.45, blur=6)
        layer.put(tank(430, tone), 250 + i * 120, 450)
    layer.line([(170, 520), (930, 520)], 13, "#8D9A9D")
    layer.line([(170, 517), (930, 517)], 4, "#E4E8E7")
    layer.put(fins(270, "#1F5FA8"), 1040, 690, angle=-62)
    layer.put(mask(170), 130, 720)
    return layer


def escala():
    """El vaixell vist des de l'aigua, amb l'escala i els qui pugen."""
    layer = water("turquesa", (0.7, -0.05), 1.0, "esc")
    surface(layer, 330, "turquesa", "esc")
    hull = smooth([(-60, 190), (120, 250), (420, 270), (640, 236), (700, 150)], False, 12)
    with layer.clip([*hull, (700, -20), (-60, -20)]) as inner:
        inner.fill(rect(-60, -20, 800, 320), linear("#8C2B24", "#5E1C1A", "#2E1418"))
        inner.texture("buc", 30, 0.35)
        inner.volume(20, up=0, down=0.6)
    layer.line([(300, 262), (340, 330), (420, 262)], 8, "#3B474C")
    layer.fill(ellipse(376, 330, 9, 44, 82), "#C79A4A")
    for x in (760, 812):
        layer.line([(x, -10), (x - 14, 330)], 9, "#DCE6E6")
        layer.line([(x - 2, -10), (x - 16, 330)], 3, "#FFFFFF", 0.8)
    for i in range(6):
        y = 50 + i * 52
        layer.line([(758 - y * 0.041, y), (810 - y * 0.041, y)], 8, "#C3CFD0")
    layer.put(diver(330, "#0C4150", 1), 900, 430, angle=-38)
    bubbles(layer, 775, 318, 12, 230, 9, 3)
    layer.put(diver(210, "#115263", 0), 420, 600, haze=("#3FB9BB", 0.22), angle=-14, flip=True)
    bubbles(layer, 515, 566, 12, 240, 6, 6)
    layer.line([(1060, -10), (1040, 400), (1060, 810)], 3, "#F4F5F2", 0.8, curve=True)
    shoal(layer, "oblada", 16, 700, 690, 260, 60, (40, 70), ("#2B98A3", 0.3), seed="esc")
    particles(layer, "esc", 60)
    return layer


def llagut_vela():
    layer = sky("tarda", 420, (760, 350), 0.7, 2)
    hills(layer, 424, [(700, 424), (900, 380), (1230, 300)], "#4D5A5A", 2, haze=("#D98E6A", 0.3))
    sea(layer, 420, "tarda", 760, 2)
    lighthouse(layer, 1090, 345, 120)
    reflection(layer, llagut(470), 420, 735, a=0.26)
    layer.put(llagut(470), 420, 410)
    wake(layer, 420, 640, 420, 4, 0.5)
    layer.put(sailboat(90), 930, 375)
    return layer


def far():
    layer = sky("serena", 470, (200, 110), 0.9, "far")
    sea(layer, 466, "serena", 200, "far", calm=1.4)
    rocks_at_sea(layer, [(430, 690), (520, 560), (680, 480), (860, 470), (1060, 520), (1270, 600), (1280, 700)], "far1", "#C7A37C", "#54443A", 40)
    lighthouse(layer, 840, 490, 400)
    house(layer, 920, 500, 110, 60, seed="far")
    for x, y in ((180, 210), (250, 250), (330, 180), (1080, 150)):  # gavines
        layer.line(smooth([(x - 20, y - 5), (x - 8, y - 9), (x, y), (x + 8, y - 9), (x + 20, y - 5)], False), [0.8, 3, 0.8], "#3B4B57", caps=False)
    layer.put(llagut(150, sail=True), 270, 430)
    return layer


def ancora():
    layer = water("blava", (0.4, -0.08), 0.55, "anc")
    sand(layer, 560, "#A9C0A6", "#4E7A82", "anc", 0.3)
    far_rock(layer, "blava", "anc1", [(-60, 480), (180, 520), (380, 860)])
    layer.fill(ellipse(660, 700, 330, 26), "#16343F", 0.5, blur=14)
    iron = Layer(W, H)
    iron.line([(560, 230), (690, 620)], [26, 34], "#5A5148")
    iron.line([(478, 330), (680, 262)], [20, 24, 20], "#5A5148")
    for p in ((478, 330), (680, 262)):
        iron.dot(*p, 17, "#5A5148")
    arms = smooth([(440, 560), (500, 660), (660, 700), (810, 620), (890, 480)], False, 12)
    iron.line(arms, [16, 36, 46, 36, 16], "#5A5148", caps=False)
    iron.fill([(440, 500), (398, 606), (492, 580)], "#5A5148")
    iron.fill([(898, 420), (838, 510), (936, 520)], "#5A5148")
    iron.line([*ellipse(548, 196, 34, n=30), (582, 196)], 13, "#5A5148", caps=False)
    iron.patches("anc", 30, "#8A4B2C", 130, 175, 0.8)
    iron.patches("anc2", 18, "#A3454B", 150, 180, 0.7)
    iron.patches("anc3", 14, "#8A8B4A", 152, 180, 0.6)
    iron.texture("anc", 16, 0.7, 4)
    iron.volume(13, up=0.45, down=0.6)
    layer.over(iron)
    layer.line([(548, 166), (470, 60), (440, -20)], 7, "#C9B98E", curve=True)
    for x, y, size, n, a in ((520, 330, 130, 80, -20), (880, 560, 150, 81, 24)):
        layer.put(gorgonian(size, "#E0A52C", n, "#FBE9A8"), x, y - size * 0.3, angle=-a)
    layer.put(sponge(110, "#D9662F", 2), 640, 610)
    line = near_rock(layer, "anc2", [(-60, 760), (500, 745), (900, 730), (1260, 700)], "#8A8570", "#274650", COOL)
    reef_life(layer, line, "anc", 14, (40, 90), kinds=("alga", "massa", "esponja"))
    shoal(layer, "castanyola", 40, 900, 210, 240, 110, (20, 40), ("#3391AE", 0.35), seed="anc")
    layer.put(fish("serra", 170), 250, 600, angle=-3, flip=True)
    particles(layer, "anc", 80)
    return layer


PLACES = {
    "ullastres-paret-gorgonies": ullastres_paret, "ullastres-cim": ullastres_cim,
    "ullastres-fons-gorgonies": ullastres_fons, "llosa-palamos-replans": llosa_replans,
    "llosa-palamos-vida": llosa_vida, "llosa-palamos-peix-lluna": llosa_lluna,
    "boreas-proa": boreas_proa, "boreas-pont": boreas_pont, "boreas-interior": boreas_interior,
    "formigues-illots": formigues_illots, "formigues-canal": formigues_canal,
    "formigues-dues-aigues": formigues_dues_aigues, "cova-dofi-boca": dofi_boca,
    "cova-dofi-sostre": dofi_sostre, "cova-dofi-entrada": dofi_entrada,
    "platja-aro-transsecte": aro_transsecte, "platja-aro-cala": aro_platja,
    "platja-aro-roques": aro_roques, "cadaques-poble": cadaques_poble,
    "cadaques-cala": cadaques_cala, "cadaques-nacres": cadaques_nacres,
    "blanes-posidonia": blanes_prat, "blanes-roca": blanes_roca, "blanes-pop": blanes_pop,
    "palamos-plantada-posidonia": palamos_plantada, "palamos-practiques": palamos_practiques,
    "palamos-badia": palamos_badia, "forum-platja": forum_platja, "forum-fons": forum_fons,
    "sant-adria-platja": sant_adria_platja,
}
BOATS = {
    "vaixell-sortida": sortida_vaixell, "vaixell-llanxa": llanxa, "port-alba": port_alba,
    "port-nit": port_nit, "boia-senyal": boia_senyal, "coberta-ampolles": coberta_ampolles,
    "escala-vaixell": escala, "llagut-vela": llagut_vela, "far": far, "ancora": ancora,
}
