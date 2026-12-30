"""Подставка-чаша, одна деталь с дном: python3 podstavka_chasha.py 2|3|4 выход.gcode слот
Дно, наружная стенка звёздным плетением и столбик резьбы прямо от дна. Потолка, рёбер и отдельной крышки нет (в старых подставках на это уходило 67–85 г).
Груз кладут сверху между столбиком и стенкой, потом вкручивают корпус. Провод: корпус → столбик → окошко внизу столбика → окошко в стенке."""
import sys, importlib; A_ = sys.argv; sys.argv = ['x']; NL_ = int(A_[1])
L = importlib.import_module('lampa%d' % NL_); from yadro import *
import lampa1 as L1; KOR = L.Korpus()
PAR = {2: dict(H=22., R0=80., Z1=13.5, RS=50., ug=90., imya='saukele'), 3: dict(H=30., R0=62., Z1=12.5, RS=34., ug=0., imya='torsyk'), 4: dict(H=28., R0=60., Z1=12.5, RS=34., ug=0., imya='shanyrak')}[NL_]
FI_ = np.linspace(-math.pi, math.pi, 1441)
def polyar(p): a = np.arctan2(p[:, 1], p[:, 0]); o = np.argsort(a); return np.interp(FI_, a[o], np.hypot(*p.T)[o], period=PI2)
NOGA = polyar(np.array(KOR.kont(0.)[0])) + .7                             # край под стенкой корпуса, на 0,7 мм шире
class Chasha(Detal):
    H = PAR['H']; HMN = .14; HM = .25; VN = .2; NAR = .2; ZP = 2.4; RS = PAR['RS']; DNO = .9
    def __init__(s):
        s.hole = 1.; v = MG.rezba and vint(s.RS); s.T0 = sorted(v[0][1], key=lambda p: np.hypot(*p.T).mean()); s.v = v; s.m = np.hypot(*s.T0[len(s.T0) // 2].T).mean(); u = math.radians(PAR['ug']); s.e = np.array((math.cos(u), math.sin(u)))
        if NL_ == 2:
            K = Karta(-50, 50, 0, 32); s.K = K
            for z, w in ((1.8, 2.6), (12.6, 2.6)): K.lin([(-50, z), (50, z)], w, 1.05)
            for i in range(-4, 5):
                t = np.linspace(-1, 1, 24)
                for q in (1, -1): K.lin(np.c_[i * 10. + 5 * t, 7.2 + q * 3.2 * np.sin(t * math.pi / 2)], 2.2, 1.05)
            K.gotovo()
        elif NL_ == 3: s.NN = 14; s.Lp = PI2 * 61 / s.NN; s.K = L1.volny(s.Lp, 2.8, 8.6, s.NN)
        else: s.f = L.setka(2.4, 12.4, 1., 26, 2.8, 1.6)
    def kont(s, z):
        z = min(max(z, 0), s.H); a = PAR['R0'] - .6 * z / PAR['Z1']; b0 = np.full(len(TT), a)
        if NL_ == 2: b0 = np.asarray(L.skr(L.shest(a), a, .02))
        t = min(1., max(0., (z - PAR['Z1']) / (s.H - 1.6 - PAR['Z1']))); t = t + .06 * math.sin(PI2 * t) * -1; return [pol(b0 * (1 - t) + np.interp(TT, FI_, NOGA, period=PI2) * t)]
    def plet(s, z): return Detal.plet(s, z) * (1 - .5 * min(1., max(0., (z - PAR['Z1'] + 1) / 3.)))
    def relef(s, P, n, z):
        if z > PAR['Z1'] + 2: return np.zeros(len(P))
        if NL_ == 2: return L.grani(P, z, s.K)
        t = np.arctan2(P[:, 1], P[:, 0])
        if NL_ == 3: q = t / PI2 * s.NN; return s.K(((q + .5) % 1 - .5) * s.Lp, z)
        k = min(1., max(0., z - 1.4) / 2., max(0., PAR['Z1'] + 1 - z) / 2.); return k * s.f(t, z, PAR['R0'])
    def polosti(s): s.hv = [Polygon(s.kont(z)[0]) for z in s.Z]
    def okno(s, z, r0, r1):
        """окошко под провод 8,4 мм, свод 45 град."""
        z = z - s.DNO
        if z < 0 or z > 8.4: return None
        h = 4.2 if z < 4.2 else 8.4 - z; n = np.array((-s.e[1], s.e[0])); return (Polygon([s.e * r0 - n * h, s.e * r1 - n * h, s.e * r1 + n * h, s.e * r0 + n * h]), h) if h > .15 else None
    def linii(s, z, h):
        G, S = Detal.linii(s, z, h); w = s.okno(z, s.RS + 6, 130)
        if z > s.H - 2.7: p = ravno(s.kont(z)[0], .35, (0., 200.)); n = norm(p); f = min(1., (z - s.H + 2.7) / 1.7); sh = .9 + .9 * f; m = 2 if sh < 1.12 else 3 if sh < 1.55 else 4; q = [p + n * (-.225 + .42 * f - (sh - .45) * j / (m - 1)) for j in range(m)]; G = [(np.vstack([a, a[:1]]), W) for a in q]      # верхняя кромка под корпус, 1,8 мм
        if w: G = [(a, W) for g in G for a in kus(LineString(g[0]).difference(w[0]))]
        return G, S
    def vnutri(s, i, z, h):
        O = []; P = Polygon(s.kont(z)[0])
        if z < s.DNO:                                                     # дно: 3 слоя, 3 кольца по краю, строчки поперёк
            Q = P.buffer(-.45 * 2 + .1); O = [np.array(r.exterior.coords) for j in range(2) for r in poly(Q.buffer(-W * (j + .5)))]; return O + shtrih(Q.buffer(-W * 2 + .1), W, 45 + 90 * (i % 2))
        w = s.okno(z, s.RS - 8, s.RS + 6); k = (s.H - z) / 1.2; t = float(np.clip(1.4 - k * .4, 0., 1.)); c = len(s.T0) // 2; T = []
        for j, p in enumerate(s.T0):
            if j in (c - 1, c): T.append(p)
            elif t >= .6: T.append(s.T0[c - 1 if j < c else c] + (p - s.T0[c - 1 if j < c else c]) * t)
        T = [p if np.allclose(p[0], p[-1]) else np.vstack([p, p[:1]]) for p in T]
        return [a for p in T for a in kus(LineString(p).difference(w[0]))] if w else T
    def sverhu(s): return s.v
if __name__ == '__main__': pechat(Chasha(), A_[2], int(A_[3]), PAR['imya'] + ' podstavka-chasha')
