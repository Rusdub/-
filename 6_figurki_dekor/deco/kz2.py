"""
Новогодние вазы ар-деко в казахском стиле, вторая версия: изящные силуэты, узор на всю поверхность.
Синий PETG, режим «спиральная ваза», без поддержек.

  «Тұмар»    — гранёная ваза: треугольные грани-тумары (обереги) зигзагом по всему телу
  «Мүйіз»    — стройная амфора, вся покрыта крупным узором из снежинок-рогов (как новогодний свитер)
  «Шаңырақ» — колонна с глубокими каннелюрами, лучи сходятся к горлу как к шаңыраку, ступенчатый венец
"""
import math
import os
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deco import OUT, smooth, solid  # noqa: E402
from kz import Relief, koshkar, place, snowflake, star8  # noqa: E402


def prof(points):
    z, r = zip(*points)
    return PchipInterpolator(z, r)


def tumar():
    """Гранёная ваза: 9-гранник, поворот граней зигзагом через каждые 21 мм — грани складываются
    в треугольники-тумары. Силуэт: узкая ножка, полное плечо, длинное горло с раструбом. 200 мм."""
    H, N = 200.0, 8
    P = prof([(0, 27), (8, 31), (60, 45), (95, 46), (135, 33), (165, 22), (185, 21), (200, 26)])
    band = 21.0

    def r(th, z):
        R = float(P(z))
        phi = (math.pi / N) * (2 * abs(z / band - math.floor(z / band + 0.5)))    # зигзаг поворота
        a = np.mod(th - phi, 2 * math.pi / N) - math.pi / N
        poly = math.cos(math.pi / N) / np.cos(a)                                  # правильный многоугольник
        return R * 0.95 * poly                                                    # плоские грани с чёткими рёбрами
    return solid(r, H, dz=0.3)


def muyiz():
    """Стройная амфора, по всей поверхности — сетка снежинок из рогов (шахматный порядок),
    между ними — восьмиконечные звёзды. Низ и горло гладкие. 205 мм."""
    H = 205.0
    P = prof([(0, 26), (6, 29), (45, 41), (90, 44), (130, 37), (165, 22), (188, 18), (205, 23)])
    rref = 40.0
    rel = Relief(2 * math.pi * rref, H)
    C = rel.circ
    cols = 6
    for row, z in enumerate((40, 74, 108, 140)):
        for k in range(cols):
            u = C * (k + 0.5 * (row % 2)) / cols
            d = 34 if row < 3 else 26
            snowflake(rel, u, z, d, width=1.5)
            star8(rel, u + C / cols / 2, z + 17 if row < 3 else z + 13, 9, width=1.3)
    field = rel.field(1.15)
    fade = lambda z: smooth(z, 18, 26) * (1 - smooth(z, 154, 162))

    def r(th, z):
        R = float(P(z))
        return R + field(th * rref * 1.0, z) * fade(z) * (R / 42.0)
    return solid(r, H, dz=0.3)


def shanyraq():
    """Ваза-труба ар-деко: ступенчатая ножка, тонкая талия, раструб кверху; 24 каннелюры расходятся
    от талии лучами, как жерди к шаңыраку; у края — бордюр из қошқар мүйіз. 200 мм."""
    H = 200.0
    P = prof([(0, 37), (3, 37), (7.5, 33.5), (10, 33.5), (14.5, 30), (17, 30), (23, 25), (60, 19), (110, 24), (150, 33),
              (178, 41), (190, 44.5), (196, 45.5), (200, 46)])
    rref = 41.0
    rel = Relief(2 * math.pi * rref, H)
    C = rel.circ
    n = 22
    for k in range(n):
        up = k % 2 == 0
        for q in place(koshkar(11.5), C * (k + 0.5) / n, 167.6 if up else 179.4, 0 if up else math.pi):
            rel.line(q, 1.4)
    rel.line([(-5, 164.5), (C + 5, 164.5)], 1.3)
    rel.line([(-5, 182.5), (C + 5, 182.5)], 1.3)
    orn = rel.field(1.0)

    def r(th, z):
        R = float(P(z))
        zone = smooth(z, 22, 30) * (1 - smooth(z, 156, 162))
        flutes = 1.8 * (0.5 - 0.5 * np.cos(24 * th)) ** 0.7 * zone * (R / 40.0)
        return R - flutes + orn(th * rref, z) * smooth(z, 160, 163) * (1 - smooth(z, 186, 189))
    return solid(r, H, dz=0.3)


KZ2 = {"kz2_tumar": ("«Тұмар»", "гранёная ваза: грани-тумары зигзагом", tumar),
       "kz2_muyiz": ("«Мүйіз»", "амфора в узоре из снежинок-рогов", muyiz),
       "kz2_shanyraq": ("«Шаңырақ»", "ваза-труба: лучи-каннелюры, бордюр из рогов", shanyraq)}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k in sys.argv[1:] or KZ2:
        m = KZ2[k][2]()
        m.export(os.path.join(OUT, k + ".stl"))
        print("%-14s %s мм  замкнута=%s" % (k, "×".join("%.0f" % v for v in m.extents), m.is_watertight))
