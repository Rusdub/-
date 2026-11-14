"""
Новогодние вазы ар-деко в казахском стиле — синий PETG, режим «спиральная ваза».

Орнамент рисуется на развёртке вазы (u — мм по окружности, z — высота), размывается и выдавливается
наружу как рельеф ~1 мм: края пологие (≤ 40°), поэтому всё печатается одной стенкой без поддержек.
Мотивы: қошқар мүйіз (бараньи рога), снежинки из рогов, восьмиконечная звезда, кереге (решётка юрты),
уықтар (шесты купола юрты).

  python3 deco/kz.py        → deco/out/kz_*.stl
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator

from deco import OUT, smooth, solid

PX = 0.15                                   # мм на пиксель развёртки


class Relief:
    """Карта высот рельефа на развёртке: u ∈ [0, circ), z ∈ [0, H]."""

    def __init__(self, circ, H):
        self.circ, self.H = circ, H
        self.w, self.h = int(circ / PX), int(H / PX) + 1
        self.img = Image.new("L", (self.w, self.h), 0)
        self.g = ImageDraw.Draw(self.img)

    def _xy(self, u, z):
        return (u / PX, (self.H - z) / PX)

    def line(self, pts, width=1.6):
        """Линия орнамента (точки в мм). Рисуется с копиями через шов, чтобы узор не рвался."""
        for sh in (-self.circ, 0, self.circ):
            q = [self._xy(u + sh, z) for u, z in pts]
            self.g.line(q, fill=255, width=max(1, int(width / PX)), joint="curve")
            r = width / PX / 2
            for x, y in (q[0], q[-1]):
                self.g.ellipse([x - r, y - r, x + r, y + r], fill=255)

    def dot(self, u, z, d):
        for sh in (-self.circ, 0, self.circ):
            x, y = self._xy(u + sh, z)
            r = d / PX / 2
            self.g.ellipse([x - r, y - r, x + r, y + r], fill=255)

    def field(self, height=1.0, soft=0.55):
        a = np.asarray(self.img, float) / 255.0
        a = ndimage.gaussian_filter(a, soft / PX, mode=("nearest", "wrap"))
        a = np.clip(a / max(a.max(), 1e-6) * 1.15, 0, 1) * height
        zs = np.linspace(self.H, 0, self.h)[::-1]
        us = np.arange(self.w) * PX
        f = RegularGridInterpolator((zs, us), a[::-1], bounds_error=False, fill_value=0.0)
        circ = self.circ
        return lambda u, z: f(np.stack([np.full_like(u, z), np.mod(u, circ)], -1))


# ---------------------------------------------------------------- мотивы
def spiral_pts(c, r0, r1, a0, a1, n=60):
    t = np.linspace(0, 1, n)
    a = a0 + (a1 - a0) * t
    r = r0 + (r1 - r0) * t
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)


def koshkar(size):
    """Қошқар мүйіз: стебель и два рога, загнутые наружу и вниз спиралью. Ось — вверх, основание в (0,0)."""
    L = size * 0.30
    R0 = size * 0.30
    stem = np.array([[0, 0], [0, L]])
    right = spiral_pts((R0, L), R0, R0 * 0.18, math.pi, math.pi - 2 * math.pi * 1.35, 100)
    left = right * [-1, 1]
    return [stem, right, left]


def place(lines, cx, cz, angle=0.0, scale=1.0):
    c, s = math.cos(angle), math.sin(angle)
    out = []
    for p in lines:
        p = np.asarray(p, float) * scale
        out.append(np.stack([cx + p[:, 0] * c - p[:, 1] * s, cz + p[:, 0] * s + p[:, 1] * c], 1))
    return out


def snowflake(rel, cx, cz, d, arms=4, width=1.5):
    """Снежинка из рогов: крест из arms стеблей, на конце каждого — пара рогов, завитых наружу;
    между лучами — короткие лучики с точкой; в центре — ромб. d — диаметр."""
    c = np.array([cx, cz])
    r_stem = d * 0.20
    horn = d * 0.42
    for k in range(arms):
        a = 2 * math.pi * k / arms
        e = np.array([math.cos(a), math.sin(a)])
        rel.line([tuple(c + e * d * 0.08), tuple(c + e * r_stem)], width)
        for p in place(koshkar(horn), *(c + e * r_stem), a - math.pi / 2):
            rel.line(p, width)
        b = a + math.pi / arms
        eb = np.array([math.cos(b), math.sin(b)])
        rel.line([tuple(c + eb * d * 0.09), tuple(c + eb * d * 0.27)], width * 0.9)
        rel.dot(*(c + eb * d * 0.33), width * 1.6)
    q = d * 0.07
    rel.line([(cx, cz - q), (cx + q, cz), (cx, cz + q), (cx - q, cz), (cx, cz - q)], width)


def star8(rel, cx, cz, d, width=1.4):
    """Сегіз қырлы жұлдыз — восьмиконечная звезда (два квадрата) с маленькими рогами на концах."""
    r = d / 2
    for rot in (0, math.pi / 4):
        sq = [(cx + r * math.cos(rot + math.pi / 2 * k), cz + r * math.sin(rot + math.pi / 2 * k)) for k in range(5)]
        rel.line(sq, width)
    rel.dot(cx, cz, d * 0.22)


def scroll_band(rel, z0, h, period, width=1.4):
    """Бордюр — цепочка қошқар мүйіз: рога поочерёдно вверх и вниз, между рамками-линиями."""
    n = int(round(rel.circ / period))
    if n % 2:
        n += 1
    p = rel.circ / n
    size = h * 0.95
    for k in range(n):
        up = k % 2 == 0
        base = (k * p + p / 2, z0 + 0.6 if up else z0 + h - 0.6)
        for q in place(koshkar(size * 0.9), base[0], base[1], 0 if up else math.pi):
            rel.line(q, width)
    rel.line([(-5, z0 - 1.6), (rel.circ + 5, z0 - 1.6)], width * 0.9)
    rel.line([(-5, z0 + h + 1.6), (rel.circ + 5, z0 + h + 1.6)], width * 0.9)


# ---------------------------------------------------------------- вазы
def vase(profile, H, rel_fn, rref, lobes=0, lobe_amp=0.0, height=1.0, sharp=False):
    """profile: [(z, r)]; rel_fn(Relief) рисует орнамент на развёртке при радиусе rref."""
    zs, rs = zip(*profile)
    if sharp:                                                # грани ар-деко: ломаная, слегка скруглённая
        zz = np.arange(0, H + 0.1, 0.1)
        rr = ndimage.gaussian_filter1d(np.interp(zz, zs, rs), 6)
        prof = lambda z: np.interp(z, zz, rr)
    else:
        prof = PchipInterpolator(zs, rs)
    rel = Relief(2 * math.pi * rref, H)
    rel_fn(rel)
    f = rel.field(height)

    def r(th, z):
        base = float(prof(z))
        if lobes:
            base = base * (1 + lobe_amp * np.cos(lobes * th))
        return base + f(th * rref, z)
    return solid(r, H, dz=0.35)


def shyrsha():
    """«Шырша» (ёлка): четыре яруса-уступа ар-деко, каждый расходится наружу скосом 40° и сужается кверху;
    восьмилучевое сечение-звезда; на ярусах — снежинки из рогов и восьмиконечные звёзды. 190 мм."""
    t40 = math.tan(math.radians(38))
    P = [(0, 34), (3, 37)]
    tiers = [(3, 37, 64, 29), (64, 35, 112, 25), (112, 30, 150, 21), (150, 25.5, 178, 17)]
    for z0, rb, z1, rt in tiers:
        if P[-1][0] < z0:
            P.append((z0, P[-1][1]))
        zf = z0 + (rb - P[-1][1]) / t40                      # скос наружу 38°
        P += [(zf, rb), (z1, rt)]
    P += [(z1 + (19.5 - 17) / t40, 19.5), (190, 19.5)]
    P = sorted({round(z, 2): r for z, r in P}.items())
    rref = 31.0

    def draw(rel):
        C = rel.circ
        for k in range(4):                                   # нижний ярус: 4 снежинки
            snowflake(rel, C * (k + 0.5) / 4, 33, 40)
        for k in range(4):                                   # второй: 4 снежинки поменьше, смещены
            snowflake(rel, C * k / 4, 88, 28)
        for k in range(4):
            star8(rel, C * (k + 0.5) / 4, 131, 13)
    return vase(P, 190, draw, rref, lobes=8, lobe_amp=0.06, height=1.1, sharp=True)


def kiiz_uy():
    """«Киіз үй» (юрта): стенки — решётка кереге, под плечом — бордюр из рогов, плечо-купол
    скосом 38° с рёбрами-уықтар, горло — шаңырақ. Спереди и сзади — снежинки. 180 мм."""
    P = [(0, 40), (4, 43), (100, 44), (112, 44), (150, 22), (160, 18.5), (168, 18.5), (174, 21), (180, 21)]
    rref = 43.0

    def draw(rel):
        C = rel.circ
        sp = C / 18                                           # кереге: ромбическая решётка
        for k in range(-20, 40):
            u = k * sp
            rel.line([(u, 10), (u + 82, 92)], 1.3)
            rel.line([(u + 82, 10), (u, 92)], 1.3)
        for k in range(36):
            for j in range(12):
                pass
        # окна для снежинок: снежинка поверх решётки на гладком круге
        for k in range(2):
            cx = C * (0.25 + 0.5 * k)
            rel.g.ellipse([(cx - 25) / PX, (180 - 51 - 25) / PX, (cx + 25) / PX, (180 - 51 + 25) / PX], fill=0)
            snowflake(rel, cx, 51, 44)
            rel.line(spiral_pts((cx, 51), 25.5, 25.5, 0, 2 * math.pi, 160), 1.4)
        scroll_band(rel, 96, 13, 22)
        for k in range(24):                                   # уықтар на плече
            u = C * k / 24
            rel.line([(u, 116), (u, 146)], 1.5)
    return vase(P, 180, draw, rref, height=1.0)


def kar_oyu():
    """«Қар ою» (снежный узор): урна ар-деко — каннелюры снизу и сверху, широкий пояс,
    в поясе — три большие снежинки из рогов между восьмиконечными звёздами, по краям — бордюр. 185 мм."""
    P = [(0, 30), (5, 33), (40, 40), (80, 46), (120, 44), (150, 30), (168, 24), (185, 27)]
    rref = 44.0

    def draw(rel):
        C = rel.circ
        scroll_band(rel, 112, 12, 20)
        scroll_band(rel, 44, 12, 20)
        for k in range(3):
            snowflake(rel, C * (k + 0.5) / 3, 80, 52)
            star8(rel, C * k / 3, 80, 16)
        for k in range(40):                                   # каннелюры над и под поясом
            u = C * (k + 0.5) / 40
            rel.line([(u, 10), (u, 38)], 1.2)
            rel.line([(u, 130), (u, 150)], 1.2)
    return vase(P, 185, draw, rref, height=1.0)


KZ = {"kz_shyrsha": ("«Шырша»", "ёлка ар-деко со снежинками из рогов", shyrsha),
      "kz_kiiz_uy": ("«Киіз үй»", "юрта: кереге, уықтар, шаңырақ", kiiz_uy),
      "kz_kar_oyu": ("«Қар ою»", "снежный узор: снежинки из қошқар мүйіз", kar_oyu)}

if __name__ == "__main__":
    import sys
    os.makedirs(OUT, exist_ok=True)
    for k in sys.argv[1:] or KZ:
        m = KZ[k][2]()
        m.export(os.path.join(OUT, k + ".stl"))
        print("%-12s %s мм  замкнута=%s  граней=%d" % (k, "×".join("%.0f" % v for v in m.extents), m.is_watertight, len(m.faces)))
