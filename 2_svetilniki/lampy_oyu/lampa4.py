"""Лампа 4 «Шаңырақ»: ваза с решёткой кереге, абажур-юрта, подставка."""
from yadro import *
m = .2235; Y0 = 1450.; Z_ = lambda y: (Y0 - y) * m
RV = prof([(1450, 190), (1438, 192), (1412, 196), (1400, 193), (862, 293), (852, 291), (772, 152), (758, 137), (752, 136), (700, 137)], m, Y0)
def setka(z0, z1, nr, NC, w, h):
    """рёбра решётки: NC ромбов по кругу, nr рядов."""
    P = (z1 - z0) / nr
    def f(t, z, r):
        k = (z - z0) / P; sh = PI2 * r / NC; b = 9e9
        for q in (1, -1): x = t / PI2 * NC + q * k / 1. * .5 * 1.; x = x - np.round(x); b = np.minimum(b, np.abs(x) * sh * P / math.hypot(P, sh / 2 * 1.))
        return h * np.sqrt(np.clip(1 - (b / (w / 2)) ** 2, 0, 1))
    return f
class Korpus(Detal):
    H = Z_(700); niz_rs = 34.; GL = .6; verh = 1; hole = 8.6; KV = 1.45
    def __init__(s): s.f = setka(Z_(1392), Z_(870), 5.6, 10, 4.8, 3.)
    def kont(s, z): return [pol(np.full(len(TT), float(RV(min(max(z, 0), s.H)))))]
    def plet(s, z): return Detal.plet(s, z) * (0. if z > Z_(862) else min(1., max(0., (Z_(868) - z) / 3.)))
    def relef(s, P, n, z):
        if not Z_(1398) < z < Z_(858): return np.zeros(len(P))
        k = min(1., (z - Z_(1398)) / 2.2, (Z_(858) - z) / 2.2); return k * s.f(np.arctan2(P[:, 1], P[:, 0]) + math.pi / 2, z, np.hypot(*P.T).mean())
    def sverhu(s): return gorlo(13., 13., s.hole + .1)
class Podstavka(Detal):
    H = 32.; HMN = .2; VN = .9; dno66 = True; provod = True; verh = 1; hole = 31.4; KV = 1.45; R = PCH([0, 7.5, 9, 20, 21.5, 26, 29, 32], [75.5, 75.5, 74.5, 71., 67., 54., 48.5, 47.])
    def __init__(s): s.f = setka(8.6, 20.6, 1., 30, 3., 1.8)
    def kont(s, z): return [pol(np.full(len(TT), float(s.R(min(max(z, 0), s.H)))))]
    def relef(s, P, n, z):
        if not 7.6 < z < 21.5: return np.zeros(len(P))
        k = min(1., (z - 7.6) / 2., (21.5 - z) / 2.); return k * s.f(np.arctan2(P[:, 1], P[:, 0]), z, np.hypot(*P.T).mean())
    def sverhu(s): return vint(34.)
YB = 640.; zb = lambda y: (YB - y) * m; HA = zb(135); NB = 8; RB = 126.2; ZO = zb(412)
KN = 2.0                                                                 # верх купола: конус, не положе 27 град.: положе нити сползают
def _kup():
    z = np.arange(0, 90, .05); r = []; q = RB - 6.4
    for x in z:
        a = min(1., x / (HA - ZO)); e = (RB - 6.4) * math.sqrt(max(0., 1 - a ** 1.5)); q = max(e, q - KN * .05); r.append(q)
    r = np.array(r); n = int(np.argmax(r < 19.)); return z[:n], r[:n]
_kz, _kr = _kup(); HK = ZO + _kz[-1]
def _ra(z): return RB - 6.4 * z / ZO if z <= ZO else float(np.interp(z - ZO, _kz, _kr))
def poyas():
    """пояс: зигзаг и рога в треугольниках, один период NB на круг."""
    L = PI2 * 123 / NB; K = Karta(-L / 2 - 6, L / 2 + 6, 0, ZO + 4); s = L / 400.; P = lambda q: [(x * s, zb(y)) for x, y in q]
    def r(q, w, h=1.5):
        for d in (-400, 0, 400): K.lin(P([(x + d, y) for x, y in np.array(q, float)]), w, h)
    for z in (1, -1):
        f = lambda g: np.array(g, float) * (z, 1); r(f([(200, 440), (0, 598)]), 3.4)
        d = lambda g: f(g) + (0, 0); r(d(spir(40, 497, 34, 10, 180, 520)), 3.); r(d(plav([(0, 560), (8, 520), (6, 497)])), 3.2); r(d(plav([(30, 465), (62, 472), (92, 466), (118, 455)])), 2.8); r(d([(0, 552), (24, 578)]), 2.6)
        e = lambda g: f(g) + (200, 0); r(e(spir(42, 545, 28, 9, 180, -170)), 3.); r(e(plav([(16, 578), (50, 580), (82, 574), (112, 584)])), 2.8); r(e(plav([(0, 505), (10, 520), (15, 545)])), 2.8)
    r([(0, 440), (0, 592)], 3.6); r([(200, 466), (200, 596)], 3.4); return K.gotovo(.8, .9)
class Abazhur(Detal):
    H = HK; VN = .25; NAR = .25; HMN = .1; ZP = 2.4; dvoinaya = False; vtul = True; GL = .8; HM = .22
    def __init__(s): s.K = poyas(); s.L = PI2 * 123 / NB
    def kont(s, z): return [pol(np.full(len(TT), max(7.5, _ra(min(max(z, 0), s.H)))))]
    def plet(s, z): return s.GL * min(1., max(0., (z - 3.) / 3.), max(0., (zb(190) - z) / 12.)) * float(np.clip(1.15 - .85 * (_ra(max(z - .4, 0.)) - _ra(min(z + .4, s.H))) / .8, .2, 1))
    def relef(s, P, n, z):
        t = np.arctan2(P[:, 1], P[:, 0]) + math.pi / 2; r = np.hypot(*P.T); O = np.zeros(len(P)); st = lambda a, b: 1.5 * min(1., max(0., (z - a) / 1.5 if a > 0 else 1.), max(0., (b - z) / 1.5))
        O = O + max(st(0, zb(588)), st(zb(447), zb(408)))
        if z < zb(400): O = np.maximum(O, s.K(((t / PI2 * NB + .5) % 1 - .5) * s.L, z))
        if z > zb(420):                                                  # три тройные ленты шаңырақа крест-накрест
            k = min(1., (z - zb(420)) / 3.); nak = min(1.9, math.hypot(1, (_ra(z - .1) - _ra(z - .7)) / .6))
            for a in (0, 60, 120):
                c = P[:, 0] * -math.sin(math.radians(a)) + P[:, 1] * math.cos(math.radians(a))
                for q in (-11.5, 0, 11.5): O = np.maximum(O, k * 2. * nak * np.sqrt(np.clip(1 - ((c - q) / 2.9) ** 2, 0, 1)))
        return O
CH = {'korpus': Korpus, 'podstavka': Podstavka, 'abazhur': Abazhur}
if __name__ == '__main__': pechat(CH[ARG[1]](), ARG[2], int(ARG[3]), 'shanyrak ' + ARG[1])
