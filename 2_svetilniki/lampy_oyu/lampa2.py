"""Лампа 2 «Сәукеле»: шестигранный корпус, тюльпан из 8 лепестков, подставка."""
from yadro import *
m = .279; Y0 = 1458.
R6 = prof([(1458, 268), (1440, 268), (1362, 256), (1350, 252), (1338, 240), (1080, 183), (790, 115), (735, 109), (722, 104), (700, 110), (685, 113)], m, Y0)
def shest(R): a = (TT - math.pi / 2 + math.pi / 6) % (math.pi / 3) - math.pi / 6; return R * math.cos(math.pi / 6) / np.cos(a)      # грань смотрит вперёд (-Y)
def skr(r, R, k=.03): return r - np.maximum(0, r - R * (1 - k)) * .55                      # углы чуть скруглены
Z_ = lambda y: (Y0 - y) * m
def uzor_grani():
    """рисунок одной грани: u от середины, v высота."""
    K = Karta(-42, 42, 0, Z_(680)); P = lambda q: [(x * m, Z_(y)) for x, y in q]; r = lambda q, w, h: K.lin(P(q), w, h)
    for y in (1440, 1364): r([(-160, y), (160, y)], 2.4, 1.5)
    for i in range(-4, 5):                                               # коса внизу
        x = i * 34.; s_ = np.linspace(-1, 1, 24); r(np.c_[x + 17 * s_, 1402 + 24 * np.sin(s_ * math.pi / 2)], 2., 1.4); r(np.c_[x + 17 * s_, 1402 - 24 * np.sin(s_ * math.pi / 2)], 2., 1.4); r(krug(x + 17, 1402, 9), 1.8, 1.3) if i < 4 else 0
    for y, w in ((1340, 3.), (1082, 3.), (1062, 2.2), (786, 2.6), (736, 2.)): r([(-160, y), (160, y)], w, 1.6)
    def dom(b, a, c, hw):                                                # площадка «домиком», кромка, внутри вязь
        q = [(-hw, b), (-hw, a), (0, c), (hw, a), (hw, b)]; K.plita(P(q), 1.15); r(q + q[:1], 2.4, 1.9); cy = (a + b) / 2; k = hw / 82.
        for z in (1, -1):
            f = lambda g: (lambda g: g if z > 0 else np.c_[-g[:, 0], g[:, 1]])(np.array(g, float))
            b_, a_ = b - 8 * k, a; hh = (b_ - a_)
            for g in (spir(33 * k, b_ - .17 * hh, 27 * k, 8 * k, 160, 560), spir(33 * k, b_ - .53 * hh, 27 * k, 8 * k, 200, -200), spir(33 * k, b_ - .88 * hh, 25 * k, 8 * k, 160, 540), plav([(0, b_ - .36 * hh), (22 * k, b_ - .33 * hh), (50 * k, b_ - .36 * hh), (64 * k, b_ - .46 * hh)]), plav([(0, b_ - .72 * hh), (24 * k, b_ - .7 * hh), (52 * k, b_ - .72 * hh), (64 * k, b_ - .62 * hh)]), plav([(0, c + 20 * k), (13 * k, c + 42 * k), (30 * k, c + 52 * k)])): r(f(g), 2.3 if k > .8 else 1.9, 1.9)
        r([(0, c + 12 * k), (0, b - 10 * k)], 2., 1.7)
    dom(1322, 1162, 1104, 82); dom(1044, 962, 906, 57); d = [(0, 808), (34, 848), (0, 888), (-34, 848)]; K.plita(P(d), 1.2); r(d + d[:1], 2.4, 1.9)
    for i in range(-2, 3): r([(i * 24 - 10, 748), (i * 24, 774), (i * 24 + 10, 748)], 1.8, 1.2)
    return K.gotovo()
def grani(P, z, K, dz=0.):
    a = (np.arctan2(P[:, 1], P[:, 0]) + math.pi / 2 + math.pi / 6) % (math.pi / 3) - math.pi / 6; return K(np.hypot(*P.T) * np.sin(a), z + dz)
class Korpus(Detal):
    H = Z_(685); niz_rs = 50.; niz_ug = -math.radians(11); GL = .6; verh = 1; hole = 8.2; KV = 1.25
    def __init__(s): s.K = uzor_grani()
    def kont(s, z): R = float(R6(min(max(z, 0), s.H))); return [pol(skr(shest(R), R))]
    def relef(s, P, n, z): return grani(P, z, s.K)
    def sverhu(s): return gorlo(20.4, .4)
