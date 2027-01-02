# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""Objectes: material de busseig, residus i mobiliari d'aula i de taller."""

import math
from functools import cache

from .base import (
    Layer,
    S,
    blob,
    dark,
    ellipse,
    light,
    linear,
    radial,
    rect,
    ribbon,
    smooth,
)
from .fons import rng_of

RUBBER, STEEL = "#1E272D", "#C3CCCD"


def metal(color, angle=0):
    return linear((0, dark(color, 0.35)), (0.22, light(color, 0.55)), (0.45, color), (0.8, dark(color, 0.3)),
                  (1, dark(color, 0.55)), angle=angle)


# --- Material ------------------------------------------------------------------------------------


@cache
def tank(size, color="#E3B23A", band=None) -> Layer:
    layer = Layer(90, 210, k=S * size / 210)
    body = [(18, 200), (18, 66), *ellipse(45, 66, 27, 30, start=180, end=360), (72, 66), (72, 200)]
    layer.fill(rect(14, 186, 62, 20, 6), linear("#36424A", "#171F25", angle=0))
    with layer.clip(body) as inner:
        inner.fill(body, metal(color))
        if band:
            inner.fill(rect(0, 74, 90, 24), linear(dark(band[0], 0.3), light(band[0], 0.3), band[0], dark(band[0], 0.4), angle=0))
            inner.fill(rect(0, 98, 90, 12), linear(dark(band[1], 0.3), light(band[1], 0.3), band[1], dark(band[1], 0.4), angle=0))
        inner.fill(rect(28, 46, 5, 150, 2), "#FFFFFF", 0.35, blur=1.2)
        inner.fill(rect(0, 183, 90, 20), "#1B242A")
    layer.fill(rect(37, 22, 16, 18, 2), metal(STEEL))
    layer.fill(rect(31, 8, 28, 17, 3), metal(STEEL))
    layer.fill(ellipse(45, 16, 6), radial("#F4F5F2", "#8D9A9D", "#3B4B57", r=0.6))
    layer.fill(rect(59, 11, 9, 9), metal(STEEL, 90))
    layer.fill(rect(67, 6, 15, 19, 4), linear("#3B4A52", RUBBER, angle=0))
    for y in (10, 14, 18):
        layer.line([(69, y), (80, y)], 1, "#53636C")
    return layer


@cache
def mask(size, color="#1F7F97") -> Layer:
    layer = Layer(220, 130, k=S * size / 220)
    strap = smooth([(30, 46), (64, 16), (110, 8), (156, 16), (190, 46)], False, 12)
    layer.line(strap, [13, 17, 13], RUBBER, caps=False)
    layer.line([(x, y - 2) for x, y in strap], [2, 3, 2], "#4A5A62", caps=False)
    skirt = smooth([(22, 46), (40, 30), (110, 26), (180, 30), (198, 46), (196, 86), (172, 112), (140, 112),
                    (122, 88), (110, 82), (98, 88), (80, 112), (48, 112), (24, 86)])
    layer.fill(skirt, linear("#34424A", RUBBER))
    layer.volume(5, up=0.35, down=0.3)
    frame = smooth([(30, 48), (46, 38), (110, 35), (174, 38), (190, 48), (187, 80), (168, 99), (142, 99),
                    (124, 78), (110, 72), (96, 78), (78, 99), (52, 99), (33, 80)])
    layer.fill(frame, linear(light(color, 0.35), color, dark(color, 0.3)))
    for side in (-1, 1):
        lens = smooth([(110 + side * x, y) for x, y in ((10, 46), (34, 43), (66, 45), (73, 54), (69, 77), (52, 91), (34, 88), (16, 64))])
        with layer.clip(lens) as inner:
            inner.fill(lens, linear("#D9F1F0", "#7FBAC6", "#2F6C80", angle=65))
            inner.fill([(110 + side * 42 - 14, 100), (110 + side * 42 + 22, 36), (110 + side * 42 + 38, 36), (110 + side * 42 + 2, 100)], "#FFFFFF", 0.4)
            inner.volume(4, lit="#0E2C38", shade="#FFFFFF", up=0.4, down=0.25)
    layer.fill(smooth([(100, 82), (110, 72), (120, 82), (128, 108), (110, 114), (92, 108)]), linear("#4A5A62", RUBBER))
    for side in (-1, 1):
        layer.fill(rect(110 + side * 88 - 7, 48, 14, 18, 3), metal("#8D9A9D"))
    return layer


@cache
def snorkel(size, color="#F0A52C") -> Layer:
    layer = Layer(120, 260, k=S * size / 260)
    tube = smooth([(86, 24), (88, 110), (84, 190), (62, 226), (36, 222), (28, 200)], False, 14)
    layer.line(tube, 19, RUBBER, caps=False)
    with layer.clip(ribbon(tube, [16, 16])) as inner:
        inner.fill(rect(0, 0, 120, 260), linear((0, color), (0.28, color), (0.281, "#22303A"), (1, "#22303A")))
        inner.line([(x - 4, y) for x, y in tube], 3.4, "#FFFFFF", 0.45, caps=False)
    layer.fill(rect(75, 6, 23, 30, 8), linear(light(color, 0.25), color, dark(color, 0.3), angle=0))
    for y in (14, 20, 26):
        layer.fill(rect(79, y, 15, 3, 1), dark(color, 0.55))
    layer.fill(rect(70, 122, 30, 15, 5), "#36424A")
    for i in range(6):  # el colze ondulat
        a = math.radians(20 + i * 24)
        cx, cy = 58 + 25 * math.cos(a), 196 + 27 * math.sin(a)
        layer.line([(cx - 6 * math.cos(a), cy - 6 * math.sin(a)), (cx + 6 * math.cos(a), cy + 6 * math.sin(a))], 2, "#53636C", 0.8)
    layer.fill(rect(12, 176, 32, 24, 9), linear("#5B6C75", "#26323A"))
    layer.fill(rect(18, 166, 20, 13, 5), "#3B4A52")
    return layer


