"""Вид по нитям из файла: python3 vid_g.py файл.gcode номер выход.png [поворот°] [крупно: x,z,масштаб] [путей]"""
import sys, re, math, numpy as np; A = sys.argv; sys.argv = ['x', 'y']
import obem as O; p = O.p; p.IDX.update(O.mat())
SL = [dict(zip((2, 3, 1, 0), ('l4_g', 'l4_p', 'l4_f', 'l4_s')))] * 3 + [{2: 'l4_g', 3: 'l4_r', 1: 'l4_k', 0: 'l4_z'}]
def niti(fn, m, cx=86., cy=92.):
    r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); t = 0; x = y = 0.; z = 0.; o = []; on = False
    for l in open(fn):
        if l[0] == ';':
            if l.startswith(';LAYER:'): on = True
            if l.startswith(';end_gcode'): break
        elif l[0] == 'T' and l[1:2].isdigit(): t = int(l[1])
        elif l[:3] in ('G0 ', 'G1 '):
            v = dict(r.findall(l)); nx = float(v.get('X', x)); ny = float(v.get('Y', y)); z = float(v.get('Z', z)); e = float(v.get('E', 0))
            if on and e > 0 and (nx != x or ny != y): d = math.hypot(nx - x, ny - y); o.append((x, y, z, nx, ny, e * 2.40528 / d / .3 / 2, t))
            x, y = nx, ny
    q = np.array(o); q = q[(q[:, 0] < 190) | (q[:, 1] < 190)]; q = q[q[:, 1] < 200]; mm = np.array([p.IDX[m.get(k, 'l4_w')] for k in range(4)])[q[:, 6].astype(int)]
    return np.c_[q[:, 0] - cx, q[:, 1] - cy, q[:, 2] - .15, q[:, 3] - cx, q[:, 4] - cy, np.clip(q[:, 5] + .02, .15, .4), np.full(len(q), .17), mm].astype(np.float32)
if __name__ == '__main__':
    i = int(A[2]); Q = niti(A[1], SL[i]); a = math.radians(float(A[4]) if len(A) > 4 else 0); spp = int(A[6]) if len(A) > 6 else 30
    for k in (0, 3): x, y = Q[:, k].copy(), Q[:, k + 1].copy(); Q[:, k] = x * math.cos(a) - y * math.sin(a); Q[:, k + 1] = x * math.sin(a) + y * math.cos(a)
    if len(A) > 5 and A[5] != '-': x, z, k = map(float, A[5].split(',')); e, l, f = (x, -900, z + 90), (x, 0, z), k * 900
    else: e, l, f = (0, -1100, 230), (0, 0, 128), 3.7
    W, H = 640, 900; p.snimok(Q, e, l, f * H if f < 100 else f * H / 900, W, H, spp, (), .85, 5.0, (.66, .60, .52), (.62, .57, .50)).save(A[3])
