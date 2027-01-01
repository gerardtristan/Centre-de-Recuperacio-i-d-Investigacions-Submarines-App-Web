# ruff: noqa: E501 (llistes de coordenades: una sola línia es llegeix com un sol traç)
# fmt: off
"""Base del dibuix: capes amb sobremostreig, corbes, degradats, soroll, volum i llum.

Totes les mesures són lògiques (les de la imatge final); cada capa les multiplica per la seva
escala `k`. Les màscares es dibuixen al doble i es redueixen: per això les vores surten netes.
"""

import math
import random
from functools import cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

S = 2  # sobremostreig de l'escena: es dibuixa a 2x i es redueix
ROOT = Path(__file__).resolve().parents[2]
FONTS = {
    "title": "barlow-condensed/BarlowCondensed-Bold.woff2",
    "subtitle": "barlow-condensed/BarlowCondensed-SemiBold.woff2",
    "text": "source-sans-3/SourceSans3-Regular.ttf.woff2",
    "strong": "source-sans-3/SourceSans3-Semibold.ttf.woff2",
    "mono": "jetbrains-mono/JetBrainsMono-Medium.woff2",
}
# La paleta de `static/css/tokens.css`.
ABISME, CASC, POSIDONIA, BOIRA = "#11212D", "#253745", "#01614B", "#CCD0CF"
PISSARRA, ESCUMA, LLAUTO, PAPER, GRANA = "#9BA8AB", "#E4E8E7", "#F5C43A", "#F4F5F2", "#88241D"


def rgb(color) -> tuple[int, int, int]:
    if isinstance(color, str):
        return tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))
    return tuple(int(v) for v in color[:3])


def mix(a, b, t: float) -> tuple[int, int, int]:
    a, b = rgb(a), rgb(b)
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b, strict=True))


def light(color, t=0.2):
    return mix(color, "#FFFFFF", t)


def dark(color, t=0.2):
    return mix(color, "#06121A", t)


def ramp(stops, t: float):
    """El color d'un degradat: `stops` és una llista de colors o de parells (posició, color)."""
    if not isinstance(stops[0], tuple) or len(stops[0]) != 2:
        stops = [(i / max(1, len(stops) - 1), c) for i, c in enumerate(stops)]
    if t <= stops[0][0]:
        return rgb(stops[0][1])
    for (p0, c0), (p1, c1) in zip(stops, stops[1:], strict=False):
        if t <= p1:
            return mix(c0, c1, (t - p0) / ((p1 - p0) or 1))
    return rgb(stops[-1][1])


def _field(size, n, color_at):
    """Un camp de color suau: es calcula en una graella petita i s'amplia."""
    w, h = (min(n, size[0]), min(n, size[1]))
    small = Image.new("RGB", (w, h))
    small.putdata(
        [color_at((x + 0.5) / w, (y + 0.5) / h) for y in range(h) for x in range(w)]
    )
    return small.resize(size, Image.Resampling.BICUBIC)


def linear(*stops, angle=90):
    """Degradat lineal dins de la capsa de la forma; 90 és de dalt a baix, 0 d'esquerra a dreta."""
    dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    low = min(0, dx) + min(0, dy)
    span = abs(dx) + abs(dy)

    def paint(size):
        if angle == 90:
            strip = Image.new("RGB", (1, size[1]))
            strip.putdata([ramp(stops, (y + 0.5) / size[1]) for y in range(size[1])])
            return strip.resize(size)
        return _field(size, 40, lambda x, y: ramp(stops, (x * dx + y * dy - low) / span))

    return paint


def radial(*stops, cx=0.5, cy=0.5, r=0.7):
    def paint(size):
        ratio = size[1] / size[0]
        return _field(
            size, 56, lambda x, y: ramp(stops, math.hypot(x - cx, (y - cy) * ratio) / r)
        )

    return paint


def smooth(points, closed=True, n=10):
    """Corba de Catmull-Rom que passa per tots els punts."""
    count = len(points)
    if count < 3:
        return list(points)
    out = []
    for i in range(count if closed else count - 1):
        p = [
            points[j % count] if closed else points[max(0, min(count - 1, j))]
            for j in range(i - 1, i + 3)
        ]
        for step in range(n):
            t = step / n
            out.append(
                tuple(
                    0.5
                    * (
                        2 * p[1][d]
                        + (p[2][d] - p[0][d]) * t
                        + (2 * p[0][d] - 5 * p[1][d] + 4 * p[2][d] - p[3][d]) * t * t
                        + (3 * p[1][d] - p[0][d] - 3 * p[2][d] + p[3][d]) * t**3
                    )
                    for d in (0, 1)
                )
            )
    if not closed:
        out.append(tuple(points[-1]))
    return out


