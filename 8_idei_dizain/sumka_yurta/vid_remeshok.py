"""Вид ремешка: python3 vid_remeshok.py сумка.gcode ремешок.gcode выход.jpg [путей]. Слева сумка с ремешком (концы уходят за кадр), справа лента вблизи на столе."""
import sys, math, numpy as np
from scipy.spatial import cKDTree
from PIL import Image
import vid_yurta as v, gen_yurta as g, remeshok as r
def polosa(n, lo, st, F, C):
    nx, ny, nz = n; a = g.osi(137.)[0]; q = np.linspace(-math.pi / 2, 0, 40)
    R = np.vstack([[(a - 8, 136.)], np.c_[a + 6 + 9 * np.cos(q), 145 + 9 * np.sin(q)], [(a + 9, 190.), (a - 8, 330.)]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(R, axis=0).T))]; s = np.arange(0, L[-1], .2); P = np.c_[np.interp(s, L, R[:, 0]), np.interp(s, L, R[:, 1])]; T = np.gradient(P, axis=0); T /= np.hypot(*T.T)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]
    X = lo[0] + (np.arange(nx) + .5) * st; Y = lo[1] + (np.arange(ny) + .5) * st; Z = (np.arange(nz) + .5) * st; iy = np.nonzero(np.abs(Y) < 6)[0]; w = Y[iy] + 6; k = np.clip((w / .3).astype(int), 0, r.NL - 1); sm = [r.smesh(i, s, 9999) for i in range(r.NL)]; kod = {0: 1, 1: 4, 2: 2, 3: 5}; D = cKDTree(P)
    for sg in (1, -1):
        ix = np.nonzero((X * sg > a - 60) & (X * sg < a + 20))[0]; iz = np.nonzero(Z > 118)[0]; xx, zz = np.meshgrid(ix, iz); Q = np.c_[X[xx.ravel()] * sg, Z[zz.ravel()]]; d, i = D.query(Q, distance_upper_bound=2.2); ok = np.isfinite(d); xx, zz, i, Q = xx.ravel()[ok], zz.ravel()[ok], i[ok], Q[ok]; off = ((Q - P[i]) * N[i]).sum(1)
        for j, kk in zip(iy, k):
            u = np.max([.27 - np.abs(off - c[i]) for c in sm[kk]], axis=0); m = u > -1.2; f = np.clip(100 * u[m], -127, 127).astype(np.int8); I = (zz[m], np.full(m.sum(), j), xx[m]); cc = C[I]; cc[f > 0] = kod[r.CV[kk]]; C[I] = cc; F[I] = np.maximum(F[I], f)
        b = np.hypot(X, 0) ; ix = np.nonzero(np.abs(X * sg - (a - 8)) < 1.5)[0]; iz = np.nonzero(np.abs(Z - 136) < 14)[0]; s_ = np.ix_(iz, iy, ix); F[s_] = 100; C[s_] = np.array([kod[r.CV[q]] for q in k], np.uint8)[None, :, None]
if __name__ == '__main__':
    st = .26; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 24; v.bins(); A = v.niti(sys.argv[2]); A = A[A[:, 0] + g.BX < 203]; A[:, [0, 2]] += g.BX - 108; A[:, [1, 3]] += g.BY - 132; n, lo = v.obem(A, .2); b = v.kadr((-60, 38, 1000, 6200, 0, 0, 5), 1000, 1300, 'k', n, lo, .2, spp); b.save(v.S + 'lenta.png'); print('лента', flush=True)
    A = v.niti(sys.argv[1]); n, lo = v.obem(A, st); nx, ny, nz = n; h = int(300 / st); F, C = [np.concatenate([np.fromfile(v.S + f, t).reshape(nz, ny, nx), np.full((h - nz, ny, nx), z, t)]) for f, t, z in (('f.bin', np.int8, -127), ('c.bin', np.uint8, 0))]
    n = [nx, ny, h]; polosa(n, lo, st, F, C); F.tofile(v.S + 'f.bin'); C.tofile(v.S + 'c.bin'); a = v.kadr((-55, 15, 1000, 4600, 0, 0, 138), 1000, 1300, 'k', n, lo, st, spp); o = Image.new('RGB', (2010, 1300), 'white'); o.paste(a, (0, 0)); o.paste(b, (1010, 0)); o.save(sys.argv[3], quality=92); print('готово', flush=True)
