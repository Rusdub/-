"""Лампа 1 «Домбыра»: корпус-домбра с плоским лицом, абажур плиссе с поясом ромбов, подставка."""
from yadro import *
m = .279; Y0 = 1450.; Z_ = lambda y: (Y0 - y) * m
WX = prof([(1450, 108), (1432, 140), (1400, 183), (1360, 215), (1300, 243), (1200, 260), (1120, 243), (1050, 205), (980, 163), (900, 118), (820, 80), (750, 56), (700, 50), (688, 50)], m, Y0)
WY = prof([(1450, 98), (1432, 108), (1400, 116), (1300, 126), (1200, 128), (1050, 116), (900, 90), (820, 72), (750, 56), (700, 50), (688, 50)], m, Y0)
def ploskii(a, b, p): c, s_ = np.abs(np.cos(TT)) / a, np.abs(np.sin(TT)) / b; return (c ** p + s_ ** p) ** (-1 / p)
def list_dombry():
    """рисунок по сетке с фото: x от середины (525), y пиксели."""
    K = Karta(-80, 80, 0, Z_(680)); P = lambda q: [(x * m, Z_(y)) for x, y in q]; r = lambda q, w=3., h=2.4: K.lin(P(q), w, h)
    C = 1190; a = np.radians(np.arange(13) * 30.); r(np.c_[112 * np.sin(a), C + 112 * np.cos(a)], 4.2, 2.8)                 # медальон, 12 граней
    for i in range(6):
        a = math.radians(i * 60); f = lambda g: np.c_[np.array(g)[:, 0] * math.cos(a) - np.array(g)[:, 1] * math.sin(a), np.array(g)[:, 0] * math.sin(a) + np.array(g)[:, 1] * math.cos(a) + C]
        r(f([(0, 0), (0, 108)]), 2.8); r(f(spir(21, 66, 15, 5, 200, 520)), 2.3); r(f(spir(-21, 66, 15, 5, -20, -340)), 2.3); r(f([(-15, 98), (0, 84), (15, 98)]), 2.3)
    for z in (1, -1):
        f = lambda g: np.array(g, float) * (z, 1)
        r(f(plav([(0, 795), (13, 818), (24, 842)])), 3.); r(f(spir(30, 880, 22, 20, 200, 480)), 2.8)
        r(f(krug(55, 940, 36)), 3.6, 2.8); r(f(krug(55, 940, 10)), 4., 2.6); r(f(plav([(20, 950), (12, 975), (30, 1002), (0, 1044)])), 3.2)
        r(f(plav([(76, 966), (112, 976), (128, 1008), (152, 1050)])), 3.); r(f(spir(98, 1006, 24, 8, 250, -110)), 2.8)
        r(f(plav([(202, 1222), (188, 1258), (182, 1300)])), 3.2); r(f(krug(153, 1312, 28)), 3.4, 2.7); r(f(krug(153, 1312, 8)), 3.8, 2.5); r(f(plav([(140, 1338), (120, 1346), (132, 1372), (146, 1356)])), 2.8)
        r(f(krug(95, 1374, 27)), 3.4, 2.7); r(f(krug(95, 1374, 8)), 3.8, 2.5); r(f(plav([(72, 1360), (54, 1398), (28, 1420)])), 3.)
    r([(0, 795), (0, 1040)], 3., 2.5); return K.gotovo()
class Korpus(Detal):
    H = Z_(690); niz_rs = 20.; verh = 1; hole = 8.6; KV = 1.3; GL = .55
    def __init__(s): s.K = list_dombry()
    def p(s, z): return 2. + 2.6 * min(1., max(0., (Z_(720) - z) / 40.)) * min(1., .4 + z / 20.)
    def kont(s, z): z = min(max(z, 0), s.H); return [pol(ploskii(float(WX(z)), float(WY(z)), s.p(z)))]
    def plet(s, z): return Detal.plet(s, z)
    def relef(s, P, n, z):
        w = float(WX(min(z, s.H))); x = P[:, 0]; k = np.clip((np.abs(n[:, 1]) - .5) / .3, 0, 1); O = k * s.K(x, z)
        d = np.abs(np.abs(x) - .87 * w) * .9; kk = min(1., z / 8., max(0., (s.H - z) / 10.)); return np.maximum(O, kk * 2. * np.sqrt(np.clip(1 - (d / 1.8) ** 2, 0, 1)))       # светлая кромка лица
    def sverhu(s): return gorlo(14., 6.8, s.hole + .1)
