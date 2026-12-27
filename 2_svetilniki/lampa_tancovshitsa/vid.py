"""Вид лампы по нитям: python3 vid.py выход.png поворот° путей [крупно: x,z,масштаб]"""
import sys, math, numpy as np
A = sys.argv; import kamen as M; from multiprocessing import get_context
sys.argv = ['x', 'y']; import vid_g as V; from shapely.geometry import LineString
p = V.p; C = dict(w=(.80, .77, .70), k=(.012, .012, .014), g=(.012, .20, .085), r=(.50, .012, .028))
for c in C: p.MAT['x_' + c] = (*C[c], .0, .25, .45)
p.IDX.update({k: i for i, k in enumerate(p.MAT)})
def seg(a):
    P, z, c = a; P = np.array(LineString(P).simplify(.03).coords); n = len(P) - 1; q = np.empty((n, 8), np.float32); q[:, :2] = P[:-1]; q[:, 2] = z; q[:, 3:5] = P[1:]; q[:, 5] = .235; q[:, 6] = .17; q[:, 7] = p.IDX['x_' + c]; return q
def kam(j): f = M.Kam(j); return [seg((L, (k + .5) * M.LH, c)) for k in range(f.NZ) for c, L in f.sloy(k) if len(L) > 1], f.H
def vse():
    with get_context('fork').Pool(4) as q: KK = q.map(kam, range(5), chunksize=1)
    f = M.podstavka(); Q = [seg((L, (k + .5) * M.LH, c)) for k in range(f.NZ) for c, L in f.sloy(k)]; z = 21.
    for S, H in KK[::-1]:
        S = np.vstack(S); S[:, 2] += z; Q.append(S); z += H
    print('верх камней', z); r = np.linspace(0, 2 * math.pi, 40); Q += [seg((np.c_[7 * np.cos(r), 7 * np.sin(r)], z + i * .3, 'k')) for i in range(75)]; Q += [seg((L, z + 18 + k * .3, c)) for k, S in enumerate(M.abazhur()) for c, L in S]; return np.vstack(Q)
if __name__ == '__main__':
    import os; F = '/tmp/claude-0/s/129253375569/scratchpad/tan/Q.npy'
    if 'staryi' in A: Q = np.load(F)
    else: Q = vse(); np.save(F, Q)
    print(len(Q)); a = math.radians(float(A[2]))
    q = np.empty((len(Q), 9), np.float32) if False else Q.copy()
    for k in (0, 3): x, y = q[:, k].copy(), q[:, k + 1].copy(); q[:, k] = x * math.cos(a) - y * math.sin(a); q[:, k + 1] = x * math.sin(a) + y * math.cos(a)
    if len(A) > 4 and ',' in A[4]: x, z, k = map(float, A[4].split(',')); e, l, f = (x, -1300, z + 40), (x, 0, z), k * 1300
    else: e, l, f = (0, -1500, 330), (0, 0, 238), 1500 * 1.85
    p.snimok(q, e, l, f, 720, 960, int(A[3]), (), .95, 5., (.72, .68, .62), (.62, .48, .33)).save(A[1])