@cache
def fins(size, color="#1F7F97") -> Layer:
    layer = Layer(190, 300, k=S * size / 300)
    for dx, turn in ((52, -5), (134, 6)):
        one = Layer(110, 300, k=layer.k)
        blade = smooth([(30, 150), (16, 60), (22, 18), (40, 8), (55, 14), (70, 8), (88, 18), (94, 60), (80, 150)], n=8)
        with one.clip(blade) as inner:
            inner.fill(blade, linear(light(color, 0.25), color, dark(color, 0.35)))
            for x0, x1 in ((28, 36), (48, 50), (62, 60), (82, 74)):
                inner.line([(x0, 14), (x1, 160)], [3, 6], dark(color, 0.45))
                inner.line([(x0 - 2, 14), (x1 - 2.6, 160)], [1, 2], light(color, 0.45), 0.7)
            inner.fill([(44, 0), (55, 46), (66, 0)], dark(color, 0.5), 0.5)
            inner.volume(7, up=0.35, down=0.35)
        pocket = smooth([(28, 148), (55, 138), (82, 148), (86, 200), (80, 236), (30, 236), (24, 200)])
        with one.clip(pocket) as inner:
            inner.fill(pocket, linear("#3E4C55", RUBBER))
            inner.fill(ellipse(55, 240, 22, 20), "#0A0F13")
            for y in (162, 176, 190):
                inner.line(ellipse(55, y + 34, 32, 36, start=200, end=340), 1.6, "#5B6C75", 0.8)
            inner.volume(7, up=0.4, down=0.3)
        strap = smooth([(28, 216), (26, 262), (55, 284), (84, 262), (82, 216)], False, 10)
        one.line(strap, 9, RUBBER)
        one.line([(x, y - 1.6) for x, y in strap], 2, "#53636C", caps=False)
        for x in (27, 83):
            one.fill(rect(x - 6, 206, 12, 18, 3), linear(light(color, 0.3), color))
        layer.put(one, dx, 150, angle=-turn)
    return layer


@cache
def regulator(size, color="#F5C43A") -> Layer:
    layer = Layer(300, 260, k=S * size / 300)
    hoses = [
        [(96, 60), (40, 84), (22, 150), (60, 208), (112, 210)],
        [(100, 70), (78, 130), (150, 168), (214, 150), (236, 176)],
        [(118, 70), (190, 74), (262, 44), (284, 92), (262, 120)],
        [(112, 76), (118, 120), (196, 232), (262, 226)],
    ]
    for i, path in enumerate(hoses):
        line = smooth(path, False, 14)
        layer.line(line, 9, color if i == 1 else RUBBER, caps=False)
        layer.line([(x - 1.5, y - 1.8) for x, y in line], 2, light(color if i == 1 else "#4A5A62", 0.3), 0.75, caps=False)
    # Primera etapa
    layer.fill(rect(70, 28, 30, 52, 6), metal(STEEL))
    layer.fill(rect(94, 36, 36, 36, 5), metal(STEEL, 90))
    for x in (100, 107, 114, 121):
        layer.line([(x, 37), (x, 71)], 1.6, "#6D7C80", 0.8)
    layer.fill(rect(54, 38, 18, 32, 5), linear("#3B4A52", RUBBER, angle=0))
    for y in (44, 50, 56, 62):
        layer.line([(55, y), (71, y)], 1.3, "#5B6C75")
    layer.dot(85, 54, 9, "#2A363D")
    layer.dot(85, 54, 5, "#F4F5F2")
    # Segones etapes
    for x, y, tone in ((130, 206, "#2A363D"), (244, 190, color)):
        layer.fill(rect(x - 38, y - 9, 24, 20, 6), "#3B4A52")
        layer.fill(smooth([(x - 32, y - 24), (x, y - 32), (x + 32, y - 20), (x + 34, y + 16), (x + 8, y + 32), (x - 28, y + 24)]), linear(light(tone, 0.25), tone, dark(tone, 0.45)))
        layer.fill(ellipse(x + 2, y - 1, 21), linear("#5B6C75", "#1B242A"))
        layer.fill(ellipse(x + 2, y - 1, 16.5), linear("#33414A", "#4A5A62"))
        for d in (-8, 0, 8):
            layer.line([(x - 9, y - 1 + d), (x + 13, y - 1 + d)], 2.2, "#131A1F")
        layer.fill(smooth([(x - 14, y + 24), (x + 14, y + 26), (x + 18, y + 42), (x - 18, y + 40)]), "#3B4A52")
    # Consola amb manòmetre
    layer.fill(rect(236, 200, 50, 54, 18), linear("#3B4A52", RUBBER))
    layer.fill(ellipse(261, 226, 20), "#F4F5F2")
    layer.line(ellipse(261, 226, 16, start=130, end=190, n=12), 4, "#C9483A", caps=False)
    for i in range(11):
        a = math.radians(130 + i * 28)
        layer.line([(261 + 13 * math.cos(a), 226 + 13 * math.sin(a)), (261 + 17.5 * math.cos(a), 226 + 17.5 * math.sin(a))], 1.1, "#1B242A")
    layer.line([(261, 226), (272, 216)], [2, 0.8], "#C9483A")
    layer.dot(261, 226, 2.4, "#1B242A")
    # Connector de l'inflador
    layer.fill(rect(254, 112, 16, 22, 3), metal(STEEL))
    return layer


