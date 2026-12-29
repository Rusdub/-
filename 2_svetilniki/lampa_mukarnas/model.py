"""Лампа «Мукарнас» (лист 29.12.2026, №1): низ-подставка, корпус с трубой под патрон, купол-абажур; всё на резьбе.
Нити по слоям: звёздное плетение (зубцы со сдвигом) и выпуклые рёбра сеткой стрельчатых ячеек. nit(часть) -> [(z, линия Nx2, ширина)]."""
import math, numpy as np
from scipy.interpolate import PchipInterpolator as PI
LH = .3
K = {'niz': [(0, 38), (3, 38), (4, 36.5), (8, 34), (12, 30), (16, 24.5), (20, 19), (24, 16), (28, 14.6), (32, 14)],
     'korpus': [(0, 16.4), (1.5, 16.4), (3, 14.4), (6, 17), (10, 21), (14, 26.5), (18, 31), (22, 34.5), (26, 37), (30, 38.8), (34, 40), (38, 41), (52, 41.5), (54.5, 42), (58, 42), (60, 38.5), (62, 31), (65, 24), (69, 18.5), (73, 16.5), (74.5, 17), (76, 17)]}
def profil(ch, H, R, r=None):
    """радиус по высоте: точки с картинки, растянутые на H; r — узкое место (пояс), R — самое широкое."""
    a = np.array(K[ch], float); z = a[:, 0] / a[-1, 0] * H; q = a[:, 1]; lo = q.min(); return PI(z, r + (q - lo) / (q.max() - lo) * (R - r))
def kupol(H0, R, otv=13., tg=1.75):
    """купол: внизу почти отвесный, наклон не положе 60 град., поэтому верх чуть острый, как у мавзолея; сверху отдушина."""
    z = [0.]; r = [R]
    while r[-1] > otv:
        x = min(1., z[-1] / H0); s = min(tg, R / H0 * x / math.sqrt(max(1e-6, 1 - x * x))); z.append(z[-1] + LH); r.append(r[-1] - s * LH)
    return np.array(z), np.array(r)
def reb(th, z, f, N, V, w, h):
    """высота ребра: линии i +- cos, сходятся через одну — стрельчатые ячейки; V(z) — номер ряда, f — радиус."""
    v = V(z); x = th / (2 * math.pi) * N; c = .5 * math.cos(math.pi * v); best = np.full(len(th), 9e9)
    for s in (0, 1):
        for d in (-2, 0, 2): i = 2 * np.round((x - s) / 2) + s + d; best = np.minimum(best, abs(x - i - (c if s == 0 else -c)))
    step = 2 * math.pi * f / N; dv = (V(z + .5) - V(z - .5)); nakl = abs(.5 * math.pi * math.sin(math.pi * v) * dv) * step; d = best * step / math.sqrt(1 + nakl ** 2)
    return h * np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1)), d      # ребро; расстояние до него, мм
def skl(d, D, k): x = k * np.maximum(0., d - 1.); return D * (x / D) / (1 + (x / D) ** 6) ** (1 / 6)      # складка: от ребра внутрь под углом, посередине ячейки излом, глубже D не уходит
MER = []
def chast(Z, Rf, N, V, poyas=(), GL=2.4, SH=5., w=2.1, h=3., vog=13., kr_=1.05):
    O = []; MER.append((Z, Rf, N, V, poyas, vog, kr_))
    for k, z in enumerate(Z):
        r = float(Rf(z)); p = any(y[0] <= z <= y[1] for y in poyas); th = np.linspace(0, 2 * math.pi, max(240, int(2 * math.pi * r / .5)), endpoint=False)
        if p:
            a0, b0 = next(q for q in poyas if q[0] <= z <= q[1])[:2]; vit = next(q for q in poyas if q[0] <= z <= q[1])[2:]; t = (z - a0) / (b0 - a0); B = h * 1.25 * math.sin(math.pi * min(1, max(0, t))) ** .6
            q = r + B + (1.1 * np.abs(np.sin(th * vit[0] / 2 + t * 2.2)) - .6 if vit else 0)
            for j in range(3): g = q - .45 * j; O.append((z, np.c_[g * np.cos(th), g * np.sin(th)], .45, 1))
        n = max(24, int(round(2 * math.pi * r / SH))); b = int(z / 2.4); s = np.arange(4 * n + 1) / (4 * n) * 2 * math.pi; f = (np.arange(4 * n + 1) / 4 + .5 * (b % 2)) % 1
        kr = min([1.] + [abs(z - q) / 10. for y in poyas for q in y[:2]]); 
        q = r - GL / 2 + GL * (abs(2 * f - 1) - .5) - (skl(reb(s, z, r, N, V, w, h)[1], vog, kr_) * kr if V and not p else 0); O.append((z, np.c_[q * np.cos(s), q * np.sin(s)], .45, 1))
        if V is None or p: continue
        e = reb(th, z, r, N, V, w, h)[0]; m = e > .25; e2 = np.where(m, e, 0)
        for j in range(int(h / .42) + 1):
            g = m & (e2 - .42 * j > -.3); i = np.flatnonzero(g)
            if len(i) < 2: continue
            for c in np.split(i, np.flatnonzero(np.diff(i) > 1) + 1):
                if len(c) > 1: q = r + e2[c] - .42 * j; O.append((z, np.c_[q * np.cos(th[c]), q * np.sin(th[c])], .42, 0))
    return O
