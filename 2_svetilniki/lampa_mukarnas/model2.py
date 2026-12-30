"""Лампа «Мукарнас» 1:1 с картинки: силуэт и узлы рёбер сняты с фото (пиксели листа × M), слой переменный 0,12–0,3, чтобы пологие места печатались без опор.
Части: niz (подставка), korpus (пояс, чаша, плечи, труба), kupol. python3 model2.py — вес, слои, расчёт опоры каждой нити."""
import math, sys, numpy as np
from scipy.interpolate import PchipInterpolator as PI
from scipy.spatial import cKDTree
M = 1.747; PI2 = 2 * math.pi                                            # мм в пикселе: купол 146 px = 255 мм
def P_(a): a = np.array(a, float) * M; return PI(a[:, 0], a[:, 1])
CH = {'niz': dict(H=43, N=26, r=P_([(0, 40.5), (10, 40.5), (12, 39), (15, 37.6), (19, 35), (23, 31), (27, 26), (31, 21.3), (35, 17.8), (39, 15.6), (43, 14.8)]), v=[(10, 0), (17, 1), (26, 2), (43, 3)], po=[(0, 10, 0)], pr=(0, 0)),
      'korpus': dict(H=88, N=30, r=P_([(0, 15.2), (10, 15), (13, 15.2), (17, 17.6), (21, 21.6), (25, 26.4), (29, 30.8), (33, 34.4), (37, 37), (41, 38.7), (45, 40), (49, 40.8), (63, 41), (65, 41.2), (68, 41.2), (69, 40.2), (72, 35.8), (76, 29.4), (80, 23), (83, 18.6), (85.6, 16.3), (88, 16)]), v=[(8.4, 0), (18, 1), (29, 2), (39.6, 3), (51, 4), (63.5, 5), (67.9, 5), (74, 6), (85.5, 7)], po=[(0, 8.5, 1), (63.6, 68, 0), (85.6, 88, 0)], pr=(0, 0)),
      'kupol': dict(H=78.5, N=40, r=P_([(0, 72), (8, 71.6), (16, 70.6), (22, 69), (28, 66.8), (34, 64), (40, 60.6), (46, 56.4), (52, 51.2), (58, 45), (64, 37.6), (69, 29.4), (73, 21.6), (76, 15), (78.5, 9.4)]), v=[(4.4, 0), (25, 1), (38.5, 2), (52, 3), (63, 4), (72, 5), (78.5, 6)], po=[(0, 4.4, 0)], pr=(.7, 5.2))}
def volna(v, pr):
    """волна ребра: у краёв плавная (стрелка), в середине прямая — рёбра перекрещиваются, как на фото."""
    c = .5 * math.cos(math.pi * v); t = 1 - 2 * abs(v / 2 - math.floor(v / 2 + .5)) * 2; a = float(np.interp(v, [pr[0], pr[0] + .5, pr[1] - .5, pr[1]], [0, .8, .8, 0])) if pr[1] else .25; return c * (1 - a) + .5 * t * a
