# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""Les 30 espècies de la taula 10.3 de la guia, cada una al seu lloc."""

import math

from .base import Layer, blob, ellipse, linear, mix, rect
from .fauna import (
    anemone,
    cuttlefish,
    hermit,
    jellyfish,
    lobster,
    nacra,
    nudibranch,
    octopus,
    red_coral,
    starfish,
    urchin,
)
from .fons import (
    WATER,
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
    sponge,
    surface,
    torch_beam,
    water,
)
from .peixos import conger, fish, moray

WARM = ("#8C4A55", "#8A7B35", "#B0703A")
COOL = ("#54707A", "#6F7A3E", "#8C4A55")
CORAL = ("#B0404A", "#C98A35", "#7C3B63")


def far_rock(layer, palette, seed, points, a=0.62):
    """Un pla llunyà de roca, mig fos amb l'aigua."""
    tones = WATER[palette]
    line = ridge(seed, points, 55)
    rock(layer, ground(line), mix("#4A6A70", tones[1], a), mix("#1C4152", tones[2], a), seed,
         cell=120, rough=0.35, shade=0.2, cracks=0.1)
    return line


def near_rock(layer, seed, points, top="#75675A", bottom="#1B2C36", crust=WARM, amp=55, cell=100, **more):
    line = ridge(seed, points, amp)
    rock(layer, ground(line), top, bottom, seed, cell=cell, crust=crust, **more)
    return line


def cover(layer, seed, n=60, y0=0, y1=H, colors=CORAL, size=(14, 46), x0=0, x1=W):
    """Un tapís d'esponges i algues incrustants sobre una paret."""
    rng = rng_of(f"tapis{seed}")
    for _ in range(n):
        x, y, r = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(*size)
        color = rng.choice(colors)
        piece = Layer(r * 3, r * 3)
        piece.fill(blob(rng, r * 1.5, r * 1.5, r, r * rng.uniform(0.5, 0.9), 0.24), color)
        piece.texture(f"{seed}{x}", 9, 0.6, 3)
        piece.volume(4, up=0.16, down=0.4)
        layer.put(piece, x, y, a=0.72)


def serra():
    layer = water("blava", (0.75, -0.05), 0.5, "serra")
    far_rock(layer, "blava", "serra1", [(-60, 430), (220, 380), (520, 520), (760, 860)])
    line = near_rock(layer, "serra2", [(-60, 700), (220, 640), (520, 690), (840, 600), (1260, 560)])
    reef_life(layer, line, "serra", 24, (50, 120))
    layer.put(fish("serra", 560), 600, 410, angle=-4)
    particles(layer, "serra")
    return layer


def escorpora():
    layer = water("fonda", (0.2, -0.2), 0.3, "escorpora")
    line = near_rock(layer, "esc1", [(-60, 330), (260, 420), (560, 600), (1260, 640)], "#6E5148", "#1A2730", CORAL)
    reef_life(layer, line[:150], "esc", 14, (60, 130), kinds=("massa", "alga", "esponja"))
    layer.fill(ellipse(700, 648, 290, 26), "#0A1820", 0.5, blur=14)
    layer.put(fish("escorpora", 620), 690, 500, angle=3)
    near = near_rock(layer, "esc2", [(-60, 770), (300, 740), (700, 690), (1260, 720)], "#6E5148", "#14202A", CORAL)
    reef_life(layer, near, "esc3", 16, (40, 84), kinds=("massa", "alga"))
    particles(layer, "esc", 60)
    return layer


def tord():
    layer = water("turquesa", (0.3, -0.05), 0.5, "tord")
    surface(layer, 110, "turquesa", "tord")
    sand(layer, 600, "#C9D6B8", "#7E9F8E", "tord")
    far_rock(layer, "turquesa", "tord1", [(700, 860), (800, 520), (1020, 430), (1260, 470)], 0.5)
    for i, (y, h, d) in enumerate(((610, 130, 0.45), (670, 190, 0.2))):
        posidonia(layer, -20, 1220, y, h, f"tord{i}", 0.45, 0.3, depth=("#3FB0B2", d))
    layer.put(fish("tord", 600), 560, 440, flip=True, angle=5)
    posidonia(layer, -20, 1220, 850, 260, "tord9", 0.32, 0.35)
    particles(layer, "tord", 50)
    return layer


