# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""Animals que no són peixos: cefalòpodes, crustacis, equinoderms, cnidaris, nacra i nudibranquis."""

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
    mix,
    radial,
    rect,
    ribbon,
    smooth,
)
from .fons import rng_of
from .peixos import _eye


def _suckers(layer, path, width, color, side=1):
    for i in range(6, len(path) - 4, 3):
        (x0, y0), (x1, y1) = path[i - 1], path[i + 1]
        d = math.hypot(x1 - x0, y1 - y0) or 1
        w = width * (1 - i / len(path)) * 0.5
        x, y = path[i][0] - (y1 - y0) / d * w * side, path[i][1] + (x1 - x0) / d * w * side
        layer.fill(ellipse(x, y, max(0.5, w * 0.34)), color, 0.9)


@cache
def octopus(size, color="#B4562F", seed=1) -> Layer:
    """Pop: el mantell enrere, els ulls alts i els braços enroscats damunt la roca."""
    layer, rng = Layer(200, 160, k=S * size / 200), rng_of(f"pop{seed}")
    arms = [
        [(92, 96), (62, 108), (34, 126), (14, 122), (12, 108), (22, 106)],
        [(100, 100), (82, 122), (58, 142), (36, 146), (28, 138), (36, 133)],
        [(108, 102), (104, 128), (92, 150), (72, 154), (66, 148)],
        [(116, 102), (124, 126), (122, 148), (138, 155), (148, 146), (140, 141)],
        [(122, 98), (146, 114), (162, 136), (182, 138), (186, 126), (176, 123)],
        [(124, 92), (152, 96), (176, 108), (192, 100), (190, 88), (181, 90)],
    ]
    web = smooth([(84, 98), (96, 84), (124, 84), (136, 94), (134, 108), (110, 114), (90, 110)])
    layer.fill(web, linear(color, dark(color, 0.35)))
    for i, points in enumerate(arms):
        part, path = layer.like(), smooth(points, False, 9)
        wide = 15 - i % 2 * 1.5
        part.fill(ribbon(path, [wide * 1.25, wide, wide * 0.7, wide * 0.4, 1.6]),
                  linear(light(color, 0.1), dark(color, 0.25)))
        part.patches(f"pop{seed}{i}", 5, light(color, 0.35), 145, 170, 0.5)
        part.volume(4, up=0.35, down=0.45)
        _suckers(part, path, wide, "#F0CDB4", 1 if i < 3 else -1)
        layer.im.alpha_composite(part.im)
    head = layer.like()
    mantle = smooth([(112, 98), (94, 90), (92, 70), (104, 54), (122, 30), (146, 14), (168, 18),
                     (176, 38), (164, 62), (142, 80), (130, 98)])
    head.fill(mantle, linear(light(color, 0.18), color, dark(color, 0.2)))
    head.patches(f"man{seed}", 11, dark(color, 0.45), 140, 165, 0.55)
    head.patches(f"man{seed}b", 7, "#F2C7A0", 150, 172, 0.55)
    head.texture(f"man{seed}", 7, 0.45, 3)
    head.volume(11, up=0.35, down=0.45)
    for _ in range(16):
        x, y = rng.uniform(108, 168), rng.uniform(24, 72)
        head.dot(x, y, rng.uniform(0.6, 1.4), light(color, 0.45), 0.6)
    layer.im.alpha_composite(head.im)
    for x, y in ((101, 68), (121, 73)):
        layer.fill(ellipse(x, y, 7.4, 6.4), linear(light(color, 0.2), dark(color, 0.15)))
        layer.fill(ellipse(x, y, 4.8, 3.8), "#F2D27A")
        layer.fill(rect(x - 3.8, y - 1, 7.6, 2.1, 1), "#14100E")
        layer.dot(x - 1.6, y - 1.9, 0.8, "#FFFFFF", 0.9)
    layer.line([(126, 86), (136, 90), (140, 84)], [5, 4, 3], dark(color, 0.3), curve=True)
    return layer


