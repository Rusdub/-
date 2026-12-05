"""Вставка (как у спиннера 7.6): пробка №9 + бобышка + штырь Ø3 — одна деталь, печать стоя.
Фигурка надевается сверху, фигурка садится гнездом на штырь и крутится на нём (как волчок на игле)."""
import numpy as np, manifold3d as mf
SEG = 96
PW, PL, PH = 8.55, 12.8, 2.2          # пробка №9
BOSS, RB = 0.4, 3.5                   # бобышка: фигурка опирается только на неё (малое трение), над упором 0,4
RP, CLR = 2.2, 0.25                   # штырь Ø4,4 (Ø3 ломался бы по слоям), зазор 0,25 — меньше качается, отдельные детали — не прихватывает
LP = 2.9                              # длина штыря над бобышкой — гнездо целиком в подиуме
FIL = 0.25                            # скос у корня штыря
CH = 0.25                             # фаска входа гнезда — маленькая: дыра в дне не съедает опору фигурки
WALLH = 0.7                           # стенка гнезда
def rev(pts, n=SEG): return mf.Manifold.revolve(mf.CrossSection([np.array(pts, float)]), n)
def pin_profile():
    return [(0, -0.02), (RP + FIL, -0.02), (RP, FIL), (RP, LP - 0.5), (RP - 0.5, LP), (0, LP)]
def pin(): return rev(pin_profile(), 64)
def bore_profile():
    """гнездо в фигурке (z=0 — низ фигурки = верх бобышки); потолок плоский — мост 3,5 мм печатается без поддержки"""
    rb = RP + CLR; ztop = LP + 0.25
    return [(0, -1), (rb + CH, -1), (rb + CH, 0.0), (rb, CH), (rb, ztop), (0, ztop)]
def bore(): return rev(bore_profile())
def hub():
    cs = mf.CrossSection([np.array(bore_profile(), float)]).offset(WALLH, mf.JoinType.Round, 2.0, 48)
    return mf.Manifold.revolve(cs, SEG) ^ mf.Manifold.cube((40, 40, 40), True).translate((0, 0, 20))
STOP, STOPT = 0.8, 0.3                 # упор на крышку: конус 45° шире овала на 0,8 + полка 0,3 — без него вставка проваливается в отверстие
def insert():
    u = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    oval = lambda w, l: mf.CrossSection([np.c_[l / 2 * np.cos(u), w / 2 * np.sin(u)]])
    p = mf.Manifold.batch_hull([oval(PW - 0.8, PL - 0.8).extrude(0.01), oval(PW, PL).extrude(0.01).translate((0, 0, 0.4)),
                                oval(PW, PL).extrude(0.01).translate((0, 0, PH - 0.01))])
    p = p + mf.Manifold.batch_hull([oval(PW, PL).extrude(0.01).translate((0, 0, PH - 0.01)),
                                    oval(PW + 2 * STOP, PL + 2 * STOP).extrude(STOPT).translate((0, 0, PH + STOP - 0.01))])
    zt = PH + STOP + STOPT
    p = p + mf.Manifold.cylinder(BOSS + 0.01, RB, RB, SEG).translate((0, 0, zt - 0.01))
    return p + pin().translate((0, 0, zt + BOSS - 0.01))
ZSEAT = PH + STOP + STOPT + BOSS                     # низ фигурки в собранном виде