def sponge_scene():
    layer = water("fonda", (0.6, -0.15), 0.45, "esponja")
    line = near_rock(layer, "esp1", [(-60, 560), (300, 600), (640, 540), (900, 610), (1260, 520)], "#705A50",
                     "#16242E", CORAL)
    reef_life(layer, line, "esp", 20, (40, 90), haze=("#1B5D7F", 0.2))
    near_rock(layer, "esp2", [(-60, 720), (400, 690), (800, 700), (1260, 740)], "#7A6253", "#14202A", CORAL)
    for x, y, size, seed, flip in ((790, 430, 480, 1, 0), (330, 520, 330, 2, 1), (1060, 590, 260, 3, 0)):
        layer.put(sponge(size, "#F0B429", seed), x, y, flip=flip)
    layer.put(sponge(210, "#C2452F", 5, "massa"), 560, 690)
    shoal(layer, "anthias", 7, 470, 190, 210, 80, (50, 84), ("#1B5D7F", 0.15), seed="esp", flip=True)
    particles(layer, "esp")
    return layer


def mero():
    layer = water("blava", (0.25, -0.1), 0.6, "mero")
    far_rock(layer, "blava", "mero1", [(560, 860), (680, 470), (900, 330), (1260, 260)])
    shoal(layer, "castanyola", 34, 330, 190, 260, 110, (18, 32), ("#3391AE", 0.45), seed="mero")
    line = near_rock(layer, "mero2", [(-60, 660), (320, 720), (760, 700), (980, 560), (1260, 500)])
    reef_life(layer, line, "mero", 18, (50, 120))
    layer.put(fish("mero", 720), 540, 450, angle=-3)
    particles(layer, "mero")
    return layer


def oblada():
    layer = water("turquesa", (0.55, -0.1), 0.7, "oblada")
    surface(layer, 240, "turquesa", "obl")
    far_rock(layer, "turquesa", "obl1", [(-60, 560), (240, 640), (620, 760), (900, 860)], 0.7)
    shoal(layer, "oblada", 26, 640, 330, 520, 190, (100, 170), ("#2B98A3", 0.32), seed="obl1")
    for x, y, a in ((330, 560, 4), (760, 470, -3), (1010, 620, 2)):
        layer.put(fish("oblada", 340), x, y, angle=a)
    particles(layer, "obl", 50)
    return layer


def nacra_scene():
    layer = water("verda", (0.5, -0.1), 0.5, "nacra")
    sand(layer, 560, "#CFD2AE", "#7F9A82", "nacra", 0.3)
    posidonia(layer, -20, 1220, lambda x: 600 + 14 * math.sin(x / 90), 130, "nac0", 0.45, 0.25, depth=("#5FAE95", 0.45))
    layer.put(nacra(250, 2), 930, 570, angle=-6, haze=("#5FAE95", 0.25))
    layer.fill(ellipse(560, 742, 130, 20), "#12352F", 0.5, blur=10)
    layer.put(nacra(540, 1), 540, 480, angle=4)
    posidonia(layer, -20, 400, 830, 250, "nac1", 0.3, 0.3)
    posidonia(layer, 690, 1220, 840, 230, "nac2", 0.34, 0.2)
    posidonia(layer, 430, 680, 790, 90, "nac3", 0.25, 0.3)
    layer.put(fish("donzella", 190), 300, 300, angle=-6, flip=True)
    particles(layer, "nac", 60)
    return layer


def hole(layer, x, y, rx, ry, seed, color="#050B10"):
    """Una escletxa a la roca."""
    layer.fill(blob(rng_of(f"forat{seed}"), x, y, rx, ry, 0.16, 11), color, 0.95, blur=7)


