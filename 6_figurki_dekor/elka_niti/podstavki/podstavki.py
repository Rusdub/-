"""10 подставок под ёлку, ТОЛЬКО вид (файлов на печать нет): python3 podstavki.py выход.png [номера=1,2,…] [масштаб=.35] [путей=10] [изнутри=0/1]
Каждая построена нитями по слоям 0,3 мм, шире 254 мм ни одна не выходит, навесы не положе 45–50°. Ёлка — нити из готового файла низа."""
import sys, os, math, subprocess, tempfile, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/..', HERE + '/../../../8_idei_dizain/klatch']; D = '/tmp/claude-0/s/129253375569/scratchpad/podst'
MAT = dict(elka=(.03, .34, .09, .05, .30, .40), med=(.80, .34, .15, .03, .55, .32), serebro=(.62, .63, .66, .03, .55, .32), korich=(.31, .14, .06, .08, 0, 0), krasn=(.66, .012, .025, .14, 0, 0), zoloto=(.86, .56, .13, .06, .50, .40), chern=(.014, .014, .016, 0, 0, 0), led=(.975, .992, .996, .55, .10, .12), zelen=(.02, .30, .07, .1, 0, 0), provod=(.03, .12, .05, 0, 0, 0), lampa=(1., .80, .42, .3, 0, 0), nitka=(.93, .90, .84, .1, 0, 0), zheltyi=(.93, .62, .02, .10, 0, 0), zelpetg=(.03, .36, .07, .10, 0, 0))   # цвет, просвет, металл, шероховатость
IDX = {k: i for i, k in enumerate(MAT)}; PI2 = 2 * math.pi; DEL = math.radians(3.3)
def m_(m, n): return np.full(n, IDX[m]) if isinstance(m, str) else np.broadcast_to(m, (n,))
def nit(A, B, z, m, a=.24, b=.18): n = len(A); return np.c_[A, np.broadcast_to(z, (n,)), B, np.broadcast_to(a, (n,)), np.broadcast_to(b, (n,)), m_(m, n)].astype(np.float32)
def shary(C, r, m): C = np.asarray(C, float); return np.c_[C, C[:, 0] + .01, C[:, 1], np.broadcast_to(r, (len(C),)), np.broadcast_to(r, (len(C),)), m_(m, len(C))].astype(np.float32)
def sloi(H, z0=0.): return np.arange(z0 + .15, H, .3)
def stenka(Rf, Z, mat, N=720, vglub=16):
    """Стенка по слоям, радиус Rf(угол, высота); там, где следующий слой уже, полка заполнена нитями внутрь. mat — имя или функция(угол, высота) -> номер."""
    T = np.arange(N) * PI2 / N; R = np.broadcast_to(Rf(T[None], Z[:, None]), (len(Z), N)); up = np.vstack([R[1:], R[-1:]]); M = np.full(R.shape, IDX[mat]) if isinstance(mat, str) else np.broadcast_to(mat(T[None], Z[:, None]), R.shape); zz = np.repeat(Z[:, None], N, 1); c, s = np.cos(T), np.sin(T); out = []
    for k in range(vglub):
        q = R - .42 * k; g = np.ones_like(q, bool) if k == 0 else q > np.minimum(up, np.roll(up, -1, 1)) - .35
        if not g.any(): break
        X, Y = q * c, q * s; X1, Y1 = np.roll(X, -1, 1), np.roll(Y, -1, 1); out.append(nit(np.c_[X[g], Y[g]], np.c_[X1[g], Y1[g]], zz[g], M[g]))
    return np.vstack(out)
def verh(R0, Rf, z, mat, N=480):
    """Верхняя площадка кольцами от R0 до края."""
    T = np.arange(N) * PI2 / N; R = np.broadcast_to(np.asarray(Rf(T) if callable(Rf) else Rf, float), (N,)); n = int((R.max() - R0) / .42) + 1; q = R[None] - .42 * np.arange(n)[:, None]; g = q > R0; X, Y = q * np.cos(T), q * np.sin(T); X1, Y1 = np.roll(X, -1, 1), np.roll(Y, -1, 1); return nit(np.c_[X[g], Y[g]], np.c_[X1[g], Y1[g]], z - .15, mat)
def kanat(R, z, m, r=2.7, k=1.9, n=70, prs=2):
    """Витой канат по кругу."""
    t = np.linspace(0, PI2, int(PI2 * R / .7), endpoint=False); o = []
    for j in range(prs): f = n * t + PI2 * j / prs; q = R + k * np.cos(f); o.append(shary(np.c_[q * np.cos(t), q * np.sin(t), z + k * np.sin(f)], r, m))
    return np.vstack(o)