class Podstavka(Detal):
    H = 30.; HMN = .2; VN = .9; dno66 = True; provod = True; verh = 1; hole = 47.; KV = 1.3
    R = PCH([0, 8, 14, 15.5, 22, 24, 30], [91., 91., 90., 87.5, 86.5, 83., 82.])
    def __init__(s):
        K = Karta(-50, 50, 0, 32); s.K = K
        for z, w in ((1.6, 2.6), (14.2, 2.6), (22.8, 2.4)): K.lin([(-50, z), (50, z)], w, 1.5)
        for i in range(-4, 5):
            x = i * 10.; t = np.linspace(-1, 1, 24)
            for q in (1, -1): K.lin(np.c_[x + 5 * t, 8 + q * 3.6 * np.sin(t * math.pi / 2)], 2., 1.5)
            K.lin([(x - 3.4, 18.8), (x, 21), (x + 3.4, 18.8), (x, 16.8), (x - 3.4, 18.8)], 1.7, 1.2)
        K.gotovo()
    def kont(s, z): R = float(s.R(min(z, s.H))); return [pol(skr(shest(R), R, .02))]
    def relef(s, P, n, z): return grani(P, z, s.K)
    def sverhu(s): return vint(50.)
NL = 8; RT = PCH([0, 5, 10, 16, 24, 34, 45, 58, 75, 100, 118, 135, 150, 172], [46, 54, 61.5, 70, 79.5, 88.5, 95, 99.5, 102, 102, 102.5, 105.5, 110.5, 121]); ZR, HT = 122., 172.
def polush(z):
    """полуширина лепестка в долях шага: выше ZR лепестки расходятся к острию."""
    t = np.clip((z - ZR) / (HT - ZR), 0, 1); return np.clip(1 - t ** 1.9, 0, 1)
class Abazhur(Detal):
    H = HT; dvoinaya = False; vtul = True; GL = .8; HM = .25
    def fa(s, t): return ((t + math.pi / 2) / PI2 * NL + .5) % 1 * 2 - 1      # -1..1 поперёк лепестка, 0 — жилка, лепесток смотрит вперёд
    def r(s, t, z): a = np.abs(s.fa(t)); k = min(1., z / 26.); return float(RT(z)) - k * 9. * a ** 2.4
    def kont(s, z): z = min(max(z, 0.), s.H); return [pol(s.r(TT, z))]
    def plet(s, z): return s.GL * min(1., max(0., (z - 3.) / 3.), max(0., (ZR + 4 - z) / 45.))
    def relef(s, P, n, z):
        if z < 3.: return np.full(len(P), 1.4 * min(1., 1.))
        t = np.arctan2(P[:, 1], P[:, 0]); a = np.abs(s.fa(t)); R = float(RT(z)); mm = a * math.pi * R / NL; kr = (1 - a) * math.pi * R / NL; k = min(1., (z - 3.) / 6. + .5)
        return k * np.maximum(2. * np.sqrt(np.clip(1 - (kr / 4.2) ** 2, 0, 1)), 1.2 * np.sqrt(np.clip(1 - (mm / 1.5) ** 2, 0, 1)))
    def linii(s, z, h):
        if z < ZR: return Detal.linii(s, z, h)
        s.ep = getattr(s, 'ep', None); O = []; b = float(polush(z)); R = float(RT(z)); hw = b * math.pi / NL
        for i in range(NL):                                              # лепестки порознь: две-три нити туда и обратно
            c = -math.pi / 2 + i * PI2 / NL; l = hw * R
            if l < .7: continue
            t = np.linspace(-hw, hw, max(6, int(2 * l / .4))); a = np.abs(t) / (math.pi / NL); kr = (hw - np.abs(t)) * R; q = R - 9. * a ** 2.4; e = 2. * np.sqrt(np.clip(1 - (np.maximum(0, kr - .8) / 3.6) ** 2, 0, 1)); e = np.maximum(np.maximum(e, 1.2 * np.sqrt(np.clip(1 - (np.abs(t) * R / 1.5) ** 2, 0, 1))), .43); e = np.maximum(1.1 * np.tanh(e / .9), .43); e = np.minimum(e, np.interp(t, *s.ep) + .24) if s.ep else e; en = t, e; f = lambda r: np.c_[r * np.cos(c + t), r * np.sin(c + t)]
            O.append((np.vstack([f(q - .225 + e * u / 4)[::-1 if u % 2 else 1] for u in range(5)]) if e.max() > 1.35 else np.vstack([f(q - .225), f(q - .225 + e / 2)[::-1], f(q - .225 + e)]) if e.max() > .7 else np.vstack([f(q - .225), f(q - .225 + e)[::-1]]), 0))
        s.ep = en if O else s.ep; return O, Polygon(s.kont(z)[0])
CH = {'korpus': Korpus, 'podstavka': Podstavka, 'abazhur': Abazhur}; IMYA = 'Saukele'
if __name__ == '__main__': pechat(CH[ARG[1]](), ARG[2], int(ARG[3]), 'saukele ' + ARG[1])