@cache
def cuttlefish(size, seed=1) -> Layer:
    """Sípia: el vel de l'aleta ondulat, el dors zebrat i els braços junts al davant."""
    layer, rng = Layer(200, 110, k=S * size / 200), rng_of(f"sip{seed}")
    for side in (-1, 1):  # el vel
        edge = [(66 + i * 4.3, 54 + side * (26 + 4 * math.sin(i * 0.9)) * math.sin(
            math.pi * min(1, (i + 1.2) / 30)) ** 0.5) for i in range(30)]
        layer.fill(smooth(edge, False, 4) + [(192, 54), (66, 54)], "#D9C9A6", 0.75)
        for x, y in edge[2:-1:2]:
            layer.line([(x - 1, 54 + side * 14), (x, y)], 0.6, "#8D7856", 0.5)
    for i, (dy, reach) in enumerate(((-9, 20), (-4, 12), (1, 9), (6, 12), (11, 22))):
        path = smooth([(56, 54 + dy), (36, 54 + dy * 1.5), (reach, 58 + dy * 1.1 + i)], False, 7)
        layer.fill(ribbon(path, [9, 7, 2]), linear("#B98F5E", "#7E5A3A"))
        _suckers(layer, path, 7, "#EBD9BC")
    body = smooth([(44, 54), (48, 41), (60, 37), (72, 33), (104, 28), (146, 30), (178, 42), (191, 54),
                   (178, 67), (146, 78), (104, 80), (72, 75), (60, 70), (48, 66)])
    with layer.clip(body) as inner:
        inner.fill(body, linear("#8C6A45", "#C4A26F", "#EAD9B6"))
        for i in range(15):
            x = 74 + i * 8 + rng.uniform(-2, 2)
            path = [(x, 24), (x + 4, 38), (x + rng.uniform(-3, 3), 52), (x + 5, 62)]
            inner.line(path, [2.4, 3.6, 2.2, 0.5], "#F3E7CC", 0.6, curve=True)
            inner.line([(a + 3.4, b) for a, b in path], [1.2, 2.4, 1.5, 0.4], "#4F3521", 0.6, curve=True)
        inner.texture(f"s{seed}", 6, 0.35, 3)
        inner.line(ellipse(66, 54, 8, 22, start=-80, end=80), [0.5, 2, 0.5], "#4F3521", 0.55)
        inner.volume(8, up=0.35, down=0.4)
    layer.fill(ellipse(56, 49, 6.4, 5.4), "#DDBE86")
    layer.fill(ellipse(56, 49, 4.9, 4), "#F2E3B0")
    layer.line([(52, 48), (54, 50.6), (56, 48.4), (58, 50.6), (60, 48)], 1.7, "#14100E")
    return layer


@cache
def jellyfish(size, seed=1, color="#E9B44C") -> Layer:
    """Medusa ou ferrat: l'ombrel·la amb el rovell i els braços curts amb botons lila."""
    layer, rng = Layer(140, 160, k=S * size / 140), rng_of(f"med{seed}")
    for i in range(26):
        x, tall = 34 + i * 2.9, rng.uniform(16, 44) * (1 - abs(i - 12.5) / 22)
        layer.line([(x, 68), (x + rng.uniform(-4, 4), 72 + tall)], [3.4, 1.6], "#D9C7A2", 0.75)
        for _ in range(2):
            layer.dot(x + rng.uniform(-2, 2), 70 + tall * rng.uniform(0.6, 1), rng.uniform(1.4, 2.3),
                      rng.choice(["#6E4BA3", "#8C6BC0", "#F3EDE0"]), 0.95)
    bell = smooth([(6, 62), (16, 50), (38, 41), (52, 37), (70, 27), (88, 37), (102, 41), (124, 50),
                   (134, 62), (122, 70), (98, 74), (70, 76), (42, 74), (18, 70)])
    with layer.clip(bell) as inner:
        inner.fill(bell, linear("#F4E3B4", "#E3C98C", "#C7A870"), 0.94)
        inner.fill(ellipse(70, 44, 31, 19), radial("#F6A92E", "#EE9A2A", "#E3B45C", r=0.52, cy=0.4))
        for i in range(25):
            a = math.pi * (i + 0.5) / 25
            inner.line([(70 + 32 * math.cos(a), 52 + 12 * math.sin(a)),
                        (70 + 66 * math.cos(a), 61 + 15 * math.sin(a))], 0.9, "#FFF6DA", 0.5)
        inner.volume(6, up=0.5, down=0.3)
    for i in range(24):
        x = 12 + i * 5
        y = 70 + 6 * math.sin(math.pi * i / 23)
        layer.fill(ellipse(x, y, 3.2, 4), "#F0DDB0", 0.8)
    return layer