def morena():
    layer = Layer(W, H)
    near_rock(layer, "mor1", [(-60, -60), (1260, -60)], "#6B5A4E", "#1A2833", CORAL, cell=140)
    cover(layer, "mor", 46)
    hole(layer, 830, 520, 300, 230, "mor")
    layer.put(moray(760), 690, 440)
    near = near_rock(layer, "mor2", [(-60, 760), (420, 720), (760, 690), (940, 640), (1260, 560)], "#7A6253", "#111C25", CORAL)
    reef_life(layer, near, "mor", 20, (50, 120), kinds=("massa", "esponja", "alga"))
    light_rays(layer, 200, -300, "#86CDD6", 0.5, "mor")
    particles(layer, "mor", 60)
    return layer


def donzella():
    layer = water("clara", (0.35, -0.1), 0.6, "donzella")
    sand(layer, 590, "#D9DDBC", "#8FB0A0", "don", 0.6)
    line = near_rock(layer, "don1", [(600, 900), (740, 690), (940, 600), (1260, 560)], "#8C7F68", "#2E4A4E", COOL)
    reef_life(layer, line, "don", 12, (60, 120), kinds=("alga", "massa"))
    layer.put(fish("donzella", 330), 380, 260, angle=7, haze=("#72CCC6", 0.18))
    layer.put(fish("donzella", 640), 520, 460, angle=-5)
    posidonia(layer, -20, 260, 830, 200, "don", 0.3, 0.3)
    particles(layer, "don", 40)
    return layer


def salpa():
    layer = water("turquesa", (0.7, -0.05), 0.5, "salpa")
    surface(layer, 120, "turquesa", "salpa")
    sand(layer, 520, "#BFD3B4", "#7FA596", "salpa", 0.5)
    for i, (y, h, d) in enumerate(((560, 70, 0.55), (610, 100, 0.38), (680, 140, 0.2))):
        posidonia(layer, -20, 1220, lambda x, y=y: y + 14 * math.sin(x / 170 + y), h, i, 0.55 - 0.06 * i, 0.35,
                  depth=("#3FB0B2", d))
    shoal(layer, "salpa", 15, 600, 330, 470, 130, (120, 200), ("#3FB9BB", 0.15), seed="salpa", flip=True)
    layer.put(fish("salpa", 330), 420, 510, flip=True, angle=-5)
    layer.put(fish("salpa", 360), 800, 560, flip=True, angle=-9)
    posidonia(layer, -20, 1220, 860, 220, "salpa9", 0.36, 0.35)
    particles(layer, "salpa", 50)
    return layer


def vaqueta():
    layer = water("fonda", (0.8, -0.2), 0.3, "vaqueta")
    line = near_rock(layer, "vaq1", [(-60, 600), (300, 560), (620, 600), (900, 580), (1260, 470)], "#8C6A58", "#1B2933", CORAL)
    reef_life(layer, line, "vaq", 16, (80, 180), kinds=("massa", "alga", "groga"))
    layer.fill(ellipse(590, 622, 330, 24), "#0C1A22", 0.5, blur=12)
    layer.put(nudibranch(700), 590, 460)
    near = near_rock(layer, "vaq2", [(-60, 720), (500, 700), (900, 690), (1260, 640)], "#8C6A58", "#15222B", CORAL)
    cover(layer, "vaq", 18, 740, 820)
    reef_life(layer, near, "vaq3", 8, (50, 90), kinds=("massa",))
    particles(layer, "vaq", 60)
    return layer


def flabellina():
    layer = water("nit", None, 0, "flabellina")
    tree = ("#E0A52C", "#FBE9A8")
    layer.put(gorgonian(620, tree[0], 11, tree[1]), 1010, 330, angle=10, haze=("#0D2030", 0.45), blur=3)
    near_rock(layer, "fla1", [(-60, 590), (360, 560), (760, 610), (1260, 530)], "#7C4E52", "#150F1C", CORAL)
    layer.fill(ellipse(560, 612, 330, 22), "#05080E", 0.6, blur=10)
    layer.put(nudibranch(780, "flabellina"), 560, 440)
    line = near_rock(layer, "fla2", [(-60, 730), (600, 690), (1260, 720)], "#7C4E52", "#120C18", CORAL)
    reef_life(layer, line, "fla", 9, (60, 110), kinds=("massa", "esponja"))
    torch_beam(layer, -40, -60, 42, 900, 20, strength=0.45)
    particles(layer, "fla", 110)
    return layer