@cache
def bcd(size, color="#1E3A46", trim="#F5C43A") -> Layer:
    """El jaquet, vist de davant."""
    layer = Layer(240, 280, k=S * size / 280)
    layer.fill(rect(92, 30, 56, 210, 12), linear("#33414A", "#161E24"))
    for side in (-1, 1):
        x = lambda d, s=side: 120 + s * d  # noqa: E731
        wing = smooth([(x(20), 16), (x(56), 20), (x(70), 70), (x(92), 128), (x(104), 190), (x(96), 236), (x(56), 250), (x(24), 238), (x(16), 170), (x(34), 110), (x(26), 60)])
        with layer.clip(wing) as inner:
            inner.fill(wing, linear(light(color, 0.18), color, dark(color, 0.35)))
            inner.texture(f"tela{side}", 7, 0.25, 2)
            inner.line([(x(44), 20), (x(56), 80), (x(70), 130), (x(78), 180)], 4, trim, curve=True)
            inner.fill(rect(min(x(38), x(90)), 176, 52, 52, 8), dark(color, 0.3))
            inner.line([(x(38), 186), (x(90), 186)], 3, dark(color, 0.6))
            inner.volume(10, up=0.35, down=0.45)
        layer.line(wing + wing[:1], 2, dark(color, 0.6), 0.6, caps=False)
        layer.line([(x(48), 74), (x(50), 120)], 10, RUBBER)
        layer.fill(rect(x(49) - 9, 92, 18, 13, 3), linear("#5B6C75", "#26323A"))
        layer.fill(ellipse(x(82), 150, 6.5, 8), metal(STEEL))
        layer.fill(ellipse(x(82), 151, 3.6, 5), dark(color, 0.4))
        layer.fill(rect(x(72) - 5, 212, 10, 26, 3), trim)
    for y, half in ((148, 40), (214, 56)):
        layer.fill(rect(120 - half, y - 8, half * 2, 16, 3), linear("#36424A", RUBBER))
        layer.fill(rect(104, y - 11, 32, 22, 5), linear("#5B6C75", "#26323A"))
        layer.line([(120, y - 9), (120, y + 9)], 1.5, "#11181D")
    hose = smooth([(158, 26), (184, 60), (196, 110), (190, 156)], False, 12)
    layer.line(hose, 14, RUBBER, caps=False)
    for i in range(2, len(hose) - 2, 2):
        layer.line([(hose[i][0] - 7, hose[i][1]), (hose[i][0] + 7, hose[i][1] - 1)], 1.4, "#4A5A62")
    layer.fill(rect(179, 150, 22, 36, 6), linear("#4A5A62", RUBBER, angle=0))
    layer.fill(ellipse(190, 160, 5), "#C9483A")
    layer.fill(ellipse(190, 174, 5), "#9BA8AB")
    layer.fill(rect(96, 8, 48, 24, 10), linear("#4A5A62", "#1E272D"))
    return layer


@cache
def wetsuit(size, color="#22303A", accent="#1F7F97", hanger=True) -> Layer:
    layer = Layer(220, 400, k=S * size / 400)
    if hanger:
        layer.line(smooth([(110, 40), (110, 24), (120, 16), (112, 6), (102, 12)], False, 8), 3.4, STEEL)
        layer.line([(60, 62), (110, 40), (160, 62)], 7, "#A57F58")
    body = smooth([(86, 48), (110, 54), (134, 48), (158, 60), (186, 120), (206, 196), (188, 204), (164, 142), (158, 128),
                   (156, 190), (160, 236), (154, 320), (148, 386), (122, 388), (116, 300), (110, 246), (104, 300), (98, 388),
                   (72, 386), (66, 320), (60, 236), (64, 190), (62, 128), (56, 142), (32, 204), (14, 196), (34, 120), (62, 60)], n=7)
    with layer.clip(body) as inner:
        inner.fill(body, linear(light(color, 0.14), color, dark(color, 0.3)))
        for side in (-1, 1):
            x = lambda d, s=side: 110 + s * d  # noqa: E731
            inner.fill(smooth([(x(50), 120), (x(30), 150), (x(34), 210), (x(50), 250), (x(70), 200), (x(64), 120)]), accent)
            inner.line([(x(34), 52), (x(44), 90), (x(62), 120)], 2, light(accent, 0.3), curve=True)
            inner.fill(ellipse(x(25), 312, 13, 21), dark(color, 0.55))
            for j in range(4):
                inner.line([(x(14), 300 + j * 8), (x(36), 300 + j * 8)], 1.4, light(color, 0.25), 0.7)
        inner.line([(110, 52), (110, 190)], 3.4, "#8D9A9D")
        inner.line([(110, 52), (110, 190)], 1, "#33414A")
        inner.texture("neo", 9, 0.25, 3)
        inner.volume(11, up=0.35, down=0.5)
    layer.fill(smooth([(88, 46), (110, 56), (132, 46), (128, 62), (110, 68), (92, 62)]), dark(color, 0.5))
    layer.fill(rect(107, 66, 6, 11, 2), STEEL)
    return layer


@cache
def computer(size, color="#F0A52C") -> Layer:
    layer = Layer(180, 300, k=S * size / 300)
    for y0, y1 in ((12, 96), (204, 288)):
        strap = rect(56, y0, 68, y1 - y0, 10)
        layer.fill(strap, linear("#36424A", "#171F25", angle=0))
        for i in range(4):
            y = y0 + 16 + i * 17
            layer.fill(rect(78, y, 24, 6, 3), "#0C1216")
    layer.fill(rect(50, 20, 80, 12, 4), metal(STEEL, 90))
    case = smooth([(36, 96), (90, 82), (144, 96), (156, 150), (144, 204), (90, 218), (36, 204), (24, 150)])
    layer.fill(case, linear("#4A5A62", "#1B242A"))
    layer.volume(6, up=0.4, down=0.4)
    layer.line([*case, case[0]], 2, "#0C1216", 0.6, caps=False)
    layer.fill(ellipse(90, 150, 55), linear(light(color, 0.3), color, dark(color, 0.3)))
    layer.fill(ellipse(90, 150, 49), "#11181D")
    with layer.clip(ellipse(90, 150, 46)) as inner:
        inner.fill(rect(40, 100, 100, 100), linear("#CFE0CE", "#9DB8A4"))
        ink = "#16241E"
        inner.text(90, 133, "18,4", 22, ink, "mono", "ms")
        inner.text(90, 144, "fondària (m)", 7.5, ink, "strong", "ms")
        inner.line([(46, 149), (134, 149)], 1, ink, 0.6)
        inner.text(68, 170, "32", 19, ink, "mono", "ms")
        inner.text(68, 179, "minuts", 7.5, ink, "strong", "ms")
        inner.text(112, 170, "24", 19, ink, "mono", "ms")
        inner.text(112, 179, "límit", 7.5, ink, "strong", "ms")
        for i in range(7):
            inner.fill(rect(65 + i * 7.4, 184, 5.6, 4), ink, 1 if i < 4 else 0.25)
        inner.fill([(48, 200), (92, 98), (112, 98), (68, 200)], "#FFFFFF", 0.14)
    for x in (30, 150):
        layer.fill(rect(x - 5, 140, 10, 20, 4), metal("#8D9A9D"))
    return layer