def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def p1():
    H = 60.; n = 20; o = []; a = np.arange(12) * PI2 / 12
    for s in range(n):
        u = (s + .5) / n; R = 125 - 6 * u - 21 * math.sin(math.pi * u) ** 1.3; f = a - (n - s) * DEL; A = np.c_[R * np.cos(f), R * np.sin(f)]; B = np.roll(A, -2, 0)
        for l in range(10): o.append(nit(A, B, s * 3 + l * .3 + .15, 'med'))
    o += [verh(100, 107.5, H - .3 * k, 'med') for k in range(4)]; return np.vstack(o), H, 'Витая, как ёлка', 'натянутые нити, медный шёлк PLA'
def p2():
    H = 66.; N = 44; Rb = lambda z: 106 + 13.5 * (z / H) ** .8 - 1.2 * np.cos(z / H * PI2)
    def R(t, z): b = np.floor(z / 3.); u = (z - 3 * b) / 1.5 - 1; return Rb(z) + 2.1 * np.sin(N / 2 * t + math.pi * b) + 1.35 * np.sqrt(np.clip(1 - u * u, 0, 1))
    Z = sloi(H - 4, 4); t = np.arange(N) * PI2 / N; o = [stenka(R, Z, 'korich', 1056, 4)]
    for z in Z: q = Rb(z) - .6; o.append(np.c_[q * np.cos(t), q * np.sin(t), np.full(N, z), q * np.cos(t) + .01, q * np.sin(t), np.full(N, 1.7), np.full(N, .18), np.full(N, IDX['korich'])].astype(np.float32))
    o += [kanat(107.5, 3.2, 'korich'), kanat(119.5, H - 3.4, 'korich'), verh(98, 116, H - 1.5, 'korich')]; return np.vstack(o), H, 'Плетёная корзина', 'плетение, коричневый PETG'
def p3():
    H = 66.; N = 24; R = 113.; o = []; Z = sloi(H - 9, 5); t = np.arange(N) * PI2 / N; L = 7.5
    for z in Z:
        for d, q in ((1, R + 1.5), (-1, R - 1.5)): a = t + d * z / R; c = np.c_[q * np.cos(a), q * np.sin(a)]; e = np.c_[-np.sin(a), np.cos(a)] * L / 2; o.append(nit(c - e, c + e, z, 'krasn', 1.5))
    P = PI2 * R / N; k = 0; C = []
    while k * P / 2 < H - 9:
        z = k * P / 2
        if z > 7: a = t + z / R + (0 if True else 0); C.append(np.c_[(R + 3.1) * np.cos(a), (R + 3.1) * np.sin(a), np.full(N, z)])
        k += 1
    o.append(shary(np.vstack(C), 2.3, 'zoloto')); K = 56
    def band(t, z): u = np.abs((t * K / PI2) % 1 - .5) * 2; h = (z - (H - 9)) / 9; return np.where((h > .12) & (h < .88) & (u < (h - .12) / .76), IDX['zoloto'], IDX['krasn'])
    o += [stenka(lambda t, z: 0 * t + 0 * z + 119.5, sloi(H, H - 9), band, 1120), stenka(lambda t, z: 0 * t + 0 * z + 119.5 - .0 * z, sloi(5.4), 'krasn'), verh(98, 119.5, H, 'krasn'), verh(106, 119.5, 5.4, 'krasn')]; return np.vstack(o), H, 'Решётка юрты (кереге)', 'косая решётка, красный и золотой PETG'
def p4():
    import uzor_k as uk; A, q, T = uk._karta(); n = 11; H = 66.; R0 = 114.5; k = PI2 * (R0 + 1) / n / T; h0 = 6.5
    def val(t, z): i = ((t * n / PI2) % 1 * T / q).astype(int); j = np.floor((z - h0) / k / q).astype(int); ok = (j >= 0) & (j < len(A)); return np.where(ok, A[np.clip(j, 0, len(A) - 1), i], 0)
    def R(t, z): v = val(*np.broadcast_arrays(t, z)); r = R0 + 5.5 * np.clip(1 - z / 5.5, 0, 1) + 5. * np.clip((z - (H - 6.)) / 6., 0, 1); wea = .35 * np.sin(180 * t + math.pi * np.floor(z / 1.2)); return r + np.where(v == 1, 1.5, np.where(v == 2, .7, wea))
    def mat(t, z): t, z = np.broadcast_arrays(t, z); v = val(t, z); return np.where((z < 2.4) | (z > H - 2.4) | (v == 1), IDX['zoloto'], np.where(v == 2, IDX['krasn'], IDX['chern']))
    return np.vstack([stenka(R, sloi(H), mat, 2200, 18), verh(98, 119.5, H, 'zoloto')]), H, 'Орнамент «рога»', 'вязка, чёрный, золотой, красный PETG'