def posidonia_scene():
    layer = water("clara", (0.6, -0.05), 0.75, "posidonia")
    surface(layer, 170, "clara", "pos")
    for i, (y, h, d) in enumerate(((520, 90, 0.6), (600, 150, 0.35), (700, 230, 0.12))):
        posidonia(layer, -20, 1220, lambda x, y=y: y + 18 * math.sin(x / 140 + y), h, f"pos{i}", 0.52, 0.22,
                  depth=("#72CCC6", d))
    layer.fill(rect(-5, 640, W + 10, H), "#1E5A3C")
    posidonia(layer, -20, 1220, 870, 400, "pos9", 0.26, 0.28)
    shoal(layer, "castanyola", 18, 340, 250, 210, 90, (30, 48), ("#72CCC6", 0.3), seed="pos")
    particles(layer, "pos", 40)
    return layer


def erico():
    layer = water("turquesa", (0.4, -0.1), 0.5, "erico")
    line = near_rock(layer, "eri1", [(-60, 420), (320, 470), (700, 430), (1260, 500)], "#9A8B72", "#3A5054", COOL, cell=130)
    reef_life(layer, line, "eri", 14, (50, 110), kinds=("alga", "alga", "massa"), haze=("#3FB9BB", 0.15))
    for x, y, size, seed in ((400, 545, 430, 1), (850, 490, 300, 2), (980, 680, 260, 3), (110, 690, 230, 4),
                             (660, 720, 190, 5)):
        layer.fill(ellipse(x, y + size * 0.3, size * 0.4, size * 0.12), "#0E2228", 0.5, blur=12)
        layer.put(urchin(size, ("#2A1E33", "#3A2430", "#20202E")[seed % 3], seed), x, y)
    particles(layer, "eri", 40)
    return layer


def sipia():
    layer = water("verda", (0.3, -0.1), 0.45, "sipia")
    sand(layer, 540, "#D6CDA4", "#8A9A7E", "sip", 0.35)
    far_rock(layer, "verda", "sip1", [(700, 880), (860, 640), (1000, 500), (1120, 430), (1260, 440)], 0.5)
    layer.fill(ellipse(560, 690, 270, 26), "#2C4238", 0.45, blur=14)
    layer.put(cuttlefish(740), 550, 440, angle=-5)
    posidonia(layer, -20, 230, 840, 240, "sip", 0.3, 0.25)
    layer.put(algae(190, "#7D6A2B", 2), 1060, 700)
    particles(layer, "sip", 70)
    return layer


def castanyola():
    layer = water("blava", (0.5, -0.05), 0.8, "castanyola")
    far_rock(layer, "blava", "cas1", [(-60, 300), (130, 420), (300, 640), (420, 860)])
    far_rock(layer, "blava", "cas2", [(800, 860), (930, 600), (1260, 420)])
    shoal(layer, "castanyola", 90, 620, 310, 560, 270, (30, 74), ("#3391AE", 0.35), seed="cas")
    for x, y, a in ((360, 480, 3), (640, 570, -5), (890, 420, 4)):
        layer.put(fish("castanyola", 300), x, y, angle=a)
    layer.put(fish("castanyola-jove", 130), 540, 700, angle=-6)
    layer.put(fish("castanyola-jove", 110), 690, 730, angle=5, flip=True)
    particles(layer, "cas")
    return layer


def fadri():
    layer = water("clara", (0.7, -0.1), 0.55, "fadri")
    line = near_rock(layer, "fad1", [(-60, 470), (240, 560), (560, 660), (900, 640), (1260, 700)], "#93876C", "#34514F", COOL)
    reef_life(layer, line, "fad", 24, (70, 150), kinds=("alga", "alga", "massa", "groga"))
    layer.put(fish("fadri", 250), 900, 250, angle=-8, haze=("#72CCC6", 0.2), flip=True)
    layer.put(fish("fadri", 640), 610, 440, angle=6)
    particles(layer, "fad", 50)
    return layer


