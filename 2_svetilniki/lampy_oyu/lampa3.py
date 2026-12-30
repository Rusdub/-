"""Лампа 3 «Торсық»: фляга с двумя ручками-рогами, абажур с цветами, подставка."""
from yadro import *
import lampa1 as L1, shapely
from scipy.ndimage import gaussian_filter1d
m = .27; Y0 = 1450.; Z_ = lambda y: (Y0 - y) * m
CX = prof([(1450, 180), (1432, 186), (1418, 204), (1400, 230), (1350, 290), (1300, 314), (1260, 318), (1200, 262), (1170, 210), (1135, 160), (1100, 122), (1060, 97), (1010, 84), (950, 78), (840, 78), (810, 88), (778, 107), (735, 107), (725, 101)], m, Y0)     # тело
CY = prof([(1450, 150), (1424, 152), (1400, 170), (1350, 194), (1300, 203), (1260, 202), (1200, 186), (1135, 146), (1100, 116), (1060, 95), (1010, 84), (950, 78), (840, 78), (810, 88), (778, 107), (735, 107), (725, 101)], m, Y0)
DL = prof([(1450, 40), (1400, 40), (1350, 90), (1300, 130), (1250, 122), (1200, 92), (1140, 60), (1100, 50), (1000, 40), (850, 34)], m, Y0)                                                                                                     # толщина рогов
ROG = [(0, 1424), (0, 1424), (195, 1424), (230, 1400), (290, 1350), (318, 1300), (333, 1250), (338, 1200), (334, 1150), (322, 1100), (298, 1050), (262, 1000), (224, 964), (224, 964), (208, 985), (190, 996), (165, 1000), (145, 988), (133, 960), (136, 930), (150, 912), (172, 893), (172, 893), (136, 855), (136, 855), (98, 893), (76, 915), (0, 915), (0, 915)]
OKNO = [(84, 973), (110, 1000), (150, 1041), (188, 1080), (206, 1102), (210, 1120), (192, 1140), (160, 1137), (122, 1102), (98, 1060), (85, 1010)]
def okr(p, k=4):
    """скругление ломаной срезанием углов; двойная точка остаётся углом."""
    p = np.array(p, float)
    for _ in range(k): q = np.roll(p, -1, 0); p = np.stack([.75 * p + .25 * q, .25 * p + .75 * q], 1).reshape(-1, 2)
    return p
def ruchka():
    f = lambda g: Polygon([(x * m, Z_(y)) for x, y in okr(g)]); p = f(ROG); p = p.buffer(1., 24).buffer(-2., 24).buffer(1., 24); return p.difference(f(OKNO))
def risunok():
    """рисунок по сетке с фото: x от середины (532)."""
    K = Karta(-95, 95, 0, Z_(720)); P = lambda q: [(x * m, Z_(y)) for x, y in q]; r = lambda q, w=4., h=2.8: K.lin(P(q), w, h)
    for z in (1, -1):
        f = lambda g: np.array(g, float) * (z, 1)
        r(f(spir(100, 1264, 122, 10, 12, 690, 200)), 6.4, 3.4); r(f(plav([(219, 1290), (226, 1250), (240, 1222), (262, 1212)])), 5., 3.); r(f(spir(262, 1238, 27, 8, 270, 610)), 4.2, 2.8)
        r(f(plav([(170, 1196), (205, 1192), (240, 1190), (272, 1178)])), 4.6, 2.8); r(f(spir(262, 1158, 24, 8, 60, -270)), 4., 2.6)
        r(f(plav([(6, 1196), (22, 1160), (46, 1146), (70, 1158), (66, 1174)])), 5., 3.); r(f(plav([(4, 1330), (10, 1356), (28, 1368), (8, 1382)])), 3.6, 2.4)
    K.plita(P(list_(0, 1062, 0, 1205, 46, .35)), 2.2); r([(0, 1066), (0, 1200)], 3., 3.2); K.plita(P(list_(0, 1322, 0, 1404, 26, .5)), 2.); return K.gotovo()