def p5():
    H = 66.; N = 20; tri = lambda x: 1 - 2 * np.abs((x % 1) - .5) * 2 + 0.
    def R(t, z): u = t * N / PI2; return 109.5 + 2.4 * np.abs(2 * z / H - 1) ** 2 + 2.9 * (tri(u + z / 22.) + tri(u - z / 22.)) + 1.5
    return np.vstack([stenka(R, sloi(H), 'serebro', 1200, 14), verh(98, lambda t: R(t, np.full_like(t, H - .3)), H, 'serebro')]), H, 'Алмазные грани', 'звёздная нить, серый шёлк PLA'
def p6():
    H = 70.; N = 17; h = 14.; hs = 27.; n = 6
    def R(t, z):
        t, z = np.broadcast_arrays(t, z); b = 86 + 22 * np.sin(np.clip(z / H, 0, 1) * math.pi / 2) ** .9; r = b.copy()
        for k in range(-1, n):
            x = (z - k * h) / hs; u = np.abs((t * N / PI2 + .5 * (k % 2)) % 1 - .5) * 2; w = np.where(x < .4, 1.04, np.clip(1 - ((np.clip(x, .4, 1) - .4) / .6) ** 1.7, 0, 1) ** .62 * 1.04); g = (x > 0) & (x < 1) & (u < w); r = np.where(g, np.maximum(r, b + x * 8.5 + 3.4 * x * np.clip(1 - u, 0, 1) ** 1.3), r)
        return np.minimum(r, 126.5)
    return np.vstack([stenka(R, sloi(H), 'med', 1200, 32), verh(96, lambda t: R(t, np.full_like(t, H - .3)), H, 'med')]), H, 'Шишка', 'чешуя, медный шёлк PLA'
def p7():
    o = []; z = 7.; H = 0; rows = [(6.6, 'krasn'), (6., 'krasn'), (5.4, 'krasn'), (5., 'krasn'), (4.6, 'krasn'), (4.2, 'krasn')]; R = 117.; k = 0
    for i, (r, m) in enumerate(rows):
        z = r + .3 if i == 0 else z + .84 * (r + rows[i - 1][0]); q = 118.5 - r - .7 * i + 1.0 * abs(i - 1); n = int(PI2 * q / (2 * r) * 1.0); a = (np.arange(n) + .5 * (i % 2)) * PI2 / n; o.append(shary(np.c_[q * np.cos(a), q * np.sin(a), np.full(n, z)], r * 1.02, m)); H = z + r
    H += 3.6; o += [stenka(lambda t, z: 0 * t + 0 * z + 109.5, sloi(H), 'krasn', 360, 1), kanat(115.6, H - 2.2, 'zoloto', 1.9, 1.3, 90), verh(98, 114, H - .2, 'zoloto')]; return np.vstack(o), H, 'Красные бусины', 'бисер каплей, красный и золотой PETG'
