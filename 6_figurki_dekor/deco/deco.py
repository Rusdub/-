"""
Три вазы в стиле ар-деко под печать одним синим PETG в режиме «спиральная ваза»
(одна стенка, без заполнения и крышки — быстро и мало пластика).
Правила печатности: каждое сечение — один замкнутый контур (так требует спиральный режим),
все уступы — скосы не круче 40° от вертикали, никаких горизонтальных полок и нависаний.

  python3 deco/deco.py      → deco/out/*.stl
"""
import math
import os

import numpy as np
import trimesh

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
NT = 720                                    # точек по окружности


def smooth(x, x0, x1):
    t = np.clip((x - x0) / (x1 - x0), 0, 1)
    return t * t * (3 - 2 * t)


def solid(rfun, H, dz=0.4):
    """Тело из сечений r(θ, z): боковая поверхность + плоское дно + плоский верх (верх слайсер в спиральном режиме не печатает)."""
    th = np.linspace(0, 2 * math.pi, NT, endpoint=False)
    zs = np.arange(0, H + 1e-6, dz)
    R = np.array([rfun(th, z) for z in zs])                 # [nz, NT]
    X, Y = R * np.cos(th), R * np.sin(th)
    Z = np.repeat(zs[:, None], NT, 1)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    nz = len(zs)
    i = np.arange(nz - 1)[:, None] * NT + np.arange(NT)[None]
    j = i + NT
    k = (np.arange(NT) + 1) % NT
    i1 = np.arange(nz - 1)[:, None] * NT + k[None]
    j1 = i1 + NT
    F = np.concatenate([np.stack([i, i1, j1], -1).reshape(-1, 3), np.stack([i, j1, j], -1).reshape(-1, 3)])
    cb, ct = len(V), len(V) + 1
    V = np.vstack([V, [0, 0, 0], [0, 0, zs[-1]]])
    bot = np.stack([np.full(NT, cb), (np.arange(NT) + 1) % NT, np.arange(NT)], 1)
    top = np.stack([np.full(NT, ct), (nz - 1) * NT + np.arange(NT), (nz - 1) * NT + (np.arange(NT) + 1) % NT], 1)
    m = trimesh.Trimesh(V, np.vstack([F, bot, top]), process=True)
    m.fix_normals()
    return m


def superellipse(th, a, b, n):
    c, s = np.abs(np.cos(th)), np.abs(np.sin(th))
    return (np.power(c / a, n) + np.power(s / b, n)) ** (-1.0 / n)


# ---------------------------------------------------------------- 1. «Манхэттен»
def manhattan():
    """Небоскрёб: квадратное сечение со срезанными углами, три уступа-отступа скосами,
    вертикальные каннелюры на гранях и угловые «рёбра» короны. 190 мм."""
    H = 190.0

    def half(z):                                            # полуширина: уступы скосами 40°
        w = 38.0
        for z0, step in ((112, 5.0), (148, 5.0), (172, 4.0)):
            w -= step * smooth(z, z0, z0 + step / math.tan(math.radians(40)))
        w += 2.5 * smooth(-z, -6, 0) * 0                    # (ровное основание)
        return w - 3.0 * (1 - smooth(z, 0, 10)) * 0 + 1.5 * (1 - smooth(z, 0, 6))      # лёгкий цоколь внизу

    def r(th, z):
        w = half(z)
        base = superellipse(th, w, w, 7.0)                  # квадрат с мягкими углами
        diag = np.abs(np.cos(2 * th))                        # 1 на гранях, 0 на углах
        cham = 1 - 0.07 * (1 - diag) ** 6                    # срезанные углы (восьмигранник)
        # каннелюры: 7 желобков на каждой грани, на углах их нет
        u = np.tan(np.mod(th + math.pi / 4, math.pi / 2) - math.pi / 4)  # координата по грани −1…1
        flutes = 0.9 * (0.5 - 0.5 * np.cos(u * 7 * math.pi)) * smooth(np.abs(u), 0.95, 0.80)
        band = smooth(z, 14, 18) * (1 - smooth(z, 104, 108))          # желобки до первого уступа
        crown = smooth(z, 150, 156) * (1 - diag) ** 8 * 2.0            # угловые рёбра короны
        # «окна» шпиля как у Крайслера: вложенные треугольники на каждой грани верхнего яруса
        a = np.abs(u)
        tri_ = 0.0
        for k in range(3):
            line = 176 + 6 * k + 9 * (1 - a)                 # вершина треугольника по центру грани
            tri_ = tri_ + np.exp(-((z - line) / 0.9) ** 2) * (a < 0.85)
        spire = 1.1 * tri_ * smooth(z, 175, 177) * diag ** 2
        return base * cham - flutes * band + crown + spire
    return solid(r, H)