@cache
def weights(size) -> Layer:
    """El cinturó de ploms."""
    layer = Layer(300, 160, k=S * size / 300)
    belt = smooth([(8, 62), (70, 98), (150, 110), (230, 98), (292, 62)], False, 12)
    back = smooth([(8, 62), (60, 34), (150, 22), (240, 34), (292, 62)], False, 12)
    layer.line(back, [22, 13, 13, 22], "#151C21", caps=False)
    layer.line(belt, 24, "#26323A", caps=False)
    layer.line([(x, y - 7) for x, y in belt], 2, "#53636C", caps=False)
    for x, y, a in ((58, 92, 24), (108, 106, 9), (196, 106, -9), (246, 91, -24)):
        lead = Layer(70, 70, k=layer.k)
        lead.fill(rect(14, 10, 42, 50, 9), linear("#B4BEC0", "#7D898D", "#4A555A"))
        lead.texture("plom", 6, 0.3, 3)
        lead.volume(5, up=0.5, down=0.5)
        for dx in (22, 42):
            lead.fill(rect(dx - 1.5, 16, 7, 38, 3), "#2A3339", 0.6)
        lead.text(35, 41, "2 kg", 11.5, "#F4F5F2", "strong", "ms", 0.95)
        layer.put(lead, x, y, angle=a * -1)
    layer.fill(rect(134, 92, 34, 36, 4), metal(STEEL, 90))
    layer.fill(rect(141, 99, 20, 22, 3), "#26323A")
    return layer


@cache
def knife(size, color="#F0A52C") -> Layer:
    layer = Layer(300, 130, k=S * size / 300)
    blade = smooth([(8, 40), (40, 24), (120, 20), (172, 22), (172, 50), (110, 50), (40, 48)], n=4)
    layer.fill(blade, linear("#F4F7F6", "#B9C5C8", "#7D8C91"))
    layer.line([(26, 38), (172, 36)], 1.4, "#7D8C91", 0.8)
    for i in range(12):
        layer.fill([(90 + i * 6.4, 20.5), (93 + i * 6.4, 25), (96.4 + i * 6.4, 20.5)], "#44525A")
    layer.fill(rect(168, 12, 10, 48, 3), metal(STEEL))
    layer.fill(smooth([(178, 20), (230, 16), (280, 22), (290, 36), (280, 50), (230, 54), (178, 50)]), linear("#4A5A62", RUBBER))
    for i in range(5):
        layer.fill(rect(192 + i * 17, 20, 8, 30, 3), color)
    layer.dot(282, 36, 4, STEEL)
    sheath = smooth([(8, 92), (40, 76), (120, 72), (186, 74), (186, 106), (110, 108), (40, 106)], n=4)
    layer.fill(sheath, linear("#3B4A52", "#141B20"))
    layer.line([(30, 92), (176, 90)], 1.6, "#5B6C75", 0.8)
    for x in (70, 146):
        layer.fill(rect(x, 68, 15, 44, 3), linear("#26323A", "#0C1216"))
        layer.fill(rect(x + 2, 84, 11, 13, 2), metal(STEEL, 90))
    return layer


@cache
def compass(size, color="#F5C43A") -> Layer:
    layer = Layer(180, 250, k=S * size / 250)
    for y0, y1 in ((8, 70), (180, 242)):
        layer.fill(rect(62, y0, 56, y1 - y0, 8), linear("#36424A", "#171F25", angle=0))
        for i in range(3):
            layer.fill(rect(80, y0 + 12 + i * 16, 20, 6, 3), "#0C1216")
    layer.fill(ellipse(90, 125, 78), linear("#4A5A62", "#161E24"))
    for i in range(36):  # bisell
        a = math.radians(i * 10)
        layer.line([(90 + 70 * math.cos(a), 125 + 70 * math.sin(a)), (90 + 77 * math.cos(a), 125 + 77 * math.sin(a))], 3, "#0E1418")
    layer.fill(ellipse(90, 125, 66), linear(light(color, 0.3), color, dark(color, 0.2)))
    for i in range(24):
        a, long = math.radians(i * 15), 8 if i % 6 == 0 else 4.5
        layer.line([(90 + 64 * math.cos(a), 125 + 64 * math.sin(a)), (90 + (64 - long) * math.cos(a), 125 + (64 - long) * math.sin(a))], 1.8 if i % 6 == 0 else 1, "#2B2410")
    with layer.clip(ellipse(90, 125, 55)) as inner:
        inner.fill(ellipse(90, 125, 55), radial("#F9FBF4", "#DCE8DC", "#9FB8AC", r=0.62))
        rose = Layer(120, 120, k=layer.k)
        for i in range(8):
            a = math.radians(i * 45 - 90)
            r = 40 if i % 2 == 0 else 25
            tip = (60 + r * math.cos(a), 60 + r * math.sin(a))
            for side, tone in ((-1, "#C9483A" if i == 0 else "#33454F"), (1, "#8E2A22" if i == 0 else "#7F9196")):
                b = a + side * math.pi / 8
                rose.fill([(60, 60), (60 + r * 0.25 * math.cos(b), 60 + r * 0.25 * math.sin(b)), tip], tone)
        for word, x, y in (("N", 60, 17), ("E", 107, 64.5), ("S", 60, 112), ("O", 13, 64.5)):
            rose.text(x, y, word, 14, "#C9483A" if word == "N" else "#22303A", "title", "ms")
        inner.put(rose, 90, 125, angle=-24)
        inner.fill([(52, 190), (112, 62), (134, 62), (74, 190)], "#FFFFFF", 0.3)
    layer.line([(90, 62), (90, 74)], 3, "#C9483A")
    return layer