@cache
def starfish(size, color="#C9302C", seed=1) -> Layer:
    layer, rng = Layer(120, 120, k=S * size / 120), rng_of(f"est{seed}")
    points, arms = [], []
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5 + rng.uniform(-0.09, 0.09)
        bend = rng.uniform(-0.14, 0.14)
        reach = 50 + rng.uniform(-4, 3)
        arms.append((a, bend, reach))
        for d, r in ((-0.38, 20), (-0.13, 36), (-0.05, reach), (0.05, reach), (0.13, 36), (0.38, 20)):
            turn = a + d + bend * (r / 54)
            points.append((60 + r * math.cos(turn), 60 + r * math.sin(turn)))
    star = smooth(points, n=5)
    with layer.clip(star) as inner:
        inner.fill(star, radial(light(color, 0.18), color, dark(color, 0.15), r=0.6))
        for a, bend, reach in arms:
            for i in range(4, 27):
                r = i * reach / 27
                for d in (-1, 0, 1):
                    turn, off = a + bend * r / 54, d * 3.4 * (1 - r / reach / 1.3)
                    x = 60 + r * math.cos(turn) - off * math.sin(turn)
                    y = 60 + r * math.sin(turn) + off * math.cos(turn)
                    inner.dot(x, y, 0.95 if d else 1.25, light(color, 0.5), 0.75)
        inner.texture(seed, 4, 0.35, 2)
        inner.volume(6, up=0.45, down=0.5)
    return layer


@cache
def urchin(size, color="#2A1E33", seed=1) -> Layer:
    layer, rng = Layer(120, 120, k=S * size / 120), rng_of(f"eri{seed}")
    spines = sorted((rng.random(), rng.uniform(0, 2 * math.pi)) for _ in range(230))
    for near, a in spines:
        r = (1 - near * 0.75) * 56 * rng.uniform(0.86, 1)
        x, y = 60 + 19 * (1 - near) * math.cos(a), 62 + 17 * (1 - near) * math.sin(a)
        tone = mix(dark(color, 0.45), light(color, 0.32), near)
        layer.line([(x, y), (60 + r * math.cos(a), 62 + r * 0.94 * math.sin(a))], [2.1, 0.35], tone)
    layer.fill(ellipse(60, 62, 17, 15), radial(light(color, 0.3), color, dark(color, 0.5)), 0.6, blur=2)
    for near, a in spines[-60:]:
        r = 30 * (1 - near) + 12
        x, y = 60 + 9 * math.cos(a), 60 + 8 * math.sin(a)
        layer.line([(x, y), (x + r * math.cos(a), y + r * math.sin(a))], [2, 0.3], light(color, 0.38))
    return layer