class Korpus(Detal):
    H = Z_(728); niz_rs = 34.; verh = 1; hole = 8.6; KV = 1.35; GL = .55; ogr = False; NAR = .2
    def __init__(s): s.K = risunok(); s.R_ = ruchka(); from shapely import affinity as af; s.R2 = unary_union([s.R_, af.scale(s.R_, -1, 1, origin=(0, 0))]).buffer(.01); shapely.prepare(s.R2.boundary)
    def osnova(s, z): z = min(max(z, 0), s.H); return [pol(L1.ploskii(float(CX(z)), float(CY(z)), 2.2))]
    def kont(s, z):
        """ручка толщиной по удалению от края силуэта: сечение меняется плавно, козырьков нет."""
        o = s.osnova(z); z = min(max(z, 0), s.H); g = LineString([(-120, z), (120, z)]).intersection(s.R2); D = [Polygon(o[0])]; t = float(DL(z)); pw = 2. + 3.5 * min(1., max(0., (z - Z_(1290)) / (Z_(1145) - Z_(1290)))); L = [sorted(c[0] for c in l.coords) for l in getattr(g, 'geoms', [g]) if l.geom_type == 'LineString' and l.length > .3]
        if not L: return o
        bm = max(b for a, b in L); k = min(1., max(0., (z - Z_(1200)) / (Z_(1150) - Z_(1200))))       # ниже окон — прежняя сплошная форма
        for a, b in L:
            if b < float(CX(z)) - 3 and a > -float(CX(z)) + 3: continue
            x = np.linspace(a, b, max(5, int((b - a) / .35))); d = shapely.distance(shapely.points(x, np.full(len(x), z)), s.R2.boundary); f = np.minimum(.7 + 1.35 * d, t); f = gaussian_filter1d(f, 2. / max(.05, x[1] - x[0]), mode='reflect')
            y = t * np.clip(1 - np.abs(x / (bm + .01)) ** pw, 0, 1) ** (1 / pw); y = np.minimum(y, f + (1 - k) * 40.); D.append(Polygon(np.r_[np.c_[x, y + .05], np.c_[x, -y - .05][::-1]]).buffer(0))
        U = unary_union(D).buffer(.8).buffer(-.8); return [np.array(q.exterior.coords)[:-1] for q in poly(U) if q.area > 2.]
    def plet(s, z): return Detal.plet(s, z) * float(np.clip(1.1 - .5 * max(0., CX(min(z + .5, s.H)) - CX(max(z - .5, 0.))), .4, 1))
    def relef(s, P, n, z): return np.clip((np.abs(n[:, 1]) - .25) / .3, 0, 1) * s.K(P[:, 0], z)
    def sverhu(s): return gorlo(14., 13., s.hole + .1)
class Podstavka(L1.Podstavka):
    H = 32.; hole = 31.6; KV = 1.45; R = PCH([0, 7.5, 9, 21, 23, 27, 30, 32], [78., 78., 77.5, 75., 71., 61., 55., 53.5]); RS = 34.; NN = 16
YB = 660.; zb = lambda y: (YB - y) * m; NP_ = 6
RA = prof([(660, 440), (600, 428), (200, 318), (90, 294)], m, YB)
def panel():
    """одна панель по сетке с фото: x от середины (533), y пиксели; сужается вместе с абажуром."""
    L = PI2 * 100 / NP_; K = Karta(-L / 2 - 12, L / 2 + 12, 0, zb(80)); F = lambda q, d=0: [((x * 180 / (143 + (y - 130) * .125) + d) * L / 360., zb(y)) for x, y in q]
    def r(q, w=6.6, h=1.7): [K.lin(F(q, d), w, h) for d in (-360, 0, 360)]
    K.lin([(-L / 2, zb(650)), (-L / 2, zb(100))], 8.6, 1.7); K.lin([(L / 2, zb(650)), (L / 2, zb(100))], 8.6, 1.7)
    for z in (1, -1):
        f = lambda g: np.array(g, float) * (z, 1)
        r(f(plav([(0, 255), (28, 288), (72, 330), (120, 385), (152, 440), (160, 495), (142, 550), (105, 586), (62, 592), (22, 566), (6, 520)])), 7.)                      # сердце
        r(f(plav([(4, 232), (18, 196), (48, 180), (82, 190), (98, 220), (88, 246), (66, 246), (58, 228)])), 6.4); r(f([(92, 236), (94, 262), (88, 288)]), (5., 3.6, 2.))                       # завиток лилии
        r(f(plav([(4, 545), (14, 492), (42, 468), (78, 470), (102, 496), (98, 526), (74, 534), (60, 520)])), 6.4)                                            # спирали внутри
        r(f(plav([(0, 430), (16, 402), (40, 392), (68, 398)])), (*np.linspace(6.4, 6.4, 40), *np.linspace(6.2, 2.4, 20)))
    K.plita(F(list_(0, 118, 0, 275, 44, .45)), 1.7); K.plita(F(list_(0, 322, 0, 500, 42, .35)), 1.7); r([(0, 440), (0, 580)], 6.); return K.gotovo(.8, .9)
class Abazhur(Detal):
    myag = True; ZP = 2.4; H = zb(92); dvoinaya = False; vtul = True; GL = .8
    def __init__(s): s.K = panel(); s.L = PI2 * 100 / NP_
    def kont(s, z): return [pol(np.full(len(TT), float(RA(min(max(z, 0.), s.H)))))]
    def plet(s, z): return s.GL * min(1., max(0., (z - 4.) / 3.), max(0., (s.H - 2 - z) / 3.))
    def relef(s, P, n, z):
        t = (np.arctan2(P[:, 1], P[:, 0]) + math.pi / 2) / PI2 * NP_; u = ((t + .5) % 1 - .5) * s.L; O = np.min([s.K(u, z + d) + abs(d) * .85 for d in np.arange(-2., 2.01, .25)], 0)      # рельеф меняется не круче 0,85 мм на 1 мм высоты: было 19 % нити мимо и мосты 5 мм
        return np.maximum(O, 1.7 * min(1., max(0., (13. - z) / 4., (z - s.H + 9.) / 3.)))
CH = {'korpus': Korpus, 'podstavka': Podstavka, 'abazhur': Abazhur}
if __name__ == '__main__': pechat(CH[ARG[1]](), ARG[2], int(ARG[3]), 'torsyk ' + ARG[1])
