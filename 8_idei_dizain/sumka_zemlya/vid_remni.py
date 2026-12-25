"""Сумка «Земля» с надетыми ремешками — нити обоих файлов: python3 vid_remni.py сумка.gcode ремни.gcode папка кадры [шаг=.36] [путей=10]
Нити ремешков взяты из файла печати и расчётом уложены по дуге: ручка на верхних петлях, длинный — на нижних, свисает и лежит на столе.
кадры: P перёд, Z зад, B бок, G три четверти."""
import sys, os, math, numpy as np
Z = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, Z)
import vid_zemlya as vz, remni_zemlya as rz
from scipy.interpolate import PchipInterpolator
v = vz.v; SG = 40.5; XV, ZV, XN, ZN_ = 92.7, 118., 98.4, 93.2          # середина загиба ремешка; оси перекладин верхней и нижней петли
def duga(T, n=60): T = np.array(T, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(T, axis=0).T))]; q = np.linspace(0, d[-1], n * len(T)); return np.c_[PchipInterpolator(d, T[:, 0])(q), PchipInterpolator(d, T[:, 1])(q)]
def dl(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
def okr(cx, cz, r, a0, a1, n=24): a = np.radians(np.linspace(a0, a1, n)); return np.c_[cx + r * np.cos(a), cz + r * np.sin(a)]
def polovina(kind, H):
    """Правая половина ремешка: точки, ширина W, толщина B (наружу — коса) от s = 0 до середины длиной H."""
    if kind == 'ruchka':
        hv = np.vstack([okr(XV, ZV, 4., 270, 360), duga([(XV + 4, ZV + .5), (XV + 3.6, ZV + 5), (XV + 1.35, ZV + 13), (XV + 1.2, ZV + 36)])]); lo_, hi_ = 60., 260.
        for _ in range(40):
            b = (lo_ + hi_) / 2; t = np.linspace(0, math.pi / 2, 200)[1:]; x0 = XV - 1.4; gl = np.vstack([okr(XV, ZV, 4., 270, 180), duga([(XV - 4, ZV + .5), (XV - 3.6, ZV + 5), (x0, ZV + 13), (x0, ZV + 26)]), np.c_[x0 * np.cos(t) ** .9, ZV + 26 + b * np.sin(t)]]); L = dl(gl)[-1]; lo_, hi_ = (b, hi_) if L < H - SG else (lo_, b)
        zn = 1
    else:
        hv = np.vstack([okr(XN, ZN_, 4., 90, 0), duga([(XN + 4, ZN_ - .5), (XN + 4, ZN_ - 5), (XN + 2.6, ZN_ - 13), (XN + 4.2, ZN_ - 36)])]); gl = np.vstack([okr(XN, ZN_, 4., 90, 180), duga([(XN - 4, ZN_ - .5), (XN - 3.4, ZN_ - 5), (XN - .1, ZN_ - 13), (XN + 1.6, ZN_ - 36), (XN + 4.5, 34), (XN + 10, 14), (XN + 19, 4.4), (XN + 32, 1.75), (XN + 44, 1.6)])]); zn = -1
    f3 = lambda q: np.c_[q[:, 0], np.zeros(len(q)), q[:, 1]]; P = f3(gl); T = np.gradient(gl, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; B = np.c_[T[:, 1] * zn, np.zeros(len(T)), -T[:, 0] * zn]
    if kind != 'ruchka':                                          # по столу: дугой назад и за сумку
        R = 58.; ost = H - SG - dl(gl)[-1]; x1 = P[-1, 0]; pr = ost - math.pi * R - x1; a = np.linspace(0, math.pi / 2, 80)[1:]; q1 = np.c_[x1 + R * np.sin(a), R * (1 - np.cos(a))]; q2 = q1[-1] + np.c_[np.zeros(40), np.linspace(0, max(pr, 1), 41)[1:]]; q3 = q2[-1] + np.c_[-R * (1 - np.cos(a)), R * np.sin(a)]; q4 = q3[-1] + np.c_[-np.linspace(0, x1, 60)[1:], np.zeros(59)]; Q = np.vstack([q1, q2, q3, q4]); P = np.vstack([P, np.c_[Q, np.full(len(Q), 1.6)]]); B = np.vstack([B, np.tile([0, 0, 1.], (len(Q), 1))])
    Ph = f3(hv)[::-1]; Th = np.gradient(hv[::-1], axis=0); Th /= np.linalg.norm(Th, axis=1)[:, None]; Bh = np.c_[Th[:, 1] * zn, np.zeros(len(Th)), -Th[:, 0] * zn]; k = dl(Ph)[-1]; s = np.r_[SG - k + dl(Ph), SG + dl(P)]; P = np.vstack([Ph, P]); B = np.vstack([Bh, B]); T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-6)[:, None]; W = np.cross(B, T); return s, P, W / np.linalg.norm(W, axis=1)[:, None], B
def remni(fn):
    A = v.niti(fn); X = A[:, [0, 1, 2, 3]] + np.array([v.g.BX, v.g.BY] * 2); LN = rz.raskladka(); r = []
    from scipy.spatial import cKDTree
    for (L, s, P, N), kind in zip(LN, ('plecho', 'ruchka')):
        n = np.maximum(1, (np.hypot(X[:, 2] - X[:, 0], X[:, 3] - X[:, 1]) / .45).astype(int)); i = np.repeat(np.arange(len(A)), n); t = (np.concatenate([np.arange(k) for k in n]) + .5) / n[i]; q = X[i, :2] + (X[i, 2:] - X[i, :2]) * t[:, None]; d, j = cKDTree(P).query(q); m = d < 8.6; i, q, j = i[m], q[m], j[m]; T = np.c_[-N[j, 1], N[j, 0]]; ss = s[j] + ((q - P[j]) * T).sum(1); y = ((q - P[j]) * N[j]).sum(1); h = A[i, 4] - A[i, 5] / 2; H = L / 2; pr = ss <= H; sv = np.where(pr, ss, L - ss); S, Q, W, B = polovina(kind, H); I = lambda V: np.c_[[np.interp(sv, S, V[:, c]) for c in range(3)]].T; G = I(Q) + I(W) * (y * np.where(pr, 1, -1))[:, None] + I(B) * (h - 1.35)[:, None]; G[:, 0] *= np.where(pr, 1, -1); r.append(np.c_[G[:, 0] - .24, G[:, 1], G[:, 0] + .24, G[:, 1], G[:, 2] + .25, np.full(len(G), .5), np.full(len(G), .52), A[i, 7]])
    return np.vstack(r).astype(np.float32)
KD = {'P': ((-90, 8, 1000, 3560, 0, 0, 132), 1300, 1120), 'Z': ((90, 8, 1000, 3560, 0, 0, 132), 1300, 1120), 'B': ((0, 6, 1000, 3560, 0, 0, 132), 860, 1120), 'G': ((-52, 17, 1000, 3300, 0, 10, 122), 1300, 1120)}
if __name__ == '__main__':
    fs, fr, out, q = sys.argv[1:5]; st = float(sys.argv[5]) if len(sys.argv) > 5 else .36; spp = int(sys.argv[6]) if len(sys.argv) > 6 else 10; os.makedirs(out, exist_ok=True); v.S = out + '/tmp_%d/' % os.getpid(); os.makedirs(v.S); vz.belyi(); v.bins(); A = np.vstack([vz.niti(fs), remni(fr)]); A = A[np.minimum(A[:, 1], A[:, 3]) < 120]; n, lo = v.obem(A, st); print('поле', n, flush=True)
    for a in q: k, W, H = KD[a]; v.kadr(k, W, H, 'k', n, lo, st, spp).save(out + '/' + a + '.png'); print('кадр', a, flush=True)
    for f_ in os.listdir(v.S): os.remove(v.S + f_)
    os.rmdir(v.S)
