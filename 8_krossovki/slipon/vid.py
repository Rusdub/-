"""Вид формы: python3 vid.py выход.png [шаг=0.5] [набор видов: f|s|t|n|vse] [палитра=1]"""
import sys, os, subprocess, numpy as np
from multiprocessing import get_context
from PIL import Image
import uzor as f
S = os.environ.get('VID', '/tmp/claude-0/s/129253375569/scratchpad/slip/'); st = float(sys.argv[2]) if len(sys.argv) > 2 else .5; ZM = 101.
PAL = {'4': ((.105, .108, .118, .10), (.60, .035, .035, .07), (.045, .16, .60, .07), (.045, .16, .60, .08)), '1': ((.105, .108, .118, .10), (.125, .128, .14, .06), (.90, .89, .86, .05), (.05, .22, .62, .08)), '2': ((.58, .045, .04, .10), (.86, .84, .79, .04), (.115, .115, .125, .05), (.05, .22, .62, .08)), '3': ((.90, .89, .86, .06), (.06, .17, .46, .05), (.90, .89, .86, .05), (.62, .05, .05, .08))}
VI = {'f': (62, 27, 900, 2550, 12, -4, 38), 's': (4, 13, 900, 2700, 0, 2, 40), 'n': (90, 40, 900, 2700, 0, 20, 40), 't': (90, 74, 900, 2500, 0, 0, 30), 'p': (-62, 22, 900, 2650, 0, -6, 44), 'z': (-90, 16, 900, 4200, 0, -60, 48), 'v': (128, 42, 900, 2600, 0, 0, 40), 'd': (90, -89, 900, 2500, 0, 4, 10)}
def one(k): F, C = f.layer(g, (k + .5) * st); return (np.clip(F * 100, -127, 127)).astype(np.int8), C
def obem():
    n = int(ZM / st)
    with get_context('fork').Pool(4) as p: L = p.map(one, range(n), chunksize=4)
    V = np.array([a for a, _ in L]); C = np.array([b for _, b in L]); V.tofile(S + 'f.bin'); C.tofile(S + 'c.bin'); open(S + 'dim', 'w').write('%d %d %d %g %g %g' % (V.shape[2], V.shape[1], V.shape[0], st, g.x[0], g.y[0])); top = np.nonzero((V > 0).any((1, 2)))[0].max() * st; print(V.shape, 'верх %.1f' % top, 'см³: подошва %.0f верх %.0f белое %.1f яркое %.1f' % tuple(((C == c) & (V > 0)).sum() * st ** 3 / 1000 for c in (1, 2, 3, 4)))
def kadr(v, W, H, pal, spp=int(os.environ.get('SPP', 2)), k=1.):
    nx, ny, nz, s, x0, y0 = [float(a) for a in open(S + 'dim').read().split()]; az, el, di, fo, cx, cy, cz = v; pf = S + 'pal%s.txt' % pal; open(pf, 'w').write(''.join('%d %g %g %g %g\n' % ((i + 1,) + c) for i, c in enumerate(PAL[pal]))); o = S + 'k%d.ppm' % os.getpid(); subprocess.run([S + 'svet', S + 'f.bin', S + 'c.bin', '%d' % nx, '%d' % ny, '%d' % nz, '%g' % s, str(az), str(el), str(di), str(fo * k), str(W), str(H), o, str(cx - x0), str(cy - y0), str(cz), pf, str(spp), '0' if el < 0 else '1'], check=True); return Image.open(o).copy()
if __name__ == '__main__':
    out = sys.argv[1]; vs = sys.argv[3] if len(sys.argv) > 3 else 'fsnp'; pal = sys.argv[4] if len(sys.argv) > 4 else '1'; W, H = 900, 640
    if st > 0: g = f.Grid(st); obem()
    L = [kadr(VI[c], W, H, pal) for c in vs]; cols = 2 if len(L) > 1 else 1; o = Image.new('RGB', (W * cols, H * ((len(L) + cols - 1) // cols)), 'white'); [o.paste(q, ((i % cols) * W, (i // cols) * H)) for i, q in enumerate(L)]; o.save(out)