# ---------------------------------------------------------------- 2. «Веер»
def fan():
    """Плоская ваза-веер: овал расширяется кверху, на обеих сторонах — солнечные лучи
    из точки под дном (мотив sunburst), верхний край ровный. 175 мм."""
    H = 175.0

    def r(th, z):
        t = z / H
        a = 30 + 26 * smooth(t, 0.0, 1.0) ** 0.9            # полуширина 30 → 56
        b = 21 - 4 * t                                       # толщина 21 → 17
        base = superellipse(th, a, b, 2.4)
        # лучи: угол точки контура относительно центра веера под дном
        x = base * np.cos(th)
        phi = np.arctan2(x, z + 45.0)
        rays = np.linspace(-0.66, 0.66, 13)
        d = np.min(np.abs(phi[:, None] - rays[None]), 1)
        gap = rays[1] - rays[0]
        ridge = 3.0 * smooth(-d, -0.34 * gap, -0.22 * gap)          # лучи-плато с чёткими гранями
        ridge = ridge * smooth(z, 0, 50) ** 0.5
        steps = sum(1.6 * smooth(-z, -(z0 + 1.6), -z0) for z0 in (6.0, 12.0)) # ступенчатый цоколь (скосы 45°)
        face = np.abs(np.sin(th)) ** 3                       # только на широких сторонах
        fade = smooth(z, 10, 22) * (1 - smooth(z, H - 8, H - 3))
        return base + ridge * face * fade + steps
    return solid(r, H)


# ---------------------------------------------------------------- 3. «Шеврон»
def chevron():
    """Урна ар-деко: круглое тело, плечо скосом, узкое горло; по поясу — зигзаг-шевроны
    (пологие, 15–20°, печатаются без поддержек), над и под поясом — гладко. 185 мм."""
    H = 185.0
    zs = np.array([0, 4, 30, 95, 125, 150, 168, 185])
    rs = np.array([33, 31, 36, 45, 45, 30, 26, 29])         # плечо 45→30 за 25 мм: скос 31°
    from scipy.interpolate import PchipInterpolator
    prof = PchipInterpolator(zs, rs)

    def tri(x):                                              # треугольная волна 0…1
        return 2 * np.abs(x - np.floor(x + 0.5))

    def r(th, z):
        base = float(prof(z))
        zig = 5.0 * tri(th * 14 / (2 * math.pi))            # 14 зубцов по окружности, размах 5 мм
        band = smooth(z, 38, 46) * (1 - smooth(z, 112, 120))
        ridges = 1.4 * (1 - tri((z - zig) / 9.0)) ** 2      # шаг 9 мм
        collar = 1.2 * np.exp(-((z - 128) / 2.5) ** 2) + 1.2 * np.exp(-((z - 33) / 2.5) ** 2)   # пояски
        return base + ridges * band + collar
    return solid(r, H)


VASES = {"manhattan": ("«Манхэттен»", manhattan), "fan": ("«Веер»", fan), "chevron": ("«Шеврон»", chevron)}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k, (name, fn) in VASES.items():
        m = fn()
        m.export(os.path.join(OUT, k + ".stl"))
        print("%-10s %s мм  замкнута=%s" % (k, "×".join("%.0f" % v for v in m.extents), m.is_watertight))