def p8():
    H = 62.; A = 117.5; rc = 15.; az = math.radians(31); NP = 1700
    def kont(o):
        a, r = A + o, rc + o; s = np.arange(NP) / NP * (8 * (a - r) + PI2 * r); q = 2 * (a - r) + PI2 * r / 4; j = np.floor(s / q); w = s - j * q; l = 2 * (a - r); f = np.clip((w - l) / r, 0, None); x = np.where(w < l, a, a - r + r * np.cos(f)); y = np.where(w < l, -(a - r) + w, a - r + r * np.sin(f)); an = j * math.pi / 2; X = x * np.cos(an) - y * np.sin(an); Y = x * np.sin(an) + y * np.cos(an); nx = np.where(w < l, 1., np.cos(f)); ny = np.where(w < l, 0., np.sin(f)); return X, Y, nx * np.cos(an) - ny * np.sin(an), nx * np.sin(an) + ny * np.cos(an), np.where(w < l, w - l / 2, 99.), j
    X, Y, nx, ny, u, st = kont(0.); s = np.arange(NP); o = []; ca, sa = math.cos(az), math.sin(az); Z = sloi(H); OF = []; MM = []
    for z in Z:
        lid = 2.6 * np.clip((z - 41.5) / 2.6, 0, 1); of = lid + .45 * np.sin(s * PI2 / 10 + math.pi * math.floor(z / 1.5)); m = np.full(NP, IDX['krasn']); b = np.abs(u) < 12.5; of = np.where(b, lid + 1.1, of); m = np.where(b, IDX['zoloto'], m)
        fr = (st == 3) | (st == 0); x, y = u, z - 33.                         # бант: две петли, узел, хвосты
        for sg in (1, -1):
            p, q = (sg * x - 19) / 19., (y - 3.2 - .12 * (sg * x)) / (4.5 + .30 * np.clip(sg * x, 0, 40)); d = p * p + q * q; g = fr & (d < 1); dy = np.sqrt(np.clip(1 - d, 0, 1)); of = np.where(g, np.maximum(of, lid + 1.1 + 6.4 * dy ** .8 * (1 - .55 * np.exp(-((p - .15) ** 2 * 5 + q * q * 5)))), of); m = np.where(g, IDX['zoloto'], m)
            t_ = -(y + 1.) / 24.; g = fr & (t_ > 0) & (t_ < 1) & (np.abs(sg * x - 3 - 17 * t_) < 4.2 + 2.6 * t_) & (t_ < 1 - .16 * (1 - np.abs(sg * x - 3 - 17 * t_) / (4.2 + 2.6 * t_))); of = np.where(g, np.maximum(of, lid + 2.8), of); m = np.where(g, IDX['zoloto'], m)
        g = fr & (np.abs(x) < 5.2) & (np.abs(y - 2.6) < 5.6); of = np.where(g, np.maximum(of, lid + 1.1 + 6.6 * np.sqrt(np.clip(1 - (x / 5.6) ** 4, 0, 1)) * np.sqrt(np.clip(1 - ((y - 2.6) / 5.8) ** 4, 0, 1))), of); m = np.where(g, IDX['zoloto'], m); OF.append(of); MM.append(m)
    OF, MM = np.array(OF), np.array(MM); up = np.vstack([OF[1:], OF[-1:]])
    for k in range(18):
        q = OF - .42 * k; g = np.ones_like(q, bool) if k == 0 else q > up - .35; g[:, 0] = g[:, 0]; X0, Y0 = X + nx * q, Y + ny * q; P0 = np.stack([X0 * ca - Y0 * sa, X0 * sa + Y0 * ca], -1); P1 = np.roll(P0, -1, 1); zz = np.repeat(Z[:, None], NP, 1); o.append(nit(P0[g], P1[g], zz[g], MM[g]))
    a, r = A + 2.4, rc + 2.4; y = np.arange(-a + .2, a, .42); c = np.clip(np.abs(y) - (a - r), 0, None); x = a - r + np.sqrt(np.clip(r * r - c * c, 0, None)); rot = lambda x, y: np.c_[x * ca - y * sa, x * sa + y * ca]; o.append(nit(rot(-x, y), rot(x, y), H - .15, 'krasn')); return np.vstack(o), H, 'Подарок с бантом', 'плетение, красный и золотой PETG'
def p9():
    H = 64.
    def R(t, z):
        t, z = np.broadcast_arrays(t, z); g1 = np.abs(np.sin(15 * t + .9 * np.sin(z / 14 + 2.2 * np.sin(4 * t)) + .5 * np.sin(z / 6 + 9 * t))); g2 = np.abs(np.sin(38 * t + 1.2 * np.sin(z / 9 + 5 * t) + .8 * np.sin(z / 4 + 3 * t))); bark = 3.4 * g1 ** .55 + 1.5 * g2 ** .6 - 3.6
        kor = np.clip(np.cos(6 * t + .6 * np.sin(2 * t) + .4), 0, 1) ** 1.8; r = 101.5 + 17.5 * ss((z - 26) / 38) + 3.5 * np.exp(-z / 9.) + 20 * kor * np.exp(-z / 14.); return np.minimum(r + bark, 126.8)
    top = lambda t: R(t, np.full_like(t, H - .3)); T = verh(98, top, H, 'korich'); r = np.hypot(T[:, 0], T[:, 1]); T[:, 2] += np.where((r % 2.6) < .9, -.45, 0); return np.vstack([stenka(R, sloi(H), 'korich', 1300, 18), T]), H, 'Пенёк с корнями', 'волнистая нить, коричневый PETG'
