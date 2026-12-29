"""Лампа «Мукарнас», файлы печати: python3 gen.py niz|korpus|kupol выход.gcode слот [вид: npy]
Стенка — одна непрерывная нить на слой: зубцы звёздного плетения, у каждого ребра пять проходов туда-обратно, поэтому переездов поперёк складок нет.
Резьба (lampy_4/rezba.py): низ -> корпус RS 20, корпус -> абажур RS 18,3. Патрон E14 26–30 мм стоит в чашке над ножкой, провод через ножку и вырез сзади у стола."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv; sys.argv = ['x', 'y', 'pla']; sys.path[:0] = [HERE, HERE + '/../lampy_4', HERE + '/../../6_figurki_dekor/elka_niti']
import gen_elka as E; E.T0, E.BED, E.PA, E.MAT, E.RO, E.QM = 220, 60, '0.025', 'PLA', 1.24, 7.
import model2 as M2, rezba; from shapely.geometry import Polygon, Point, LineString, box
PI2 = 2 * math.pi; W = .45; C0 = 128.; RN = 20.; HS = 14.; RT = 15.5
T_ = np.linspace(0, PI2, 361); kol = lambda r: np.c_[r * np.cos(T_), r * np.sin(T_)]
class St(M2.Chast):
    def __init__(s, n):
        super().__init__(n); s.kr2 = [s.H] if n == 'niz' else []; s.a0 = math.pi / 2; r0 = s.r
    def sloi(s):
        Z, H = super().sloi()
        if s.n != 'korpus': return Z, H
        a = s.H - 14.5; q = [z for z in Z if z < a]; b = [(z, h) for z, h in zip(Z, H) if z >= a]; z = q[-1]                  # под потолком плеч слой не толще 0,2
        while z < s.H - .05: h = min(.2, next((h for u, h in b if u >= z), .2), max(.12, s.H - z)); z += h; q.append(z)
        return np.array(q), np.diff(np.r_[0, q])
    def zatuh(s, z): return min([1.] + [abs(z - e) / 6.5 for e in s.kr2])
    def baza(s, th, z): r = float(s.r(z)); return r - (r - super().baza(th, z)) * s.zatuh(z)
    def zub(s, t, z):
        r = float(s.r(z)); g = abs(float(s.r(z + .1) - s.r(z - .1)) / .2); GL = min(4., max(2., 1.6 * g)); m = max(1, int(round(PI2 * r / s.N / 4.4))); f = t / PI2 * s.N * m; zn = 1. - 2 * (int(z / 1.8) % 2)
        if g > .55: u = (z / 3.6) % 1; K = max(1., .8 / (1.11 * GL * min(.3, max(.12, .45 / g)))); zn = float(np.clip((1 - 4 * abs(u - .5)) * -K, -1, 1))      # на пологом зубцы переходят плавно, слой за слоем, петли не висят
        return s.baza(t, z) - GL / 2 + GL / 2 * zn * np.clip(1.35 * np.cos(PI2 * f), -1, 1), GL
    def vnutr(s, z): t = np.linspace(0, PI2, 720, endpoint=False); q, GL = s.zub(t, z); q = s.baza(t, z) - GL + .3; return Polygon(np.c_[q * np.cos(t), q * np.sin(t)]).buffer(0)
    def stena(s, z):
        """линия (точки, ширины) вдоль всей стенки."""
        r = float(s.r(z)); sh = PI2 * r / s.N; wr = max(.8, min(2., .3 * sh)); n = int(PI2 * r / .35); th = np.arange(n) / n * PI2; d = s.d(th, z); m = d < wr; kr = min([abs(z - x) for y in s.po for x in y[:2]] + [abs(z - e) for e in s.kr2]); hr = 3. * min(1., .35 + kr / 5.) * min(1., wr / 1.4)
        e = hr * np.sqrt(np.clip(1 - (d / wr) ** 2, 0, 1)); I = 1.8
        k = np.flatnonzero(m & ~np.roll(m, 1)); L = []
        if not m.any(): k = []
        if len(k):                                                       # просвет уже 1,6 мм закрыть
            for a in np.flatnonzero(~m & np.roll(m, 1)):
                j = 0
                while not m[(a + j) % n] and j < 8: j += 1
                if j * .35 < 1.6 and m[(a + j) % n]: m[(a + np.arange(j)) % n] = True
            k = np.flatnonzero(m & ~np.roll(m, 1))
        def pyat(i):
            t = th[i % n]; T = I + e[i % n]; tol = np.clip((T - 2.25) / .3, 0, 1); o = []; w = np.maximum(.3, np.minimum(W, T / 5))
            for j in range(5): rav = T * (j + .5) / 5; pl = np.where(j < 2, .225 + .45 * j, T - .225 - .45 * (4 - j)); q = r - I + rav * (1 - tol) + pl * tol; p = np.c_[q * np.cos(t), q * np.sin(t)]; o.append((p, w))
            return o
        if not len(k):
            if m.all(): return [(np.vstack([p, p[:1]]), np.r_[w, w[:1]]) for p, w in pyat(np.arange(n))]
            t = np.linspace(s.a0, s.a0 + PI2, 2 * n); q, _ = s.zub(t, z); return [(np.c_[q * np.cos(t), q * np.sin(t)], np.full(len(t), W))]
        g0 = [(np.angle(np.exp(1j * (th[a] - s.a0 - .5 * wr / r))) , a) for a in k]; a = min(g0, key=lambda q: abs(q[0]))[1]      # начало у того же ребра, что в прошлом слое
        s.a0 = th[a] - .5 * wr / r; i = a; P = []; Q = []
        while i < a + n:
            j = i
            while m[j % n] and j < i + n: j += 1
            for u, (p, w) in enumerate(pyat(np.arange(i, j))): P.append(p[::-1] if u % 2 else p); Q.append(w[::-1] if u % 2 else w)
            b = j
            while not m[b % n] and b < a + n: b += 1
            if b > j + 1: t = np.arange(j + 1, b) / n * PI2; q, _ = s.zub(t, z); P.append(np.c_[q * np.cos(t), q * np.sin(t)]); Q.append(np.full(len(t), W))
            i = b
        return [(np.vstack(P), np.concatenate(Q))]
    def kaima(s, z, k):
        """гладкий пояс: внутри зубцы, снаружи три кольца, между ними распорка."""
        r = float(s.r(z)); p = s.poyas(z); t = (z - p[0]) / (p[1] - p[0]); th = np.linspace(0, PI2, int(PI2 * r / .4)); niz = 9. if p[0] == 0 else z - p[0]; mx = 2.4 if p[2] else 3.2 if s.n == 'kupol' else 3.9; B = min(mx, niz * .95, (p[1] - z) * 1.15)
        if s.n == 'niz' and t > .62: B = min(B, 2.6)
        q = r + .42 + max(0., B - .7 * max(0., 1 - min(niz, p[1] - z) / 1.5) ** 2) * np.ones(len(th))
        if p[2]: a = th * 9; kk = min(1., (p[1] - z) / 2.); q = np.maximum(r + .42, q + kk * (2.1 * np.maximum(np.abs(np.sin(a + 2.6 * t)), np.abs(np.sin(a - 2.6 * t))) - 1.5))
        L = lambda q: (np.c_[q * np.cos(th), q * np.sin(th)], np.full(len(th), W)); z_, _ = s.zub(th, z); O = [L(z_)]
        if p[0] == 0 and k < 3: n = int((q.max() - r + 2) / W); return [L(r - 2 + (q - r + 2) * (j + .5) / n) for j in range(n)]
        n = max(1, min(3, int((q.min() - r) / W))); zaz = q - (n - 1) * W - r
        if zaz.max() > .75: f = th * int(r * 1.1); u = .5 + .5 * np.clip(1.3 * np.cos(f), -1, 1); O.append(L(r + .36 + np.maximum(0., zaz - .72) * u))
        return O + [L(q - W * j) for j in range(n)[::-1]]
def kus(g): return [np.array(l.coords) for l in getattr(g, 'geoms', [g]) if l.geom_type in ('LineString', 'LinearRing') and l.length > .8]
def dob(s, z, k):
    """внутренности: резьбы, полки, ножка, спицы."""
    O = []; r = float(s.r(min(z, s.H)))
    if s.n == 'niz' and s.H - 7.5 < z < s.H: b = 18.4 + max(0., s.H - .9 - z); O += [kol(q) for q in np.arange(b, r - 2.3, W)]; O += [kol(q) for q in np.arange(r - 2.3 + .2, r, W)] if False else []
    if s.n == 'korpus':
        if z < 12.9:
            rs = rezba.RS; rezba.RS = RN; O += [q[1] for q in rezba.vtulka(z, 4)]; rezba.RS = rs; O = [np.vstack([p, p[:1]]) for p in O]; a = rezba.gnezdo(z) if False else None; o4 = np.hypot(*O[3].T); fi = np.arctan2(O[3][:, 1], O[3][:, 0]); O += [np.c_[q * np.cos(fi), q * np.sin(fi)] for u in range(1, 6) for q in [o4 + (r - 2.05 - o4) * u / 6.]]
        h = s.H - z
        if 0 < h < 15:
            c = 9.38 + 1.7 * max(0., h - .9); O += [kol(c + j * W) for j in range(4)]
            if h > .9: O += [np.c_[np.linspace(c + 1.65, r, 20) * math.cos(a), np.linspace(c + 1.65, r, 20) * math.sin(a)][::1 if j % 2 else -1] for j, a in enumerate(np.arange(30) / 30 * PI2)]
            else: O += [kol(q) for q in np.arange(c + 4 * W, r - 1.6, W)]
    if s.n == 'kupol' and z < 11.6: import gen_abazhur as ga; ga.R0 = 122.2; O += [np.vstack([q[1], q[1][:1]]) for q in ga.plan(k) if np.hypot(*q[1].T).min() < 115.]
    if s.n == 'kupol' or (s.n == 'korpus' and 0 < s.H - z < 15): g = s.vnutr(z).buffer(.35); O = [q for p in O for q in ([p] if np.hypot(*p.T).max() < 60 and s.n == 'kupol' else kus(LineString(p).intersection(g)))]
    return O
def sverh(s):
    """выше стенки: у низа резьба, у корпуса ножка, раструб, резьба и чашка."""
    R = []
    if s.n == 'niz':
        rezba.RS = RN
        for z in np.arange(.15, rezba.VYS, .3): R.append((.3, [np.vstack([q[1], q[1][:1]]) for q in rezba.vorot(z, 17.8, lambda g, n: [])])); 
        rezba.RS = 18.3
    if s.n == 'korpus':
        for z in np.arange(.15, HS, .3): ro = 9.6 + max(0., z - (HS - 10.8)); ri = max(7.6, ro - 4.9); n = int(round((ro - ri) / W)); R.append((.3, [kol(ro - (j + .5) * (ro - ri) / n) for j in range(n)] + (usy(z - HS + 1.) if z > HS - 1. else [])))
        for z in np.arange(.15, rezba.VYS + 8, .3): R.append((.3, ([np.vstack([q[1], q[1][:1]]) for q in rezba.vorot(z, 15.4, lambda g, n: [])] + [kol(RT + .22 + W * j) for j in range(2)] if z < rezba.VYS else [kol(RT + .22 + W * j) for j in range(4)]) + usy(z + 1.)))
    return R
def usy(h):
    e = 12.6 + 2.35 * max(0., 1 - h / 5.) + max(0., h - 18.) * .85; a = np.linspace(0, 1, 14); O = []
    for q in range(6): u = np.radians(60 * q + 30 + 38 * a); rr = RT + .1 + (e - RT - .1) * np.sin(a * math.pi / 2); O.append(np.c_[rr * np.cos(u), rr * np.sin(u)])
    return O
def main(n, fn, slot):
    s = St(n); Z, H = s.sloi(); o = E.Out(); o.w = W; V0 = 48.; H_ = s.H; zt = 0.; ves = {}
    def put(p, w, v, h):
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; i = 0; P = p + C0
        if math.hypot(P[0, 0] - o.x, P[0, 1] - o.y) > .9 or abs(o.z - o.zl) > 1e-6: o.go([tuple(P[0])])
        q = LineString(P).simplify(.012, preserve_topology=False); c = np.array(q.coords); I = [0]                       # упрощение без потери ширины
        j = 0
        for u in c[1:]:
            while j < len(P) - 1 and (P[j + 1] != u).any(): j += 1
            j += 1; I.append(min(j, len(P) - 1))
        for a, b in zip(I, I[1:]): o.ext(P[b, 0], P[b, 1], h / E.H, v, float(np.mean(w[a:b + 1])))
    sl = [(float(z), float(h), None) for z, h in zip(Z, H)]; top = sl[-1][0]
    for h, L in sverh(s): top += h; sl.append((top, h, L))
    for k, (zv, h, L) in enumerate(sl):
        z = min(zv - h / 2, H_ - .02) if L is None else zv - h / 2; o.layer(zv); t0 = o.t; o.blow(0 if k == 0 else 100 if k < 3 else 230 if h < .2 else 200); G = []
        if L is None:
            G = [(p, w) for p, w in (s.kaima(z, k) if s.poyas(z) else s.stena(z))]
            D = dob(s, z, k)
        else: D = L
        if n == 'niz' and z < 8.2:                                      # вырез под провод сзади, свод 45 град.
            hw = 4.2 if z < 4. else 4.2 - (z - 4.) * 1.0
            if hw > .1: v = box(-hw, 20, hw, 100); G = [(q, np.full(len(q), W)) for p, _ in G for q in kus(LineString(p).difference(v))]
        l = sum(np.hypot(*np.diff(p, axis=0).T).sum() for p in [g[0] for g in G] + D); v = 20. if k == 0 else 35. if h < .2 else V0; v = max(9., min(v, l / 9.))
        v0 = o.vol; part = [(p, np.full(len(p), W)) for p in D]
        while part:
            e = np.array([(q[0][0], q[0][-1]) for q in part]) + C0; j, t = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); p, w = part.pop(j); put(p[::-1] if t else p, w, min(v, 40.) if len(p) > 20 else min(v, 25.), h)
        ves['внутри'] = ves.get('внутри', 0) + o.vol - v0; v0 = o.vol
        for p, w in G: put(p, w, v, h)
        ves['стенка'] = ves.get('стенка', 0) + o.vol - v0
    g, sec = E.write(o, fn, slot, o.zl); t = open(fn).read().replace('string star tree (elka)', 'muqarnas lamp ' + n); open(fn, 'w').write(t); sys.path.insert(0, HERE + '/../../8_idei_dizain/barashek'); sys.argv = ['x']
    import vremya; T, tc = vremya.est(fn); q = sum(T.values()) + 60; h_ = '%dh %dm %ds' % (q // 3600, q % 3600 // 60, q % 60); import re; t = re.sub(r'(estimated printing time \(normal mode\) = ).*', r'\g<1>' + h_, t); open(fn, 'w').write(t)
    print('%s: верх %.1f мм, слоёв %d, %.0f г (%s), %d ч %02d мин, %.0f МБ' % (n, o.zl, o.nl, g, ', '.join('%s %.0f' % (a, b / 1000 * 1.24) for a, b in ves.items()), q // 3600, q % 3600 // 60, os.path.getsize(fn) / 1e6))
if __name__ == '__main__': main(A[1], A[2], int(A[3]))
