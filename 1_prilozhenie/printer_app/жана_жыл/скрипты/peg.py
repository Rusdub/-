"""Ножка: снизу пробка №9 с рёбрами (в крышку), упор 45° + полка, сверху такая же ребристая пробка (в гнездо фигурки).
Печать стоя, отдельно. Гнездо в дне фигурки: овал №9 + 0,1 на сторону, глубина 2,5, потолок — мост 8,75 мм."""
import sys, numpy as np, manifold3d as mf
sys.path.insert(0, '../tot')
from mech import plug9, PW, PL, PH, STOP, STOPT
u = np.linspace(0, 2 * np.pi, 192, endpoint=False)
def oval(w, l): return mf.CrossSection([np.c_[l / 2 * np.cos(u), w / 2 * np.sin(u)]])
Z_SHELF = PH + STOP + STOPT                     # 3.3 — на полку садится фигурка
SOCK_C, SOCK_D, CH = 0.1, 2.0, 0.3
TOP_H = 1.8                                     # верхняя пробка в фигурку
def peg():
    p = plug9()
    stop = mf.Manifold.batch_hull([oval(PW, PL).extrude(0.01).translate((0, 0, PH - 0.01)),
                                   oval(PW + 2 * STOP, PL + 2 * STOP).extrude(STOPT).translate((0, 0, PH + STOP - 0.01))])
    top = plug9().scale((1, 1, TOP_H / PH)).mirror((0, 0, 1)).translate((0, 0, Z_SHELF + TOP_H - 0.01))
    return p + stop + top
def socket():
    w, l = PW + 2 * SOCK_C, PL + 2 * SOCK_C
    return mf.Manifold.batch_hull([oval(w + 2 * CH, l + 2 * CH).extrude(0.01).translate((0, 0, -1)), oval(w + 2 * CH, l + 2 * CH).extrude(0.01),
                                   oval(w, l).extrude(0.01).translate((0, 0, CH))]) + oval(w, l).extrude(SOCK_D).translate((0, 0, 0))
if __name__ == '__main__':
    p = peg(); print('peg h', round(p.bounding_box()[5], 2), 'vol', round(p.volume(), 1))
    s = socket(); top = plug9().scale((1, 1, TOP_H / PH)).mirror((0, 0, 1)).translate((0, 0, TOP_H - 0.01))
    print('натяг рёбер мм3', round((top - s).volume(), 2), 'зазор над пробкой', round(SOCK_D - TOP_H, 2))
