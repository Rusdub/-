"""Собранная лампа по нитям из готовых файлов (камни — без опоры): python3 vid_sborka.py папка выход.png поворот° путей [x,z,масштаб]"""
import sys, re, math, numpy as np; A = sys.argv; import vid as W_; V = W_.V; p = V.p; I = p.IDX
def niti(fn, cx, cy, box=None):
    r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); t = 0; x = y = z = 0.; o = []; on = False
    for l in open(fn):
        if l.startswith(';LAYER:'): on = True
        elif l[0] == 'T' and l[1:2].isdigit(): t = int(l[1])
        elif l[:3] in ('G0 ', 'G1 '):
            v = dict(r.findall(l)); nx = float(v.get('X', x)); ny = float(v.get('Y', y)); z = float(v.get('Z', z)); e = float(v.get('E', 0))
            if on and e > 0 and (nx != x or ny != y): o.append((x, y, z - .15, nx, ny, min(.4, e * 2.40528 / math.hypot(nx - x, ny - y) / .6 + .02), .17, I['x_' + 'krgw'[t]]))
            x, y = nx, ny
    q = np.array(o); a, b, c, d = box or (0, 185, 20, 140); q = q[(q[:, 0] > a) & (q[:, 0] < b) & (q[:, 1] > c) & (q[:, 1] < d) & (q[:, 3] > a) & (q[:, 3] < b) & (q[:, 4] > c) & (q[:, 4] < d)]; q[:, [0, 3]] -= cx; q[:, [1, 4]] -= cy; return q
if __name__ == '__main__':
    d = A[1]; P = niti(d + '/pod.gcode', 84, 62, (0, 170, 5, 113)); P[:, 2] = 21 - P[:, 2]; P[:, [0, 3]] *= -1; Q = [P]; z = 21.
    from multiprocessing import Pool
    N = [143, 208, 161, 168][::-1]; N = [168, 161, 208, 143, 238]
    with Pool(2) as pl: KK = pl.starmap(niti, [('%s/v%d.gcode' % (d, j), 92, 78) for j in (5, 4, 3, 2, 1)])
    for q, n in zip(KK, N): q[:, 2] += z; Q.append(q); z += n * .3
    s = niti(d + '/pod.gcode', 200, 150, (178, 222, 128, 172)); s = s[(s[:, 2] > 7.2)]; s[:, 2] += z - 7.2; Q.append(s); a = niti(d + '/ab.gcode', 128, 128, (0, 256, 0, 256)); a[:, 2] += z + 20.1; Q.append(a); print('камни до', z, 'абажур', z + 20, '…', z + 182)
    Q = np.vstack(Q).astype(np.float32); a = math.radians(float(A[3]))
    for k in (0, 3): x, y = Q[:, k].copy(), Q[:, k + 1].copy(); Q[:, k] = x * math.cos(a) - y * math.sin(a); Q[:, k + 1] = x * math.sin(a) + y * math.cos(a)
    if len(A) > 5: x, zz, k = map(float, A[5].split(',')); e, l, f = (x, -1300, zz + 40), (x, 0, zz), k * 1300
    else: e, l, f = (0, -1500, 330), (0, 0, 238), 1500 * 1.85
    p.snimok(Q, e, l, f, 720, 960, int(A[4]), (), .95, 5., (.72, .68, .62), (.62, .48, .33)).save(A[2])
