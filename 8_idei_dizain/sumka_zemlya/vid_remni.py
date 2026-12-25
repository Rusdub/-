"""Сумка «Земля» с надетыми ремешками: python3 vid_remni.py сумка.gcode папка кадры [шаг=.36] [путей=10]
Сумка — нити из файла. Ремешки — те же слои, что печатаются (remni_zemlya.sloy), только язычки карабинов уже в пазах; длинный ремешок показан коротким куском, остальное уходит за сумку.
кадры: P перёд, Z зад, B бок, G три четверти, K карабины крупно, R верх ручки крупно."""
import sys, os, math, numpy as np
Z = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, Z)
import vid_zemlya as vz, remni_zemlya as rz
from scipy.interpolate import PchipInterpolator
from multiprocessing import get_context
v = vz.v; CV = {0: 1, 1: 4, 3: 5}
def nitki(P, N, q, bk):
    """Точки вдоль нитей всех слоёв: a, b на плоскости ремешка, высота, цвет."""
    t = [rz.tolshina(len(P), q, g) for g in (1, -1)]
    with get_context('fork').Pool(4) as p: S = p.map(rz.sloy, [(k, P, N, t, q['he'], 0., bk, q['sh']) for k in range(rz.NL)], chunksize=1)
    r = []
    for k, W in enumerate(S):
        for c, Q in W.items():
            for a, L, w in Q:
                L = np.vstack([L, L[:1]]) if a == 'ring' else np.asarray(L); d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; n = max(2, int(d[-1] / .4)); u = np.linspace(0, d[-1], n); r.append(np.c_[np.interp(u, d, L[:, 0]), np.interp(u, d, L[:, 1]), np.full(n, rz.HL * (k + .5) - rz.WZ / 2), np.full(n, CV[c])])
    return np.vstack(r)
def kapli(x, y, z, c): return np.c_[x - .22, y, x + .22, y, z + .24, np.full(len(x), .48), np.full(len(x), .5), c].astype(np.float32)
BK = (np.array([1., 0]), np.array([-1., 0]))
def remni():
    Q, h = rz.ruchka(); P, N = rz.ravno(Q); a = nitki(P, N, rz.RUCHKA, BK); r = [kapli(a[:, 0], a[:, 2], a[:, 1] + 110 + 2.5 + rz.UB + rz.LK, a[:, 3])]
    T = np.array([(99.4, 73.4), (101., 66), (107, 55), (113, 42), (114., 28), (107., 14), (92, 5.6), (74, 3.6), (0, 3.6)]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(T, axis=0).T))]; q = np.linspace(0, d[-1], 600); L = np.c_[PchipInterpolator(d, T[:, 0])(q), PchipInterpolator(d, T[:, 1])(q)]; P, N = rz.ravno(np.vstack([L, (L * [-1, 1])[::-1][1:]])); a = nitki(P, N, rz.PLECHO, BK); s = np.clip((40 - a[:, 1]) / 35, 0, 1); r.append(kapli(a[:, 0], a[:, 2] + 64 * s * s * (3 - 2 * s), a[:, 1], a[:, 3])); return np.vstack(r)
KD = {'P': ((-90, 8, 1000, 3560, 0, 0, 132), 1160, 1120), 'Z': ((90, 8, 1000, 3560, 0, 0, 132), 1160, 1120), 'B': ((0, 6, 1000, 3560, 0, 0, 132), 860, 1120), 'G': ((-50, 16, 1000, 3400, 0, 0, 126), 1160, 1120), 'K': ((-28, 10, 1000, 9000, 92, 0, 108), 1000, 1120), 'R': ((-90, 12, 1000, 7600, 0, 0, 236), 1160, 620)}
if __name__ == '__main__':
    fs, out, q = sys.argv[1:4]; st = float(sys.argv[4]) if len(sys.argv) > 4 else .36; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 10; os.makedirs(out, exist_ok=True); v.S = out + '/tmp_%d/' % os.getpid(); os.makedirs(v.S); vz.belyi(); v.bins(); A = np.vstack([vz.niti(fs), remni()]); A = A[np.minimum(A[:, 4], 999) > .05]; A = A[(A[:, 0] > 55) & (A[:, 4] > 50) & (A[:, 4] < 165)] if q == 'K' else A[A[:, 4] > 190] if q == 'R' else A; n, lo = v.obem(A, st); print('поле', n, flush=True)
    for a in q: k, W, H = KD[a]; v.kadr(k, W, H, 'k', n, lo, st, spp).save(out + '/' + a + '.png')
    for f_ in os.listdir(v.S): os.remove(v.S + f_)
    os.rmdir(v.S)
