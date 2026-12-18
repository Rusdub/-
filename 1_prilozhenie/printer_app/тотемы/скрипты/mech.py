"""Вставка (как у спиннера 7.6): пробка №9 + бобышка + штырь Ø3 — одна деталь, печать стоя.
Фигурка надевается сверху, фигурка садится гнездом на штырь и крутится на нём (как волчок на игле)."""
import numpy as np, manifold3d as mf
SEG = 96
PW, PL, PH = 8.55, 12.8, 2.2          # пробка №9
BOSS, RB = 0.4, 3.5                   # бобышка: фигурка опирается только на неё (малое трение), над упором 0,4
RP, CLR = 2.2, 0.25                   # штырь Ø4,4 (Ø3 ломался бы по слоям), зазор 0,25 — меньше качается, отдельные детали — не прихватывает
LP = 1.8                              # штырь над бобышкой: гнездо неглубокое — подиум не надо наращивать (фигурка стоит плоско на бобышке, штырь только центрует)
ROOF = 0.15                           # зазор над штырём
FIL = 0.25                            # скос у корня штыря
CH = 0.25                             # фаска входа гнезда — маленькая: дыра в дне не съедает опору фигурки
WALLH = 0.6                           # стенка гнезда
def rev(pts, n=SEG): return mf.Manifold.revolve(mf.CrossSection([np.array(pts, float)]), n)
def pin_profile():
    return [(0, -0.02), (RP + FIL, -0.02), (RP, FIL), (RP, LP - 0.4), (RP - 0.4, LP), (0, LP)]
def pin(): return rev(pin_profile(), 64)
def bore_profile():
    """гнездо в фигурке (z=0 — низ фигурки = верх бобышки); потолок плоский — мост 3,5 мм печатается без поддержки"""
    rb = RP + CLR; ztop = LP + ROOF
    return [(0, -1), (rb + CH, -1), (rb + CH, 0.0), (rb, CH), (rb, ztop), (0, ztop)]
def bore(): return rev(bore_profile())
def hub():
    cs = mf.CrossSection([np.array(bore_profile(), float)]).offset(WALLH, mf.JoinType.Round, 2.0, 48)
    return mf.Manifold.revolve(cs, SEG) ^ mf.Manifold.cube((40, 40, 40), True).translate((0, 0, 20))
STOP, STOPT = 0.8, 0.3                 # упор на крышку: конус 45° шире овала на 0,8 + полка 0,3 — без него вставка проваливается в отверстие
NRIB, RIB_R, RIB_OUT = 12, 0.35, 0.2   # рёбра-сминатели: выступают на 0,2 за овал №9, при вдавливании сминаются — держит плотно в любой крышке
def plug9():
    u = np.linspace(0, 2 * np.pi, 192, endpoint=False)
    oval = lambda w, l: mf.CrossSection([np.c_[l / 2 * np.cos(u), w / 2 * np.sin(u)]])
    core = mf.Manifold.batch_hull([oval(PW - 0.8, PL - 0.8).extrude(0.01), oval(PW - 0.1, PL - 0.1).extrude(0.01).translate((0, 0, 0.4)),
                                   oval(PW - 0.1, PL - 0.1).extrude(0.01).translate((0, 0, PH - 0.01))])
    # рёбра равномерно по периметру овала
    t = np.linspace(0, 2 * np.pi, 2000); P = np.c_[PL / 2 * np.cos(t), PW / 2 * np.sin(t)]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    ribs = []
    for k in range(NRIB):
        i = np.searchsorted(L, L[-1] * k / NRIB); x, y = P[i]
        nx, ny = x / (PL / 2) ** 2, y / (PW / 2) ** 2; nn = np.hypot(nx, ny); nx, ny = nx / nn, ny / nn
        c = np.array([x + nx * (RIB_OUT - RIB_R), y + ny * (RIB_OUT - RIB_R)])
        rib = mf.Manifold.batch_hull([mf.Manifold.cylinder(0.01, RIB_R * 0.4, RIB_R * 0.4, 16).translate((c[0] - nx * 0.25, c[1] - ny * 0.25, 0.0)),
                                      mf.Manifold.cylinder(PH - 0.8, RIB_R, RIB_R, 16).translate((c[0], c[1], 0.8))])   # снизу заход на конус
        ribs.append(rib)
    return mf.Manifold.batch_boolean([core] + ribs, mf.OpType.Add)
STOP, STOPT = 0.8, 0.3                 # упор на крышку: конус 45° шире овала на 0,8 + полка 0,3 — без него вставка проваливается в отверстие
def insert():
    u = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    oval = lambda w, l: mf.CrossSection([np.c_[l / 2 * np.cos(u), w / 2 * np.sin(u)]])
    p = plug9()
    p = p + mf.Manifold.batch_hull([oval(PW, PL).extrude(0.01).translate((0, 0, PH - 0.01)),
                                    oval(PW + 2 * STOP, PL + 2 * STOP).extrude(STOPT).translate((0, 0, PH + STOP - 0.01))])
    zt = PH + STOP + STOPT
    p = p + mf.Manifold.cylinder(BOSS + 0.01, RB, RB, SEG).translate((0, 0, zt - 0.01))
    return p + pin().translate((0, 0, zt + BOSS - 0.01))
ZSEAT = PH + STOP + STOPT + BOSS                     # низ фигурки в собранном виде
