"""Дно: толщина и как на нём стоят стенки. Лестница-календарь 02.01.2027: дно 0,48 мм, обод одной нитью по краю — порвалось в руках.
python3 -I 0_proverka/dno.py файл.gcode"""
import sys, re, math, numpy as np
from PIL import Image, ImageDraw
def dno(f, D=.15, N=10):
    """(площадь пятна см², толщина дна мм, ширина опоры стенок на дне мм); дно — слои, залитые почти как первый. None — дна нет."""
    x = y = z = 0.; L = []; cur = None
    for l in open(f, errors='ignore'):
        if l.startswith(';LAYER:'):
            if len(L) >= N: break
            cur = []; L.append(cur); continue
        if cur is None or l[:3] not in ('G0 ', 'G1 '): continue
        q = dict(re.findall(r'([XYZE])(-?[\d.]+)', l)); nx, ny, e = float(q.get('X', x)), float(q.get('Y', y)), float(q.get('E', 0)); nz = float(q.get('Z', z))
        d = math.hypot(nx - x, ny - y)
        if e > 0 and d > .05: cur.append((x, y, nx, ny, e / d, z))
        x, y, z = nx, ny, nz
    if len(L) < 3: return None
    M = []; Z = []
    for c in L:
        im = Image.new('1', (int(256 / D),) * 2); d = ImageDraw.Draw(im)
        for a, b, p, q, e, h in c: d.line([(a / D, b / D), (p / D, q / D)], fill=1, width=3)
        M.append(np.array(im)); Z.append(max([h for *_, h in c] or [0]))
    S = [m.sum() * D * D / 100 for m in M]; k = 0
    while k < len(M) and (M[k] & M[0]).sum() > .6 * M[0].sum() and S[k] > .6 * S[0]: k += 1
    if S[0] < 40 or k >= len(M) or k == 0: return None
    return S[0], Z[k - 1]
if __name__ == '__main__': print('дно:', dno(sys.argv[1]))
