"""Виды набора из настоящих путей сопла. Собрать лучи: gcc -O3 -march=native -fopenmp luch2.c -o ПАПКА/luch2 -lm
python3 vid.py ПАПКА W H лучей sbor — подготовить детали; потом вместо sbor: set | golova УГОЛ | rog | ushko | knopka → ПАПКА/*.ppm"""
import sys, os, math, subprocess, numpy as np, shapely
from scena import niti, zapis
from forma import *
from obodok import Uho, Obodok, MESTO
import roga as RG
B = sys.argv[1]; W_, H_, SP = [int(v) for v in sys.argv[2:5]] if len(sys.argv) > 4 else (1000, 640, 4)
RX = lambda a: np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); RY = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); RZ = lambda a: np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
def v_kuske(A, g): m = np.c_[(A[:, 1] + A[:, 3]) / 2, (A[:, 2] + A[:, 4]) / 2]; return shapely.contains_xy(g, m[:, 0], m[:, 1])
def nabor(A1, A2, kar=None, p=''):
    """-> [(имя bin, R, T)] в осях набора; kar(x, y) — надетый ободок разжат по голове"""
    f_ = kar or (lambda P: P)
    def zap(n, A, c, D):
        A = A.copy(); A[:, 1:3] = f_(A[:, 1:3] - np.array(D[:2])); A[:, 3:5] = f_(A[:, 3:5] - np.array(D[:2])); zapis(B + '/' + p + n, A, c, (0, 0, D[2])); return B + '/' + p + n
    out = []; uh = [Uho(-1), Uho(1)]; uh[0].sdv = np.array(MESTO[0]) - uh[0].f.c; uh[1].sdv = np.array(MESTO[1]) - uh[1].f.c; I = np.eye(3); used = A1[:, 1] > 230
    for i, u in enumerate(uh):
        g = shapely.affinity.translate(unary_union([u.kon, u.tab, u.f.poly([(-9, -6), (9, -6), (9, 6), (-9, 6)])]).buffer(2.5), *u.sdv); m = v_kuske(A1, g) & ~used; used |= m; out.append((zap('uho%d.bin' % i, A1[m], np.where(A1[m][:, 8] == 1, 4, 2), (u.sdv[0], u.sdv[1], -E0)), I, np.zeros(3)))
    out.append((zap('ob.bin', A1[~used], 2, (128, 128, 0)), I, np.zeros(3)))
    W = RG.sobrat(); used = np.zeros(len(A2), bool)
    for i, r in enumerate(W[:2]):
        g = shapely.affinity.translate(unary_union([p for z in (.3, 6., 12., 20.) for p in r.sech(z)]).buffer(2.), *r.sdv); m = v_kuske(A2, g) & ~used; used |= m; out.append((zap('rog%d.bin' % i, A2[m], 3, (r.sdv[0], r.sdv[1], -Z0R)), I, np.zeros(3)))
    M = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); b = W[2]
    m = v_kuske(A2, Point(b.c).buffer(15)); zapis(B + '/bub.bin', A2[m], 3, (b.c[0], b.c[1], 0)); k = W[4]; m = v_kuske(A2, Point(k.c).buffer(8)); zapis(B + '/kol.bin', A2[m], 3, (k.c[0], k.c[1], k.top / 2)); hh = b.z2 - 1.2 + 3.6
    for i, u in enumerate(uh):
        q = np.r_[f_(np.array([u.bell]))[0], E0 + 1.05]; out.append((B + '/kol.bin', np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float), q + (0, -4.2, 0))); out.append((B + '/bub.bin', RY(.35 * (1 if i else -1)) @ M, q + (0, -8.6 - hh, 0)))
    return out
def razzhat(P):
    """Ободок на голове: концы разжаты до ширины головы."""
    P = np.asarray(P, float); u = np.clip((72. - P[:, 1]) / 143., 0, 1.05); return np.c_[P[:, 0] + np.sign(P[:, 0]) * np.minimum(1., np.abs(P[:, 0]) / 20.) * DTIP * u ** 1.7, P[:, 1]]