def ribbon(points, widths):
    """El contorn d'un traç d'amplada variable: `widths` són els gruixos, repartits al llarg."""
    left, right, last = [], [], len(points) - 1
    for i, (x, y) in enumerate(points):
        (x0, y0), (x1, y1) = points[max(0, i - 1)], points[min(last, i + 1)]
        length = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / length, (x1 - x0) / length
        at = i / last * (len(widths) - 1)
        low = min(int(at), len(widths) - 2)
        half = (widths[low] + (widths[low + 1] - widths[low]) * (at - low)) / 2
        left.append((x + nx * half, y + ny * half))
        right.append((x - nx * half, y - ny * half))
    return left + right[::-1]


def ellipse(cx, cy, rx, ry=None, angle=0, start=0, end=360, n=48):
    ry, a = rx if ry is None else ry, math.radians(angle)
    out = []
    for i in range(n + (end - start < 360)):
        t = math.radians(start + (end - start) * i / n)
        x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    return out


def rect(x, y, w, h, r=0):
    if not r:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    r = min(r, w / 2, h / 2)
    out = []
    for cx, cy, start in (
        (x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180),
    ):
        out += ellipse(cx, cy, r, start=start, end=start + 90, n=8)
    return out


def blob(rng, cx, cy, rx, ry=None, rough=0.18, n=9):
    """Una taca orgànica."""
    ry = rx if ry is None else ry
    turn = rng.random() * 6.3
    points = []
    for i in range(n):
        a, f = turn + 2 * math.pi * i / n, 1 + rng.uniform(-rough, rough)
        points.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
    return smooth(points, n=6)


@cache
def noise(size, seed, cell, octaves=3) -> Image.Image:
    """Soroll fractal en grisos, sempre igual amb la mateixa llavor."""
    rng = random.Random(seed)  # noqa: S311 (dibuix, no seguretat)
    out, weight = None, 0.5
    for _ in range(octaves):
        w, h = max(2, int(size[0] / cell) + 2), max(2, int(size[1] / cell) + 2)
        raw = Image.frombytes("L", (w, h), rng.randbytes(w * h))
        layer = raw.resize(size, Image.Resampling.BICUBIC)
        out = layer if out is None else Image.blend(out, layer, weight)
        cell, weight = max(2, cell / 2), weight * 0.72
    return out


def shifted(mask, dx, dy, edge=0):
    out = Image.new("L", mask.size, edge)
    out.paste(mask, (round(dx), round(dy)))
    return out


def blurred(image, radius):
    if radius <= 0:
        return image
    if image.mode == "RGBA":  # amb l'alfa premultiplicada: si no, les vores es tornen negres
        return image.convert("RGBa").filter(ImageFilter.GaussianBlur(radius)).convert("RGBA")
    return image.filter(ImageFilter.GaussianBlur(radius))


def contrast(mask, low, high):
    span = max(1, high - low)
    return mask.point([max(0, min(255, round((v - low) * 255 / span))) for v in range(256)])


