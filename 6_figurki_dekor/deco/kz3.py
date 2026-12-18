"""
Казахские символы как форма вазы (новогодняя серия, синий PETG, спиральный режим, без поддержек).

  «Домбыра»  — ваза для одного цветка: корпус домбры — ёмкость, гриф — горлышко; струны, лады, розетка-снежинка
  «Бәйтерек» — ствол-решётка раскрывается кроной-чашей: в неё — золотой ёлочный шар («золотое яйцо») или ветки ели
  «Сәукеле»  — высокий конус свадебного убора с подвесками-жақтау и узорными полосами; ветки — его перья үкі
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deco import OUT, smooth, solid, superellipse  # noqa: E402
from kz import PX, Relief, koshkar, place, snowflake, spiral_pts, star8  # noqa: E402


def prof(points):
    z, r = zip(*points)
    return PchipInterpolator(z, r)


class Flat(Relief):
    """Рельеф на плоской грани: x ∈ [−W/2, W/2] (мм), z ∈ [0, H]."""

    def __init__(self, W, H):
        super().__init__(W, H)
        self.W = W

    def line(self, pts, width=1.6):
        pts = [(x + self.W / 2, z) for x, z in pts]
        q = [self._xy(u, z) for u, z in pts]
        self.g.line(q, fill=255, width=max(1, int(width / PX)), joint="curve")
        r = width / PX / 2
        for x, y in (q[0], q[-1]):
            self.g.ellipse([x - r, y - r, x + r, y + r], fill=255)

    def dot(self, x, z, d):
        cx, cy = self._xy(x + self.W / 2, z)
        r = d / PX / 2
        self.g.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)

    def field(self, height=1.0, soft=0.5):
        a = np.asarray(self.img, float) / 255.0
        a = ndimage.gaussian_filter(a, soft / PX)
        a = np.clip(a / max(a.max(), 1e-6) * 1.15, 0, 1) * height
        zs = np.linspace(self.H, 0, self.h)[::-1]
        xs = np.arange(self.w) * PX - self.W / 2
        f = RegularGridInterpolator((zs, xs), a[::-1], bounds_error=False, fill_value=0.0)
        return lambda x, z: f(np.stack([np.full_like(x, z), x], -1))


# ---------------------------------------------------------------- «Домбыра»
def dombyra():
    H = 232.0
    W = prof([(0, 33), (12, 41), (36, 46), (62, 43), (88, 32), (108, 19), (122, 12), (200, 11), (206, 12.5), (214, 13.5), (232, 13.5)])
    D = prof([(0, 15), (36, 19.5), (88, 15), (122, 9.5), (200, 8.5), (214, 7.5), (232, 7.5)])
    front = Flat(100, H)
    snowflake(front, 0, 46, 34, width=1.4)                                   # розетка-снежинка
    for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):                # кольцо «голосников»
        front.dot(21.5 * math.cos(a), 46 + 21.5 * math.sin(a), 1.8)
    front.line([(-13, 20), (13, 20)], 2.2)                                   # подставка (тиек)
    for x in (-2.6, 2.6):
        front.line([(x, 14), (x, 222)], 0.9)                                 # две струны
    for x in (-6, 6):
        front.dot(x, 222, 4.2)                                               # колки
    back = Flat(100, H)
    for p in place(koshkar(46), 0, 26, 0):
        back.line(p, 1.6)
    star8(back, 0, 84, 14)
    ff, fb = front.field(1.0), back.field(1.0)
    frets = [124 + 76 * (1 - 0.5 ** (k / 6.5)) for k in range(1, 13)]        # лады сгущаются к корпусу

    def r(th, z):
        w, d = float(W(z)), float(D(z))
        base = superellipse(th, w, d, 2.25)
        x = base * np.cos(th)
        s = np.sin(th)
        fr = sum(0.7 * np.exp(-((z - zf) / 0.55) ** 2) for zf in frets) if 122 < z < 202 else 0.0
        return base + ff(x, z) * np.clip(-s, 0, 1) ** 1.5 + fb(x, z) * np.clip(s, 0, 1) ** 1.5 + fr
    return solid(r, H, dz=0.3)


# ---------------------------------------------------------------- «Бәйтерек»
def baiterek():
    H = 205.0
    P = prof([(0, 40), (3, 40), (7, 36), (10, 36), (14, 32), (17, 32), (24, 26), (60, 17), (120, 15.5), (150, 17.5),
              (172, 28), (190, 40), (205, 45)])
    N = 12

    def r(th, z):
        R = float(P(z))
        tw = math.radians(28) * math.sin(z / 46.0 * math.pi) * smooth(z, 20, 30) * (1 - smooth(z, 150, 165))  # «плетение» ствола
        trunk = 1 + 0.10 * np.cos(N * (th + tw)) * smooth(z, 22, 30)
        crown_k = smooth(z, 150, 190)                                         # в кроне лучи глубже — ветви
        lob = 0.5 - 0.5 * np.cos(N * th)
        crown = 1 - 0.22 * crown_k * (1 - lob ** 0.6)
        steps = 1.0
        c = smooth(z, 138, 158)                                               # ствол плавно переходит в крону
        return R * (trunk * (1 - c) + crown * c)
    return solid(r, H, dz=0.3)


# ---------------------------------------------------------------- «Сәукеле»
def saukele():
    """Высокий конус сәукеле: внизу меховой обод (бөрік) и жемчужный пояс, спереди — снежинка в медальоне,
    по кругу — узорные полосы из рогов, по бокам — подвески-жақтау с бусинами; наверху — коронка. 215 мм."""
    H = 215.0
    P = prof([(0, 44), (3, 47), (9, 49), (15, 47), (20, 44), (40, 41.5), (80, 36), (120, 30), (170, 24), (194, 20.5), (200, 22.5), (215, 22.5)])
    rref = 38.0
    rel = Relief(2 * math.pi * rref, H)
    C = rel.circ
    front = 0.75 * C                                                          # θ = −90° (фронт к −Y)
    for k in range(6):
        u = front + C * (k + 0.5) / 6
        if abs(((u - front + C / 2) % C) - C / 2) < 1:
            continue
        rel.line([(u - 6.5, 28), (u - 6.5, 188)], 1.0)
        rel.line([(u + 6.5, 28), (u + 6.5, 188)], 1.0)
        for j, z in enumerate(np.arange(36, 184, 13)):
            for q in place(koshkar(9.0), u, z if j % 2 == 0 else z + 8.5, 0 if j % 2 == 0 else math.pi):
                rel.line(q, 1.15)
    rel.line(spiral_pts((front, 92), 22, 22, 0, 2 * math.pi, 160), 1.4)       # медальон спереди
    snowflake(rel, front, 92, 36, width=1.4)
    for u in (front - C / 4, front + C / 4):                                  # подвески-жақтау по бокам
        for side in (-1, 1):
            x = u + side * 4
            rel.line([(x, 22), (x, 70)], 1.2)
            for z in np.arange(30, 72, 7):
                rel.dot(x, z, 3.0)
    for k in range(int(C / 4.4)):                                             # жемчужный пояс
        rel.dot(k * C / int(C / 4.4), 24.5, 2.6)
    orn = rel.field(1.0)

    def r(th, z):
        R = float(P(z))
        crown = 1.6 * smooth(z, 200, 204) * (0.5 + 0.5 * np.cos(16 * th)) ** 2
        return R + orn(th * rref, z) * smooth(z, 20, 22) * (1 - smooth(z, 192, 195)) + crown
    return solid(r, H, dz=0.3)


KZ3 = {"kz3_dombyra": ("«Домбыра»", "ваза-домбра для одного цветка: розетка-снежинка, струны, лады", dombyra),
       "kz3_baiterek": ("«Бәйтерек»", "крона-чаша для золотого ёлочного шара или веток ели", baiterek),
       "kz3_saukele": ("«Сәукеле»", "свадебный убор: ветки становятся перьями үкі", saukele)}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k in sys.argv[1:] or KZ3:
        m = KZ3[k][2]()
        m.export(os.path.join(OUT, k + ".stl"))
        print("%-14s %s мм  замкнута=%s" % (k, "×".join("%.0f" % v for v in m.extents), m.is_watertight))