DTIP = 30.                                                  # на сколько отходит каждый конец на манекене, мм
def kapsuly(fn, P, Q, r, cvet=6):
    S = np.zeros((len(P), 11), np.float32); S[:, 0] = 3; S[:, 1] = cvet; S[:, 2:5] = P; S[:, 5:8] = Q; S[:, 8] = r; S.tofile(fn)
RM = 135.                                                   # изгиб маски по лицу на виде
def gnut(x, y, z): a = x / RM; return np.c_[(RM + z) * np.sin(a), y, (RM + z) * np.cos(a) - RM]
def maska_rez(A3, knop=0):
    """Маска чуть согнута по лицу, резинка петлёй сзади, кнопка knop в дырке. -> список bin в осях маски"""
    import maska as MK
    from scipy.interpolate import CubicSpline
    m, r = MK.sobrat(); g = shapely.affinity.translate(m.kon.buffer(2.), *m.sdv); a = v_kuske(A3, g); Am, Ar = A3[a], A3[~a]; D = m.sdv; rad = lambda A: np.sqrt(A[:, 6] * A[:, 7]) * 1.22
    kapsuly(B + '/maska.bin', gnut(Am[:, 1] - D[0], Am[:, 2] - D[1], Am[:, 5] - Am[:, 7]), gnut(Am[:, 3] - D[0], Am[:, 4] - D[1], Am[:, 5] - Am[:, 7]), rad(Am))
    x0, y0 = MK.DYR[0] * MK.KG, MK.DYR[1] * MK.KG; K = r.K; c = r.KN[knop]                       # резинка: q вдоль от конца, кривая сверху
    def petlya(gl):
        P = [(-x0 + 7, 0), (-x0, 0), (-x0 - 9, 0)]; P = [tuple(gnut(np.array([p[0]]), 0., 0.)[0][[0, 2]]) for p in P]; h = P[1]; s = [(h[0] - 17, h[1] - 14), (h[0] - 22, h[1] - 34), (h[0] - 16, h[1] - 34 - gl * .35), (h[0] + 22, h[1] - 34 - gl * .8), (0, h[1] - 34 - gl)]; L_ = P + s; L_ = np.array(L_ + [(-a, b) for a, b in L_[::-1][1:]]); t = np.r_[0, np.cumsum(np.hypot(*np.diff(L_, axis=0).T) ** .6)]; C = CubicSpline(t, L_)(np.linspace(0, t[-1], 3000)); l = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; i0 = np.argmin(np.hypot(*(C - h).T)); return C, l, l[i0], l[-1] - l[i0]
    need = K.L - 2 * c; lo, hi = 10., 260.
    for _ in range(40):
        gl = (lo + hi) / 2; C, l, a0, a1 = petlya(gl); lo, hi = (gl, hi) if a1 - a0 < need else (lo, gl)
    T = np.gradient(C, l, axis=0); T /= np.hypot(*T.T)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]; N *= np.sign(N[np.argmin(np.abs(l - a0))][1])
    from scipy.spatial import cKDTree
    q = np.linspace(0, K.L, int(K.L / .05)); p, n = K.at(q); tr = cKDTree(p)
    def vv(x, y, z):
        _, i = tr.query(np.c_[x, y]); d = np.c_[x, y] - p[i]; ro = (d * n[i]).sum(1); s_ = a0 - c + q[i] + (d * np.c_[n[i][:, 1], -n[i][:, 0]]).sum(1); f = lambda A: np.c_[np.interp(s_, l, A[:, 0]), np.interp(s_, l, A[:, 1])]; X = f(C) + f(N) * (z - MK.Rezinka.TL - .1)[:, None]; return np.c_[X[:, 0], y0 + ro * SG, X[:, 1]]
    SG = 1.
    kapsuly(B + '/rez.bin', vv(Ar[:, 1], Ar[:, 2], Ar[:, 5] - Ar[:, 7]), vv(Ar[:, 3], Ar[:, 4], Ar[:, 5] - Ar[:, 7]), rad(Ar)); return [B + '/maska.bin', B + '/rez.bin']
def snyat(L, fn, glaz, cel, fov, pol, W=W_, H=H_, sp=SP):
    with open(fn + '.list', 'w') as f:
        for n, R, T in L: f.write(n + ' ' + ' '.join('%.6f' % x for x in np.asarray(R).ravel()) + ' ' + ' '.join('%.4f' % x for x in T) + '\n')
    subprocess.run([B + '/luch2', fn + '.list', fn] + [str(x) for x in (W, H, sp, *glaz, *cel, fov, pol)], check=True)