class Layer:
    """Una capa RGBA en coordenades lògiques."""

    def __init__(self, w, h, k=S):
        self.w, self.h, self.k = w, h, k
        self.im = Image.new("RGBA", (max(1, round(w * k)), max(1, round(h * k))))

    def like(self):
        return Layer(self.w, self.h, self.k)

    # Formes

    def mask(self, points):
        """La màscara d'un polígon i on va; `None` si cau fora de la capa."""
        pts = [(x * self.k, y * self.k) for x, y in points]
        x0 = max(0, math.floor(min(p[0] for p in pts)) - 1)
        y0 = max(0, math.floor(min(p[1] for p in pts)) - 1)
        x1 = min(self.im.width, math.ceil(max(p[0] for p in pts)) + 1)
        y1 = min(self.im.height, math.ceil(max(p[1] for p in pts)) + 1)
        if x1 <= x0 or y1 <= y0:
            return None
        big = Image.new("L", ((x1 - x0) * 2, (y1 - y0) * 2))
        ImageDraw.Draw(big).polygon([((x - x0) * 2, (y - y0) * 2) for x, y in pts], fill=255)
        return big.reduce(2), (x0, y0)

    def stamp(self, mask, at, paint, a=1.0):
        """Pinta a través d'una màscara: un color o un degradat."""
        if a < 1:
            mask = mask.point([round(v * a) for v in range(256)])
        if callable(paint):
            source = paint(mask.size).convert("RGBA")
        else:
            source = Image.new("RGBA", mask.size, (*rgb(paint), 255))
        source.putalpha(mask)
        self.im.alpha_composite(source, at)

    def fill(self, points, paint, a=1.0, blur=0):
        if blur:
            soft = self.like()
            soft.fill(points, paint)
            box = soft.im.getbbox()
            if box:
                pad = math.ceil(blur * self.k * 3)
                box = (max(0, box[0] - pad), max(0, box[1] - pad),
                       min(self.im.width, box[2] + pad), min(self.im.height, box[3] + pad))
                piece = blurred(soft.im.crop(box), blur * self.k)
                if a < 1:
                    piece.putalpha(piece.getchannel("A").point([round(v * a) for v in range(256)]))
                self.im.alpha_composite(piece, box[:2])
            return
        found = self.mask(points)
        if found:
            self.stamp(*found, paint, a)

    def line(self, points, width, paint, a=1.0, curve=False, blur=0, caps=True):
        """Un traç; `width` pot ser un número o una llista de gruixos (s'aprima)."""
        if curve:
            points = smooth(points, closed=False)
        widths = [width, width] if isinstance(width, int | float) else list(width)
        self.fill(ribbon(points, widths), paint, a, blur)
        if caps and a == 1 and not blur and not callable(paint):
            for (x, y), w in ((points[0], widths[0]), (points[-1], widths[-1])):
                if w * self.k > 2:
                    self.fill(ellipse(x, y, w / 2, n=20), paint)

    def dot(self, x, y, r, paint, a=1.0, blur=0):
        self.fill(ellipse(x, y, r, n=max(12, min(64, int(r * self.k) + 8))), paint, a, blur)

    def clip(self, points):
        return _Clip(self, points)

    # Capa sencera

    def put(self, other, x, y, angle=0, flip=False, a=1.0, haze=None, blur=0, size=1.0):
        """Enganxa una peça centrada a (x, y); `haze` és (color de l'aigua, quantitat)."""
        im = other.im
        if flip:
            im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if size != 1:
            im = im.resize((max(1, round(im.width * size)), max(1, round(im.height * size))),
                           Image.Resampling.LANCZOS)
        if angle:
            im = im.rotate(angle, Image.Resampling.BICUBIC, expand=True)
        if haze or a < 1 or blur:
            alpha = im.getchannel("A")
            if haze and haze[1]:
                im = Image.blend(im.convert("RGB"), Image.new("RGB", im.size, rgb(haze[0])), haze[1])
                im = im.convert("RGBA")
            if a < 1:
                alpha = alpha.point([round(v * a) for v in range(256)])
            im.putalpha(alpha)
            im = blurred(im, blur * self.k)
        left, top = round(x * self.k - im.width / 2), round(y * self.k - im.height / 2)
        box = (max(0, -left), max(0, -top),
               min(im.width, self.im.width - left), min(im.height, self.im.height - top))
        if box[2] > box[0] and box[3] > box[1]:
            self.im.alpha_composite(im.crop(box), (max(0, left), max(0, top)))

    def over(self, other, a=1.0, blur=0):
        im = blurred(other.im, blur * self.k)
        if a < 1:
            im = im.copy()
            im.putalpha(im.getchannel("A").point([round(v * a) for v in range(256)]))
        self.im.alpha_composite(im)

    def screen(self, other, a=1.0):
        """Suma de llum: només aclareix."""
        black = Image.new("RGBA", other.im.size, (0, 0, 0, 255))
        black.alpha_composite(other.im)
        glow = black.convert("RGB")
        if a < 1:
            glow = glow.point([round(v * a) for v in range(256)] * 3)
        alpha = self.im.getchannel("A")
        self.im = ImageChops.screen(self.im.convert("RGB"), glow).convert("RGBA")
        self.im.putalpha(alpha)

    def texture(self, seed, cell, strength=0.5, octaves=4, bump=True, stretch=1.0):
        """Relleu de roca, sorra o tela: el soroll il·luminat de costat, amb llum suau."""
        w, h = self.im.size
        cell *= self.k
        step = max(1, round(cell / 9)) if bump else 0
        size = (w + step, h + step)
        grain = noise((size[0], max(1, round(size[1] * stretch))), seed, cell, octaves)
        grain = grain.resize(size) if stretch != 1 else grain
        if bump:
            grain = ImageChops.subtract(
                grain.crop((step, step, *size)), grain.crop((0, 0, w, h)), scale=0.42, offset=128
            )
        grain = Image.blend(Image.new("L", grain.size, 128), grain, strength)
        alpha = self.im.getchannel("A")
        base = self.im.convert("RGB")
        self.im = ImageChops.overlay(base, Image.merge("RGB", (grain,) * 3)).convert("RGBA")
        self.im.putalpha(alpha)

    def patches(self, seed, cell, paint, low=140, high=170, a=1.0):
        """Taques irregulars de color, només on ja hi ha dibuix."""
        mask = contrast(noise(self.im.size, seed, cell * self.k, 4), low, high)
        self.stamp(ImageChops.multiply(mask, self.im.getchannel("A")), (0, 0), paint, a)

    def volume(self, r, lit="#FFFFFF", shade="#06121A", up=0.5, down=0.5, dx=-0.5, dy=-1.0):
        """Volum: un fil de llum a dalt i ombra a baix, seguint el contorn de la peça."""
        alpha = self.im.getchannel("A")
        r *= self.k
        soft = blurred(alpha, r * 0.6)
        for color, strength, sign in ((shade, down, 1), (lit, up, -1)):
            if strength:
                inner = ImageChops.invert(shifted(soft, sign * dx * r, sign * dy * r, 255))
                self.stamp(ImageChops.multiply(alpha, inner), (0, 0), color, strength)

    def shadow(self, other, x, y, a=0.35, blur=6, color="#06121A", angle=0, squash=1.0):
        """L'ombra projectada d'una peça."""
        pad = round(blur * 3 * self.k)  # lloc perquè l'ombra es difumini sense vora
        flat = other.like()
        flat.im = Image.new("RGBA", (other.im.width + 2 * pad, other.im.height + 2 * pad))
        flat.stamp(other.im.getchannel("A"), (pad, pad), color)
        if squash != 1:
            size = (flat.im.width, max(1, round(flat.im.height * squash)))
            flat.im = flat.im.resize(size)
        self.put(flat, x, y, angle=angle, a=a, blur=blur)

    def text(self, x, y, words, size, color=ABISME, font="strong", anchor="ls", a=1.0, spacing=0):
        """Text en una línia; torna l'amplada."""
        face = fonts(font, round(size * self.k))
        if spacing:
            return self._spaced(x, y, words, face, color, anchor, a, spacing)
        box = face.getbbox(words, anchor=anchor)
        pad = 4
        mask = Image.new("L", (max(1, round(box[2] - box[0])) + 2 * pad,
                               max(1, round(box[3] - box[1])) + 2 * pad))
        ImageDraw.Draw(mask).text((pad - box[0], pad - box[1]), words, 255, face, anchor=anchor)
        left, top = round(x * self.k + box[0]) - pad, round(y * self.k + box[1]) - pad
        whole = Image.new("L", self.im.size)
        whole.paste(mask, (left, top))
        self.stamp(whole, (0, 0), color, a)
        return face.getlength(words) / self.k

    def _spaced(self, x, y, words, face, color, anchor, a, spacing):
        widths = [face.getlength(c) / self.k + spacing for c in words]
        total = sum(widths) - spacing
        x -= {"l": 0, "m": total / 2, "r": total}[anchor[0]]
        size = face.size / self.k
        name = next(n for n, f in FONTS.items() if str(f) in str(face.path).replace("\\", "/"))
        for char, width in zip(words, widths, strict=True):
            self.text(x, y, char, size, color, name, "l" + anchor[1], a)
            x += width
        return total