@cache
def anemone(size, color="#8C9B4A", tips="#A45BC2", seed=1) -> Layer:
    """Anèmona comuna: tentacles ondulats amb les puntes liles."""
    layer, rng = Layer(160, 120, k=S * size / 160), rng_of(f"ane{seed}")
    column = smooth([(60, 118), (52, 104), (60, 84), (100, 84), (108, 104), (100, 118)])
    layer.fill(column, linear("#A8744B", "#6B4630"))
    for i in range(9):
        layer.line([(60 + i * 5, 84), (56 + i * 6, 118)], [1, 1.6], "#5A3826", 0.5)
    layer.texture(f"ane{seed}", 8, 0.45, 3)
    layer.volume(6, up=0.3, down=0.45)
    arms = []
    for _ in range(95):
        a, near = rng.uniform(-math.pi * 1.04, math.pi * 0.04), rng.random()
        arms.append((near, a, rng.uniform(40, 72)))
    for near, a, r in sorted(arms):
        x, y = 80 + 24 * math.cos(a) * near, 88 - 6 * (1 - near) + 3 * near
        wave, r = rng.uniform(-13, 13), r * (1 - near * 0.3)
        end = (x + r * math.cos(a), y + r * 0.96 * math.sin(a) + 9 * near)
        mid = ((x + end[0]) / 2 - wave * math.sin(a), (y + end[1]) / 2 + wave * math.cos(a) * 0.7)
        path, tone = smooth([(x, y), mid, end], False, 9), mix(dark(color, 0.35), light(color, 0.3), near)
        layer.line(path, [5.2, 4.6, 3.6, 2.6], tone)
        layer.line([(px - 0.8, py - 0.8) for px, py in path], [1.4, 1.2, 0.6], light(tone, 0.4), 0.5)
        layer.fill(ellipse(*end, 2.5), radial(light(tips, 0.35), tips, cy=0.35))
    return layer


@cache
def nacra(size, seed=1) -> Layer:
    """Nacra: la valva dreta, clavada al fons, amb les línies de creixement."""
    layer, rng = Layer(100, 180, k=S * size / 180), rng_of(f"nac{seed}")
    shell = smooth([(44, 178), (36, 130), (20, 80), (14, 40), (26, 14), (50, 5), (74, 12), (86, 38),
                    (80, 80), (64, 130), (56, 178)])
    back = [(x + 7, y + 3) for x, y in shell]
    layer.fill(back, linear("#4E3A2C", "#2E231B"))
    with layer.clip(shell) as inner:
        inner.fill(shell, linear("#C79A66", "#8C6140", "#553A2A"))
        for i in range(13):
            r = 30 + i * 12
            arc = ellipse(50, 176, r * 0.36, r, start=185, end=355, n=26)
            inner.line(arc, [0.8, 1.9, 0.8], "#3E2A1D", 0.5)
            inner.line([(x, y + 2) for x, y in arc], [0.5, 1.5, 0.5], "#EBCB9A", 0.45)
        for i in range(9):
            a = math.radians(-117 + i * 6.8)
            inner.line([(50, 178), (50 + 190 * math.cos(a), 178 + 190 * math.sin(a))], [0.6, 2.2],
                       "#5B3D2A", 0.3)
        for _ in range(9):
            inner.fill(blob(rng, rng.uniform(20, 80), rng.uniform(15, 120), rng.uniform(3, 8)),
                       rng.choice(["#C76A6E", "#D9CDB2", "#7E8A4B"]), 0.55)
        inner.texture(seed, 9, 0.4, 3)
        inner.volume(8, up=0.4, down=0.5, dx=-1, dy=-0.4)
    layer.line(smooth([(15, 40), (27, 14), (50, 5.5), (74, 12.5), (85, 38)], False), [1, 2.4, 1],
               "#F3DDB4", 0.9)
    return layer