def estrella():
    layer = water("blava", (0.5, -0.2), 0.3, "estrella")
    near_rock(layer, "est1", [(-60, 200), (400, 130), (900, 180), (1260, 110)], "#7E7365", "#22343E", CORAL, cell=150)
    cover(layer, "est", 40, 230, 800, ("#7C3B63", "#9A5A62", "#8A7B35", "#54707A"), (16, 60))
    layer.fill(ellipse(600, 500, 260, 230), "#0B1A22", 0.4, blur=24)
    layer.put(starfish(600, seed=2), 590, 465, angle=14)
    layer.put(starfish(170, "#D9682F", 4), 1040, 660, angle=-20)
    for x, y, s in ((150, 620, 190), (1010, 300, 150)):
        layer.put(urchin(s, seed=s), x, y)
    light_rays(layer, 900, -300, "#86CDD6", 0.55, "est")
    particles(layer, "est", 50)
    return layer


def congre():
    layer = Layer(W, H)
    near_rock(layer, "con1", [(-60, -60), (1260, -60)], "#4B5B63", "#0F1C26", ("#8A7B35", "#54707A", "#8C4A55"), cell=150)
    hole(layer, 760, 470, 470, 250, "con")
    layer.put(conger(1000), 660, 400)
    near = near_rock(layer, "con2", [(-60, 660), (360, 700), (800, 660), (1060, 560), (1260, 480)], "#5A6A70", "#0C1720", COOL)
    reef_life(layer, near, "con", 16, (50, 120), kinds=("massa", "alga", "groga"))
    torch_beam(layer, -60, 160, 16, 640, 17, strength=0.38)
    particles(layer, "con", 110)
    return layer


def reig():
    layer = water("verda", (0.6, -0.1), 0.6, "reig")
    sand(layer, 660, "#C2C49C", "#6F8E7C", "reig", 0.25)
    for x, y, size, a, mist in ((880, 250, 330, 3, 0.45), (330, 220, 300, -3, 0.5), (960, 560, 420, 2, 0.25)):
        layer.put(fish("reig", size), x, y, angle=a, haze=("#5FAE95", mist))
    layer.put(fish("reig", 760), 530, 430, angle=-3)
    particles(layer, "reig", 110)
    return layer


def gorgonia(color="#A3182A", tips="#E4605A", seed="gorv"):
    layer = water("fonda", (0.25, -0.1), 0.6, seed)
    far_rock(layer, "fonda", f"{seed}1", [(620, 860), (760, 500), (980, 380), (1260, 320)])
    for x, y, size, n, mist in ((980, 330, 260, 21, 0.5), (1120, 300, 210, 22, 0.5)):
        layer.put(gorgonian(size, color, n, tips), x, y, haze=("#1B5D7F", mist))
    layer.put(diver(210, "#0C2B40", 1), 880, 150, haze=("#1B5D7F", 0.25), angle=-8)
    bubbles(layer, 783, 158, 12, 150, 7, 4)
    line = near_rock(layer, f"{seed}2", [(-60, 640), (300, 690), (640, 700), (900, 660), (1260, 690)], "#6B5B55", "#13212B", CORAL)
    layer.put(gorgonian(330, color, 23, tips), 1010, 560, angle=6)
    layer.put(gorgonian(660, color, 24, tips), 450, 385, angle=-4)
    reef_life(layer, line, seed, 18, (50, 110), kinds=("massa", "esponja", "alga"))
    particles(layer, seed)
    return layer


