"""Вид косы: python3 vid_kosa.py сумка.gcode коса.gcode выход.jpg [путей]. Слева сумка с косой (концы за кадром), справа коса вблизи на столе."""
import sys, math, numpy as np
from scipy.spatial import cKDTree
from PIL import Image
import vid_yurta as v, gen_yurta as g, kosa as r
def polosa(n, lo, st, F, C):
    nx, ny, nz = n; a = g.osi(137.)[0]; q = np.linspace(-math.pi / 2, 0, 40); R = np.vstack([[(a - 8, 134.5)], np.c_[a + 6 + 9 * np.cos(q), 143.5 + 9 * np.sin(q)], [(a + 9, 190.), (a - 8, 330.)]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(R, axis=0).T))]; s = np.arange(0, L[-1], .1); P = np.c_[np.interp(s, L, R[:, 0]), np.interp(s, L, R[:, 1])]; T = np.gradient(P, axis=0); T /= np.hypot(*T.T)[:, None]; N = np.c_[T[:, 1], -T[:, 0]]
    X = lo[0] + (np.arange(nx) + .5) * st; Y = lo[1] + (np.arange(ny) + .5) * st; Z = (np.arange(nz) + .5) * st; iy = np.nonzero(np.abs(Y) < 16.5)[0]; D = cKDTree(P); H = r.vysoty(s[:, None], Y[iy][None], 9999.)
    for sg in (1, -1):
        ix = np.nonzero((X * sg > a - 60) & (X * sg < a + 22))[0]; iz = np.nonzero(Z > 116)[0]; xx, zz = np.meshgrid(ix, iz); xx, zz = xx.ravel(), zz.ravel(); Q = np.c_[X[xx] * sg, Z[zz]]; d, i = D.query(Q, distance_upper_bound=5.); ok = np.isfinite(d); xx, zz, i, Q = xx[ok], zz[ok], i[ok], Q[ok]; off = ((Q - P[i]) * N[i]).sum(1)
        for jj, j in enumerate(iy):
            hb, hr = H[0][i, jj], H[2][i, jj]; u = np.minimum(np.maximum(hb, hr) - off, off) * .75; m = u > -1.2; f = np.clip(100 * u[m], -127, 127).astype(np.int8); I = (zz[m], np.full(m.sum(), j), xx[m]); cc = C[I]; cc[f > 0] = np.where(hr[m] > hb[m], 2, 1)[f > 0]; C[I] = cc; F[I] = np.maximum(F[I], f)
if __name__ == '__main__':
    st = .26; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 24; v.bins(); A = v.niti(sys.argv[2]); A = A[A[:, 0] + g.BX < 203]; A[:, [0, 2]] += g.BX - 103; A[:, [1, 3]] += g.BY - 136; n, lo = v.obem(A, .2); b = v.kadr((-60, 48, 1000, 5700, 0, 0, 2), 1000, 1300, 'k', n, lo, .2, spp); b.save(v.S + 'lenta.png'); print('коса', flush=True)
    A = v.niti(sys.argv[1]); n, lo = v.obem(A, st); nx, ny, nz = n; h = int(300 / st); F, C = [np.concatenate([np.fromfile(v.S + f, t).reshape(nz, ny, nx), np.full((h - nz, ny, nx), z, t)]) for f, t, z in (('f.bin', np.int8, -127), ('c.bin', np.uint8, 0))]
    n = [nx, ny, h]; polosa(n, lo, st, F, C); F.tofile(v.S + 'f.bin'); C.tofile(v.S + 'c.bin'); a = v.kadr((-48, 15, 1000, 4600, 0, 0, 138), 1000, 1300, 'k', n, lo, st, spp); o = Image.new('RGB', (2010, 1300), 'white'); o.paste(a, (0, 0)); o.paste(b, (1010, 0)); o.save(sys.argv[3], quality=92); print('готово', flush=True)
