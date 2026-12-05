"""Печать на месте, одним заданием, без сборки.
Внизу (на столе) — неподвижная подставка: пробка №9 с рёбрами (0..2,2) -> конус-упор 45° -> полка под подиум.
В пробке гнездо с поднутрением. Над полкой через пустой слой — фигурка; из её дна вниз ось с шишкой,
шишка напечатана внутри гнезда (горло уже шишки) — фигурку не снять, она крутится на полке/шишке.
Нависания: только 45° конусы или поверхности над соседней деталью через зазор 0,3 (1 пустой слой). Подпорок нет."""
import numpy as np, manifold3d as mf
from mech import plug9, PW, PL, PH
SEG = 96
ZG = 0.3                  # вертикальный зазор = пустой слой
RG = 0.5                  # радиальный зазор (у спиннеров 0,4 затягивало нитками)
SHELF = 0.3               # толщина полки
RS, RK = 1.8, 2.9         # ось Ø3,6; шишка Ø5,8 (горло Ø4,6 — перекрытие 0,6 на сторону)
Z_FLOOR = 0.6             # дно гнезда
Z_K0 = Z_FLOOR + ZG       # низ шишки 0,9
KH = 0.4                  # цилиндр шишки
def zb(R):
    """низ фигурки при радиусе полки R"""
    c = max(0.8, R - (PW / 2 - 0.8 + 0.8))   # конус 45° от овала (короткая полуось) к кругу полки; не ниже 0,8
    return PH + c + SHELF + ZG, c
def rev(pts, n=SEG): return mf.Manifold.revolve(mf.CrossSection([np.array(pts, float)]), n)
def pin(Zb):
    k1 = Z_K0 + KH; k2 = k1 + (RK - RS)
    return rev([(0, Z_K0), (RK, Z_K0), (RK, k1), (RS, k2), (RS, Zb + 1.0), (0, Zb + 1.0)], 64)
def socket(Zb):
    k1 = Z_K0 + KH; d = RG * np.sqrt(2) - RG            # конус гнезда параллелен конусу шишки, нормальный зазор RG
    rk = RK + RG; rm = RS + RG
    zc0 = k1 + d + 0.0; zc1 = zc0 + (rk - rm)
    return rev([(0, Z_FLOOR), (rk, Z_FLOOR), (rk, zc0), (rm, zc1), (rm, Zb + 1), (0, Zb + 1)])
def base(R):
    Zb, c = zb(R)
    u = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    oval = mf.CrossSection([np.c_[PL / 2 * np.cos(u), PW / 2 * np.sin(u)]])
    circ = mf.CrossSection.circle(R, SEG)
    p = plug9() + mf.Manifold.batch_hull([oval.extrude(0.01).translate((0, 0, PH - 0.01)), circ.extrude(SHELF).translate((0, 0, PH + c - 0.01))])
    return p - socket(Zb), Zb