@cache
def lobster(size, seed=1) -> Layer:
    """Llagosta: antenes llargues, closca espinosa i la cua plegada."""
    layer = Layer(260, 150, k=S * size / 260)
    shell, deep, pale = "#B5492B", "#6E2417", "#F0B27A"
    for dy, tip in ((0, (4, 12)), (5, (2, 58))):  # antenes
        path = smooth([(92, 76 + dy), (64, 58 + dy), (34, 34 + dy * 3), tip], False, 12)
        layer.line(path, [5.5, 3.4, 2, 0.8], shell)
        layer.line([(x, y - 0.8) for x, y in path], [1.4, 0.8, 0.5, 0.3], pale, 0.7)
    for i in range(5):  # potes
        x = 104 + i * 14
        for side, tone in ((0, dark(shell, 0.35)), (1, shell)):
            foot = (x - 34 + i * 13 + side * 9, 138 - side * 3 + (i % 2) * 4)
            path = [(x + side * 5, 92), (x - 12 + i * 7 + side * 7, 108), foot]
            layer.line(path, [6.5, 4.6, 1.5], tone, curve=True)
            layer.dot(*path[1], 2.6, pale, 0.9)
    for i in range(6):  # abdomen, de darrere cap endavant
        k = 5 - i
        x, y, r = 168 + k * 14, 78 + k * k * 1.15, 24 - k * 2.1
        seg = ellipse(x, y, 11.5, r, 12 + k * 7)
        with layer.clip(seg) as inner:
            inner.fill(seg, linear(light(shell, 0.12), shell, deep))
            inner.fill(ellipse(x + 5, y, 4.5, r, 12 + k * 7), deep, 0.7)
            inner.dot(x - 2, y - r * 0.35, 2.3, pale, 0.95)
            inner.dot(x - 1, y + r * 0.35, 2, pale, 0.85)
            inner.volume(4, up=0.4, down=0.4)
    for d in (-32, -12, 10, 32):  # ventall de la cua
        a = math.radians(42 + d)
        cx, cy = 244 - 6 + 13 * math.cos(a) - 6, 112 + 14 * math.sin(a) - 4
        layer.fill(ellipse(cx, cy, 15, 6.5, 42 + d), linear(shell, deep, "#E3915E", angle=42 + d))
    body = smooth([(84, 78), (92, 64), (114, 54), (146, 53), (170, 60), (176, 80), (168, 98), (140, 104),
                   (108, 102), (90, 94)])
    with layer.clip(body) as inner:
        inner.fill(body, linear(light(shell, 0.1), shell, deep))
        inner.texture(seed, 6, 0.55, 3)
        inner.line(ellipse(128, 66, 18, 30, start=-10, end=130), [0.8, 2.2, 0.8], deep, 0.8)
        for i in range(30):
            rng = rng_of(f"lla{seed}{i}")
            x, y = rng.uniform(94, 170), rng.uniform(58, 94)
            inner.fill([(x, y - 1.6), (x, y + 1.6), (x - 5, y - 2.4)], pale, 0.85)
        inner.volume(9, up=0.4, down=0.45)
    for y in (66, 74):  # banyes de sobre els ulls
        layer.fill([(98, y - 2.5), (98, y + 3.5), (76, y - 10)], linear(pale, shell, angle=0))
    _eye(layer, 92, 71, 4.3, "#3A2A22")
    layer.line([(92, 88), (74, 92), (60, 86)], [5, 3.6, 1.2], shell, curve=True)
    return layer