class Chast:
    RZ, RR, SN, SV, HM = 14., 62., .26, .26, .1      # складка мелеет к поясам на 14 мм; сдвиг стенки за слой не больше 0,26 (при 0,45 нити на печати 30.12.2026 сползли)
    def __init__(s, n):
        c = CH[n]; s.n = n; s.H = c['H'] * M; s.N = c['N']; s.r = c['r'] if n != 'kupol' else (lambda z, q=c['r']: q(z) * .98);      # кромка купола 254,6 мм: стол 255
        a = np.array(c['v'], float); s.fv = PI(a[:, 0] * M, a[:, 1]) if len(set(a[:, 0])) == len(a) else None; s.v0, s.v1 = a[0, 0] * M, a[-1, 0] * M; s.po = [(q[0] * M, q[1] * M, q[2]) for q in c['po']]; s.pr = c['pr']
    def V(s, z): return float(s.fv(min(max(z, s.v0), s.v1)))
    def poyas(s, z): return next((q for q in s.po if q[0] <= z <= q[1]), None)
    def d(s, th, z):
        """расстояние по стенке до ближайшего ребра, мм."""
        v = s.V(z); c = volna(v, s.pr); dc = (volna(s.V(z + .3), s.pr) - volna(s.V(z - .3), s.pr)) / .6; r = float(s.r(z)); sh = PI2 * r / s.N; x = th / PI2 * s.N; b = np.full(len(th), 9e9)
        for k in (0, 1): u = (x - k - (c if k == 0 else -c)) / 2; b = np.minimum(b, abs(u - np.round(u)) * 2)
        return b * sh / math.sqrt(1 + min(abs(dc) * sh, 1.6) ** 2)
    def baza(s, th, z):
        r = float(s.r(z)); p = s.poyas(z)
        if p: return np.full(len(th), r)
        u = min([1.] + [abs(z - e) / s.RZ for q in s.po for e in q[:2]]); k = min(u * u * (3 - 2 * u), r / s.RR); D = 12.; x = 1.05 * np.maximum(0., sum(w * s.d(th, z + q) for q, w in ((-1.8, .12), (-.9, .23), (0, .3), (.9, .23), (1.8, .12))) - 1.); return r - k * s.pl(z) * x / (1 + (x / D) ** 6) ** (1 / 6)
    def pl(s, z):
        """на пологих плечах корпуса складка на треть мельче: там стенка и так уходит внутрь."""
        if s.n != 'korpus': return 1.
        u = min(1., max(0., (z - 118.) / 6)); return 1 - .4 * u * u * (3 - 2 * u)
    def sloi(s):
        """высоты слоёв: сдвиг стенки за слой наружу до 0,34, внутрь до 0,45 мм."""
        th = np.linspace(0, PI2 / s.N * 2, 90); Z = [.3]; h = .3
        while Z[-1] < s.H - .05:
            z = Z[-1]; g = (s.baza(th, z + .3) - s.baza(th, z)) / .3 if not s.poyas(z) and not s.poyas(z + .3) else np.array([float(s.r(z + .3) - s.r(z)) / .3]); t = min(s.SN / max(1e-3, g.max()), s.SV / max(1e-3, -g.min())); h = float(np.clip(min(t, h + .02), s.HM, .3 if s.n == 'niz' or s.poyas(z) and s.poyas(z + .3) else .22)); Z.append(z + h)      # наклонные рёбра за слой уезжают вбок: слой 0,22
        return np.array(Z), np.diff(np.r_[0, Z])
    def sloy(s, z, h):
        O = []; r = float(s.r(z)); p = s.poyas(z); th = np.linspace(0, PI2, max(300, int(PI2 * r / .4)), endpoint=False); f0 = lambda q, w=.45: O.append((np.c_[q * np.cos(th), q * np.sin(th)], w, 1))
        if p:
            t = (z - p[0]) / (p[1] - p[0]); niz = 9. if p[0] == 0 else z - p[0]; mx = 2.4 if p[2] else 3.9; B = min(mx, niz * .95, (p[1] - z) * 1.15)      # снизу и сверху скат около 45 град.
            if s.n == 'niz' and t > .62: B = min(B, 2.6)                 # уступ на подставке
            B = B - .7 * max(0., 1 - min(niz, p[1] - z) / 1.5) ** 2; q = r + B
            if p[2]: a = th * 9; k = min(1., (p[1] - z) / 2.); q = q + k * (2.1 * np.maximum(np.abs(np.sin(a + 2.6 * t)), np.abs(np.sin(a - 2.6 * t))) - 1.5)      # пояс — косичка
            for j in range(3): f0(q - .45 * j)
        g = abs(float(s.r(z + .1) - s.r(z - .1)) / .2); GL = min(4., max(2., 1.6 * g)); n = max(20, int(round(PI2 * r / 5.))); b = int(z / 1.8); t = np.arange(8 * n + 1) / (8 * n) * PI2; f = np.arange(8 * n + 1) / 8 + .5 * (b % 2); q = s.baza(t, z) - GL / 2 + GL / 2 * np.clip(1.35 * np.cos(PI2 * f), -1, 1); O.append((np.c_[q * np.cos(t), q * np.sin(t)], .45, 1))
        if p: return O
        kr = min(abs(z - x) for y in s.po for x in y[:2]); e = 3. * min(1., .35 + kr / 5.) * np.sqrt(np.clip(1 - (s.d(th, z) / 2.) ** 2, 0, 1)); m = e > .2
        if m.any():
            for j in range(8):
                i = np.flatnonzero(m & (e - .42 * j > -.25)); 
                if len(i) < 2: break
                for c in np.split(i, np.flatnonzero(np.diff(i) > 1) + 1):
                    if len(c) > 1: q = r + e[c] - .42 * j; O.append((np.c_[q * np.cos(th[c]), q * np.sin(th[c])], .42, 0))
        return O
    def vse(s): Z, H = s.sloi(); return [(z, h, s.sloy(z - h / 2, h)) for z, h in zip(Z, H)]