@cache
def torch(size, color="#22303A", trim="#F0A52C") -> Layer:
    layer = Layer(290, 130, k=S * size / 290)
    layer.fill(rect(110, 52, 158, 40, 10), linear(light(color, 0.4), color, dark(color, 0.5)))
    for i in range(9):
        layer.fill(rect(130 + i * 13, 53, 5, 38, 2), dark(color, 0.55))
    layer.fill([(112, 50), (70, 32), (70, 112), (112, 94)], linear(light(color, 0.35), color, dark(color, 0.45)))
    layer.fill(rect(48, 26, 26, 92, 7), linear(light(trim, 0.3), trim, dark(trim, 0.4)))
    layer.fill(ellipse(48, 72, 11, 42), linear("#FFFDF0", "#F7E7A8"))
    layer.fill(ellipse(46, 72, 6, 27), "#FFFFFF")
    layer.fill(rect(150, 36, 34, 18, 6), linear(light(trim, 0.2), dark(trim, 0.2)))
    layer.fill(rect(262, 58, 14, 28, 4), dark(color, 0.3))
    layer.line([(272, 72), (286, 84), (276, 112), (244, 122), (224, 108)], 3.4, trim, curve=True)
    return layer


@cache
def boots(size, color="#22303A", trim="#1F7F97") -> Layer:
    layer = Layer(300, 210, k=S * size / 300)
    for dx, dy, shade in ((66, -14, 0.25), (0, 0, 0)):
        tone = dark(color, shade)
        boot = smooth([(118 + dx, 24 + dy), (176 + dx, 22 + dy), (182 + dx, 90 + dy), (190 + dx, 150 + dy), (182 + dx, 182 + dy),
                       (100 + dx, 184 + dy), (34 + dx, 182 + dy), (14 + dx, 164 + dy), (28 + dx, 144 + dy), (84 + dx, 124 + dy), (112 + dx, 90 + dy)], n=8)
        with layer.clip(boot) as inner:
            inner.fill(boot, linear(light(tone, 0.2), tone, dark(tone, 0.3)))
            inner.texture("neo2", 8, 0.25, 3)
            inner.fill(smooth([(10 + dx, 150 + dy), (60 + dx, 146 + dy), (120 + dx, 158 + dy), (196 + dx, 150 + dy), (196 + dx, 190 + dy), (10 + dx, 190 + dy)]), dark(trim, shade))
            inner.line([(146 + dx, 20 + dy), (150 + dx, 90 + dy), (160 + dx, 142 + dy)], 4, "#9BA8AB", curve=True)
            inner.line([(146 + dx, 20 + dy), (150 + dx, 90 + dy), (160 + dx, 142 + dy)], 1.2, "#33414A", curve=True)
            inner.line(smooth([(84 + dx, 130 + dy), (112 + dx, 138 + dy), (136 + dx, 160 + dy)], False), 1.8, light(tone, 0.4), 0.7)
            inner.volume(10, up=0.35, down=0.3)
        layer.fill(rect(16 + dx, 176 + dy, 172, 14, 6), linear("#151C21", "#05080A"))
        for i in range(15):
            layer.line([(26 + dx + i * 11, 182 + dy), (26 + dx + i * 11, 190 + dy)], 2.2, "#36424A")
        layer.fill(ellipse(147 + dx, 24 + dy, 29, 7), "#0A0F13")
    return layer


def light_cable(layer, points, color=RUBBER, width=5):
    line = smooth(points, False, 12)
    layer.line(line, width, color, caps=False)
    layer.line([(x - width * 0.15, y - width * 0.25) for x, y in line], width * 0.25, light(color, 0.35), 0.8, caps=False)


@cache
def compressor(size) -> Layer:
    """Un compressor d'aire inventat, amb manòmetres i mànegues."""
    layer = Layer(420, 300, k=S * size / 420)
    layer.fill(ellipse(210, 284, 196, 10), "#06121A", 0.35, blur=5)
    layer.fill(rect(24, 250, 372, 20, 4), linear("#5B6C75", "#26323A"))
    for x in (54, 366):
        layer.fill(ellipse(x, 272, 15), RUBBER)
        layer.fill(ellipse(x, 272, 6), STEEL)
    layer.fill(rect(40, 96, 168, 154, 10), linear("#2D8276", "#01614B", "#013F31"))
    layer.volume(6, up=0.3, down=0.3)
    for i in range(9):
        layer.fill(rect(58, 176 + i * 7.4, 132, 3.6, 1.5), "#012E24")
    layer.fill(rect(58, 112, 132, 52, 6), linear("#DDE2DF", "#A9B5B8"))
    for i, x in enumerate((84, 124, 164)):
        layer.fill(ellipse(x, 138, 17), "#33414A")
        layer.fill(ellipse(x, 138, 14), "#FBFCF9")
        for j in range(9):
            a = math.radians(140 + j * 32)
            layer.line([(x + 10 * math.cos(a), 138 + 10 * math.sin(a)), (x + 13 * math.cos(a), 138 + 13 * math.sin(a))], 0.9, "#1B242A")
        a = math.radians((210, 300, 255)[i])
        layer.line([(x, 138), (x + 11 * math.cos(a), 138 + 11 * math.sin(a))], [2, 0.7], "#C9483A")
    # Motor i cilindres amb aletes
    layer.fill(rect(236, 170, 132, 78, 20), linear("#A9B5B8", "#6D7C80", "#33414A"))
    for i in range(11):
        layer.line([(252 + i * 10, 174), (252 + i * 10, 244)], 2, "#33414A", 0.6)
    for x, a in ((262, -18), (306, 0), (350, 18)):
        cylinder = Layer(60, 110, k=layer.k)
        cylinder.fill(rect(18, 10, 24, 92, 4), metal("#9BA8AB"))
        for j in range(9):
            cylinder.fill(rect(9, 20 + j * 8.4, 42, 4.6, 1.5), linear("#5B6C75", "#DCE3E2", "#6D7C80", "#33414A", angle=0))
        cylinder.fill(rect(16, 4, 28, 12, 3), metal("#C9953A"))
        layer.put(cylinder, x, 122, angle=-a)
    layer.fill(ellipse(222, 196, 46), linear("#4A5A62", "#1B242A"))
    layer.fill(ellipse(222, 196, 36), "#11181D")
    for i in range(6):
        a = math.radians(i * 60 + 12)
        layer.line([(222, 196), (222 + 35 * math.cos(a), 196 + 35 * math.sin(a))], 7, "#6D7C80")
    layer.fill(ellipse(222, 196, 10), STEEL)
    light_cable(layer, [(200, 120), (232, 62), (300, 40), (372, 52), (404, 120), (396, 210)], "#F0A52C", 6)
    layer.fill(rect(386, 204, 20, 34, 4), metal(STEEL))
    return layer