@cache
def hermit(size, seed=1) -> Layer:
    """Cranc ermità dins d'una closca de caragol."""
    layer = Layer(180, 130, k=S * size / 180)
    leg, deep = "#C4532B", "#7A2A18"
    for i in range(3):
        path = [(66, 92), (44 - i * 10, 84 + i * 8), (30 - i * 9, 120 - i * 2)]
        layer.line(path, [7.5, 6, 1.6], mix(deep, leg, i / 2), curve=True)
        layer.dot(*path[1], 2.8, "#F2B27C", 0.9)
    shell = smooth([(60, 74), (70, 44), (96, 22), (128, 18), (152, 34), (163, 62), (158, 92), (136, 112),
                    (102, 117), (74, 108)])
    with layer.clip(shell) as inner:
        inner.fill(shell, linear("#EBD5AC", "#B98C5D", "#6E4C34"))
        for i in range(5):
            r = 50 - i * 10
            arc = ellipse(118 + i * 4.5, 66 - i * 4, r, r * 0.9, start=10, end=372 - 20, n=40)
            inner.line(arc, [1.5, 4.4, 1.5], "#6B452E", 0.75)
            inner.line([(x - 1, y + 3) for x, y in arc], [0.8, 2.4, 0.8], "#FBEBC8", 0.6)
        inner.patches(f"erm{seed}", 12, "#A35B6B", 145, 175, 0.5)
        inner.texture(seed, 7, 0.45, 3)
        inner.volume(10, up=0.45, down=0.5)
    layer.fill(smooth([(58, 78), (72, 72), (84, 84), (82, 104), (68, 110), (56, 98)]), "#2C1913", 0.9)
    thorax = smooth([(50, 82), (62, 76), (80, 82), (82, 100), (66, 106), (50, 100)])
    layer.fill(thorax, linear("#E8875A", leg, deep))
    for points, size_ in (([(70, 98), (46, 102), (34, 98)], 15), ([(70, 90), (50, 86), (40, 78)], 11)):
        layer.line(points, [11, 10, 8], leg, curve=True)
        cx, cy = points[-1]
        claw = smooth([(cx + 8, cy - size_ * 0.5), (cx - 8, cy - size_ * 0.75), (cx - 24, cy - 3),
                       (cx - 12, cy), (cx - 23, cy + 4), (cx - 8, cy + size_ * 0.6),
                       (cx + 7, cy + size_ * 0.5)])
        with layer.clip(claw) as inner:
            inner.fill(claw, linear("#E8875A", leg, deep))
            inner.texture(seed + 1, 3.5, 0.6, 2)
            inner.volume(3.5, up=0.4, down=0.4)
    for x, tip in ((60, (48, 60)), (67, (58, 55))):
        layer.line([(x, 82), tip], [3.4, 2.5], "#F2B27C")
        layer.dot(*tip, 3.5, "#1B1410")
        layer.dot(tip[0] - 1, tip[1] - 1.2, 1, "#FFFFFF", 0.9)
    for tip in ((18, 50), (26, 38)):
        layer.line([(60, 84), (40, 66), tip], [1.8, 1.1, 0.5], "#E8875A", curve=True)
    return layer