Y0 = 122.                                                   # макушка манекена − линия глаз
class Golova:
    """Манекен: голова 25 см от подбородка до макушки, 15 см в ширину. Оси: x вправо, y вверх (0 — как у ободка), z вперёд."""
    from scipy.interpolate import PchipInterpolator as _P
    Y1 = 71.; T = [0, .01, .046, .104, .18, .3, .45, .56, .66, .76, .86, .95, 1.]
    w = _P(T, [2, 21, 42, 56.5, 66, 73, 75, 74.5, 71, 64, 53, 38, 20]); f = _P(T, [2, 25, 50, 68, 80, 88, 90, 89, 90, 90, 90, 86, 70]); b = _P(T, [2, 26, 52, 72, 86, 95, 95, 88, 76, 62, 52, 48, 46])
    def sech(s, y, g=0.):
        """Обвод головы на высоте y с зазором g: точки от середины лба вправо по кругу."""
        t = np.clip((s.Y1 - y) / 250., 0, 1); a = np.linspace(0, 2 * math.pi, 2001); w, f, b = s.w(t) + g, s.f(t) + g, s.b(t) + g; return np.c_[w * np.sin(a), np.where(np.cos(a) > 0, f, b) * np.cos(a)]
    def setki(s, nt=150, na=220):
        """Сетки точек головы и шеи: (ряды, na+1, 3)."""
        t = np.linspace(0, 1, nt); a = np.linspace(0, 2 * math.pi, na + 1); Y = s.Y1 - 250 * t; w, f, b = s.w(t), s.f(t), s.b(t); X = w[:, None] * np.sin(a); Z_ = np.where(np.cos(a) > 0, f[:, None], b[:, None]) * np.cos(a); u = np.clip((t - .5) / .19, 0, 1); nos = np.where(t < .69, 22 * u ** 1.4, 22 * np.exp(-((t - .69) / .018) ** 2)); Z_ = Z_ + nos[:, None] * np.exp(-(X / (8.5 + 5 * u[:, None])) ** 2) * (np.cos(a) > 0); P = np.stack([X, np.repeat(Y[:, None], na + 1, 1), Z_], 2)
        n = 40; q = np.linspace(0, 1, n); N = np.stack([(40 + 15 * np.clip(q[:, None] * 4, 0, 1)) * np.sin(a) * (1 + .5 * q[:, None] ** 3), np.repeat((-70 - 170 * q)[:, None], na + 1, 1), -20 + (40 + 15 * np.clip(q[:, None] * 4, 0, 1)) * np.cos(a) * (1 + .3 * q[:, None] ** 3)], 2); return P, N
    def setka(s, fn, nt=150, na=220):
        R = []
        for G in s.setki(nt, na): A, B_, C, D = G[:-1, :-1], G[:-1, 1:], G[1:, 1:], G[1:, :-1]; R += [np.concatenate([A, B_, C], 2).reshape(-1, 9), np.concatenate([A, C, D], 2).reshape(-1, 9)]
        R = np.vstack(R); S = np.zeros((len(R), 11), np.float32); S[:, 0] = 1; S[:, 1] = 7; S[:, 2:] = R; S.tofile(fn)
