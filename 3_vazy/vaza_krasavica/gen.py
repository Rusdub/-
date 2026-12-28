"""Ваза «Красавица» 24 см, один цвет: python3 gen.py выход.gcode [слот=1] [скорость, мм/с] [температура] [высота, мм]. Рисунок с лампы 1 (2_svetilniki/lampy_4/risunki.py, картинка владельца 27.12.2026), лицо с двух сторон.
Стенка — звёздное плетение: нить зубцами, каждые 3,6 мм зубцы сдвигаются на полшага, изнутри гладкое кольцо. Линии рисунка — выпуклый гладкий шнур в две нити, лицо — мелкие зубцы, верх — кромка.
Слой — одна непрерывная нить: кольцо, зубцы, а на шнуре петля вперёд-назад-вперёд. Матовый PLA-хамелеон, 215/60."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv; sys.argv = ['x', 'y', 'pla']; sys.path[:0] = [HERE + '/../../2_svetilniki/lampy_4', HERE + '/../../6_figurki_dekor/elka_niti']
import gen_elka as G, risunki as r
from shapely.geometry import Polygon, LineString
from scipy import ndimage as nd
from PIL import Image, ImageDraw
G.T0, G.BED, G.PA, G.MAT, G.RO, G.QM = 215, 60, '0.025', 'PLA', 1.24, 9.
LH, W, H, C0 = .3, .45, float(A[5]) if len(A) > 5 else 240., 128.; Y0, Y1 = 796., 94.; M = H / (Y0 - Y1); XC = 224.; NL = int(round(H / LH))
SHAG, GL_, GLL, BAND, RELM, WL = 3.4, 2.0, .9, 12, 1.7, 8.                 # шаг зубцов, глубина, глубина на лице, слоёв в полосе, высота шнура, ширина линии (единицы картинки)
GLU = np.array([56, 60, 72, 82, 86, 84, 78, 70, 62, 50, 44]) * 1.14 * H / 240          # глубина вазы снизу вверх
KRAI = 1.5; PX = M / r.K                                                                # мм в точке карты
def karty():
    m, R, C, lab = r.karta(0, WL); n = m.shape[0]; o = r.MOD[0]()[3]
    for P, c in o:                                                          # губы и камни серёг — выпуклые
        g = Image.new('L', (m.shape[1], n), 0); ImageDraw.Draw(g).polygon([tuple(q) for q in np.asarray(P) * r.K], fill=255); R = R | ((np.asarray(g) > 0) & m)
    k_ = Image.new('L', (m.shape[1], n), 0); d = ImageDraw.Draw(k_); T = lambda P: [tuple(np.array(q) * r.K) for q in P]      # канавки: вокруг камня серьги и линия рта
    for x in (89, 347): d.line(T(r.O(x, 581, 18.5)), fill=255, width=int(7 * r.K))
    d.line(T([(178, 562), (196, 568), (216, 565), (236, 568), (254, 562)]), fill=255, width=int(5 * r.K), joint='curve'); kan = np.asarray(k_) > 0; R = R & ~kan
    zak = nd.distance_transform_edt(nd.distance_transform_edt(~R) * PX <= .8) * PX > .8; R = (zak | R) & m & ~kan      # щели уже 1,6 мм между линиями закрыты: там оставались огрызки (фото 27.12.2026)
    e = np.clip(nd.distance_transform_edt(R) * PX / KRAI, 0, 1); RV = nd.gaussian_filter(RELM * np.sqrt(1 - (1 - e) ** 2), 1.5) * R      # шнур круглый, к краям сходит на нет: на пологих линиях нет ступенек
    rows = [min(n - 1, int((Y0 - (k + .5) * LH / M) * r.K)) for k in range(NL)]
    rel = []; pr = None                                                     # высота шнура по точкам самой стенки
    for k in range(NL):                                                     # шнур растёт наружу не круче 45° вместе с расширением стенки
        P, N, c, u, S = forma(k); t = RV[rows[k]][c] * (k > 5); h = np.zeros(len(P))
        if pr is not None:
            P0, h0, u0 = pr; f = u / S; q = np.c_[np.interp(f, u0, P0[:, 0], period=1), np.interp(f, u0, P0[:, 1], period=1)]; ro = np.clip(.3 - ((P - q) * N).sum(1), .08, .3)
            p = nd.maximum_filter1d(np.interp(f, u0, h0, period=1), 5, mode='wrap'); h = np.where(p > .01, p + ro, .02)
        h = np.where(t > 0, np.maximum(np.minimum(h, t), .02), 0); rel.append(h); pr = (P, h, u / S)
    sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../../2_svetilniki/lampy_10'); from gladko import gladko; gladko([forma(k)[0] for k in range(NL)], rel)      # контуры без полочек (владелец, 28.12.2026)
    C[:, :96 * r.K] = ' '; C[:, 347 * r.K:] = ' '                              # мелкие зубцы только на лице
    lico = np.array([(C[y] == 'w') & ~R[y] for y in rows]); return rel, lico
SIL = Polygon(r.MOD[0]()[0]).buffer(0)
def _kr():
    o = []
    for k in range(NL):
        y = Y0 - (k + .5) * LH / M; g = SIL.intersection(LineString([(-50, y), (650, y)])); o.append([(g.bounds[0] - XC) * M, (g.bounds[2] - XC) * M])
    o = np.array(o)
    for k in range(1, NL): o[k, 0] = min(o[k, 0], o[k - 1, 0] + .27); o[k, 1] = max(o[k, 1], o[k - 1, 1] - .27)      # к горлу стенка сходится не положе 42°
    return o
KR = _kr()
def forma(k):
    """Край модели (кончики зубцов) на слое k: точки через 0,2 мм от правого бока, наружная нормаль, столбец карты."""
    a, b = KR[k]; D = np.interp(k / NL, np.linspace(0, 1, 11), GLU); n = 2.5
    t = np.linspace(0, 2 * np.pi, 4001); P = np.c_[(a + b) / 2 + (b - a) / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n), D / 2 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / n)]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; m = int(round(s[-1] / .2)); u = np.linspace(0, s[-1], m + 1)[:-1]; P = np.c_[np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])]
    T = np.roll(P, -2, 0) - np.roll(P, 2, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.hypot(*N.T)[:, None]; x = (P[:, 0] - (a + b) / 2) * .985 + (a + b) / 2; return P, N, np.clip(((x / M) + XC) * r.K, 0, r.W * r.K - 1).astype(int), u, s[-1]
def sloy(k, rel, lico, NZ):
    """[(точки, вид)] одной нитью; вид: k кольцо, z зубцы, s шнур."""
    P, N, c, u, S = forma(k); R = rel[k]; g = nd.gaussian_filter1d(np.where(lico[k][c], GLL, GL_).astype(float), 8, mode='wrap'); z = (k + .5) * LH; m = len(P); E = NL - k
    at = lambda d: P + N * np.broadcast_to(np.asarray(d, float), (m,))[:, None]; cl = lambda q: np.vstack([q, q[:1]])
    if E <= 32:                                                             # верх: кольца прибавляются изнутри наружу, последние 24 слоя (7 мм) — гладкий поясок
        n = min(4, 2 + (32 - E) // 3) if E > 24 else 5; return [(cl(at(-GL_ - W / 2 + j * (GL_ / 4))), 'k') for j in range(n)] + ([] if n == 5 else zub(k, P, N, R, np.full(m, GL_ - (n - 1) * GL_ / 4), u, S, NZ, GL_ - (n - 1) * GL_ / 4))
    return [(cl(at(-GL_ - W / 2)), 'k')] + zub(k, P, N, R, g, u, S, NZ)
def zub(k, P, N, R, g, u, S, NZ, gp=GL_):
    m = len(P); f = (u / S * NZ + .5 * ((k // BAND) % 2)) % 1; tr = 1 - np.abs(2 * f - 1); pol = R > 0; verh = np.where(pol, np.maximum(R - 2 * W, -gp + .3), 0.) - W / 2; niz = np.where(pol, -gp, -g) - W * .5 + .1
    q = P + N * (niz + (verh - niz) * tr)[:, None]; o = []; st = [i for i in range(m) if pol[i] and (i == 0 or not pol[i - 1])]; i0 = 0
    for s in st:
        e = s
        while e + 1 < m and pol[e + 1]: e += 1
        if e - s < 4: continue
        if s > i0: o.append((q[i0:s], 'z'))
        d = R[s:e + 1]; o.append((np.vstack([P[s:e + 1] + N[s:e + 1] * (d - W / 2)[:, None], (P[s:e + 1] + N[s:e + 1] * (d - 1.5 * W)[:, None])[::-1]]), 's')); i0 = s
    o.append((np.vstack([q[i0:], q[:1]]), 'z')); return o
def dno(k):
    P, N, *_ = forma(k); p = Polygon(P); o = [np.vstack([np.array(p.buffer(-(j + .5) * W).exterior.coords)]) for j in range(5)]; n = p.buffer(-5.2 * W); a = math.radians(45 if k % 2 else 135); U = np.array((math.cos(a), math.sin(a))); V = np.array((-U[1], U[0])); L = []
    for j, d in enumerate(np.arange(-70, 70, W)):
        for s in getattr(q := LineString([V * d - U * 90, V * d + U * 90]).intersection(n), 'geoms', [q]):
            if s.geom_type == 'LineString' and s.length > .6: L.append(np.array(s.coords)[::1 if j % 2 else -1])
    return o, L
VMAX = float(A[3]) if len(A) > 3 else 99.; G.T0 = int(A[4]) if len(A) > 4 else G.T0      # предел скорости, мм/с; температура сопла
def main(fn, slot=1):
    rel, lico = karty(); o = G.Out(); o.w = W; NZ = 0; VID = {q: min(v, VMAX) for q, v in {'k': 50., 'z': 45., 's': 34.}.items()}; NZ = int(round(np.mean([forma(k)[4] for k in range(0, NL, 40)]) / SHAG))
    for k in range(NL):
        o.layer((k + 1) * LH); o.blow(0 if k == 0 else 120 if k < 3 else 235); go = lambda p: o.go([tuple(p + C0)])
        if k < 6:
            A_, L = dno(k); v = 20. if k == 0 else min(45., VMAX)
            for q in A_: go(q[0]); [o.ext(x, y, 1., v, W) for x, y in q[1:] + C0]
            while L: e = np.array([(l[0], l[-1]) for l in L]) + C0; j, t = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); l = L.pop(j); l = l[::-1] if t else l; go(l[0]); o.ext(*(l[1] + C0), 1., v, W)
            continue
        first = True
        for q, t in sloy(k, rel, lico, NZ):
            q = np.array(LineString(q).simplify(.012).coords)
            if first: go(q[0]); first = False
            else: o.ext(*(q[0] + C0), 1., VID[t], W)
            for x, y in q[1:] + C0: o.ext(x, y, 1., VID[t], W)
    g, sec = G.write(o, fn, slot, o.zl); s = open(fn).read().replace('string star tree (elka)', 'star weave vase (krasavica)'); open(fn, 'w').write(s); P = forma(NL - 1)[0]; print('ваза: %.0f г, %d ч %d мин, зубцов %d, верх снаружи %.0f×%.0f, самое широкое %.0f, МБ %.0f' % (g, sec // 3600, sec % 3600 // 60, NZ, *np.ptp(P, 0), max(np.ptp(forma(k)[0][:, 0]) for k in range(0, NL, 20)), len(s) / 1e6))
if __name__ == '__main__': main(A[1], int(A[2]) if len(A) > 2 else 1)