@cache
def nudibranch(size, kind="vaqueta", seed=1) -> Layer:
    """Vaqueta suïssa (blanca amb taques fosques) o flabel·lina (lila amb cerates)."""
    layer, rng = Layer(200, 110, k=S * size / 200), rng_of(f"nud{seed}{kind}")
    if kind == "vaqueta":
        foot = smooth([(14, 82), (30, 72), (100, 70), (170, 74), (194, 88), (168, 92), (60, 94), (24, 92)])
        layer.fill(foot, linear("#F8F5EA", "#CFC8B6"))
        body = smooth([(16, 74), (20, 56), (40, 42), (80, 32), (124, 34), (158, 48), (180, 72), (186, 84),
                       (150, 84), (90, 86), (40, 86)])
        with layer.clip(body) as inner:
            inner.fill(body, linear("#FFFEF8", "#F0ECDD", "#CDC6B3"))
            for x, y, r in ((44, 60, 9), (66, 48, 11), (72, 70, 8), (92, 58, 12), (112, 44, 8),
                            (118, 68, 10), (140, 56, 9), (144, 76, 7), (164, 72, 7), (30, 72, 6),
                            (52, 77, 6), (95, 79, 6)):
                inner.fill(blob(rng, x, y, r, r * 0.86, 0.1, 8), radial("#7A4A33", "#4B2A1E", r=0.55))
            inner.volume(10, up=0.3, down=0.45)
        for i in range(9):  # brànquies
            a = math.radians(-170 + i * 20)
            path = [(142, 42), (142 + 14 * math.cos(a), 40 + 15 * math.sin(a)),
                    (142 + 25 * math.cos(a), 42 + 23 * math.sin(a))]
            layer.line(path, [5, 4, 1], mix("#F3EEDF", "#B9AE97", i % 2), curve=True)
            layer.line(path, [1.6, 1, 0.5], "#6B4030", 0.7, curve=True)
        for x in (38, 54):  # rinòfors
            layer.line([(x, 52), (x - 5, 24)], [6.5, 4.6], "#F6F1E4")
            for j in range(5):
                layer.line([(x - 5.6 - j * 0.2, 42 - j * 4), (x + 0.6 - j * 0.9, 41 - j * 4)], 1.6,
                           "#5A3324", 0.85)
        return layer
    body = [(14, 82), (40, 78), (90, 76), (140, 80), (188, 92)]
    spine = smooth(body, False, 12)
    layer.fill(ribbon(spine, [15, 19, 17, 11, 2]), linear("#B78BE0", "#7B4DB3"))
    layer.volume(5, up=0.45, down=0.4)
    for row in range(7):
        cx = 46 + row * 17
        for i in sorted(range(11), key=lambda i: -abs(i - 5)):
            a = math.radians(-165 + i * 15 + rng.uniform(-6, 6))
            r = rng.uniform(25, 36) * (1 - row * 0.05)
            tip = (cx + r * math.cos(a), 70 + r * 0.95 * math.sin(a))
            mid = ((cx + tip[0]) / 2 + 2, (70 + tip[1]) / 2 - 2)
            path = smooth([(cx, 72), mid, tip], False, 6)
            layer.fill(ribbon(path, [3.2, 5, 4.2, 1.4]), linear("#F5EAFB", "#D24E6E", "#9C55C4"))
            layer.dot(tip[0], tip[1] + 1, 1.5, "#FBF6FF")
    for x, dx, tall in ((26, -6, 30), (34, 3, 32), (16, -14, 12), (20, -10, 20)):
        layer.line([(x, 76), (x + dx * 0.4, 76 - tall * 0.6), (x + dx, 76 - tall)], [4.6, 3.4, 1.6],
                   "#A374D6", curve=True)
        layer.dot(x + dx, 76 - tall, 1.2, "#F5EAFB")
    return layer


@cache
def red_coral(size, seed=1) -> Layer:
    """Corall vermell amb els pòlips blancs oberts."""
    layer, rng = Layer(160, 130, k=S * size / 160), rng_of(f"cor{seed}")
    polyps = []

    def grow(x, y, a, length, width, level):
        x1, y1 = x + length * math.cos(a), y + length * math.sin(a)
        if not (6 < x1 < 154 and 6 < y1 < 120):
            return
        mid = ((x + x1) / 2 + rng.uniform(-3, 3), (y + y1) / 2)
        layer.line([(x, y), mid, (x1, y1)], [width, width * 0.95, width * 0.85], "#C41E24", curve=True)
        for i in range(5):
            f = (i + rng.random()) / 5
            side = rng.choice((-1, 1)) * width * 0.5
            polyps.append((x + (x1 - x) * f - side * math.sin(a), y + (y1 - y) * f + side * math.cos(a)))
        if level:
            for turn in (-1, 1):
                grow(x1, y1, a + turn * rng.uniform(0.3, 0.72), length * rng.uniform(0.66, 0.92),
                     width * 0.8, level - 1)

    for start in (-1.95, -1.25):
        grow(80, 126, start, 27, 10.5, 4)
    layer.texture(seed, 5, 0.3, 2)
    layer.volume(3, up=0.35, down=0.4)
    for x, y in polyps:
        for i in range(8):
            a = i * math.pi / 4 + x
            layer.line([(x, y), (x + 3 * math.cos(a), y + 3 * math.sin(a))], [0.9, 0.5], "#FFF9F0", 0.9)
        layer.dot(x, y, 0.9, "#F7D9CC")
    return layer