# --- Residus -------------------------------------------------------------------------------------


@cache
def pet_bottle(size, color="#8FC4CF", cap="#2C6E8F") -> Layer:
    """Ampolla de plàstic, sense etiqueta de ningú."""
    layer = Layer(90, 220, k=S * size / 220)
    body = smooth([(34, 30), (34, 46), (18, 72), (16, 100), (21, 118), (16, 136), (17, 200), (26, 211), (45, 206), (64, 211), (73, 200), (74, 136), (69, 118), (74, 100), (72, 72), (56, 46), (56, 30)], n=6)
    with layer.clip(body) as inner:
        inner.fill(body, linear(dark(color, 0.1), light(color, 0.55), color, dark(color, 0.25), angle=0), 0.62)
        for y in (84, 96, 142, 154, 166, 178, 190):
            inner.line(ellipse(45, y - 4, 30, 7, start=10, end=170), 1.5, light(color, 0.6), 0.75)
        inner.fill(rect(16, 103, 60, 30), linear("#EEF1EC", "#FFFFFF", "#C9D2D0", angle=0), 0.85)
        inner.fill(rect(23, 50, 6, 150, 3), "#FFFFFF", 0.5, blur=1)
        inner.volume(5, up=0.3, down=0.35)
    layer.line([*body, body[0]], 1, light(color, 0.5), 0.7, caps=False)
    layer.fill(rect(32, 12, 26, 19, 4), linear(dark(cap, 0.2), light(cap, 0.3), dark(cap, 0.3), angle=0))
    for x in range(35, 57, 4):
        layer.line([(x, 14), (x, 29)], 0.9, dark(cap, 0.45), 0.7)
    return layer


@cache
def glass_bottle(size, color="#2F6B45") -> Layer:
    layer = Layer(80, 230, k=S * size / 230)
    body = smooth([(32, 12), (33, 60), (28, 84), (14, 106), (12, 210), (22, 220), (58, 220), (68, 210), (66, 106), (52, 84), (47, 60), (48, 12)], n=6)
    with layer.clip(body) as inner:
        inner.fill(body, linear(dark(color, 0.35), light(color, 0.25), color, dark(color, 0.5), angle=0), 0.92)
        inner.fill(rect(19, 110, 6, 98, 3), "#FFFFFF", 0.5, blur=1)
        inner.fill(ellipse(40, 222, 24, 9), dark(color, 0.6), 0.7)
        inner.patches("vidre", 14, "#B9B08A", 160, 190, 0.5)
        inner.volume(5, up=0.3, down=0.4)
    layer.fill(rect(30, 8, 20, 9, 3), light(color, 0.2))
    return layer


@cache
def can(size, color="#A8402E") -> Layer:
    layer = Layer(90, 150, k=S * size / 150)
    body = smooth([(18, 22), (14, 32), (17, 70), (12, 84), (16, 126), (22, 138), (68, 138), (75, 126), (78, 84), (72, 70), (76, 32), (72, 22)], n=6)
    with layer.clip(body) as inner:
        inner.fill(body, metal(color))
        inner.fill([(0, 96), (90, 60), (90, 84), (0, 120)], "#F4F5F2", 0.75)
        inner.patches("llauna", 20, "#7A4A2E", 145, 180, 0.6)
        inner.texture("llauna", 16, 0.4, 3)
        inner.volume(5, up=0.3, down=0.4)
    layer.fill(ellipse(45, 22, 27, 8), linear("#F4F5F2", "#9BA8AB"))
    layer.fill(ellipse(45, 22, 21, 5.5), "#8D9A9D")
    layer.fill(ellipse(45, 24, 8, 2.6), "#1B242A")
    return layer


@cache
def tyre(size) -> Layer:
    """Un pneumàtic vell, colonitzat."""
    layer = Layer(240, 180, k=S * size / 240)
    outer, hole = ellipse(120, 92, 110, 78), ellipse(122, 84, 58, 38)
    with layer.clip(outer) as inner:
        inner.fill(outer, linear("#4A555A", "#22292E", "#0E1317"))
        for i in range(52):
            a = math.radians(i * 360 / 52)
            inner.line([(120 + 92 * math.cos(a), 92 + 64 * math.sin(a)), (120 + 111 * math.cos(a + 0.05), 92 + 79 * math.sin(a + 0.05))], 3.4, "#0B0F12")
        inner.line(ellipse(120, 89, 82, 56) + [(202, 89)], 2, "#5B6C75", 0.6, caps=False)
        inner.patches("roda", 20, "#6F7A3E", 140, 175, 0.75)
        inner.patches("roda2", 13, "#A3454B", 152, 180, 0.7)
        inner.patches("roda3", 9, "#D9CDB2", 160, 180, 0.7)
        inner.texture("roda", 9, 0.5, 3)
        inner.volume(10, up=0.4, down=0.5)
    layer.fill(hole, linear("#05080A", "#1B242A"))
    layer.line(ellipse(122, 84, 58, 38, start=20, end=160), 5, "#5B6C75", 0.5)
    return layer


