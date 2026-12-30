"""Шаңырақ на отверстие сверху абажура «Шаңырақ»: python3 shanyrak_kryshka.py выход.gcode слот
Лицом на стол: обод Ø48 и две тройки перекладин крест-накрест (1,4 мм), сверху (внутрь абажура) три дужки Ø37, чтобы не съезжал.
Отверстие абажура по G-code: r 19,0 по оси нити, в свету 18,8; расширяется вниз, поэтому защёлки нет — держится своим весом."""
import sys; A_ = sys.argv; sys.argv = ['x']
from yadro import *
R1, R2, BW, SH, RD = 17.2, 24., 1.8, 5.4, 18.45
def main(fn, slot):
    o = E.Out(); o.w = W; E.T0 = 220; z = 0.
    d = lambda a: unary_union([box(-30, c - BW / 2, 30, c + BW / 2) if a == 0 else box(c - BW / 2, -30, c + BW / 2, 30) for c in (-SH, 0, SH)]).intersection(Point(0, 0).buffer(R1 + .5, 90))
    def put(q, h, v):
        p = q + C0
        if math.hypot(p[0, 0] - o.x, p[0, 1] - o.y) > .6 or abs(o.z - o.zl) > 1e-6: o.go([tuple(p[0])])
        else: o.ext(*p[0], h / E.H, v, W)
        for x, y in p[1:]: o.ext(x, y, h / E.H, v, W)
    def krug(r, a0=0, a1=360): t = np.radians(np.linspace(a0, a1, int((a1 - a0) * r / 30) + 2)); return np.c_[r * np.cos(t), r * np.sin(t)]
    def polosy(a, cut):
        L = []
        for c in (-SH, 0, SH):
            for j in range(4):
                u = c - BW / 2 + W / 2 + j * (BW - W) / 3; l = LineString([(-30, u), (30, u)] if a == 0 else [(u, -30), (u, 30)]).intersection(Point(0, 0).buffer(R1 + .5, 90))
                if cut is not None: l = l.difference(cut.buffer(.1))
                L += kus(l, .6)
        return L
    for k in range(7 + 14):
        h = .2; z += h; o.layer(z); o.blow(0 if k == 0 else 100 if k < 3 else 200); v = 20. if k == 0 else 35.
        if k < 7:                                                        # лицо: перекладины (кто сверху в перекрестье — через слой), потом обод
            a = k % 2; L = polosy(a, None) + polosy(1 - a, d(a)); n = 0
            while L:
                e = np.array([(p[0], p[-1]) for p in L]) + C0; j, r = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); p = L.pop(j); put(p[::-1] if r else p, h, v)
            for i in range(int((R2 - R1) / .43) + 1):
                r = R1 + W / 2 + .43 * i
                if r <= R2 - W / 2 + .05 and not (k >= 5 and abs(r - (R1 + R2) / 2) < 1.): put(krug(r), h, v)   # канавка по ободу на стороне, что смотрит внутрь
        else:                                                            # три дужки по 70 град
            for i in range(3):
                for r in (RD - W, RD): put(krug(r, 30 + 120 * i, 100 + 120 * i)[::1 if r == RD else -1], h, 25.)
    MG.itog(o, fn, 'shanyrak kryshka verha', slot - 1, {slot - 1: o.vol}, [], {})
main(A_[1], int(A_[2]))