def gorgonia_blanca():
    layer = water("blava", (0.8, -0.1), 0.6, "gorb")
    far_rock(layer, "blava", "gorb1", [(-60, 380), (200, 440), (420, 640), (520, 860)])
    line = near_rock(layer, "gorb2", [(-60, 760), (300, 700), (700, 640), (1000, 560), (1260, 520)], "#7C7262", "#1A2D37", COOL)
    for x, y, size, n, flip in ((260, 560, 330, 31, 0), (1080, 380, 360, 32, 1), (690, 380, 580, 33, 0)):
        layer.put(gorgonian(size, "#CFCDBF", n, "#FFFFFF"), x, y, flip=flip, angle=5 if flip else -3)
    shoal(layer, "anthias", 12, 330, 260, 230, 120, (40, 70), ("#3391AE", 0.2), seed="gorb", flip=True)
    reef_life(layer, line, "gorb", 16, (50, 110), kinds=("massa", "esponja", "alga"))
    particles(layer, "gorb")
    return layer


def variada():
    layer = water("turquesa", (0.3, -0.1), 0.6, "variada")
    far_rock(layer, "turquesa", "var1", [(-60, 430), (260, 520), (520, 860)], 0.55)
    line = near_rock(layer, "var2", [(-60, 760), (460, 720), (820, 640), (1260, 560)], "#94886F", "#38555A", COOL)
    reef_life(layer, line, "var", 18, (60, 120), kinds=("alga", "alga", "massa"))
    shoal(layer, "variada", 9, 840, 260, 270, 130, (120, 190), ("#3FB9BB", 0.3), seed="var")
    layer.put(fish("variada", 560), 480, 440, angle=-4)
    particles(layer, "var", 50)
    return layer


def pop():
    layer = water("blava", (0.7, -0.1), 0.45, "pop")
    line = near_rock(layer, "pop1", [(-60, 560), (260, 520), (560, 600), (900, 640), (1260, 560)], "#7E6E5E", "#1C2E38", WARM)
    reef_life(layer, line, "pop", 16, (50, 110), haze=("#155A7A", 0.15))
    near_rock(layer, "pop2", [(-60, 700), (500, 690), (900, 700), (1260, 640)], "#86745F", "#182831", WARM)
    layer.fill(ellipse(600, 690, 330, 30), "#0A161D", 0.5, blur=16)
    layer.put(octopus(780), 620, 430)
    particles(layer, "pop", 60)
    return layer


def corall():
    layer = Layer(W, H)
    layer.fill(rect(0, 0, W, H), linear("#0A1A26", "#0B2030", "#07131E"))
    roof = ridge("cor1", [(-60, 250), (260, 300), (600, 250), (900, 320), (1260, 260)], 45)
    rock(layer, [(-60, -60), (1260, -60), *roof[::-1]], "#3E3440", "#5E4650", "cor1", cell=110, crust=CORAL)
    for x, y, size, n in ((210, 360, 330, 1), (980, 390, 340, 3), (610, 390, 480, 2)):
        piece = red_coral(size, n)
        layer.put(piece, x, y, angle=180)
    line = near_rock(layer, "cor2", [(-60, 720), (500, 700), (1260, 740)], "#54424A", "#0B141C", CORAL)
    reef_life(layer, line, "cor", 12, (50, 100), kinds=("massa", "esponja"))
    torch_beam(layer, 620, 900, -92, 760, 24, strength=0.55)
    particles(layer, "cor", 110)
    return layer


def sard():
    layer = water("clara", (0.45, -0.05), 0.7, "sard")
    surface(layer, 130, "clara", "sard")
    line = near_rock(layer, "sar1", [(-60, 560), (300, 660), (700, 720), (1000, 640), (1260, 600)], "#9C9078", "#3E5E60", COOL)
    reef_life(layer, line, "sar", 20, (60, 120), kinds=("alga", "alga", "massa"))
    for x, y, size, a, flip in ((940, 250, 260, 4, 0), (290, 250, 230, -6, 1)):
        layer.put(fish("sard", size), x, y, angle=a, flip=flip, haze=("#72CCC6", 0.22))
    layer.put(fish("sard", 620), 610, 450, angle=-3)
    particles(layer, "sard", 40)
    return layer