def ryady(Z, Rf, N, k=1.5):
    """номер ряда так, чтобы высота ячейки была k её ширин (на узком месте ячейки сами мельчают)."""
    z = np.asarray(Z); s = np.r_[0, np.cumsum(np.hypot(np.diff(Rf(z)), np.diff(z)) / (k * 2 * math.pi * np.maximum(Rf(z[1:]), 1) / N * 1.))]; return lambda q: float(np.interp(q, z, s))
def ryady_fix(Z, n0, n1): return lambda q: n0 + (n1 - n0) * (q - Z[0]) / (Z[-1] - Z[0])
def truba(z0, z1, r): 
    t = np.linspace(0, 2 * math.pi, 200); return [(z, np.c_[(r - .45 * j) * np.cos(t), (r - .45 * j) * np.sin(t)], .45, 1) for z in np.arange(z0, z1, LH) for j in range(3)]
def uzly(z0, z1, X, Y): f = PI(np.array(X) * (z1 - z0) + z0, Y); return lambda q: float(f(min(max(q, z0), z1)))
def gorlo(z0, RS, L=11.7):
    """наружная резьба: 3 захода, ход 12, как в lampy_4/rezba.py; RS — средний радиус."""
    t = np.linspace(0, 2 * math.pi, 361); O = []
    for h in np.arange(.15, L, LH):
        r = RS + .6 * np.sin(2 * math.pi * h / 4. - 3 * t) - .75 * max(0., h - L + 1.6)
        for j in range(3): O.append((z0 + h, np.c_[(r - .45 * j) * np.cos(t), (r - .45 * j) * np.sin(t)], .45, 1))
    return O
def lampa(HN, RN, HK, RK, HA, RA, rp, trub=16., N=24, NA=40, vint=False):
    """HN — низ, HK — корпус вместе с трубой, HA — высота купола без острия."""
    P = {}; z = np.arange(.15, HN, LH); f = profil('niz', HN, RN, rp); P['niz'] = (0., chast(z, f, N, uzly(7., HN, [0, .2, .45, 1.], [0, 1, 2, 3]), [(0, 7.)]) + (gorlo(HN, rp - 5.) if vint else []))
    hk = HK - trub; z = np.arange(.15, hk, LH); f = profil('korpus', hk, RK, rp); a = hk / 76; y0 = min(14., 4.6 * a); r1 = uzly(y0, 54.5 * a, [0, .34, .58, .8, 1.], [0, 1, 2, 3, 4]); r2 = uzly(58 * a, 73.5 * a, [0, 1.], [4.02, 5.])
    P['korpus'] = (HN, chast(z, f, N, lambda q: r1(q) if q < 56 * a else r2(q), [(0, y0, 26), (54.5 * a, 58 * a), (73.5 * a, hk)]) + truba(hk, HK, 20.4) + (gorlo(HK, 18.3) if vint else []))
    zz, rr = kupol(HA, RA); f = lambda q: np.interp(q, zz, rr); z = zz + .15; e = zz[-1]; P['kupol'] = (HN + HK, chast(z[z < e], f, NA, uzly(6., e, [0, .34, .6, .8, 1.], [0, 1, 2, 3, 4]), [(0, 6.), (e - 3., e)], vog=14.)); P['H'] = HN + HK + e; return P
def massa(O): return sum(np.hypot(*np.diff(q[1], axis=0).T).sum() * q[2] * LH for q in O) * 1.24e-3, sum(np.hypot(*np.diff(q[1], axis=0).T).sum() for q in O)
def otrezki(P):
    R = []
    for n in ('niz', 'korpus', 'kupol'):
        z0, O = P[n]
        for z, p, w, zamk in O:
            if zamk and np.hypot(*(p[0] - p[-1])) > 1e-6: p = np.vstack([p, p[:1]])
            R.append(np.c_[p[:-1], np.full(len(p) - 1, z0 + z + .15), p[1:], np.full(len(p) - 1, w / 2), np.zeros(len(p) - 1)])
    return np.vstack(R).astype(np.float32)
VAR = {'a': dict(HN=150., RN=75., HK=200., RK=78., HA=138., RA=124., rp=28.), 'b': dict(HN=70., RN=75., HK=150., RK=74., HA=138., RA=124., rp=26.)}
def naves(z, f, N, V, poyas, vog=13., kr_=1.05):
    """на сколько мм стенка сдвигается за слой наружу и внутрь (по лучам)."""
    t = np.linspace(0, 2 * math.pi, 1440, endpoint=False); L = []; 
    for q in z: p = any(y[0] <= q <= y[1] for y in poyas); kr = min([1.] + [abs(q - e) / 10. for y in poyas for e in y[:2]]); L.append(np.full(1440, float(f(q))) - (0 if p else skl(reb(t, q, float(f(q)), N, V, 2.1, 3.)[1], vog, kr_) * kr))
    d = np.diff(np.array(L), axis=0); return 'наружу 99%% %.2f макс %.2f; внутрь 99%% %.2f макс %.2f мм' % (np.percentile(d, 99), d.max(), -np.percentile(d, 1), -d.min())
if __name__ == '__main__':
    for v in VAR:
        P = lampa(**VAR[v]); print(v, 'всего %.0f мм' % P['H'], {n: '%.0f г, нить %.0f м' % (lambda m: (m[0], m[1] / 1000))(massa(P[n][1])) for n in ('niz', 'korpus', 'kupol')})
        for q in MER[-3:]: print('   сдвиг за слой', naves(*q))