RST = 9.6; HS = 14.
def truba(z0):
    """тонкая ножка с раструбом 45 град. под гнездо патрона и резьбу абажура."""
    t = np.linspace(0, PI2, 160); return [(z0 + z, .3, [((lambda q: np.c_[q * np.cos(t), q * np.sin(t)])(RST + max(0., z - (HS - 10.8)) - .45 * j), .45, 1) for j in range(4)]) for z in np.arange(.3, HS + .1, .3)]
def rezba(z0, RS):
    t = np.linspace(0, PI2, 361); O = []
    for z in np.arange(.3, 11.8, .3): r = RS + .6 * np.sin(PI2 * z / 4. - 3 * t) - .75 * max(0., z - 10.1); O.append((z0 + z, .3, [(np.c_[(r - .45 * j) * np.cos(t), (r - .45 * j) * np.sin(t)], .45, 1) for j in range(3)]))
    return O
def lampa(vint=False):
    P = {n: Chast(n).vse() for n in CH}; hn, hk = CH['niz']['H'] * M, CH['korpus']['H'] * M; P['korpus'] += truba(hk) + (rezba(hk + HS, 18.3) if vint else []); P['niz'] += rezba(hn, 20.) if vint else []; return P, dict(niz=0., korpus=hn, kupol=hn + hk + HS)
def otrezki(P, Z0, D=None):
    R = []
    for n, L in P.items():
        for z, h, O in L:
            for p, w, zam in O:
                if zam and np.hypot(*(p[0] - p[-1])) > 1e-6: p = np.vstack([p, p[:1]])
                u = np.zeros((len(p) - 1, 7), np.float32); u[:, :2] = p[:-1]; u[:, 2] = Z0[n] + (D or {}).get(n, 0) + z; u[:, 3:5] = p[1:]; u[:, 5] = w / 2; R.append(u)
    return np.vstack(R)
def opora(L):
    """доля нити дальше 0,45 мм по столу от прошлого слоя и худшие места."""
    T = None; A = B = 0; X = []
    for z, h, O in L:
        Q = []
        for p, w, zam in O:
            if zam: p = np.vstack([p, p[:1]])
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.arange(0, s[-1], .25); Q.append(np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])])
        Q = np.vstack(Q)
        if T is not None: d = T.query(Q)[0]; b = d > .47; A += len(Q); B += b.sum(); X.append((b.mean(), d.max(), z))
        T = cKDTree(Q)
    X.sort(reverse=True); return 100 * B / A, X[:6]
if __name__ == '__main__':
    P, Z0 = lampa()
    def odna(n):
        L = P[n]; m = sum(np.hypot(*np.diff(p, axis=0).T).sum() * w * h for z, h, O in L for p, w, _ in O); d = sum(np.hypot(*np.diff(p, axis=0).T).sum() for z, h, O in L for p, w, _ in O) / 1000; o, X = opora(L); return '%s: высота %.0f, слоёв %d (тоньше 0,2: %d), %.0f г, нить %.0f м; дальше 0,47 мм от прошлого слоя %.1f %%, худшие слои %s' % (n, L[-1][0], len(L), sum(h < .2 for _, h, _ in L), m * 1.24e-3, d, o, ['%.0f%% до %.1f мм z%.0f' % (100 * a, b, c) for a, b, c in X])
    from multiprocessing import get_context
    with get_context('fork').Pool(3) as p:
        for s in p.imap(odna, list(P)): print(s)
    print('вся лампа %.0f мм' % (Z0['kupol'] + CH['kupol']['H'] * M))