def ermita():
    layer = water("verda", (0.65, -0.1), 0.35, "ermita")
    sand(layer, 470, "#DCD0A6", "#9A9A78", "erm", 0.45)
    rng = rng_of("pedres")
    for _ in range(34):
        x, y = rng.uniform(0, W), rng.uniform(560, 790)
        r = rng.uniform(6, 26) * (y / 700)
        pebble = Layer(r * 3, r * 3)
        pebble.fill(blob(rng, r * 1.5, r * 1.5, r, r * 0.6, 0.1), rng.choice(["#B7AC90", "#8B8674", "#D8CFB6", "#7A6A5C"]))
        pebble.volume(4, up=0.4, down=0.5)
        layer.fill(ellipse(x + 4, y + r * 0.5, r, r * 0.3), "#3A4030", 0.35, blur=3)
        layer.put(pebble, x, y)
    layer.fill(ellipse(640, 690, 300, 34), "#2E3526", 0.5, blur=14)
    layer.put(hermit(660), 600, 480)
    posidonia(layer, 980, 1220, 820, 260, "erm", 0.3, -0.25)
    particles(layer, "erm", 50)
    return layer


def anemona():
    layer = water("turquesa", (0.3, -0.1), 0.55, "anemona")
    line = near_rock(layer, "ane1", [(-60, 590), (300, 640), (620, 690), (940, 640), (1260, 560)], "#8E8068", "#304A4E", COOL)
    reef_life(layer, line, "ane", 14, (60, 130), kinds=("alga", "massa"))
    layer.put(anemone(360, "#A8A45A", "#8E5CC9", 2), 1000, 520)
    layer.put(anemone(760, seed=1), 480, 455)
    near_rock(layer, "ane2", [(-60, 760), (600, 740), (1260, 720)], "#8E8068", "#2A4146", COOL)
    layer.put(fish("fadri", 170), 930, 210, angle=-6, haze=("#8FE0D2", 0.15))
    particles(layer, "ane", 50)
    return layer


def medusa():
    layer = water("blava", (0.5, -0.1), 0.8, "medusa")
    for x, y, size, a, mist in ((220, 220, 200, 12, 0.5), (1010, 200, 240, -14, 0.42), (990, 620, 170, 8, 0.55)):
        layer.put(jellyfish(size, size), x, y, angle=a, haze=("#3391AE", mist))
    layer.put(jellyfish(620), 560, 440, angle=-8)
    shoal(layer, "oblada", 8, 560, 650, 130, 50, (34, 50), ("#3391AE", 0.15), seed="med")
    particles(layer, "med", 120)
    return layer


def llagosta():
    layer = Layer(W, H)
    near_rock(layer, "lla1", [(-60, -60), (1260, -60)], "#5B5550", "#16232D", CORAL, cell=150)
    cover(layer, "lla", 34, 0, 330)
    hole(layer, 660, 430, 520, 210, "lla")
    floor = near_rock(layer, "lla2", [(-60, 600), (400, 640), (800, 610), (1260, 560)], "#75655A", "#121E27", WARM)
    layer.fill(ellipse(620, 640, 360, 22), "#060D13", 0.6, blur=12)
    layer.put(lobster(860), 610, 440)
    reef_life(layer, floor, "lla", 12, (50, 100), kinds=("massa", "esponja"))
    light_rays(layer, 200, -400, "#86CDD6", 0.35, "lla")
    particles(layer, "lla", 80)
    return layer


SPECIES_SCENES = {
    "escorpora": escorpora, "serra": serra, "tord": tord, "esponja-groga": sponge_scene, "mero": mero,
    "oblada": oblada, "nacra": nacra_scene, "morena": morena, "donzella": donzella, "salpa": salpa,
    "vaqueta-suissa": vaqueta, "posidonia": posidonia_scene, "erico-negre": erico, "sipia": sipia,
    "castanyola": castanyola, "fadri": fadri, "estrella-vermella": estrella, "congre": congre,
    "reig": reig, "gorgonia-vermella": gorgonia, "gorgonia-blanca": gorgonia_blanca,
    "variada": variada, "pop": pop, "corall-vermell": corall, "sard": sard,
    "flabellina": flabellina, "cranc-ermita": ermita, "anemona": anemona, "medusa-ou-ferrat": medusa,
    "llagosta": llagosta,
}