class _Clip:
    """`with capa.clip(contorn) as dins:` el que es dibuixa a `dins` no surt del contorn."""

    def __init__(self, layer, points):
        self.layer, self.points = layer, points

    def __enter__(self):
        self.inner = self.layer.like()
        return self.inner

    def __exit__(self, kind, *_):
        found = self.layer.mask(self.points)
        if kind is None and found:
            whole = Image.new("L", self.inner.im.size)
            whole.paste(*found)
            self.inner.im.putalpha(ImageChops.multiply(self.inner.im.getchannel("A"), whole))
            self.layer.im.alpha_composite(self.inner.im)


@cache
def fonts(name, size):
    return ImageFont.truetype(str(ROOT / "static/fonts" / FONTS[name]), size)


def wrap(words, font, size, width) -> list[str]:
    """Parteix un text en línies que hi càpiguen."""
    lines, face = [""], fonts(font, 100)
    for word in words.split():
        test = f"{lines[-1]} {word}".strip()
        if face.getlength(test) * size / 100 > width and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = test
    return lines


def finish(layer, vignette=0.28, seed=1) -> Image.Image:
    """La imatge final: vora una mica més fosca, un gra finíssim i la mida de debò."""
    im = layer.im.convert("RGB")
    size = (round(layer.w), round(layer.h))
    im = im.resize(size, Image.Resampling.LANCZOS)
    if vignette:
        spot = Image.radial_gradient("L").resize(size, Image.Resampling.BICUBIC)
        spot = contrast(spot, 120, 330).point([round(v * vignette) for v in range(256)])
        im = Image.composite(Image.new("RGB", size, rgb("#04121B")), im, spot)
    grain = Image.blend(Image.new("L", size, 128), noise(size, seed, 3, 1), 0.03)
    return ImageChops.overlay(im, Image.merge("RGB", (grain,) * 3))