@cache
def plastic_bag(size, color="#DCE8E6", seed=1) -> Layer:
    """Una bossa de plàstic que sura."""
    layer, rng = Layer(160, 210, k=S * size / 210), rng_of(f"bossa{seed}")
    for side in (-1, 1):
        layer.line(smooth([(80 + side * 16, 62), (80 + side * 26, 24), (80 + side * 44, 20), (80 + side * 48, 70)], False), [6, 7, 6], light(color, 0.3), 0.75)
    body = smooth([(40, 62), (80, 54), (122, 64), (138, 110), (130, 160), (146, 194), (110, 186), (84, 200), (56, 186), (18, 196), (30, 150), (22, 104)])
    with layer.clip(body) as inner:
        inner.fill(body, linear(light(color, 0.4), color, dark(color, 0.14), angle=30), 0.72)
        for _ in range(16):
            x = rng.uniform(30, 130)
            inner.line([(x, 60), (x + rng.uniform(-20, 20), 120), (x + rng.uniform(-26, 26), 198)], [0.6, 3, 0.8],
                       rng.choice(["#FFFFFF", "#8FB0B3"]), 0.5, curve=True, blur=0.6)
        inner.volume(8, up=0.35, down=0.35)
    return layer


@cache
def cup(size, color="#F4F5F2") -> Layer:
    layer = Layer(100, 130, k=S * size / 130)
    body = [(14, 18), (86, 18), (74, 120), (26, 120)]
    with layer.clip(body) as inner:
        inner.fill(body, linear(dark(color, 0.12), light(color, 0.5), color, dark(color, 0.22), angle=0))
        inner.fill([(0, 50), (100, 50), (100, 84), (0, 84)], "#63B4C2", 0.7)
        inner.texture("got", 20, 0.25, 2)
        for y in (30, 98, 106):
            inner.line([(0, y), (100, y)], 1.2, dark(color, 0.25), 0.6)
    layer.fill(ellipse(50, 18, 36.5, 9), light(color, 0.4))
    layer.fill(ellipse(50, 18.6, 31.5, 6.6), dark(color, 0.35))
    return layer


@cache
def cigarette(size, seed=1) -> Layer:
    layer = Layer(90, 30, k=S * size / 90)
    layer.fill(rect(6, 7, 42, 16, 5), linear("#E9B25E", "#C98A35", "#8F5D22"))
    layer.fill(rect(44, 7, 30, 16, 2), linear("#FFFFFF", "#D9D6CA"))
    layer.fill(blob(rng_of(f"cig{seed}"), 76, 15, 8, 7.5), "#4A4540")
    for x, y in ((14, 11), (20, 18), (28, 12), (36, 17)):
        layer.dot(x, y, 1, "#FBE3B0")
    return layer


def rope(layer, points, width=12, color="#3E7F92", curve=True):
    """Corda trenada."""
    line = smooth(points, False, 16) if curve else points
    layer.line([(x + width * 0.2, y + width * 0.35) for x, y in line], width, "#06121A", 0.25, caps=False, blur=2)
    layer.line(line, width, color)
    far = 0.0
    for (x0, y0), (x1, y1) in zip(line, line[1:], strict=False):
        far += math.hypot(x1 - x0, y1 - y0)
        if far < width * 0.6:
            continue
        far = 0.0
        a = math.atan2(y1 - y0, x1 - x0)
        for turn, tone in ((0.9, dark(color, 0.45)), (0.75, light(color, 0.4))):
            dx, dy = math.cos(a + turn) * width * 0.5, math.sin(a + turn) * width * 0.5
            off = 0 if turn == 0.9 else width * 0.2
            layer.line([(x0 - dx + off, y0 - dy), (x0 + dx + off, y0 + dy)], width * 0.16, tone, 0.75)


def net(layer, outline, seed=1, cell=34, color="#3F7F6B", width=2.4, sag=12):
    """Xarxa vella: una malla deformada dins d'un contorn."""
    rng = rng_of(f"xarxa{seed}")
    x0, x1 = min(p[0] for p in outline), max(p[0] for p in outline)
    y0, y1 = min(p[1] for p in outline), max(p[1] for p in outline)
    cols, rows = int((x1 - x0) / cell) + 2, int((y1 - y0) / cell) + 2
    knots = {(i, j): (x0 + i * cell + rng.uniform(-1, 1) * cell * 0.17 + sag * math.sin(j * 0.6 + i * 0.2),
                      y0 + j * cell + rng.uniform(-1, 1) * cell * 0.17 + sag * math.sin(i * 0.5))
             for i in range(-1, cols + 1) for j in range(-1, rows + 1)}
    with layer.clip(outline) as inner:
        for shade, d, a in (("#06121A", width, 0.35), (color, 0, 1.0), (light(color, 0.4), -width * 0.3, 0.5)):
            for (i, j), (x, y) in knots.items():
                for di, dj in ((1, 0), (0, 1)):
                    other = knots.get((i + di, j + dj))
                    if other:
                        mid = ((x + other[0]) / 2 + (cell * 0.1 if dj else 0), (y + other[1]) / 2 + (cell * 0.14 if di else 0))
                        inner.line([(x + d, y + d), (mid[0] + d, mid[1] + d), (other[0] + d, other[1] + d)], width if not d else width * 0.6, shade, a, curve=False, caps=False)
        for x, y in knots.values():
            inner.dot(x, y, width * 1.05, dark(color, 0.2))


@cache
def crate(size, color="#2C6E8F") -> Layer:
    """Una caixa de plàstic calada."""
    layer = Layer(260, 170, k=S * size / 260)
    layer.fill([(14, 24), (246, 24), (230, 62), (30, 62)], dark(color, 0.62))
    front = [(14, 24), (246, 24), (234, 160), (26, 160)]
    layer.fill(front, linear(light(color, 0.2), color, dark(color, 0.25)))
    layer.fill(rect(8, 16, 244, 15, 5), linear(light(color, 0.4), color))
    for row in range(3):
        for i in range(8):
            x = 34 + i * 25 + row * 0.6
            layer.fill(rect(x, 46 + row * 36, 17, 26, 3), dark(color, 0.6))
    layer.fill(rect(98, 42, 64, 20, 8), dark(color, 0.7))
    return layer


