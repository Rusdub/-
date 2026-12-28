"""Абажур Ø250×180: python3 gen_abazhur.py выход.gcode слот pla|petg. Без опор, целиком.
Полотно: внутри гладкий круг, снаружи нить волной, каждые 4 слоя выпуклости меняются местами, как переплетение льна. Внизу три спицы и втулка: садится на стаканчик фигуры и держится тремя пружинящими лепестками."""
import sys, os, math, numpy as np
A_ = sys.argv; import gen_figura as gf
from gen_figura import puti, golova, Out, finish, length, kolca, setka, affinity, box, Point, unary_union, LineString, chasti
LH = .3; R0, AM, NV, HA = 123.6, .45, 240, 180.; RV = 18.55; C = 128.; PI2 = 2 * math.pi; ZL = 3.3       # радиус гладкого круга, волна, волн по кругу, высота; ZL — отсюда растут лепестки
def plan(k):
    z = (k + .5) * LH; O = []; c = Point(0, 0)
    if z < 11.6:
        kr = lambda q: c.buffer(q, 90); ri = RV + .25 + max(0., .6 - z) * .6
        if z < ZL: g = unary_union([kr(20.2)] + [affinity.rotate(box(0, -3.4, 128, 3.4), 90 + 120 * j, origin=(0, 0)) for j in range(3)]).intersection(c.buffer(R0 - 1.13, 360)).difference(kr(ri))
        else:                                                            # три лепестка .9 мм с выступом: заходят под поясок стаканчика; между ними жёсткие дуги с зазором
            v = .42 * float(np.interp(z, [4.8, 7.6, 8.4, 8.5], [0, 1, 1, 0])); sek = lambda w: unary_union([affinity.rotate(box(0, -w, 30, w), 30 + 120 * j, origin=(0, 0)) for j in range(3)])
            g = unary_union([kr(ri - v + .92).difference(kr(ri - v)).intersection(sek(6.)), kr(20.2).difference(kr(ri)).difference(sek(6.9))])
        O += kolca(g, 9)
    t = np.linspace(0, PI2, 1440, endpoint=False); krug = lambda q: ('ring', np.c_[q * np.cos(t), q * np.sin(t)], .5)
    if z < 3.3: O += [krug(q) for q in (R0 - .96, R0 - .48, R0, R0 + .48, R0 + .96)]
    elif z > HA - 2.4: O += [krug(q) for q in (R0, R0 + .48, R0 + .96)]
    else: s = np.linspace(0, PI2, NV * 12, endpoint=False); q = R0 + .47 + AM + AM * np.sin(NV * s + math.pi * (k // 4 % 2)); O += [krug(R0), ('ring', np.c_[q * np.cos(s), q * np.sin(s)], .48)]
    return O
def main(fn, slot, mat):
    pla = mat != 'petg'                                                  # petg, pla (шёлк 225°) или число — температура PLA
    if pla: gf.na_pla(int(mat) if mat.isdigit() else 225)
    golova.HEAD = golova.HEAD.replace('table lamp body', 'woven lampshade')
    o = Out(slot - 1); n = int(round(HA / LH))
    for k in range(n):
        o.layer((k + 1) * LH, LH); o.blow(0 if k < 1 else 100 if k < 3 else 200 if pla else 90); Q = plan(k); live = list(range(len(Q)))
        while live:
            c = np.array([o.x, o.y]) - C; j = min(live, key=lambda j: ((Q[j][1] - c) ** 2).sum(1).min()); live.remove(j); a, P, w = Q[j]; i0 = int(((P - c) ** 2).sum(1).argmin()); P = np.vstack([P[i0:], P[:i0 + 1]]); P[-1] += (P[-2] - P[-1]) * .3
            if k % 2 and length(P) > 700: P = P[::-1]
            o.ext(np.array(LineString(P).simplify(.008).coords) + C, w, 20. if k == 0 else 48. if pla else 55., wipe=3.)
    o.retract(); finish(o, fn, str(slot), int(o.t)); sys.argv = ['x']; import vremya; T, tc = vremya.est(fn); q = sum(T.values()) + 60; g = finish(o, fn, str(slot), int(q))
    print('абажур %s: слоёв %d, время %d ч %02d мин, %.0f г, МБ %.1f' % (mat, n, q // 3600, q % 3600 // 60, sum(g) * (1.24 if pla else 1.27) / 1.22, os.path.getsize(fn) / 1e6))
if __name__ == '__main__': main(A_[1], int(A_[2]), A_[3])