def na_golove(A3):
    """Маска обёрнута по лицу, резинка вокруг головы. -> bin-файлы в осях ободка"""
    import maska as MK
    m, r = MK.sobrat(); G = Golova(); y0 = G.Y1 - Y0 - 2.9; hy = MK.DYR[1] * MK.KG; g = shapely.affinity.translate(m.kon.buffer(2.), *m.sdv); a = v_kuske(A3, g); Am, Ar = A3[a], A3[~a]; D = m.sdv; rad = lambda A: np.sqrt(A[:, 6] * A[:, 7]) * 1.22
    C = G.sech(y0 + hy, 2.); l = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; LL = l[-1]; T = np.gradient(C, l, axis=0); T[0] = T[-1] = (1, 0); T /= np.hypot(*T.T)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]; N = -N if N[0, 1] < 0 else N; f = lambda A, s: np.c_[np.interp(s % LL, l, A[:, 0]), np.interp(s % LL, l, A[:, 1])]
    mm = lambda x, y, z: (lambda X: np.c_[X[:, 0], y + y0, X[:, 1]])(f(C, x - D[0]) + f(N, x - D[0]) * z[:, None]); M = lambda A, i: mm(A[:, i], A[:, i + 1] - D[1], A[:, 5] - A[:, 7]); kapsuly(B + '/gmaska.bin', M(Am, 1), M(Am, 3), rad(Am))
    from scipy.spatial import cKDTree
    K = r.K; c = r.KN[0]; x0 = MK.DYR[0] * MK.KG; k = (LL - 2 * x0) / (K.L - 2 * c); q = np.linspace(0, K.L, int(K.L / .05)); p, n = K.at(q); tr = cKDTree(p); print('обхват по резинке %.0f мм, резинка растянута на %.0f %%' % (LL, (k - 1) * 100))
    def vv(x, y, z):
        _, i = tr.query(np.c_[x, y]); d = np.c_[x, y] - p[i]; ro = (d * n[i]).sum(1); s_ = -x0 - (q[i] + (d * np.c_[n[i][:, 1], -n[i][:, 0]]).sum(1) - c) * k; X = f(C, s_) + f(N, s_) * (z - MK.Rezinka.TL - .1)[:, None]; return np.c_[X[:, 0], y0 + hy + ro, X[:, 1]]
    kapsuly(B + '/grez.bin', vv(Ar[:, 1], Ar[:, 2], Ar[:, 5] - Ar[:, 7]), vv(Ar[:, 3], Ar[:, 4], Ar[:, 5] - Ar[:, 7]), rad(Ar)); G.setka(B + '/golova.bin'); return [B + '/gmaska.bin', B + '/grez.bin', B + '/golova.bin']
def niz(L):
    """Самая нижняя точка списка деталей (мировой y)."""
    m = 1e9
    for n, R, T in L:
        A = np.fromfile(n, np.float32).reshape(-1, 11)
        for P in ((np.c_[A[:, 2:4], A[:, 6]], np.c_[A[:, 4:6], A[:, 6]]) if A[0, 0] == 2 else (A[:, 2:5], A[:, 5:8])): m = min(m, float((P @ np.asarray(R).T + T)[:, 1].min()) - .25)
    return m
def ves():
    A1 = niti(os.environ.get('OBODOK', 'Barashek_1_obodok_ushki_belyi_rozovyi_PETG.gcode')); A2 = niti('Barashek_2_roga_zoloto_PETG_v2.gcode'); A3 = niti('Barashek_3_maska_rezinka_belyi_TPU_v2.gcode', 1.02); return nabor(A1, A2), maska_rez(A3)
def sbor():
    """bin-файлы всех деталей и список набора — один раз, дальше виды снимаются отдельно."""
    import pickle
    A1 = niti(os.environ.get('OBODOK', 'Barashek_1_obodok_ushki_belyi_rozovyi_PETG.gcode')); A2 = niti('Barashek_2_roga_zoloto_PETG_v2.gcode'); A3 = niti('Barashek_3_maska_rezinka_belyi_TPU_v2.gcode', 1.02); pickle.dump((nabor(A1, A2), maska_rez(A3), na_golove(A3), nabor(A1, A2, razzhat, 'g')), open(B + '/nabor.pkl', 'wb'))
    import maska as MK; m, r = MK.sobrat(); g = shapely.affinity.translate(m.kon.buffer(2.), *m.sdv); a = v_kuske(A3, g); zapis(B + '/pm.bin', A3[a], 6, (m.sdv[0] - MK.DYR[0] * MK.KG, m.sdv[1] + MK.DYR[1] * MK.KG, 0)); c = r.K(np.array([r.KN[0]]), np.zeros(1))[0]; zapis(B + '/pr.bin', A3[~a], 6, (c[0], c[1], 0))
