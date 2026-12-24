"""Стопа против напечатанных нитей (объём из vid_gcode.py), настоящие мм: STOPA=215 NOSOK=100 python3 posadka_g.py слои.pkl"""
import os, sys, numpy as np, posadka as p, forma as f
S = os.environ.get('VID', '/tmp/claude-0/s/129253375569/scratchpad/slip/g/'); nx, ny, nz, s, x0, y0 = [float(a) for a in open(S + 'dim').read().split()]; nx, ny, nz = int(nx), int(ny), int(nz)
V = np.memmap(S + 'f.bin', np.int8, 'r', shape=(nz, ny, nx))
import pickle; Z, H, L = pickle.load(open(sys.argv[1], 'rb')); import vid_gcode; ox, oy = vid_gcode.sdvig(L)
K = f.K                                                       # точки и ход — в мм формы, печатаются настоящие (× K)
def solid(x, y, z): i = ((np.asarray(x) * K - ox - x0) / s).astype(int).clip(0, nx - 1); j = ((np.asarray(y) * K - oy - y0) / s).astype(int).clip(0, ny - 1); k = ((np.asarray(z) - f.DZ) * K / s).astype(int).clip(0, nz - 1); return V[k, j, i] > 0
def run(x, y, z, d, m=200.):
    """Свободный ход от точки по направлению d, мм."""
    t = np.arange(0, m, .1); h = solid(x + d[0] * t, y + d[1] * t, z + d[2] * t); return (float(t[h.argmax()]) if h.any() else m) * K
print('по нитям: длина внутри на высоте 12 мм над стелькой: %.1f мм' % (run(-3, 0, f.zin(0.) + 12, (0, 1, 0)) + run(-3, 0, f.zin(0.) + 12, (0, -1, 0))))
print('от пальцев: ширина (на 12 и 25 мм) и высота по гребню против стопы'); yt = 127.5
for d in (8, 20, 40, 60, 75, 90, 105, 112):
    y = yt - d; c = p.mid(y); zi = float(f.zin(y)); w = [run(c, y, zi + h, (1, 0, 0)) + run(c, y, zi + h, (-1, 0, 0)) for h in (12, 25)]; print('  %3.0f мм: ширина %.0f/%.0f, стопа %.0f; высота %.0f, стопа %.0f' % (d * K, w[0], w[1], 2 * K * np.interp(d, p.T[:, 0], p.T[:, 1]), run(c, y, zi + 1, (0, 0, 1), 120), K * np.interp(d, p.T[:, 0], p.T[:, 2])))
print('дальше от пальцев, ширина на высоте %.0f/%.0f/%.0f мм:' % (18 * K, 45 * K, 54 * K), ['%.0f: %s' % (d * K, '/'.join('%.0f' % (run(p.mid(yt - d), yt - d, float(f.zin(yt - d)) + h, (1, 0, 0)) + run(p.mid(yt - d), yt - d, float(f.zin(yt - d)) + h, (-1, 0, 0))) for h in (18, 45, 54))) + ' стопа %.0f/%.0f/%.0f' % (2 * a * K, 2 * b * K, 2 * e * K) for d, a, b, e in p.P2])
