"""Вставка (как у спиннера 7.6): пробка №9 + бобышка + разрезной штырь Ø3 с зубом — одна деталь, печать стоя.
Фигурка надевается сверху, зуб защёлкивается в канавку гнезда, фигурка крутится на штыре."""
import numpy as np, manifold3d as mf
SEG = 96
PW, PL, PH = 8.55, 12.8, 2.2          # пробка №9
BOSS, RB = 0.8, 2.4                   # бобышка: фигурка опирается на неё, низ фигурки на 0,8 выше овала
RP, CLR = 1.5, 0.25                   # штырь Ø3, зазор в гнезде
LP = 4.4                              # длина штыря над бобышкой
ZT, RT = 2.8, 1.8                     # зуб: плоская нижняя грань на высоте ZT, радиус 1,8 (+0,3)
SLOT, SLOT_Z = 0.7, 1.0               # прорезь 0,7, от верха до 1,0 над бобышкой
WALLH = 0.8                           # стенка гнезда в фигурке
def rev(pts, n=SEG): return mf.Manifold.revolve(mf.CrossSection([np.array(pts, float)]), n)
def pin_profile():
    return [(0, -0.02), (RP, -0.02), (RP, ZT - 0.05), (RT, ZT), (RT, ZT + 0.1), (RP, ZT + 0.1 + (RT - RP)),
            (RP, LP - 0.5), (RP - 0.5, LP), (0, LP)]
def pin():
    p = rev(pin_profile(), 64)
    cut = mf.Manifold.cube((SLOT, 10, LP), True).translate((0, 0, SLOT_Z + LP / 2))
    return p - cut
def bore_profile():
    """гнездо в фигурке (z=0 — низ фигурки = верх бобышки)"""
    rb, rg = RP + CLR, RT + CLR
    zg0 = ZT - 0.15                    # пол канавки (держит фигурку), люфт по высоте 0,15
    zg1 = ZT + 0.1 + (RT - RP) + 0.25  # верх канавки — дальше скос 45°
    ztop = LP + 0.25
    return [(0, -1), (rg, -1), (rg, 0.0), (rb, rg - rb), (rb, zg0), (rg, zg0), (rg, zg1), (rb, zg1 + (rg - rb)),
            (rb, ztop), (0, ztop + rb)]
def bore(): return rev(bore_profile())
def hub():
    cs = mf.CrossSection([np.array(bore_profile(), float)]).offset(WALLH, mf.JoinType.Round, 2.0, 48)
    return mf.Manifold.revolve(cs, SEG) ^ mf.Manifold.cube((40, 40, 40), True).translate((0, 0, 20))
def insert():
    u = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    oval = lambda w, l: mf.CrossSection([np.c_[l / 2 * np.cos(u), w / 2 * np.sin(u)]])
    p = mf.Manifold.batch_hull([oval(PW - 0.8, PL - 0.8).extrude(0.01), oval(PW, PL).extrude(0.01).translate((0, 0, 0.4)),
                                oval(PW, PL).extrude(0.01).translate((0, 0, PH - 0.01))])
    p = p + mf.Manifold.cylinder(BOSS + 0.01, RB, RB, SEG).translate((0, 0, PH - 0.01))
    return p + pin().translate((0, 0, PH + BOSS - 0.01))
ZSEAT = PH + BOSS                     # низ фигурки в собранном виде
