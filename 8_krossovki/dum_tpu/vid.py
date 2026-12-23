"""Быстрый вид формы (без пути сопла): python3 vid.py выход.png [шаг=0.5] [крупно]"""
import sys, os, subprocess, numpy as np
from multiprocessing import get_context
from PIL import Image
import forma as f
S = os.environ.get('VID', '/tmp/dum/'); os.makedirs(S, exist_ok=True); st = float(sys.argv[2]) if len(sys.argv) > 2 else .5; ZM = 110.
if not os.path.exists(S + 'vid2'):
    s = open('/home/user/-/8_idei_dizain/sumka_shelkunchik/vid.c').read(); s = s.replace('{.86, .62, .16}', '{.04, .42, .13}').replace('{.1, .1, .11}', '{.15, .15, .165}'); open(S + 'vid2.c', 'w').write(s); subprocess.run(['gcc', '-O3', '-march=native', '-fopenmp', '-o', S + 'vid2', S + 'vid2.c', '-lm'], check=True)
g = f.Grid(st)
def one(k): F, C = f.layer(g, (k + .5) * st); C = np.where(F > 0, C, 0); return np.concatenate([C[:, :0:-1], C], 1).astype(np.uint8)
def shot(shape, views, W, H, out, cols=2):
    nz, ny, nx = shape; L = []
    for i, (az, el, fo, dy, cz) in enumerate(views): subprocess.run([S + 'vid2', S + 'f.bin', str(nx), str(ny), str(nz), str(st), str(az), str(el), '900', str(fo), str(W), str(H), S + 'v%d.ppm' % i, str(nx * st / 2), str(ny * st / 2 + dy), str(cz)], check=True); L.append(Image.open(S + 'v%d.ppm' % i))
    n = (len(L) + cols - 1) // cols; o = Image.new('RGB', (W * cols, H * n)); [o.paste(q, ((i % cols) * W, (i // cols) * H)) for i, q in enumerate(L)]; o.save(out)
if __name__ == '__main__':
    n = int(ZM / st)
    with get_context('fork').Pool(4) as p: V = np.array(p.map(one, range(n), chunksize=6))
    V.tofile(S + 'f.bin'); top = np.nonzero(V.any((1, 2)))[0].max() * st; print(V.shape, 'высота %.0f' % top, 'объём см³: ч %.0f к %.1f б %.1f з %.1f' % tuple((V == c).sum() * st ** 3 / 1000 * f.K ** 3 for c in (1, 2, 3, 4)))
    if len(sys.argv) > 3: shot(V.shape, ((90, 44, 4900, 72, 42), (42, 28, 4300, 40, 42), (0, 9, 3100, 0, 36), (140, 34, 3300, 10, 36)), 1200, 1000, sys.argv[1])
    else: shot(V.shape, ((90, 46, 2900, 40, 40), (52, 32, 2400, 0, 40), (0, 12, 2300, 0, 40), (90, 14, 2900, 40, 40), (90, 89, 2300, 0, 40), (-60, 38, 2300, 0, 40)), 900, 900, sys.argv[1], 3)
