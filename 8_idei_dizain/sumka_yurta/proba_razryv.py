"""Кольцо на разрыв: кусок стенки сумки-юрты с «Х»-швами на смене цвета. Чёрный идёт насквозь, полоски красная (85A) и синяя.
python3 proba_razryv.py выход.gcode — порвать руками вдоль слоёв; если держит, печатать большую сумку."""
import sys, re, numpy as np
from shapely.geometry import Polygon
src = open(__file__.replace('proba_razryv', 'proba_sumochka')).read().split("if __name__ == '__main__'")[0]
def R(a, b):
    global src
    assert a in src, a; src = src.replace(a, b)
R("0 if k == 0 else 120 if k < 3 else 200 if z < ZE else 230", "0 if k < 3 else 70"); R("small woven yurt bag, test", "tear test ring of yurt bag wall")
R("ZF, ZE, ZR, ZT = .9, 20.7, 36., 39.3", "ZF, ZE, ZR, ZT = .9, 20.7, 36., 15.9"); R("[SIN, ZEL, KRA, CH]", "[SIN, KRA, CH]"); R("slot 2 blue, slot 3 red, slot 4 green (all TPU 95A)", "slot 2 blue, slot 3 red (TPU)")
exec(compile(src, 'proba_sumochka', 'exec'))
g.ARK = (); uz.DH = -9.; g.KH = 6.3; g.korzina = lambda z: 0 * U; puti.QT[KRA] = 2.8; puti.TEMP = 235; H0, NX = 4.8, 10
POL = ((2.4, 2.4 + H0, KRA), (8.7, 8.7 + H0, SIN))
def plan(k):
    z = ZZ[k] - HL / 2; C, Nn, P = g.krug(z)
    if z < ZF: return {CH: ploskoe(Polygon(C + Nn * (.85 + .35 * min(1., z / .9))), (45, -45)[k % 2])}
    b = next((q for q in POL if q[0] <= z < q[1]), None); S = None
    if b: w = P / NX; x = np.abs((U * NX) % 1 - .5) * w; S = np.where(np.abs(x - w / 2 * abs((z - b[0]) / H0 * 2 - 1)) < 1.9, -1, 1); S = g.ubrat(S, P)
    q, _ = g.scepki(z, S, P); lens = g.linza(z, q, P, .222 * P / g.N)
    if S is None: return {CH: [('ring', zamk(C + Nn * d[:, None]), g.WS) for d in (KISS + lens, -KISS - lens)]}
    d = g.niti2(ss((g.vglub(S, P) + .45) / .9), lens); return {b[2]: [('ring', zamk(C + Nn * e[:, None]), g.WS) for e in d], CH: g.petli(C, Nn, S, lens, P / M)}
if __name__ == '__main__': main(sys.argv[1])
