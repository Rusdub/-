"""Переходник с гнездом E14 в подставку ёлки и ажурный колпачок, пока только вид: python3 vid_patron.py папка [путей]"""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1]; spp = int(sys.argv[2]) if len(sys.argv) > 2 else 20; A = sys.argv; sys.argv = ['x', 'y', 'pla']; sys.path[:0] = [HERE, HERE + '/../podstavki', HERE + '/../zvezda', HERE + '/..']
import podstavki as p, svet, gen_podstavka as gp
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union
PI2 = 2 * math.pi; W = .45; ZR = 9.; ZT = 27.; ZP = 9.               # верх обода; верх трубки; полка патрона (под ней 9 мм на изгиб провода)
def linii(P, z, m):
    P = np.asarray(P, float); return p.nit(P[:-1], P[1:], np.full(len(P) - 1, z), m, .25, .18)
def ex(g): return [np.array(q.exterior.coords) for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon'] + [np.array(i.coords) for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' for i in q.interiors]
def kolca(g, n):
    o = []
    for i in range(n):
        q = g.buffer(-(i + .5) * W)
        if q.is_empty: break
        o += ex(q)
    return o
def perehodnik(m='zelpetg'):
    o = []
    for i, z in enumerate(np.arange(.15, ZT, .3)):
        L = []; c = Point(0, 0)
        if z < ZR:
            th = np.arange(721) / 720 * PI2; rr = lambda t: gp.kont(t, z) - gp.T + gp.WK - .1 - .35; k = Polygon(np.c_[rr(th) * np.cos(th), rr(th) * np.sin(th)]); n = 150; t = (np.arange(2 * n + 1) + (i // 10 % 2)) * math.pi / n; q = rr(t) - np.where(np.arange(2 * n + 1) % 2, 2.6, .2); s = np.c_[q * np.cos(t), q * np.sin(t)]
            L += [s] + kolca(k.buffer(-2.4), 1) + (kolca(k, 6) if z < .6 or z > ZR - .9 else [])
            for j in range(6):                                           # спицы: пустая балка в две стенки с зигзагом
                a = j * PI2 / 6 + gp.VYR + PI2 / 12; u = np.array((math.cos(a), math.sin(a))); v = np.array((-u[1], u[0])); b = Polygon([u * 17 + v * 3.6, u * 103 + v * 3.6, u * 103 - v * 3.6, u * 17 - v * 3.6]).intersection(k); L += kolca(b, 2)
                if z < .6 or z > ZR - .6: L += kolca(b, 12)
                else: t = np.arange(18, 102, 4.); L.append(np.array([u * r + v * (2.6 if (int(r / 4) + i // 10) % 2 else -2.6) for r in t]))
        n = 24; f = (np.arange(n * 2 + 1) + (i // 10 % 2)) * PI2 / n / 2; r = np.where(np.arange(n * 2 + 1) % 2, 18.6, 16.4); L.append(np.c_[r * np.cos(f), r * np.sin(f)]); L += [np.array(c.buffer(16., 32).exterior.coords)]
        if z > ZT - 1.2: L += [np.array(c.buffer(q, 32).exterior.coords) for q in (16.4, 16.9, 17.4, 17.9, 18.4)]
        if ZP - 1.5 < z < ZP: L += [np.array(c.buffer(q, 32).exterior.coords) for q in np.arange(5.5, 16, W)]
        o += [linii(l, z, m) for l in L if len(l) > 1]
    q = np.vstack(o); x, y = (q[:, 0] + q[:, 3]) / 2, (q[:, 1] + q[:, 4]) / 2; c, d = math.cos(gp.VYR), math.sin(gp.VYR); h = np.where(q[:, 2] < 4, 5., 9. - q[:, 2]); return q[~((q[:, 2] < 9) & (x * c + y * d > 0) & (np.abs(y * c - x * d) < h))]      # канавка под провод
HK, ZK = 150., 19.                                                      # колпачок: высота, низ (юбка надета на трубку)
def rk(h): return 19.6 if h < 7 else 19.6 + (44. - 19.6) * p.ss((h - 7) / 34) - 17. * p.ss((h - 52) / 74.)
def kolpak(m='med', vid_=1):
    """Ажур: две встречные спирали полос, на перекрёстках срастаются; снизу юбка, сверху открытый ободок."""
    o = []; n = 18
    for i, h in enumerate(np.arange(.15, HK, .3)):
        r = float(rk(h)); T = lambda a, b, q: np.array([(q * math.cos(t), q * math.sin(t)) for t in np.linspace(a, b, max(4, int(abs(b - a) * r / .8)))])
        if h < 8 or h > HK - 2.4: L = [T(0, PI2, r + q) for q in (0, .45, .9)]
        else:
            u = p.ss((h - 40) / 80.); w = (1.5 if vid_ == 1 else 3.6 - 2.7 * float(u)) / r; L = []; tw = K_TW[i]
            for j in range(n):
                for s in (1, -1): c = j * PI2 / n + s * tw; L += [T(c - w, c + w, r), T(c - w, c + w, r + .45), T(c - w * .6, c + w * .6, r + .9)]
        o += [linii(l, h, m) for l in L]
    return np.vstack(o)
_h = np.arange(.15, HK, .3); K_TW = np.cumsum([.3 * .72 / float(rk(h)) for h in _h])
def up(q, d): q = q.copy(); q[:, 2] += d; return q
def patron():
    o = []
    for z in np.arange(ZP + .2, ZP + 32, .4): r = 13.5 if z < ZP + 26 else 12.5; o.append(linii(np.array(Point(0, 0).buffer(r, 32).exterior.coords), z, 'nitka'))
    return np.vstack(o)
LAMPA = [(0, 0, ZP + 32 + 44, 22.5)]                                    # шарик G45
def ruki(q, y=0.): return q[(q[:, 1] < y) | (q[:, 4] < y) if False else (q[:, 1] > y)]
def chashka(zc, r, h):
    """Корпус лампочки-рефлектора: непрозрачная чашка, свет только вверх."""
    return np.vstack([linii(np.array(Point(0, 0).buffer(q, 32).exterior.coords), z, 'chern') for z in np.arange(zc - r - 3, zc + h, .3) for q in ((r + 1.5, r + 1.9) if z > zc - r - 1 else np.arange(.3, r + 2, .4))])
SVET = {'shar': (LAMPA, 1., None), 'r50': ([(0, 0, ZP + 32 + 34, 22.)], 2.2, 6.), 'spot': ([(0, 0, ZP + 32 + 24, 12.)], 5., 17.)}      # лампа, во сколько раз ярче сам кружок при тех же люменах (400 лм), край чашки над серединой
def noch(a):
    """Вечерний вид и яркость по высоте ёлки."""
    nm, k, l = a; LA, fl, cu = SVET[l]; B = [svet.scena(), perehodnik(), patron()] + ([up(kolpak(vid_=k), ZK)] if k else []); W0, H0 = 416, 800
    if cu: B.append(chashka(LA[0][2], LA[0][3], cu))
    im = svet.kadr(np.vstack(B), LA, 87000 * svet.SV * (30 / LA[0][3]) ** 2 * fl, W0, H0, spp * 2); im.save(D + '/noch_%s.png' % nm); q = (np.asarray(im, float) / 255) ** 2.2 @ (.2126, .7152, .0722)
    return nm, [round(float(q[int(y0 * H0):int(y1 * H0), 83:333].mean()) * 1000, 1) for y0, y1 in ((.18, .30), (.30, .43), (.43, .56), (.56, .69), (.69, .82))]
def reflektor():
    """Лампочка-рефлектор E14: конус Ø50 вверх, стекло сверху."""
    z0 = ZP + 30; o = [linii(np.array(Point(0, 0).buffer(12.5 + 12.5 * p.ss((h - 8) / 26.), 40).exterior.coords), z0 + h, 'serebro') for h in np.arange(0, 38, .3)]; o += [linii(np.array(Point(0, 0).buffer(q, 40).exterior.coords), z0 + 37, 'nitka') for q in np.arange(.5, 24.6, .42)]; return np.vstack(o)
def den(k=2):
    H = svet.HF; P = perehodnik(); K = kolpak(vid_=k); gr = lambda q: float(np.hypot(q[:, 3] - q[:, 0], q[:, 4] - q[:, 1]).sum()) * .45 * .3 * 1.25e-3; print('переходник %.0f г, колпачок %.0f г' % (gr(P), gr(K)))
    import vid; S = svet.dob(vid.niti(HERE + '/../podstavki/Podstavka_elki_s_zamkom_slot1_PLA_shelk.gcode'), 'med'); E = p.elka(H); lamp = reflektor(); z = lambda q: q[q[:, 1] > -8.]
    p.snimok(np.vstack([z(S), z(E[E[:, 2] < 215]), P, patron(), lamp, up(K[K[:, 1] > -1.], ZK)]), (0, -800, 300), (0, 0, 98), 2.55 * 800, 800, 800, spp).save(D + '/razrez.png')
    p.snimok(np.vstack([P, up(patron(), 50), up(lamp, 70), up(K, 200)]), (0, -950, 430), (0, 0, 165), 2.0 * 800, 640, 800, spp).save(D + '/chasti.png')
if __name__ == '__main__':
    if len(A) > 3: print(*noch((A[3], int(A[4]), A[5])), flush=True)
    else: den()
