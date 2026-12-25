"""Вид сумки со звездой по нитям из файла: python3 vid_zv.py файл.gcode папка кадры(p,l,o,z,k,b,r) [шаг=.3] [путей=12] [без] [ruchki=файл ручек]
p — спереди (как правая картинка), l — сзади вполоборота (как левая), o — спереди вполоборота, z — сзади, b — бок, k — карман вблизи, r — край под молнию вблизи.
С ruchki= на сумку надеты настоящие нити ручек и кос с кистями из их файла; кольца, карабины, молния и ремень дорисованы: железо и молнию владелец ставит сам. «без» — только то, что напечатано в этом файле."""
import sys, os, math, subprocess, numpy as np
from multiprocessing import Pool
Z = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z, Z + '/../sumka_yurta', Z + '/../sumki']
import vid_yurta as v, forma as f
from vidrem import liniya
BX, BY = 128., 67.
def niti(fn, d):
    e = d + '/niti'
    if not os.path.exists(e): subprocess.run(['gcc', '-O2', '-o', e, Z + '/niti.c', '-lm'], check=True)
    subprocess.run([e, fn, d + '/n.f32', str(BX), str(BY), '150'], check=True, stdout=subprocess.DEVNULL); return np.fromfile(d + '/n.f32', np.float32).reshape(-1, 8)
MAT = {1: '0 .020 .020 .023 .9', 2: '0 .56 .035 .022 .9', 3: '0 .55 .37 .14 1.2', 4: '0 .030 .17 .60 .9', 5: '0 .30 .54 .16 .9'}      # цвета — по фото напечатанной сумки-юрты 25.12.2026: выпуклые петли на чёрном
def kadr(c, n, lo, st, spp, out):
    az, el, di, fo, cx, cy, cz, W, H = c; S = v.S; m = S + 'm%d.txt' % os.getpid(); o = S + 'k%d.f32' % os.getpid(); open(m, 'w').write(''.join('%d %s\n' % q for q in MAT.items())); e = dict(os.environ, NEBO=os.environ.get('NEBO', '.62'), LAMPA=os.environ.get('LAMPA', '11'))
    subprocess.run([S + 'steklo', S + 'f.bin', S + 'c.bin', *map(str, n), '%g' % st, str(az), str(el), str(di), str(fo), str(W), str(H), o, str(cx - lo[0]), str(cy - lo[1]), str(cz), m, str(spp), '1', '1'], check=True, env=e); A, B = np.fromfile(o, np.float32).reshape(2, H, W, 3); os.remove(o); os.remove(m); A, B = v.ton(A, .66), v.ton(B, .66); v.Image.fromarray((255 * v.chisto(A, B, 3, .45)).clip(0, 255).astype(np.uint8)).save(out)
def nit(P, r, c, st=.35):
    """Круглая нить радиуса r вдоль P; c — материал или список материалов вдоль неё."""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.arange(0, s[-1], st); Q = np.c_[[np.interp(t, s, P[:, i]) for i in range(3)]].T; o = []; rr = np.full(len(t), r) if np.ndim(r) == 0 else np.interp(t / s[-1], np.linspace(0, 1, len(r)), r); m = np.full(len(t), c) if np.ndim(c) == 0 else np.asarray(c)[np.minimum((t / s[-1] * len(c)).astype(int), len(c) - 1)]
    for dz in np.arange(-rr.max(), rr.max(), .3) + .15: h = rr * rr - dz * dz; q = h > .01; o.append(np.c_[Q[q, 0] - .2, Q[q, 1], Q[q, 0] + .2, Q[q, 1], Q[q, 2] + dz, np.full(q.sum(), .3), 2 * np.sqrt(h[q]), m[q]])
    return np.vstack(o)
def ramka(Q, Y=(0, 1., 0)):
    T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S = np.cross(T, np.array(Y)); S /= np.linalg.norm(S, axis=1)[:, None]; return S, np.cross(S, T)