if __name__ == '__main__':
    import pickle
    kak = sys.argv[5]
    if kak == 'sbor': sbor(); sys.exit()
    N, M, G, NH = pickle.load(open(B + '/nabor.pkl', 'rb')); I = np.eye(3)
    if kak == 'set':
        R = RY(math.radians(21)) @ RX(math.radians(-4)); L = [(n, R @ r, R @ t + (-42, 0, 0)) for n, r, t in N]; pol = niz(L); Rm = RY(math.radians(20)) @ RX(math.radians(-24)); tm = np.array([96., 0., 128.]); tm[1] = pol - niz([(n, Rm, tm) for n in M[:1]]); L += [(n, Rm, tm) for n in M]
        snyat(L, B + '/set.ppm', (-20, 100, 860), (8, 7, 40), 29.8, pol)
    TR = RX(math.radians(12)); cm = np.array([0., 72., 12.]); NG = [(n, TR @ r, TR @ (t - cm) + cm + (0, 0, -8)) for n, r, t in NH]          # ободок надет: разжат по голове, макушка впереди, концы за ушами
    if kak == 'golova':
        R = RY(math.radians(float(sys.argv[6]) if len(sys.argv) > 6 else 24)); L = [(n, R @ r, R @ t) for n, r, t in NG] + [(n, R, np.zeros(3)) for n in G]; x, y, u = [float(v) for v in sys.argv[7:10]] if len(sys.argv) > 9 else (0., -20., 20.5); snyat(L, B + '/%s%s.ppm' % ('golova' if u > 20 else 'krupno', sys.argv[6] if len(sys.argv) > 6 else ''), (x, y + 30 * u / 20.5, 1000), (x, y, 0), u, -400)          # ещё X Y УГОЛ_ОБЗОРА — крупно
    if kak == 'vmeste':                                     # надето вместе: насколько маска далека от ободка, рогов, ушек и бубенчиков
        from scipy.spatial import cKDTree
        def tch(n, r, t):
            A = np.fromfile(n, np.float32).reshape(-1, 11).astype(float); P, Q = (np.c_[A[:, 2:4], A[:, 6]], np.c_[A[:, 4:6], A[:, 6]]) if A[0, 0] == 2 else (A[:, 2:5], A[:, 5:8]); return ((P + Q) / 2)[::2] @ np.asarray(r).T + t
        V = {n.split('/')[-1] + str(i): tch(n, r, t) for i, (n, r, t) in enumerate(NG)}
        for g, nm in ((G[0], 'маска'), (G[1], 'резинка')):
            q = cKDTree(tch(g, np.eye(3), np.zeros(3)))
            for k, P in V.items(): d, i = q.query(P, distance_upper_bound=25., workers=-1); j = d.argmin(); print(nm, '—', k.replace('.bin', ' '), 'ближе всего %.1f мм' % d[j], 'место', P[j].round(0).tolist()) if d[j] < 25 else None
    if kak in ('rog', 'ushko'):                             # вид сзади: деталь выдвинута назад из паза
        i = 1 if kak == 'rog' else 1; sd = -1; f = Rama((34. if kak == 'rog' else UGU) * -sd); Z0 = f.c if hasattr(f, 'c') else None; R = RX(math.radians(28)) @ RY(math.radians(180 - 28)) @ RZ(math.radians(34 if kak == 'rog' else UGU)); c = np.array([f.c[0], f.c[1], 6.]); L = []
        for n, r, t in N:
            b = n.split('/')[-1]
            if b == 'ob.bin': d = np.zeros(3)
            elif b == ('rog1.bin' if kak == 'rog' else 'uho1.bin'): d = np.r_[f.n * (17. if kak == 'rog' else 14.), -24.]
            else: continue
            L.append((n, R @ r, R @ (t + d - c)))
        snyat(L, B + '/z_%s.ppm' % kak, (0, 0, 420), (0, 8, 0), 13.5 if kak == 'rog' else 12.5, -400)
    if kak == 'knopka':                                     # вид сзади: кнопка резинки перед дыркой маски
        import maska as MK
        R = RX(math.radians(24)) @ RY(math.radians(180 + 52)); L = [(B + '/pm.bin', R, np.zeros(3)), (B + '/pr.bin', R @ RZ(math.pi / 2), R @ np.array([0, 0, -MK.Rezinka.TL - 13.]))]; snyat(L, B + '/z_knopka.ppm', (0, 0, 420), (2, 0, 0), 8.5, -400)
