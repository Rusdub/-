"""Ядро ламп с листа «8 zero-support» (30.12.2026): слои, выпуклый рисунок, звёздное плетение, резьбы.
Стенка корпуса — две нити рядом, обе идут зубцами звёздного плетения; рисунок выпуклый, растёт не больше 0,22 мм за слой (gladko).
Стенка абажура — одна нить, под рисунком три: на просвет рисунок тёмный, фон светится.
Полости внутри закрываются сами, не положе 50 град. (V считается сверху вниз), опор нет."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ARG = sys.argv; sys.argv = ['x']; sys.path.insert(0, HERE + '/../lampa_mukarnas'); ARG = getattr(sys, '_oyu', ARG); sys._oyu = ARG
import gen as MG, rezba; E = MG.E; W = .45; C0 = 128.; PI2 = 2 * math.pi
from shapely.geometry import Polygon, Point, LineString, MultiPolygon, box
from shapely.ops import unary_union
from scipy.interpolate import PchipInterpolator as PCH
from scipy.ndimage import map_coordinates, maximum_filter1d, distance_transform_edt as edt
def prof(a, m, y0, i=1):
    """профиль с фото: (y пикселя, полуширина пикселя) -> r(z) в мм."""
    a = np.array(a, float); z = (y0 - a[:, 0]) * m; o = np.argsort(z); return PCH(z[o], a[o, i] * m)
# ---------- рисунок ----------
class Karta:
    """карта высот рисунка: u, v в мм, шаг 0,2."""
    P = .2
    def __init__(s, u0, u1, v0, v1): s.u0, s.v0 = u0, v0; s.H = np.zeros((int((v1 - v0) / s.P) + 2, int((u1 - u0) / s.P) + 2), np.float32)
    def lin(s, pts, w, h, kon=1.):
        """линия: точки (u, v), ширина w (число или по точкам), высота h; гребень округлый."""
        p = np.array(pts, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = max(2, int(d[-1] / .25)); t = np.linspace(0, d[-1], n); x = np.interp(t, d, p[:, 0]); y = np.interp(t, d, p[:, 1]); ww = np.interp(t, d, np.broadcast_to(w, len(p)).astype(float)) / 2
        for a, b, r in zip(x, y, ww):
            i0, i1 = int((b - r - s.v0) / s.P), int((b + r - s.v0) / s.P) + 2; j0, j1 = int((a - r - s.u0) / s.P), int((a + r - s.u0) / s.P) + 2; i0, j0 = max(i0, 0), max(j0, 0); q = s.H[i0:i1, j0:j1]
            if q.size == 0: continue
            yy = s.v0 + np.arange(i0, i0 + q.shape[0]) * s.P - b; xx = s.u0 + np.arange(j0, j0 + q.shape[1]) * s.P - a; D = (yy[:, None] ** 2 + xx[None] ** 2) / r ** 2; np.maximum(q, h * min(1., r / .9) * np.clip(1 - D ** 1.6, 0, 1) ** .5, out=q)
        return s
    def plita(s, pts, h):
        """плоская выпуклая площадка с фаской."""
        from PIL import Image, ImageDraw
        im = Image.new('L', s.H.shape[::-1]); ImageDraw.Draw(im).polygon([((a - s.u0) / s.P, (b - s.v0) / s.P) for a, b in pts], fill=1); s.H = np.maximum(s.H, np.minimum(edt(np.array(im)) * s.P * 1.2, h).astype(np.float32)); return s
    def gotovo(s, vverh=.22 / .25, vniz=.24 / .25):
        """не круче: снизу растёт, сверху сходит плавно, полочек нет."""
        H = s.H; a, b = vverh * s.P, vniz * s.P
        for i in range(1, len(H)): H[i] = np.minimum(H[i], maximum_filter1d(H[i - 1], 3) + a)
        for i in range(len(H) - 2, -1, -1): H[i] = np.minimum(H[i], maximum_filter1d(H[i + 1], 3) + b)
        return s
    def __call__(s, u, v): return map_coordinates(s.H, [np.broadcast_to((np.asarray(v, float) - s.v0) / s.P, np.shape(u)), (np.asarray(u, float) - s.u0) / s.P], order=1, mode='constant')
def list_(x0, y0, x1, y1, w, k=.4):
    """листок: от (x0,y0) к (x1,y1), ширина w, самое широкое место на доле k."""
    a = np.array((x0, y0), float); d = np.array((x1, y1)) - a; n = np.array((-d[1], d[0])) / np.hypot(*d); t = np.linspace(0, 1, 24); b = np.where(t < k, np.sin(t / k * math.pi / 2), np.cos((t - k) / (1 - k) * math.pi / 2)) * w / 2; return np.vstack([a + d * t[:, None] + n * b[:, None], (a + d * t[:, None] - n * b[:, None])[::-1]])
def spir(cx, cy, r0, r1, a0, a1, n=60): a = np.radians(np.linspace(a0, a1, n)); r = np.linspace(r0, r1, n); return np.c_[cx + r * np.cos(a), cy + r * np.sin(a)]
def krug(cx, cy, r): return spir(cx, cy, r, r, 0, 360)
def plav(p, n=60):
    """гладкая кривая через точки."""
    p = np.array(p, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, d[-1], n); return np.c_[PCH(d, p[:, 0])(t), PCH(d, p[:, 1])(t)]
def zerk(p): p = np.array(p, float).copy(); p[:, 0] *= -1; return p
# ---------- кривые ----------
def rasst(p): return np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([p, p[:1]]), axis=0).T))]
def ravno(p, sh=.35, nach=None):
    """замкнутая кривая равным шагом, начало у точки nach."""
    if nach is not None: i = int(np.hypot(*(p - np.array(nach)).T).argmin()); p = np.roll(p, -i, axis=0)
    d = rasst(p); q = np.vstack([p, p[:1]]); n = max(12, int(d[-1] / sh)); t = np.arange(n) / n * d[-1]; return np.c_[np.interp(t, d, q[:, 0]), np.interp(t, d, q[:, 1])]
def norm(p): t = np.roll(p, -2, 0) - np.roll(p, 2, 0); t /= np.maximum(1e-9, np.hypot(*t.T))[:, None]; a = Polygon(p).exterior.is_ccw; return np.c_[t[:, 1], -t[:, 0]] * (1 if a else -1)
TT = np.linspace(0, PI2, 1440, endpoint=False)
def pol(r): return np.c_[r * np.cos(TT), r * np.sin(TT)]
def kus(g, m=.8): return [np.array(l.coords) for l in getattr(g, 'geoms', [g]) if l.geom_type in ('LineString', 'LinearRing') and l.length > m]
def poly(g): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .2]
def konc(g, n=99):
    """сплошная заливка кольцами внутрь."""
    O = []; k = 0
    while k < n:
        q = g.buffer(-W * (k + .5)); L = [r for p in poly(q) for r in [p.exterior, *p.interiors]]
        if not L: break
        O += [np.array(r.coords) for r in L if r.length > 1.]; k += 1
    return O
def shtrih(g, sh, a):
    """строчки: направление a град., шаг sh."""
    if g.is_empty: return []
    u, v = np.array((math.cos(math.radians(a)), math.sin(math.radians(a)))), np.array((-math.sin(math.radians(a)), math.cos(math.radians(a)))); O = []
    zv = []                                                             # соседние строчки соединять змейкой, без переездов
    for d in np.arange(-130 + (sh / 2), 130, sh):
        nz = []
        for q in kus(LineString([v * d - u * 180, v * d + u * 180]).intersection(g)):
            j = min(((np.hypot(*(c[-1] - e)), i, k) for i, c in enumerate(zv) for k, e in enumerate((q[0], q[-1]))), default=None, key=lambda a: a[0])
            if j and j[0] < 1.9 * sh + .3: c = zv.pop(j[1]); nz.append(np.vstack([c, q[::-1] if j[2] else q]))
            else: nz.append(q[::-1] if len(nz) % 2 else q)
        O += zv; zv = nz
    return O + zv
def krugi(g):
    """заливка дугами вокруг середины."""
    if g.is_empty: return []
    rm = max(np.hypot(*np.array(q.exterior.coords).T).max() for q in poly(g)) if poly(g) else 0; a = np.linspace(0, PI2, 361); return [np.array(q) for r in np.arange(W, rm + W, W) for q in kus(LineString(np.c_[r * np.cos(a), r * np.sin(a)]).intersection(g), 1.)]
def rz(RS, f, vys=11.7, zaz=.4): return MG.s_rezboi(RS, f, zaz, vys)
def pov(p, a): c, s = math.cos(a), math.sin(a); return p @ np.array([[c, s], [-s, c]])
# ---------- деталь ----------
class Detal:
    """kont(z) -> [(точки контура N×2)], relef(P, n, z) -> высота рисунка, plet(z) -> амплитуда зубцов."""
    H = 100.; dvoinaya = True; HM = .25; HMN = .12; GL = .9; niz_rs = None; niz_ug = 0.; dno66 = False; verh = None; vtul = False; provod = False; NP = 3; hole = 0.; KV = 1.2; ogr = True; NAR = .27; VN = .36; ZP = 1.8; RSD = 66.
    def plet(s, z): return s.GL * min(1., max(0., min(z - 1.5, s.H - 2.2 - z) / 2.))
    def relef(s, P, n, z): return np.zeros(len(P))
    def nach(s, p): return (0., 200.)
    def osnova(s, z): return s.kont(z)
    def sloi(s):
        Z = [.3]; h = .25; naruzhu, vnutr = s.NAR, s.VN
        def sdv(z):
            a, b = s.osnova(z), s.osnova(min(z + .25, s.H)); g = 0., 0.
            if len(a) != len(b): return g
            for p, q in zip(a, b):
                if len(p) != len(q): return g
                d = ((q - p) * norm(p)).sum(1) / .25; g = max(g[0], np.percentile(d, 99.5)), max(g[1], -np.percentile(d, .5))
            return g
        while Z[-1] < s.H - .05: z = Z[-1]; a, b = sdv(z); h = float(np.clip(min(naruzhu / max(a, 1e-3), vnutr / max(b, 1e-3), h + .02, s.HM), s.HMN, .3)); h = min(h, s.H - z) if s.H - z > .1 else h; Z.append(z + h)
        s.Z = np.array(Z); s.dh = np.diff(np.r_[0, Z]); s.sd = [0.] + [max(sdv(max(z - h / 2, 0))) * h for z, h in zip(s.Z[1:], s.dh[1:])]; s.Rp = None; return s.Z, s.dh
    def rel(s, P, n, z):
        """рисунок наружу растёт не больше 0,24 мм за слой: сравнение с прошлым слоем по углу."""
        R = s.relef(P, n, z)
        if not s.dvoinaya: R = 1.1 * np.tanh(R / .9)                     # абажур: рисунок 1,1 мм — три нити вплотную, без щелей
        if not s.ogr: return R
        a = np.arctan2(P[:, 1], P[:, 0])
        if s.Rp is not None: R = np.minimum(R, np.interp(a, *s.Rp, period=PI2) + .24)
        o = np.argsort(a); s.Rp = a[o], maximum_filter1d(R[o], 3, mode='wrap'); return R
    def linii(s, z, h):
        """нити стенки в слое: [(точки, ширины)], и контур для внутренностей."""
        O = []; S = []
        for p in s.kont(z):
            S.append(Polygon(p)); p = ravno(p, .35, s.nach(p)); n = norm(p); R = s.rel(p, n, z); gl = s.plet(z); d = rasst(p); L = d[-1]; m = max(3, int(round(L / 4.4))); f = d[:-1] / L * m; sm = float(np.clip(2.1 * math.cos(math.pi * z / s.ZP), -1, 1))     # зубцы меняют сторону плавно, за 3–4 слоя
            k = np.clip(1 - R / 1., 0, 1); q = R + k * (-gl / 2 + gl / 2 * sm * np.clip(1.35 * np.cos(PI2 * f), -1, 1)); w = np.full(len(p), W); z2 = lambda a: np.vstack([a, a[:1]])
            if s.dvoinaya:
                for j in (1, 0): O.append((z2(p + n * (q - .225 - .43 * j)[:, None]), np.r_[w, W]))
                continue
            M = R > .7
            if M.all():
                np_ = max(3, int(round(R.max() / .52)) + 1); [O.append((z2(p + n * (R * (j / (np_ - 1)) - .225)[:, None]), np.r_[w, W])) for j in range(np_)]
                continue
            if M.any(): i = int(np.flatnonzero(~M & np.roll(M, 1))[0]); p, n, R, q, M = [np.roll(a, -i, axis=0) for a in (p, n, R, q, M)]
            X = []; V = []; i = 0; N = len(p)
            while i < N:
                j = i
                while j < N and M[j] == M[i]: j += 1
                if not M[i]: X.append(p[i:j] + n[i:j] * (q[i:j] - .225)[:, None]); V.append(w[i:j])
                elif j - i < 3: X.append(p[i:j] + n[i:j] * (R[i:j] - .225)[:, None]); V.append(w[i:j])
                else:
                    np_ = 3
                    for u in range(np_):
                        r = R[i:j]; o_ = r * (1 - u / (np_ - 1)); v = w[i:j]
                        if getattr(s, 'myag', False): g = np.clip((r - .7) / .35, 0, 1); o_ = o_ * g + .21 * (2 - u) * (1 - g); v = v * g + .3 * (1 - g)      # начало рельефа: три узкие нити рядом у прошлой, а не сразу на всю толщину
                        a = p[i:j] + n[i:j] * (r - o_ - .225)[:, None]; X.append(a[::-1] if u % 2 else a); V.append(v[::-1] if u % 2 else v)
                i = j
            X = np.vstack(X); V = np.concatenate(V); O.append((z2(X), np.r_[V, V[:1]]))
        return O, unary_union(S)
    def polosti(s):
        """пустота внутри сверху вниз: сужается вверх не положе KV мм на мм."""
        n = len(s.Z); s.Sv = []; s.Tp = Polygon()
        for z, h in zip(s.Z, s.dh):
            z = z - h / 2; Q = []
            for p in s.kont(min(z, s.H)):
                if s.dvoinaya:                                            # настоящая внутренняя нить: с рёбрами рисунка
                    p = ravno(p, .5, s.nach(p)); m_ = norm(p); r = s.relef(p, m_, z); p = p + m_ * (r - np.clip(1 - r, 0, 1) * s.plet(z) - .82)[:, None]
                q = Polygon(p).buffer(0); Q.append(q if s.dvoinaya else q.buffer(-s.GL - .5))
            s.Sv.append(unary_union(Q).buffer(-.3).buffer(.3))
        V = [None] * n; dy = Point(0, 0).buffer(s.hole, 48) if s.hole else Point(0, 0).buffer(.01)
        cur = dy if s.verh else s.Sv[-1]
        for i in range(n - 1, -1, -1): cur = unary_union([cur.buffer(s.KV * s.dh[i], 12), dy]).intersection(s.Sv[i]).simplify(.03); V[i] = cur
        if s.dno66:                                                      # свод не должен заходить в резьбу крышки
            i = int(np.searchsorted(s.Z, 7.4)); r = min(np.hypot(*np.array(q.exterior.coords).T).min() for q in poly(V[i])); print('пустота над крышкой: r %.1f (надо от %.1f)' % (r, s.RSD + .5))
        s.V = V
    def vnutri(s, i, z, h):
        O = []; S = s.Sv[i]
        if s.dvoinaya and not (s.dno66 and z < 7.2):
            C = S.difference(s.V[i].buffer(.02))
            C = unary_union([q for q in poly(C.buffer(-.15).buffer(.15)) if q.area > 1.5]) if not C.is_empty else C
            if not C.is_empty:
                j = int(np.searchsorted(s.Z, s.Z[i] + 1.05)); up = s.Sv[j] if j < len(s.Z) else (Point(0, 0).buffer(.01) if s.verh else None); T = C.difference(up.buffer(.25)) if up is not None else Polygon(); D = C.buffer(.25)
                for a in (.24, .68):
                    for v in poly(s.V[i].buffer(a)): O += kus(LineString(v.exterior.coords).intersection(D), 1.2)
                R = C.difference(s.V[i].buffer(.85)).buffer(.2)
                if T.area > 1.:                                          # потолок: первый слой кругами, поперёк лучей
                    T = T.buffer(.3).intersection(R); nov = T if i % 2 == 1 else T.difference(s.Tp.buffer(.3)).buffer(.3).intersection(T); O += krugi(nov); O += shtrih(T.difference(nov), W, 45 + 90 * (i % 2)); R = R.difference(T); s.Tp = T
                else: s.Tp = Polygon()
                O += s.luchi(R)
        if s.niz_rs and z < 12.6: O += s.gnezdo(z, S, s.niz_rs, 12.6, s.niz_ug, .4)
        if s.dno66 and z < 7.2: O += s.gnezdo(z, S, s.RSD, 7.2, 0., .45)
        if s.vtul and z < 11.6:
            O += [np.vstack([p[1], p[1][:1]]) for p in rezba.vtulka(z, 4 if z > 3.3 else 2)]
            if z < 3.3:
                d = Polygon(rezba._p(rezba.gnezdo(z) + .9)); c = Point(0, 0); from shapely import affinity as af; b = unary_union([c.buffer(22., 64)] + [af.rotate(box(0, -3.6, 128, 3.6), 90 + 120 * j, origin=(0, 0)) for j in range(3)]).intersection(S.buffer(s.GL + .5 + .3)).difference(d); O += konc(b, 12)
        return O
    def luchi(s, K):
        """рёбрышки лучами от центра, одни и те же на всех слоях: через 4,6 мм у края, ближе к середине через одно."""
        if not hasattr(s, 'nl'): rm = max(np.hypot(*q.T).max() for z in s.Z[::8] for q in s.kont(z)); s.nl = 2 * int(PI2 * rm / 9.2); s.rl = rm * .52
        O = []
        for i in range(s.nl):
            a = PI2 * (i + .5) / s.nl; c, q = math.cos(a), math.sin(a); r0 = s.rl if i % 2 else s.rl * .5 if i % 4 else 3.; O += [g[::-1] if i % 2 else g for g in kus(LineString([(r0 * c, r0 * q), (130 * c, 130 * q)]).intersection(K), .9)]
        return O
    def gnezdo(s, z, S, RS, vys, ug, zaz):
        """гнездо резьбы и его связь со стенкой: у стола сплошь, выше рёбрышки."""
        O = [pov(np.vstack([p[1], p[1][:1]]), ug) for p in rz(RS, lambda: rezba.vtulka(z, 3), 11.7, zaz)]; r = RS + zaz + .6 + 1.35; K = S.buffer(.3).difference(Polygon(O[-1]).buffer(.2))
        if K.is_empty: return O
        if z < 1.3: return O + konc(K, 60)
        return O + s.luchi(K)
    def sverhu(s): return []
    def rv(s, i):
        z = s.Z[i]
        return s.RSD + (2.2 if z < 7.2 else .5)
def gorlo(rs, Hn, r0=7.6):
    """горлышко под абажур: ножка rs, раструб 45 град., резьба RS 18,3, чашка патрона E14."""
    R = [];
    for z in np.arange(.15, Hn, .3): ro = max(rs, 20.4 - (Hn - .15 - z)); ri = max(r0, ro - 4.9); n = max(3, int(round((ro - ri) / W))); R.append((.3, [MG.kol(ro - (j + .5) * (ro - ri) / n) for j in range(n)] + (MG.usy(z - Hn + 1.) if z > Hn - 1. else [])))
    for z in np.arange(.15, rezba.VYS + 8, .3): R.append((.3, ([np.vstack([q[1], q[1][:1]]) for q in rezba.vorot(z, 15.4, lambda g, n: [])] + [MG.kol(MG.RT + .22 + W * j) for j in range(2)] if z < rezba.VYS else chashka(z)) + MG.usy(z + 1.)))
    return R
def chashka(z):
    """кольца чашки над резьбой: наружу не больше 0,3 мм за слой от верхнего витка."""
    b = Polygon(rezba._p(rezba.narezka(rezba.VYS - .15))).buffer(.3 * (1 + round((z - rezba.VYS) / .3))); O = []
    for j in range(4): O += [np.array(l.coords) for q in poly(Point(0, 0).buffer(MG.RT + .22 + W * j, 90).intersection(b.buffer(-.225 - W * (3 - j)))) for l in [q.exterior]]
    return O
def vint(RS):
    """резьба подставки под корпус."""
    return [(.3, [np.vstack([p[1], p[1][:1]]) for p in rz(RS, lambda: rezba.vorot(z, 1., lambda g, n: []))]) for z in np.arange(.15, 11.7, .3)]
def pechat(s, fn, slot, imya, v0=48.):
    o = E.Out(); o.w = W; s.sloi(); s.polosti(); ves = {}; top = 0.
    L = [(float(z), float(h), i) for i, (z, h) in enumerate(zip(s.Z, s.dh))]; top = L[-1][0]
    for h, O in s.sverhu(): top += h; L.append((top, h, O))
    def put(p, w, v, h):
        P = p + C0
        if math.hypot(P[0, 0] - o.x, P[0, 1] - o.y) > .6 or abs(o.z - o.zl) > 1e-6: o.go([tuple(P[0])])
        else: o.ext(*P[0], h / E.H, v, w)                                # сперва довести до начала нити, иначе вся она ложится наискось
        for x, y in np.array(LineString(P).simplify(.012, preserve_topology=False).coords)[1:]: o.ext(x, y, h / E.H, v, w)
    for k, (zv, h, q) in enumerate(L):
        o.layer(zv); o.blow(0 if k == 0 else 100 if k < 3 else 230 if h < .2 else 200); G = []; z = zv - h / 2
        if isinstance(q, int): G, _ = s.linii(z, h); G = [g[0] for g in G]; wl = float(np.clip(s.sd[q] + .26, W, .62)); D = s.vnutri(q, z, h)
        else: D = q; wl = W
        if s.provod and z < 8.2:                                         # вырез под провод сзади, свод 45 град.
            hw = 4.2 if z < 4. else 4.2 - (z - 4.)
            if hw > .1: B = box(-hw, 20, hw, 128); G = [a for g in G for a in kus(LineString(g).difference(B))]; D = [a for g in D for a in kus(LineString(g).difference(B.buffer(.3)))] + ([a for c in (-1, 1) for a in kus(LineString([(c * (hw + .22), s.RSD - 6), (c * (hw + .22), 128)]).intersection(s.Sv[q].difference(Point(0, 0).buffer(s.rv(q)))), 1.)] if isinstance(q, int) else [])
        l = sum(np.hypot(*np.diff(p, axis=0).T).sum() for p in G + D); v = 20. if k == 0 else 35. if h < .18 else v0; v = max(9., min(v, l / 9.)); a = o.vol; D = list(D)
        while D:
            e = np.array([(p[0], p[-1]) for p in D]) + C0; j, t = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); p = D.pop(j); put(p[::-1] if t else p, W, min(v, 45.), h)
        ves['внутри'] = ves.get('внутри', 0) + o.vol - a; a = o.vol
        G = list(G)
        while G:
            e = np.array([p[0] for p in G]) + C0; j = int(np.hypot(e[:, 0] - o.x, e[:, 1] - o.y).argmin()); put(G.pop(j), wl, min(v, 9. / (wl * h)) if wl > W else v, h)
        ves['стенка'] = ves.get('стенка', 0) + o.vol - a
    MG.itog(o, fn, imya, slot - 1, {slot - 1: o.vol}, [], ves)
