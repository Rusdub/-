"""Лампа «Мукарнас», файлы печати: python3 gen.py niz|korpus|kupol выход.gcode слот_плетения слот_поясов; python3 gen.py dno выход.gcode слот
Пояса, кромки и ножка — вторым цветом целыми слоями: смен всего 1–4, башни нет, головка разгоняется на скрытом внутреннем кольце.
dno — крышка снизу, закручивается в подставку (RS 66)
Стенка — одна непрерывная нить на слой: зубцы звёздного плетения, у каждого ребра пять проходов туда-обратно, поэтому переездов поперёк складок нет.
Резьба (lampy_4/rezba.py): низ -> корпус RS 20, корпус -> абажур RS 18,3. Патрон E14 26–30 мм стоит в чашке над ножкой, провод через ножку и вырез сзади у стола."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv; sys.argv = ['x', 'y', 'pla']; sys.path[:0] = [HERE, HERE + '/../lampy_4', HERE + '/../../6_figurki_dekor/elka_niti']
import gen_elka as E; E.T0, E.BED, E.PA, E.MAT, E.RO, E.QM = 220, 60, '0.025', 'PLA', 1.24, 7.
import model2 as M2, rezba; from shapely.geometry import Polygon, Point, LineString, box
PI2 = 2 * math.pi; W = .45; C0 = 128.; RN = 20.; RD, VD = 66., 6.6; HS = 14.; RT = 15.5
SVET = 'svet' in A; A = [q for q in A if q != 'svet']      # svet — абажур с просветами: мелкие ромбы вдоль рёбер, тонкий пояс, один цвет (просьба владельца 31.12.2026)
MD, FD = 5, .46                                             # просветов по стороне ромба, доля просвета
T_ = np.linspace(0, PI2, 361); kol = lambda r: np.c_[r * np.cos(T_), r * np.sin(T_)]
class St(M2.Chast):
    def __init__(s, n):
        super().__init__(n); s.NP = 5 if n == 'niz' else 1; s.kr2 = [s.H] if n == 'niz' else []; s.a0 = math.pi / 2; r0 = s.r
    def sloi(s):
        Z, H = super().sloi()
        if s.n != 'korpus': return Z, H
        a = s.H - 25.; q = [z for z in Z if z < a]; b = [(z, h) for z, h in zip(Z, H) if z >= a]; z = q[-1]                  # под потолком плеч слой не толще 0,2
        while z < s.H - .05: h = min(.13 if z < s.H - .9 else .2, next((h for u, h in b if u >= z), .2), max(.12, s.H - z)); z += h; q.append(z)
        return np.array(q), np.diff(np.r_[0, q])
    def zatuh(s, z): return min([1.] + [abs(z - e) / 6.5 for e in s.kr2])
    def baza(s, th, z): r = float(s.r(z)); return r - (r - super().baza(th, z)) * s.zatuh(z)
    def zub(s, t, z):
        r = float(s.r(z)); g = abs(float(s.r(z + .1) - s.r(z - .1)) / .2); GL = min(s.GX, max(2., 1.6 * g)); m = max(1, int(round(PI2 * r / s.N / 4.4))); f = t / PI2 * s.N * m
        h = s.h; dd = [s.sdvig(t, min(max(z + q, .3), s.H - .3)) * 1. for q in (-1.5, 0, 1.5)]; ds = np.max(dd, 0); gl = ds / h; g = max(abs(float(s.r(z + q + .1) - s.r(z + q - .1)) / .2) * 1. for q in (-1.5, 0, 1.5)); v = (z / 3.6 - .25) % 1; tri = -(1 - 4 * abs(v - .5))      # на пологом зубцы переходят плавно: ход зубца и уход стенки вместе не больше 0,40 мм за слой
        K = np.clip(.30 - ds, .02, .22) / (1.11 * 1.35 * GL / 2 * h); K = K if SVET else K if g > .72 else np.exp(np.log(np.maximum(K, .05)) * max(0., (g - .5) / .22) + math.log(40.) * min(1., (.72 - g) / .22)); zn = np.clip(tri * K, -1, 1)      # на крутом боку — обычные зубцы звёздного плетения
        return s.baza(t, z) - GL / 2 + GL / 2 * zn * np.clip(1.35 * np.cos(PI2 * f), -1, 1), GL
    h = .2; NP = 5; GX = 4.
    def sdvig(s, t, z): a, b = min(z + s.h / 2, s.H - .02), max(z - s.h / 2, .01); return np.abs(s.baza(t, a) - s.baza(t, b))
    def shir(s, t, z):
        """где нить уходит от нижней, она шире, чтобы легла на неё; рывок зубца (больше 0,8) идёт мостиком обычной ширины."""
        u = np.abs(s.zub(t, z)[0] - s.zub(t, max(z - s.h, .05))[0]); return np.where(u > .8, .5, np.clip(.45 + .75 * (u - .12), .45, .66))
    def okna(s, p, w, z):
        """режет нить просветами: ромбики между линиями, параллельными рёбрам; верх сходится углом, мостиков нет."""
        r = float(s.r(z)); f = FD * min(1., max(0., (z - s.po[0][1] - 3.) / 3.), max(0., (s.H * .80 - z) / 6.)); sh = PI2 * r / s.N
        if f / MD * 2 * sh < 1.2: return [(p, w)]
        x = np.arctan2(p[:, 1], p[:, 0]) / PI2 * s.N; c = M2.volna(s.V(z), s.pr); m = np.ones(len(p), bool)
        for k in (0, 1): q = (x - k - (c if k == 0 else -c)) / 2; q = q - np.floor(q); u = q * MD; m &= (np.abs(u - np.floor(u) - .5) < f / 2) & (np.abs(q - .5) < 1.5 / MD)      # у самых рёбер просветов нет: 9 в середине каждого ромба
        i = np.flatnonzero(~m); return [(p[q], w[q]) for q in np.split(i, np.flatnonzero(np.diff(i) > 1) + 1) if len(q) > 3]
    def niz_p(s, z): return z <= s.po[0][1]
    def vglub(s, z):
        """тонкий нижний пояс: к верху утолщается внутрь под 45 град. до настоящей стенки над ним."""
        e = s.po[0][1]; g = e + .15; h_, s.h = s.h, .22; m = float(s.r(e) - s.zub(np.linspace(0, PI2, 720), g)[0].min()); s.h = h_; return max(.03, m + .15 - max(0., e - z))
    def vnutr(s, z): t = np.linspace(0, PI2, 720, endpoint=False); q, GL = s.zub(t, z); q = (float(s.r(z)) - s.vglub(z) - .40 if SVET and s.niz_p(z) else q - .5) * np.ones(len(t)) if SVET else s.baza(t, z) - GL + .3; return Polygon(np.c_[q * np.cos(t), q * np.sin(t)]).buffer(0)
    def stena(s, z):
        """линия (точки, ширины) вдоль всей стенки."""
        NP = 5 if s.n == 'korpus' and z > 115 else s.NP      # плечи над средним поясом пологие и держат потолок: там рёбра плотные, полые только у чаши
        r = float(s.r(z)); sh = PI2 * r / s.N; wr = max(.8, min(2., .3 * sh)); n = int(PI2 * r / .35); th = np.arange(n) / n * PI2; d = s.d(th, z); m = d < wr; kr = min([abs(z - x) for y in s.po for x in y[:2]] + [abs(z - e) for e in s.kr2]); hr = 3. * min(1., .35 + kr / 5.) * min(1., wr / 1.4)
        e = hr * np.sqrt(np.clip(1 - (d / wr) ** 2, 0, 1)); I = 1.8
        k = np.flatnonzero(m & ~np.roll(m, 1)); L = []
        if not m.any(): k = []
        if len(k) and NP > 1:                                          # просвет уже 1,6 мм закрыть; у полых рёбер нельзя: нить повисла бы над впадиной
            for a in np.flatnonzero(~m & np.roll(m, 1)):
                j = 0
                while not m[(a + j) % n] and j < 8: j += 1
                if j * .35 < 1.6 and m[(a + j) % n]: m[(a + np.arange(j)) % n] = True
            k = np.flatnonzero(m & ~np.roll(m, 1))
        def pyat(i):
            t = th[i % n]; T = I + e[i % n]; tol = np.clip((T - .45 * NP) / .3, 0, 1); o = []; w = np.maximum(.3, np.minimum(W, T / NP)) * (1 + np.clip(1.6 * (s.sdvig(t, z) - .2), 0, .3))
            if NP == 1: q = r - I + T - .225; return [(np.c_[q * np.cos(t), q * np.sin(t)], np.clip(.45 + .75 * (s.sdvig(t, z) - .12), .45, .66))]      # лёгкое ребро: одна нить по гребню, внутри пусто
            iz = (NP - 1) // 2                                          # сколько проходов прижато к изнанке, остальные к лицу
            for j in range(NP): rav = T * (j + .5) / NP; pl = np.where(j < iz, .225 + .45 * j, T - .225 - .45 * (NP - 1 - j)); q = r - I + rav * (1 - tol) + pl * tol; p = np.c_[q * np.cos(t), q * np.sin(t)]; o.append((p, w))
            return o
        if not len(k):
            if m.all(): return [(np.vstack([p, p[:1]]), np.r_[w, w[:1]]) for p, w in pyat(np.arange(n))]
            t = np.linspace(s.a0, s.a0 + PI2, 2 * n); q, _ = s.zub(t, z); return [(np.c_[q * np.cos(t), q * np.sin(t)], s.shir(t, z))]
        g0 = [(np.angle(np.exp(1j * (th[a] - s.a0 - .5 * wr / r))) , a) for a in k]; a = min(g0, key=lambda q: abs(q[0]))[1]      # начало у того же ребра, что в прошлом слое
        s.a0 = th[a] - .5 * wr / r; i = a; P = []; Q = []
        while i < a + n:
            j = i
            while m[j % n] and j < i + n: j += 1
            for u, (p, w) in enumerate(pyat(np.arange(i, j))): P.append(p[::-1] if u % 2 else p); Q.append(w[::-1] if u % 2 else w)
            b = j
            while not m[b % n] and b < a + n: b += 1
            if b > j + 1: t = np.arange(j + 1, b) / n * PI2; q, _ = s.zub(t, z); q = q if NP > 1 else r - .225 - (r - .225 - q) * min(1., (b - j) * PI2 * r / n / 9.); P.append(np.c_[q * np.cos(t), q * np.sin(t)]); Q.append(s.shir(t, z))      # у полых рёбер впадина в узком углу мельчает: где рёбра сходятся, нить не прыгает
            i = b
        return [(np.vstack(P), np.concatenate(Q))]
    def obod(s, z, k, th, e):
        """тонкий нижний обод: снизу два кольца вплотную, последние 3 мм снаружи скос до стенки, рёбра вырастают из обода.
        До 01.01.2027 было три кольца на месте двух (в 1,5 раза больше пластика) и ступенька 1,5 мм с голыми кольцами: на печати нити разошлись."""
        r = float(s.r(z)); u = min(1., max(0., (z - e + 3.) / 3.)); re = float(s.r(e)); b = r - s.vglub(z)
        if not hasattr(s, 'verh_'):
            h_, a_, s.h = s.h, s.a0, .22; t = np.linspace(0, PI2, 4000, endpoint=False); G = s.stena(e + .12); s.h, s.a0 = h_, a_; P = np.vstack([g[0] for g in G]); f = np.arctan2(P[:, 1], P[:, 0]) % PI2; i = np.argsort(f); q = np.interp(t, f[i], np.hypot(*P[i].T), period=PI2)
            s.gl_ = re - .52; s.verh_ = np.maximum(s.gl_, q)          # между рёбрами ровный круг у гребней зубцов, на рёбрах их же линия
        a0 = (r + .42) * (1 - u) + s.gl_ * u; a = (r + .42) * (1 - u) + np.interp(th, np.linspace(0, PI2, 4000, endpoint=False), s.verh_, period=PI2) * u; c = a0 - .45; b = min(b, c)      # внутри скоса всегда целое кольцо
        n = max(1, int(round((c - b) / .45)) + 1); w = (c - b + .45) / n; Q = [(b - .225 + w * (j + .5)) * np.ones(len(th)) for j in range(n)]
        if k < 2: Q = [Q[0] - .45] + Q                                # к столу шире, чтобы держался
        return [(np.c_[q * np.cos(th), q * np.sin(th)], np.full(len(th), x)) for q, x in zip(Q + [a], [min(.6, w)] * len(Q) + [W])]
    def kaima(s, z, k):
        """гладкий пояс: внутри зубцы, снаружи три кольца, между ними распорка."""
        r = float(s.r(z)); p = s.poyas(z); t = (z - p[0]) / (p[1] - p[0]); th = np.linspace(0, PI2, int(PI2 * r / .4)); niz = 9. if p[0] == 0 else z - p[0]; mx = 2.4 if p[2] else .05 if SVET else 2.0 if s.n == 'kupol' else 3.9; B = min(mx, niz * .95, (p[1] - z) * 1.15)
        if s.n == 'niz' and t > .62: B = min(B, 2.6)
        q = r + .42 + max(0., B - .7 * max(0., 1 - min(niz, p[1] - z) / 1.5) ** 2) * np.ones(len(th))
        if p[2]: a = th * 9; kk = min(1., (p[1] - z) / 2.); q = np.maximum(r + .42, q + kk * (2.1 * np.maximum(np.abs(np.sin(a + 2.6 * t)), np.abs(np.sin(a - 2.6 * t))) - 1.5))
        L = lambda q: (np.c_[q * np.cos(th), q * np.sin(th)], np.full(len(th), W)); z_, _ = s.zub(th, z); O = [L(z_)]
        if SVET and p[0] == 0: return s.obod(z, k, th, p[1])
        if p[0] == 0 and k < 3: n = int((q.max() - r + 2) / W); return [L(r - 2 + (q - r + 2) * (j + .5) / n) for j in range(n)]
        n = max(1, min(1 if s.n == 'kupol' else 3, int((q.min() - r) / W))); zaz = q - (n - 1) * W - r
        if zaz.max() > .75: f = th * int(r * 1.1); u = .5 + .5 * np.clip(1.3 * np.cos(f), -1, 1); O.append(L(r + .36 + np.maximum(0., zaz - .72) * u))
        if s.n != 'niz' and .02 < p[1] - z < .95 and s.n + str(p[1] > s.H - 5) != 'kupolTrue': O = [L(r + .3 - W * j * np.ones(len(th))) for j in range(4 if p[1] > s.H - 5 else 8 if s.n == 'korpus' else 4)[::-1] ]; return O + [L(q)] * int(q.min() > r + .6)      # верх пояса закрыт кольцами: иначе у стенки видна чёрная щель (фото 30.12.2026)
        return O + [L(q - W * j) for j in range(n)[::-1]]
def kus(g): return [np.array(l.coords) for l in getattr(g, 'geoms', [g]) if l.geom_type in ('LineString', 'LinearRing') and l.length > .8]
def s_rezboi(RS, f, zaz=.4, vys=11.7):
    a = rezba.RS, rezba.ZAZ, rezba.VYS; rezba.RS, rezba.ZAZ, rezba.VYS = RS, zaz, vys; q = f(); rezba.RS, rezba.ZAZ, rezba.VYS = a; return q
def dno():
    """слои крышки: диск 0,9 мм, над ним кольцо с резьбой; три просвета, чтобы провод вышел при любом заходе."""
    L = []; R0_ = 73.6; dyr = [Point(x, 0).buffer(4.5, 24) for x in (-34, 34)]
    for k in range(3):
        O = [kol(R0_ - (j + .5) * W) for j in range(3)] + [np.array(q.buffer((j + .5) * W).exterior.coords) for q in dyr for j in range(2)]; g = Point(0, 0).buffer(R0_ - 3 * W + .03, 180)
        for q in dyr: g = g.difference(q.buffer(2 * W - .03))
        a = math.radians(45 + 90 * (k % 2)); u, v = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a))); L.append((.3, O, [q for i, d in enumerate(np.arange(-75, 75, W)) for q in kus(LineString([v * d - u * 80, v * d + u * 80][::1 if i % 2 else -1]).intersection(g))]))
    from shapely.ops import unary_union
    pr = unary_union([Polygon([(0, 0)] + [(90 * math.cos(b), 90 * math.sin(b)) for b in np.radians(np.linspace(c - 17, c + 17, 9))]) for c in (90, 210, 330)])
    for z in np.arange(.15, VD, .3): L.append((.3, [q for p in s_rezboi(RD, lambda: rezba.vorot(z, 60, lambda g, n: []), .45, VD) for q in kus(LineString(np.vstack([p[1], p[1][:1]])).difference(pr))], []))
    return L
def dob(s, z, k, smena=False):
    """внутренности: резьбы, полки, ножка, спицы."""
    O = []; r = float(s.r(min(z, s.H)))
    if s.n == 'niz' and s.H - 7.5 < z < s.H: b = 18.4 + max(0., s.H - .9 - z); O += [kol(q) for q in np.arange(b, r - 2.3, W)]; O += [kol(q) for q in np.arange(r - 2.3 + .2, r, W)] if False else []
    if s.n == 'niz' and z < 7.2:                                         # гнездо под крышку
        p = s_rezboi(RD, lambda: rezba.vtulka(z, 1), .45)[0][1]; p = np.vstack([p, p[:1]]); o4 = np.hypot(*p.T); fi = np.arctan2(p[:, 1], p[:, 0]); O += [np.c_[q * np.cos(fi), q * np.sin(fi)] for u in range(5) for q in [o4 + (r - 2.42 - o4) * u / 4.]]
    if smena and s.n != 'kupol' and not 0 < s.H - z < 8: O += [kol(min(float(s.zub(T_, z - s.h)[0].min()) - .3, float(s.zub(T_, z)[0].min()) - .3 if z < 3 else 999.))]      # разгон головки: кольцо внутри, снаружи не видно
    if s.n == 'korpus':
        if 12.9 <= z < 15.4: O += [kol(q) for q in np.arange(r - 3.8, r - 2.3, W)]
        if z < 12.9:
            O += [q[1] for q in s_rezboi(RN, lambda: rezba.vtulka(z, 4))]; O = [np.vstack([p, p[:1]]) for p in O]; a = rezba.gnezdo(z) if False else None; o4 = np.hypot(*O[3].T); fi = np.arctan2(O[3][:, 1], O[3][:, 0]); O += [np.c_[q * np.cos(fi), q * np.sin(fi)] for u in range(1, 6) for q in [o4 + (r - 2.05 - o4) * u / 6.]]
        h = s.H - z
        if 0 < h < 24.6:
            c = 7.85 + 2.0 * max(0., h - .9); O += [kol(c + j * W) for j in range(5)]      # ножка (7,6–9,6) стоит на них целиком, а не на одном кольце
            if h > .9: O += [np.c_[np.linspace(c + 1.2, r, 20) * math.cos(a), np.linspace(c + 1.2, r, 20) * math.sin(a)][::1 if j % 2 else -1] for j, a in enumerate(np.arange(30) / 30 * PI2)]
            else: O += [kol(q) for q in np.arange(c + 5 * W, r - 1.6, W)]
    if s.n == 'kupol' and z < 11.6: import gen_abazhur as ga; ga.R0 = 125.5 if SVET else 122.2; O += [np.vstack([q[1], q[1][:1]]) for q in ga.plan(z / ga.LH - .5) if np.hypot(*q[1].T).min() < 115.]
    if s.n == 'kupol' or (s.n == 'korpus' and 0 < s.H - z < 24.6): g = s.vnutr(z).buffer(.35); O = [q for p in O for q in ([p] if np.hypot(*p.T).max() < 60 and s.n == 'kupol' else kus(LineString(p).intersection(g)))]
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
def main(n, fn, slot, slot2=None):
    slot2 = slot2 or slot; a_, b_ = slot - 1, slot2 - 1; MET = []; VT = {a_: 0., b_: 0.}; SM = []; s = St(n); Z, H = s.sloi(); o = E.Out(); o.w = W; tek = b_; V0 = 70. if SVET else 48.; H_ = s.H; zt = 0.; ves = {}
    def put(p, w, v, h):
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; i = 0; P = p + C0
        g_ = math.hypot(P[0, 0] - o.x, P[0, 1] - o.y)
        if SVET and .6 < g_ < 12 and abs(o.z - o.zl) < 1e-6: o.raw('G1 E-0.50%s' % o._f(45), .02); o.raw('G0 X%.3f Y%.3f%s' % (P[0, 0], P[0, 1], o._f(200)), g_ / 200 + .02); o.raw('G1 E0.50%s' % o._f(40), .02); o.x, o.y = P[0]      # через просвет: короткий отвод без подъёма
        elif g_ > .9 or abs(o.z - o.zl) > 1e-6: o.go([tuple(P[0])])
        elif SVET and g_ > .05: o.ext(P[0, 0], P[0, 1], h / E.H, v, .45)
        q = LineString(P).simplify(.012, preserve_topology=False); c = np.array(q.coords); I = [0]                       # упрощение без потери ширины
        j = 0
        for u in c[1:]:
            while j < len(P) - 1 and (P[j + 1] != u).any(): j += 1
            j += 1; I.append(min(j, len(P) - 1))
        for a, b in zip(I, I[1:]): wm = float(np.mean(w[a:b + 1])); o.ext(P[b, 0], P[b, 1], h / E.H, v * (1. if wm < .5 else max(.55, 1 - 3.2 * (wm - .5))), wm)      # широкая нить на пологом — медленнее
    sl = [(float(z), float(h), None) for z, h in zip(Z, H)]; top = sl[-1][0]
    for h, L in sverh(s): top += h; sl.append((top, h, L))
    for k, (zv, h, L) in enumerate(sl):
        z = min(zv - h / 2, H_ - .02) if L is None else zv - h / 2; vv = o.vol; nov = b_ if L is None and s.poyas(z) or n == 'korpus' and z > 149 else a_; sm = nov != tek
        if k == 0 and a_ != b_: prolog(o, a_, b_)
        if sm: smena(o, tek, nov, SM, MET); tek = nov
        s.h = h; o.layer(zv); MET.append((len(o.b), o.t)); t0 = o.t; o.blow(0 if k == 0 else 100 if k < 3 else 230 if h < .2 else 200); G = []
        if L is None:
            G = [(p, w) for p, w in (s.kaima(z, k) if s.poyas(z) else [g for q in s.stena(z) for g in s.okna(*q, z)] if SVET else s.stena(z))]
            D = dob(s, z, k, sm)
        else: D = L
        if n == 'niz' and z < 8.2:                                      # вырез под провод сзади, свод 45 град.
            hw = 4.2 if z < 4. else 4.2 - (z - 4.) * 1.0
            if hw > .1: v = box(-hw, 20, hw, 100); G = [(q, np.full(len(q), W)) for p, _ in G for q in kus(LineString(p).difference(v))]; D = [q for p in D for q in kus(LineString(p).difference(v))]
        l = sum(np.hypot(*np.diff(p, axis=0).T).sum() for p in [g[0] for g in G] + D); v = 20. if k == 0 else 23. if n == 'korpus' and 118 < z < 146 else (50. if SVET else 35.) if h < .2 else V0; v = max(9., min(v, l / 9.))
        v0 = o.vol; part = [(p, np.full(len(p), W)) for p in D]
        while part:
            e = np.array([(q[0][0], q[0][-1]) for q in part]) + C0; j, t = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); p, w = part.pop(j); put(p[::-1] if t else p, w, min(v, 40.) if len(p) > 20 else min(v, 25.), h)
        ves['внутри'] = ves.get('внутри', 0) + o.vol - v0; v0 = o.vol
        for i, (p, w) in enumerate(G): put(p, w, min(v, 30.) if SVET and L is None and s.poyas(z) and i == len(G) - 1 else v, h)      # наружное кольцо обода медленнее
        ves['стенка'] = ves.get('стенка', 0) + o.vol - v0; VT[tek] += o.vol - vv
    itog(o, fn, n, b_, VT, SM, ves)
def prolog(o, a, b):
    """вторая головка один раз прочищается у края стола и остывает до своей очереди."""
    T = E.T0; o.zl = .3; o.raw('G1 E-1.20 F2100\nG0 Z3.00 F1200\nM104 S%d T%d\nT%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=%s\nG0 X250.00 Y4.40 F12000\nG0 Z0.30 F1200\nG1 E8.20 F200\nG1 X214.00 Y4.40 E2.70 F840\nG1 X214.00 Y4.95 E0.04\nG1 X246.00 Y4.95 E2.40\nG1 E-1.20 F2100\nG0 X238 Y4.95 F6000\nG0 Z3.00 F1200\nM104 S0 T%d\nT%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=%s\nG1 E1.20 F2100' % (T, b, a, T, a, E.PA, a, b, T, b, E.PA), 60.); o.f = 0; o.x, o.y, o.z = 238., 4.95, 3.
def smena(o, a, b, SM, MET):
    SM.append((len(o.b), o.t, a, b)); o.raw('G1 E-1.20 F2100\nG0 Z%.2f F1200\nM104 S0 T%d\nT%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=%s\nG1 E2.40 F1200' % (o.z + 2, a, b, E.T0, b, E.PA), 12.); o.f = 0; o.z += 2; o.MET = MET
def itog(o, fn, n, t0, VT, SM, ves):
    for i, t, a, b in reversed(SM):                                      # греть вторую головку заранее, за 110 с
        j = next((q for q, w in reversed(o.MET) if w < t - 110 and q < i), None)
        if j: o.b.insert(j, 'M104 S%d T%d' % (E.T0, b))
    T = sorted(VT)
    for t in T: o.raw('M104 S0 T%d' % t)
    g, sec = E.write(o, fn, t0 + 1, o.zl); t = open(fn).read().replace('string star tree (elka)', 'muqarnas lamp ' + n); gg = [VT.get(q, 0.) / 1000 * E.RO for q in range(4)]; import re
    t = re.sub(r'; filament: .*', '; filament: ' + ','.join(str(q + 1) for q in T), t, count=1); t = re.sub(r'; filament used \[g\] = .*', '; filament used [g] = ' + ','.join('%.2f' % q for q in gg), t); open(fn, 'w').write(t); sys.path.insert(0, HERE + '/../../8_idei_dizain/barashek'); sys.argv = ['x']
    import vremya; Q, tc = vremya.est(fn); q = sum(Q.values()) + 60; h_ = '%dh %dm %ds' % (q // 3600, q % 3600 // 60, q % 60); t = re.sub(r'(estimated printing time \(normal mode\) = ).*', r'\g<1>' + h_, t); open(fn, 'w').write(t)
    print('%s: верх %.1f мм, слоёв %d, %.0f г (%s; по слотам %s), смен %d, %d ч %02d мин, %.0f МБ' % (n, o.zl, o.nl, g, ', '.join('%s %.0f' % (a, b / 1000 * 1.24) for a, b in ves.items()), ' '.join('%d: %.0f' % (q + 1, gg[q]) for q in T), len(SM), q // 3600, q % 3600 // 60, os.path.getsize(fn) / 1e6))
def main_dno(fn, slot):
    o = E.Out(); o.w = W; zv = 0.
    for k, (h, O, L) in enumerate(dno()):
        zv += h; o.layer(zv); o.blow(0 if k == 0 else 100 if k < 3 else 200); v = 22. if k == 0 else 50. if k < 3 else 30.
        for part in (list(O), list(L)):
            while part:
                e = np.array([(l[0], l[-1]) for l in part]) + C0; j, t = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); l = part.pop(j); l = (l[::-1] if t else l) + C0; o.go([tuple(l[0])]); [o.ext(x, y, h / E.H, v, W) for x, y in np.array(LineString(l).simplify(.012).coords)[1:]]
    itog(o, fn, 'dno', slot - 1, {slot - 1: o.vol}, [], {})
if __name__ == '__main__': main_dno(A[2], int(A[3])) if A[1] == 'dno' else main(A[1], A[2], int(A[3]), int(A[4]) if len(A) > 4 else None)
