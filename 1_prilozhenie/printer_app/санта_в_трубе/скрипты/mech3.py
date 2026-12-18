"""Пробка №9 с поворотным замком, печать на месте внутри основания модели.
Печать: пробка стоит на столе внутри выемки (длинная ось по X). После печати пробка выпадает вниз на 2,2 мм,
её поворачивают на 90° (длинная ось по Y) — фланец уходит под потолок камеры: дом давит пробку в дырку, губа не даёт снять.
Все потолки — конусы 50° или мосты над пробкой, зазоры 0,4."""
import numpy as np, manifold3d as mf, sys
sys.path.insert(0, '../tot')
from mech import plug9, PW, PL, PH, RIB_OUT
G = 0.4
LIP = 0.8
TRAV = PH
RN = 4.0                         # шейка (крутится в губе)
import os
PAR = os.environ.get('PAR', '1') == '1'      # фланец вдоль тела пробки: при печати концы фланца смотрят вбок
FX, FY = (6.4, 5.4) if PAR else (5.4, 6.4)
FL = max(FX, FY)                # фланец при печати: полуоси (поперёк, вдоль Y)
TAN = np.tan(np.radians(float(os.environ.get('CONE', 40))))     # конусы 50° от вертикали
OX, OY = PL / 2 + RIB_OUT + G, PW / 2 + RIB_OUT + G      # проём губы 7.0 x 4.875
Z_N0 = PH; Z_N1 = LIP + G + PH                            # шейка 2.2..3.4
Z_F1 = Z_N1 + (FL - RN) * TAN; Z_F2 = Z_F1 + 0.3; Z_F3 = Z_F2 + (FL - RN) * TAN
def oval(a, b, n=96):
    u = np.linspace(0, 2 * np.pi, n, endpoint=False); return mf.CrossSection([np.c_[a * np.cos(u), b * np.sin(u)]])
def rev(pts, n=96): return mf.Manifold.revolve(mf.CrossSection([np.array(pts, float)]), n)
def flange(off=0.0):
    prof = [(0, Z_N1 - off), (RN + off * 0.0, Z_N1 - off), (FL + off, Z_F1), (FL + off, Z_F2), (RN, Z_F3 + off), (0, Z_F3 + off)]
    # нормальный зазор: сдвиг профиля по нормали конусов ~ off/cos
    if off:
        cs = mf.CrossSection([np.array([(0, Z_N1), (RN, Z_N1), (FL, Z_F1), (FL, Z_F2), (RN, Z_F3), (0, Z_F3)], float)]).offset(off, mf.JoinType.Miter, 2.0)
        cs = cs ^ mf.CrossSection.square((50, 50)).translate((0, -10))
        r = mf.Manifold.revolve(cs, 96)
    else:
        r = rev(prof)
    return r ^ oval(FX + off, FY + off).extrude(30).translate((0, 0, -5))
def neck(off=0.0): return mf.Manifold.cylinder(Z_N1 - Z_N0 + 0.02 + 2 * off, RN + off, RN + off, 64).translate((0, 0, Z_N0 - 0.01 - off))
def plug():
    return plug9() + neck() + flange()
def chamber():
    """полость в модели (координаты печати, z=0 — стол)"""
    parts = [oval(OX, OY).extrude(PH + G + 1.0).translate((0, 0, -1.0))]      # проём губы + место тела над губой
    up = neck(G) + flange(G)
    parts.append(mf.Manifold.batch_hull([up, up.translate((0, 0, -TRAV))]) if False else
                 mf.Manifold.batch_boolean([mf.Manifold.batch_hull([flange(G), flange(G).translate((0, 0, -TRAV))]),
                                            mf.Manifold.batch_hull([neck(G), neck(G).translate((0, 0, -TRAV))])], mf.OpType.Add))
    low = up.translate((0, 0, -TRAV))
    for a in np.arange(3, 90.01, 3): parts.append(low.rotate((0, 0, float(a))))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)
TOP = Z_F3 + G
if __name__ == '__main__':
    p = plug(); c = chamber()
    print('plug h', round(p.bounding_box()[5], 2), 'chamber top', round(c.bounding_box()[5], 2), 'R', round(max(c.bounding_box()[3], c.bounding_box()[4]), 2))
    print('печать: зазор', round(p.min_gap(mf.Manifold.cube((40, 40, 20), True).translate((0, 0, 10)) - c, 1.0), 3))
    final = p.translate((0, 0, -TRAV)).rotate((0, 0, 90))
    body = mf.Manifold.cube((40, 40, 20), True).translate((0, 0, 10)) - c
    print('после поворота: зазор', round(final.min_gap(body, 1.0), 3))
    print('давит вниз (дом ниже на 0.7 врезается во фланец):', round((final ^ body.translate((0, 0, -0.7))).volume(), 2))
    print('не снять (дом вверх на 0.6):', round((final ^ body.translate((0, 0, 0.6))).volume(), 2))
    print('до поворота пробка болтается вверх-вниз свободно:', round(p.translate((0, 0, -TRAV)).min_gap(body, 1.0), 3))
    for a in (0, 30, 60, 90): print('поворот', a, round(p.translate((0, 0, -TRAV)).rotate((0, 0, a)).min_gap(body, 1.0), 3))