def po_dline(P, n=900, st=.5): P = liniya(P, n); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.arange(0, s[-1], st); return np.c_[[np.interp(t, s, P[:, i]) for i in range(3)]].T, t
def kosa(P, cv, r=2., w=3., shag=17., nn=3):
    """Коса из трёх прядей."""
    Q, t = po_dline(P); S, N = ramka(Q); o = []
    for i in range(nn): a = 2 * math.pi * (t / shag + i / nn); o.append(nit(Q + S * (w * np.sin(a))[:, None] + N * (w * .62 * np.sin(2 * a))[:, None], r, cv[i]))
    return np.vstack(o)
def ruchka(P, cveta, R=9.0, shag=8.):
    """Толстая ручка: ёлочка из косых стежков по кругу, цвета меняются вдоль."""
    Q, t = po_dline(P); S, N = ramka(Q); L = t[-1]; o = [nit(Q, R - 2.2, 1)]; nst = int(L / shag); q = np.linspace(-.5, .5, 26); I = lambda x, G: np.c_[[np.interp(x, t, G[:, j]) for j in range(3)]].T
    for sto in range(8):
        for i in range(-1, nst + 1):
            a = (sto + .5) * math.pi / 4 + q * math.pi / 4 * 1.25; x = np.clip((i + .5 + (1 if sto % 2 else -1) * q * 1.1) * shag, 0, L); r = R - 2.4 + .9 * np.cos(np.pi * q); B, s_, n_ = I(x, Q), I(x, S), I(x, N); o.append(nit(B + s_ * (r * np.cos(a))[:, None] + n_ * (r * np.sin(a))[:, None], 1.95 * np.array([.55, .9, 1, .9, .55]), cveta[(i + 1) // 1 % len(cveta)]))
    return np.vstack(o)
def obmotka(c, R, z0, z1, cv):
    """Обмотка кольцами."""
    a = np.linspace(0, 2 * math.pi, 60); return np.vstack([nit(np.c_[c[0] + R * np.cos(a), c[1] + R * np.sin(a), np.full(60, z)], 1.35, cv[i % len(cv)]) for i, z in enumerate(np.arange(z0, z1, 2.5))])
def kolco(c, R, r, n, m=3):
    """Кольцо из проволоки: n — нормаль плоскости."""
    n = np.array(n, float); n /= np.linalg.norm(n); a = np.cross(n, [0, 0, 1.]); a /= np.linalg.norm(a); b = np.cross(n, a); q = np.linspace(0, 2 * math.pi, 80); return nit(np.array(c) + R * (np.cos(q)[:, None] * a + np.sin(q)[:, None] * b), r, m)
def kist(c, L, seed, sy):
    """Кисть: нити расходятся вниз."""
    g = np.random.default_rng(seed); o = [nit(np.array([[c[0], c[1], c[2] + 1], [c[0], c[1], c[2] - 7]]), 5.2, 2)]
    for i in range(64):
        a = g.uniform(0, 2 * math.pi); q = math.sqrt(g.uniform(.05, 1)); e = np.array([math.cos(a) * 18 * q, math.sin(a) * 7.5 * q]); l = L * g.uniform(.93, 1.02); u = np.linspace(0, 1, 9)[:, None]; k = u ** .75; y = c[1] + e[1] * k[:, 0]; z = c[2] - 4 - l * u[:, 0]; x = c[0] + (e[0] * .28 * np.minimum(1, u[:, 0] * 6) + e[0] * .72 * k[:, 0]); st = np.array([f.ab(q_)[1] for q_ in np.clip(z, 1, f.H)]) + 3.4; y = np.where(sy < 0, np.minimum(y, -st), np.maximum(y, st)); o.append(nit(np.c_[x, y, z], 1.05, (2, 5, 2, 5, 1)[i % 5]))
    return np.vstack(o)
def nadet(fn, st, n, lo):
    """Ручки и косы из их файла — в объём сумки: деталь лежала на столе, на сумке стоит, верх печати смотрит наружу."""
    from ruchki_zv import MR, MT, HL
    e = v.S + 'niti'; S0 = v.S; d = v.S + 'det/'; os.makedirs(d, exist_ok=True); subprocess.run([e, fn, d + 'r.f32', '0', '0', '260'], check=True, stdout=subprocess.DEVNULL); A = np.fromfile(d + 'r.f32', np.float32).reshape(-1, 8); X, Y = (A[:, 0] + A[:, 2]) / 2, (A[:, 1] + A[:, 3]) / 2; nx, ny, nz = n
    F = np.memmap(S0 + 'f.bin', np.int8, 'r+', shape=(nz, ny, nx)); C = np.memmap(S0 + 'c.bin', np.uint8, 'r+', shape=(nz, ny, nx)); kos = np.zeros(len(A), bool)
    for x, y in MT: kos |= (np.abs(X - x - 47) < 50) & (np.abs(Y - y) < 19.5)
    def obj(B, sx, sy):
        B = B.copy(); B[:, [0, 2]] -= sx; B[:, [1, 3]] -= sy; v.S = d
        for q in ('vid_gcode', 'steklo'):
            if not os.path.exists(d + q): os.symlink(S0 + q, d + q)
        m, l = v.obem(B, st); f_ = np.fromfile(d + 'f.bin', np.int8).reshape(m[::-1]); c_ = np.fromfile(d + 'c.bin', np.uint8).reshape(m[::-1]); v.S = S0; return f_, c_, l
    def vstav(f_, c_, x0, y0, z0):
        """f_ (z, y, x) кладётся так, что её угол в точке x0, y0, z0; y0 — число или по одному на каждый слой z."""
        ix = int(round((x0 - lo[0]) / st)); iz = int(round(z0 / st)); y0 = np.broadcast_to(y0, f_.shape[0])
        for k in range(f_.shape[0]):
            iy = int(round((y0[k] - lo[1]) / st))
            if not 0 <= iz + k < nz: continue
            a, b = max(0, -iy), min(f_.shape[1], ny - iy); g = f_[k, a:b]; s_ = np.s_[iz + k, iy + a:iy + b, ix:ix + g.shape[1]]; q = g > F[s_]; F[s_] = np.where(q, g, F[s_]); C[s_] = np.where(q, c_[k, a:b], C[s_])
    for sy, (sx_, sy_) in zip((-1, 1), MR):
        B = A[~kos & (X < 200) & ((Y < 125) == (sy_ < 100))]; f_, c_, l = obj(B, sx_, sy_); f_, c_ = f_.transpose(1, 0, 2), c_.transpose(1, 0, 2); t = f_.shape[1] * st
        if sy < 0: f_, c_ = f_[:, ::-1], c_[:, ::-1]
        vstav(f_, c_, l[0], YR - 6.6 if sy > 0 else -YR + 6.6 - t, ZR + l[1])
    for i, (x, y) in enumerate(MT):
        B = A[kos & (np.abs(X - x - 47) < 50) & (np.abs(Y - y) < 19.5)]; f_, c_, l = obj(B, x, y); f_, c_ = f_.transpose(2, 0, 1)[::-1], c_.transpose(2, 0, 1)[::-1]; h = f_.shape[0] * st; z0 = ZK - l[0] - h; z = z0 + (np.arange(f_.shape[0]) + .5) * st; w = np.array([f.ab(q)[1] for q in np.clip(z, 1, f.H)]) + 2.7; w = np.maximum(w, np.maximum.accumulate(w)[::1] * 0 + w); sy = -1 if i < 2 else 1; sx = -1 if i % 2 else 1; t = f_.shape[1] * st
        if sy < 0: f_, c_ = f_[:, ::-1], c_[:, ::-1]
        vstav(f_, c_, sx * 87. + l[1], w if sy > 0 else -w - t, z0)
    F.flush(); C.flush()
YR, ZR, ZK = 19., 226., 205.                                    # на сумке: полурасстояние между ручками, высота нуля ручки, верх косы
def zhelezo():
    """Кольца в ушках ручек."""
    b = float(f.ab(203.6)[1]); r = []
    for sx in (-1, 1):
        for sy in (-1, 1): p, q = np.array([sx * 83.5, sy * YR, 218.5]), np.array([sx * 91., sy * b, 203.]); r.append(kolco((p + q) / 2, np.linalg.norm(p - q) / 2 + 1.6, 1.35, np.cross(q - p, (0, 1., 0))))
    return r
def dobavki(remen=True, svoi=False):
    b = lambda z: float(f.ab(min(z, f.H))[1]); r = []; cv = [5, 5, 1, 1, 2, 2, 1, 5, 5, 5, 1, 2, 2]
    for sy in () if svoi else (-1, 1):
        y0 = sy * 17.; P = [(-83.5, y0, 244), (-82.5, y0, 256), (-72, y0, 283), (-48, y0, 306), (-16, y0, 317), (16, y0, 317), (48, y0, 306), (72, y0, 283), (82.5, y0, 256), (83.5, y0, 244)]; r.append(ruchka(P, cv))
        for sx in (-1, 1):
            c = (sx * 83.5, y0); r.append(obmotka(c, 8.7, 225, 247, (2, 2, 5, 5, 1, 2, 2, 5, 2))); r.append(nit(np.array([[*c, 224.], [*c, 247.]]), 8.4, 1)); T = [(sx * 84, y0, 226), (sx * 84.5, sy * (b(210) + 7.5), 211), (sx * 84, sy * (b(195) + 7.8), 195), (sx * 83.4, sy * (b(178) + 7.8), 178), (sx * 83, sy * (b(163) + 7.8), 163)]; r.append(kosa(T, (2, 5, 2), 2.25, 3.4, 18)); r.append(kist((sx * 83, sy * (b(163) + 7.8), 163), 43, 7 + sx + 2 * sy, sy)); r.append(kosa([(sx * 87, y0, 226), (sx * 90, sy * (b(212) + 1.), 219), (sx * 91.5, sy * (b(212) + 1.4), 213)], (1, 5, 1), 1.9, 2.4, 14)); r.append(kolco((sx * 91.2, sy * b(207), 208.4), 8.2, 1.35, (1, 0, 0)))
    for sx in (-1, 1): a = float(f.ab(f.BKZ)[0]); r.append(kolco((sx * (a + 3.5), 0, f.BKZ - 3.5), 9.5, 1.4, (0, 1, 0)))
    # молния: чёрная лента между краями, золотые зубчики и бегунок
    for th in np.linspace(-68, 68, 420):
        q = math.radians(th); x, z = (f.PR + 2.2) * math.sin(q), f.PZ - (f.PR + 2.2) * math.cos(q); w = b(z) - 1.5; r.append(np.array([[x - .5, -w, x - .5, w, z + dz, .3, .75, 1] for dz in (-.3, 0., .3)])); r.append(np.array([[x - .3, -2.2, x - .3, 2.2, z + dz, .3, .42, 3] for dz in (.6, .9, 1.2)]) if int((th + 68) * 3.08) % 2 else np.zeros((0, 8)))
    q = math.radians(-46); x, z = (f.PR - .5) * math.sin(q), f.PZ - (f.PR - .5) * math.cos(q); r += [nit(np.array([[x - 3, 0, z + 3.], [x + 4, 0, z - 3.5]]), 3., 3), nit(np.array([[x, -3, z + 2], [x + 4, -b(z) - 1.5, z + 2], [x + 14, -b(z) - 5.0, z - 14], [x + 23, -b(z - 18) - 5.5, z - 29]]), 1.7, 3)]
    if remen:
        a = float(f.ab(f.BKZ)[0]); w = 7.5
        for sx in (-1, 1):
            X = sx * (a + 6); r += [nit(np.array([[X - sx * 2, 0, f.BKZ - 11], [X + sx * 3, 0, f.BKZ - 24]]), 2.6, 3), kolco((X + sx * 4.5, 0, f.BKZ - 30), 7.5, 1.4, (0, 1, 0))]
        def lenta(P, W):
            Q, t = po_dline(P, 1500, .4); W = np.c_[[np.interp(t / t[-1], np.linspace(0, 1, len(W)), np.array(W, float)[:, i]) for i in range(3)]].T; T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; W = W - T * (W * T).sum(1)[:, None]; W /= np.linalg.norm(W, axis=1)[:, None]; N = np.cross(T, W); o = []
            for u in np.arange(-w, w + .1, .4):
                for h in np.arange(-1.3, 1.31, .3): k = .35 * np.abs(np.sin(np.pi * t / 3.2)) * np.abs(np.sin(np.pi * u / 3.)); m = np.abs(h) <= .95 + k; G = (Q + W * u + N * h)[m]; o.append(np.c_[G[:, 0] - .25, G[:, 1], G[:, 0] + .25, G[:, 1], G[:, 2], np.full(len(G), .42), np.full(len(G), .5), np.ones(len(G))])
            return np.vstack(o)
        r.append(lenta([(-a - 11, 0, f.BKZ - 37), (-a - 15, 2, 120), (-a - 17, 6, 70), (-a - 12, 18, 30), (-a + 6, 44, 12), (-70, 62, 8.4), (-20, 72, 8.4), (40, 78, 8.4), (95, 76, 8.4), (140, 58, 8.4), (152, 32, 9), (138, 14, 24), (a + 12.5, 5, 62), (a + 13.5, 1, 115), (a + 11, 0, f.BKZ - 37)], [(0, 1, 0), (0, 1, 0), (.1, 1, 0), (.2, .6, .5), (0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1), (.1, .5, .7), (0, 1, .2), (0, 1, 0), (0, 1, 0)]))
    return np.vstack(r).astype(np.float32)
VS = {'p': (-90, 6, 3000, 10860, 0, 0, 164, 1028, 1280), 'l': (62, 13, 3000, 10680, 0, 0, 158, 1060, 1320), 'o': (-118, 13, 3000, 10680, 0, 0, 158, 1060, 1320), 'z': (90, 6, 3000, 10860, 0, 0, 164, 1028, 1280), 'b': (0, 8, 3000, 10860, 0, 0, 160, 700, 1280), 'k': (-108, 14, 3000, 21000, 0, -45, 88, 1280, 1050), 'r': (-112, 30, 3000, 27000, -52, 0, 178, 1280, 1000)}
if __name__ == '__main__':
    a = sys.argv; fn, d, kd = a[1:4]; st = float(a[4]) if len(a) > 4 else .3; spp = int(a[5]) if len(a) > 5 else 12; os.makedirs(d, exist_ok=True); v.S = d + '/'; v.bins(); A = niti(fn, d)
    if 'bez' not in a: A = np.vstack([A, dobavki('bezremnya' not in a, any(q.startswith('ruchki=') for q in a))])
    rf = next((q[7:] for q in a if q.startswith('ruchki=')), None)
    if rf: A = np.vstack([A] + zhelezo() + [np.array([[x, y, x + .3, y, 326., .3, .05, 1] for x in (-110., 110.) for y in (-54., 54.)])]).astype(np.float32)
    n, lo = v.obem(A, st)
    if rf: nadet(rf, st, n, lo)
    print('нитей', len(A), 'объём', n, flush=True)
    for q in kd: kadr(VS[q], n, lo, st, spp, '%s/v_%s.png' % (d, q)); print('кадр', q, flush=True)