@cache
def scale(size, reading="46,50") -> Layer:
    """Una balança de plataforma amb la lectura."""
    layer = Layer(300, 260, k=S * size / 300)
    layer.fill(ellipse(150, 246, 140, 10), "#06121A", 0.35, blur=5)
    layer.fill(rect(214, 60, 15, 150, 3), metal(STEEL))
    layer.fill(rect(24, 204, 226, 18, 5), linear("#F4F7F6", "#A9B5B8"))
    layer.fill(rect(36, 220, 202, 20, 5), linear("#5B6C75", "#26323A"))
    for x in (52, 222):
        layer.fill(rect(x - 8, 238, 16, 8, 2), RUBBER)
    layer.fill(rect(166, 14, 112, 62, 9), linear("#4A5A62", "#1B242A"))
    layer.fill(rect(176, 23, 92, 34, 4), "#C7D9B8")
    layer.text(264, 50, f"{reading} kg", 17, "#16241E", "mono", "rs")
    for i in range(4):
        layer.fill(rect(178 + i * 23, 62, 16, 7, 2), "#F5C43A" if i == 3 else "#8D9A9D")
    return layer


@cache
def sack(size, color="#3E7F92", label=None, seed=1) -> Layer:
    """Un sac ple i lligat."""
    layer, rng = Layer(190, 220, k=S * size / 220), rng_of(f"sac{seed}")
    body = smooth([(78, 52), (112, 52), (148, 84), (174, 140), (168, 196), (130, 212), (60, 212), (22, 196), (16, 140), (42, 84)])
    with layer.clip(body) as inner:
        inner.fill(body, linear(light(color, 0.25), color, dark(color, 0.35)))
        for _ in range(13):
            x = rng.uniform(20, 170)
            inner.line([(95 + (x - 95) * 0.25, 56), (x, 120), (x + rng.uniform(-10, 10), 208)], [1, 4, 1.4],
                       rng.choice([light(color, 0.45), dark(color, 0.45)]), 0.4, curve=True, blur=1)
        inner.texture(f"sac{seed}", 24, 0.5, 4)
        inner.volume(12, up=0.35, down=0.5)
    layer.fill(smooth([(77, 54), (66, 36), (72, 24), (86, 30), (98, 22), (110, 31), (122, 25), (126, 37), (113, 54)]), linear(light(color, 0.3), dark(color, 0.1)))
    layer.fill(rect(73, 48, 44, 11, 5), "#F5C43A")
    if label:
        layer.fill(rect(54, 118, 82, 40, 4), "#F4F5F2")
        layer.text(95, 144, label, 17, "#253745", "subtitle", "ms")
    return layer


@cache
def glove(size, color="#F0A52C") -> Layer:
    layer = Layer(120, 180, k=S * size / 180)
    hand = smooth([(30, 168), (28, 110), (12, 84), (10, 62), (20, 58), (34, 78), (34, 30), (42, 20), (49, 30), (52, 66), (56, 16), (64, 8), (71, 17), (70, 66), (77, 24), (85, 18), (91, 28), (86, 74), (94, 46), (102, 44), (106, 54), (96, 110), (92, 168)], n=6)
    with layer.clip(hand) as inner:
        inner.fill(hand, linear(light(color, 0.2), color, dark(color, 0.25)))
        inner.fill(smooth([(34, 90), (90, 86), (92, 130), (36, 132)]), dark(color, 0.3), 0.5)
        inner.texture("guant", 5, 0.4, 2)
        inner.volume(7, up=0.35, down=0.4)
    layer.fill(rect(24, 150, 74, 24, 5), linear("#4A5A62", RUBBER))
    return layer


@cache
def bucket(size, color="#01614B") -> Layer:
    layer = Layer(170, 190, k=S * size / 190)
    layer.line(ellipse(85, 44, 66, 40, start=180, end=360), 3.4, STEEL)
    body = [(16, 46), (154, 46), (136, 180), (34, 180)]
    with layer.clip(body) as inner:
        inner.fill(body, linear(dark(color, 0.25), light(color, 0.35), color, dark(color, 0.4), angle=0))
        inner.line([(0, 68), (170, 68)], 3, dark(color, 0.4), 0.6)
        inner.line([(0, 160), (170, 160)], 3, dark(color, 0.4), 0.6)
    layer.fill(ellipse(85, 46, 70, 15), light(color, 0.25))
    layer.fill(ellipse(85, 47, 63, 11.5), dark(color, 0.65))
    return layer


@cache
def lift_bag(size, color="#F0A52C") -> Layer:
    """Un globus d'elevació ple d'aire."""
    layer = Layer(170, 250, k=S * size / 250)
    body = smooth([(85, 8), (136, 26), (158, 76), (148, 128), (112, 166), (85, 172), (58, 166), (22, 128), (12, 76), (34, 26)])
    with layer.clip(body) as inner:
        inner.fill(body, linear(light(color, 0.3), color, dark(color, 0.3)))
        for d in (-46, -18, 18, 46):
            inner.line(smooth([(85, 6), (85 + d * 1.35, 76), (85 + d * 0.6, 172)], False), 2, dark(color, 0.45), 0.6)
        inner.volume(13, up=0.45, down=0.4)
    for d in (-26, -9, 9, 26):
        layer.line([(85 + d, 166), (85, 226)], 2, "#F4F5F2")
    layer.line(ellipse(85, 234, 8, n=24) + [(93, 234)], 3.4, STEEL, caps=False)
    return layer


def shade(layer, x, y, rx, ry=12, a=0.35, color="#06121A"):
    layer.fill(ellipse(x, y, rx, ry), color, a, blur=max(4, ry * 0.55))