def volny(L, z0, h, n):
    """пояс подставки: бегущие рога «қошқар мүйіз», n штук по кругу; карта одного повтора."""
    K = Karta(-L / 2 - 4, L / 2 + 4, 0, z0 + h + 3); r = lambda q, w=2.9, a=2.1: [K.lin(np.array(q) + (d, 0), w, a) for d in (-L, 0, L)]
    for z in (1, -1): f = lambda g: np.array(g, float) * (z, 1); q = h * .27; r(f(spir(h * .4, z0 + h * .6, q, q * .3, 180, -200))); r(f(plav([(0, z0 + .4), (h * .1, z0 + h * .3), (h * .4 - q, z0 + h * .6)]))); r(f(plav([(h * .25, z0 + h * .12), (L * .3, z0 + h * .16), (L / 2, z0 + h * .5), (L / 2, z0 + h * .8)])))
    r([(-L / 2, z0 - .6), (L / 2, z0 - .6)], 2.4, 1.6); r([(-L / 2, z0 + h + .8), (L / 2, z0 + h + .8)], 2.4, 1.6); return K.gotovo()
class Podstavka(Detal):
    H = 42.; dno66 = True; provod = True; verh = 1; hole = 17.6; KV = 1.45; R = PCH([0, 7.5, 9, 21, 23, 29, 36, 42], [76., 76., 75.5, 73., 69.5, 57., 43., 33.]); RS = 20.; NN = 16; HMN = .2; VN = .9
    def __init__(s): s.L = PI2 * 75 / s.NN; s.K = volny(s.L, 8.4, 12., s.NN)
    def kont(s, z): return [pol(np.full(len(TT), float(s.R(min(max(z, 0), s.H)))))]
    def relef(s, P, n, z): t = (np.arctan2(P[:, 1], P[:, 0]) + math.pi / 2) / PI2 * s.NN; return s.K(((t + .5) % 1 - .5) * s.L, z)
    def sverhu(s): return vint(s.RS)
YB = 670.; zb = lambda y: (YB - y) * m; NS = 40; NR = 10
RA = prof([(670, 441), (640, 436), (580, 402), (400, 322), (265, 266), (235, 260), (215, 262), (150, 280), (90, 300)], m, YB)
class Abazhur(Detal):
    H = zb(92); dvoinaya = False; vtul = True; GL = .8
    def amp(s, z): return 5. * min(1., z / 8.) * float(RA(z)) / 123. + (1.5 if z > zb(230) else 0) * min(1., (z - zb(230)) / 12.) if z > 0 else 0.
    def skl(s, t, z): f = (t + math.pi / 2) / PI2 * NS; return np.abs((f % 1) * 2 - 1)           # 1 — гребень складки
    def romb(s, t, z):
        """пояс ромбов: 1 в середине ромба, 0 на краю."""
        zc, hh = (zb(580) + zb(265)) / 2, (zb(265) - zb(580)) / 2; f = (((t + math.pi / 2) / PI2 * NR + .5) % 1 - .5) * 2; return 1 - np.abs(f) - abs(z - zc) / hh
    def r(s, t, z): a = s.amp(z); q = np.clip(s.romb(t, z) * 9, 0, 1); k = s.skl(t, z); return float(RA(z)) - a * (1 - k) * (1 - .8 * q) + .0
    def kont(s, z): z = min(max(z, 0.), s.H); return [pol(s.r(TT, z))]
    def plet(s, z): return s.GL * .5 * min(1., max(0., (z - 2.) / 3.), max(0., (s.H - 2 - z) / 3.))
    def relef(s, P, n, z):
        t = np.arctan2(P[:, 1], P[:, 0]); b = s.romb(t, z); O = np.zeros(len(P)); w = PI2 * float(RA(z)) / NR / 2 * .87
        for c in (.03, .36, .68): O = np.maximum(O, 1.5 * np.sqrt(np.clip(1 - ((b - c) * w / 1.9) ** 2, 0, 1)))
        kr = lambda c, h: max(0., 1 - ((z - c) / h) ** 2) ** .5
        return np.maximum(O, 1.6 * max(kr(0, 4.) if z > .1 else 1., kr(zb(238), 3.), kr(s.H, 3.)))
CH = {'korpus': Korpus, 'podstavka': Podstavka, 'abazhur': Abazhur}
if __name__ == '__main__': pechat(CH[ARG[1]](), ARG[2], int(ARG[3]), 'dombyra ' + ARG[1])
