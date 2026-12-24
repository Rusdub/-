"""Вид пробной сумочки по нитям из файла, с прозрачностью: python3 vid_sumochka.py файл.gcode выход.png вид(g|z|v|k) [шаг=0.13] [путей=64]"""
import sys, os, re, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
import vid_yurta as v
KOD = {0: 1, 1: 4, 2: 2, 3: 5}
def niti(fn):
    x = y = z = 0.; h = .3; t = 0; L = -1; R = []; r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
    for l in open(fn, errors='ignore'):
        if l.startswith(';LAYER:'): L += 1; continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l[0] == 'T' and l[1:2].isdigit(): t = int(l[1]); continue
        if l[:3] not in ('G0 ', 'G1 '): continue
        q = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny, z = q.get('X', x), q.get('Y', y), q.get('Z', z); d = math.hypot(nx - x, ny - y); e = q.get('E', 0.)
        if L >= 0 and e > 0 and d > 1e-3 and max(nx, x) < 200: R.append((x - 160., y - 100., nx - 160., ny - 100., z, h, min(e * 2.40528 / h / d / 1.02, 1.1), KOD[t]))
        x, y = nx, ny
    return np.array(R, np.float32)
def kadr(c, W, H, n, lo, st, spp):
    az, el, di, fo, cx, cy, cz = c; m = v.S + 'mat4.txt'; open(m, 'w').write('1 0 .020 .020 .023 .55\n2 1 %s .3\n4 1 %s .3\n5 1 %s .3\n' % (v.CV['k'], v.CV['s'], v.CV['z'])); o = v.S + 'p%d.f32' % os.getpid()
    a = [v.S + 'steklo', v.S + 'f.bin', v.S + 'c.bin', *map(str, n), '%g' % st, str(az), str(el), str(di), str(fo), str(W), str(H), o, str(cx - lo[0]), str(cy - lo[1]), str(cz), m, str(spp), '1', '1']
    subprocess.run(a, check=True); A, B = np.fromfile(o, np.float32).reshape(2, H, W, 3); os.remove(o); k = .62; return Image.fromarray((255 * v.chisto(v.ton(A, k), v.ton(B, k))).clip(0, 255).astype(np.uint8))
VS = {'g': (-62, 21, 400, 6400, 0, -1, 18.5, 1000, 860), 'z': (74, 14, 400, 4300, 0, 0, 19.5, 700, 476), 'v': (-70, 50, 400, 4300, 0, -1, 18, 700, 476), 'k': (-78, 10, 400, 9800, 1, -12, 11, 700, 476)}
if __name__ == '__main__':
    fn, out, q = sys.argv[1:4]; st = float(sys.argv[4]) if len(sys.argv) > 4 else .13; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 64; v.bins(); A = niti(fn); n, lo = v.obem(A, st); *c, W, H = VS[q]; kadr(c, W, H, n, lo, st, spp).save(out)