def p10():
    H = 68.; N = 12; Ro, Ri = 119.5, 105.; Rm = (Ro + Ri) / 2; pt = PI2 / N; g0 = 23.5 / Rm; z1, z2 = 26., 55.; o = []; f = np.linspace(0, PI2, 40, endpoint=False)
    for z in sloi(H):
        if z < 6 or z > z2: 
            continue
        k = g0 if z < z1 else g0 * (1 - ((z - z1) / (z2 - z1)) ** 1.35)
        for i in range(N):
            c = (i + .5) * pt
            if z < z1 + 1.:                                                # витая колонна
                r = 5.1 + 1.25 * np.cos(4 * (f - z * .16)) + (1.6 * max(0, 1 - abs(z - 7.2) / 1.5) + 1.6 * max(0, 1 - abs(z - z1) / 1.8)); x, y = r * np.cos(f), r * np.sin(f); P = np.c_[(Rm + x) * math.cos(c) - y * math.sin(c), (Rm + x) * math.sin(c) + y * math.cos(c)]
            else: a = np.linspace(c - pt / 2 + k, c + pt / 2 - k, 16); P = np.r_[np.c_[(Ro - 2) * np.cos(a), (Ro - 2) * np.sin(a)], np.c_[Ri * np.cos(a[::-1]), Ri * np.sin(a[::-1])]]
            o.append(nit(P, np.roll(P, -1, 0), z, 'zoloto'))
    pr = lambda t, z: Ro + .8 - 1.6 * np.clip(np.abs(z - (H - 6.5)) - 2, 0, 1.2) + .45 * np.sin(120 * t + math.pi * np.floor(z / 1.2))
    o += [stenka(lambda t, z: 0 * t + Ro + 1.2 - .9 * np.clip(z - 4., 0, 9), sloi(6), 'zoloto'), verh(102, Ro - .5, 6, 'zoloto'), stenka(pr, sloi(H, z2), 'zoloto'), verh(98, Ro - 1, H, 'zoloto')]; return np.vstack(o), H, 'Арки на витых колоннах', 'вязка, золотой PETG'
ALL = [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10]
def elka(dz):
    f = D + '/elka.npy'
    if not os.path.exists(f):
        import vid; np.save(f, vid.niti(HERE + '/../Elka_kak_na_video_2_NIZ_slot1_PLA_shelk.gcode'))
    q = np.load(f); q = np.c_[q, np.full(len(q), IDX['elka'])].astype(np.float32); q[:, 2] += dz; return q
def snimok(Q, eye, look, foc, W, H, spp, L=(), sky=.80, key=5.2, bg=(.60, .57, .53), tab=(.40, .37, .34), gl=130):
    with tempfile.TemporaryDirectory(dir=D) as t:
        Q.tofile(t + '/q'); np.array(L if len(L) else [0.] * 4, np.float32).tofile(t + '/l'); np.array(list(MAT.values()), np.float32).tofile(t + '/m')
        subprocess.run([D + '/niti2', t + '/q', str(len(Q)), t + '/l', str(len(L))] + [str(q) for q in (*eye, *look, foc, W, H, spp, t + '/o', 0, 0, 0, 0, sky, key, *bg, *tab, gl)] + [t + '/m', str(len(MAT))], check=True); im = np.fromfile(t + '/o', np.float32).reshape(H, W, 3)
    im = im / (1 + im * .28); return Image.fromarray((np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
_n = HERE + '/niti2.c'
if not os.path.exists(D + '/niti2') or os.path.getmtime(D + '/niti2') < os.path.getmtime(_n): os.makedirs(D, exist_ok=True); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', _n, '-o', D + '/niti2', '-lm'], check=True)
if __name__ == '__main__':
    out = sys.argv[1]; NUM = [int(q) for q in sys.argv[2].split(',')] if len(sys.argv) > 2 and sys.argv[2] else range(1, 11); ms = float(sys.argv[3]) if len(sys.argv) > 3 else .35; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 10
    for n in NUM:
        S, H, name, mt = ALL[n - 1](); r = np.hypot(S[:, 0], S[:, 1]).max(); Q = np.vstack([S, elka(H)]); W, HH = int(760 * ms), int(640 * ms); im = snimok(Q, (0, -760, 250), (0, 0, 60), (2.06 if n == 8 else 2.42) * W, W, HH, spp, ()); im.save('%s/v%d_%s' % (D, n, out)); print(n, name, '|', mt, '| нитей', len(S), 'Ø до %.0f, высота %.0f' % (2 * r, H), flush=True)
