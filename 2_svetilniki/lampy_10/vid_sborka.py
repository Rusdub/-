"""Лампа в сборе по нитям из файлов, в пластиках владельца (28.12.2026): python3 vid_sborka.py номер корпус.gcode основание.gcode абажур.gcode выход.png [ширина высота путей]
Корпус — PLA, абажур — PETG, основание серое. Цвета полей по номерам — CV: светлое, тёмное, каркас с контуром, яркое; последним — абажур."""
import sys, os, re, math, numpy as np
A = sys.argv; sys.argv = ['x', 'y']; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../lampy_4']; import vid_g as V; p = V.p
PLA = dict(roz=(.62, .12, .22, .03, .45, .3), zel=(.008, .095, .055, .0, .25, .5), ser=(.075, .085, .10, .03, .45, .3), sal=(.36, .66, .16, .0, .25, .5), zol=(.72, .36, .045, .03, .5, .3), med=(.33, .115, .045, .03, .45, .3))
PETG = dict(zel=(.02, .38, .13), sin=(.018, .05, .30), kor=(.075, .020, .013), cher=(.012, .012, .014), zol=(.42, .25, .04), fiol=(.10, .04, .52), sir=(.52, .09, .42), kras=(.42, .010, .018), zhel=(.80, .42, .01), ser=(.36, .37, .39))
CV = {1: ('zol', 'zel', 'med', 'ser', 'zol'), 2: ('zol', 'dva', 'ser', 'med', 'sin'), 3: ('zol', 'zel', 'med', 'ser', 'kor'), 4: ('zol', 'ser', 'med', 'zel', 'kras'), 5: ('zol', 'zel', 'med', 'ser', 'zol'),
      6: ('zol', 'dva', 'med', 'zel', 'sir'), 7: ('zol', 'dva', 'med', 'ser', 'fiol'), 8: ('zol', 'sal', 'zel', 'dva', 'zel'), 9: ('zol', 'zel', 'med', 'ser', 'kor'), 10: ('zol', 'zel', 'ser', 'dva', 'sir'),
      11: ('ser', 'dva', 'zol', 'roz', 'zol'), 12: ('ser', 'dva', 'zol', 'roz', 'zol'), 13: ('ser', 'dva', 'zol', 'roz', 'zol'), 14: ('zel', 'ser', 'zol', 'med', 'zol')}      # 11–14 — lampy_4 (корпус вместе с подставкой); номер 25,5-сантиметровых: V255=1
V5 = 'V255' in os.environ; CEN = {2: (120., 100.) if V5 else (106., 100.), 3: (118.5, 100.) if V5 else (114.5, 100.)}; CEN.update({i: (86., 92.) for i in (11, 12, 13, 14)})
for k, c in PLA.items(): p.MAT['p_' + k] = c
for k, c in PETG.items(): p.MAT['t_' + k] = (*c, .0, .25, .5)
ND = 9
for j in range(ND): q = j / (ND - 1); p.MAT['d%d' % j] = (*(np.array((.70, .030, .22)) * (1 - q) + np.array((.045, .035, .42)) * q), .03, .45, .3)      # розово-синий: сторона нити меняет цвет
p.IDX.update({k: i for i, k in enumerate(p.MAT)})
def seg(fn, cx, cy, bash=False):
    c = fn + '.npy'
    if not os.path.exists(c):
        r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); t = 0; x = y = z = 0.; o = []; on = False
        for l in open(fn):
            if l[0] == ';':
                on |= l.startswith(';LAYER:')
                if l.startswith(';end_gcode'): break
            elif l[0] == 'T' and l[1:2].isdigit(): t = int(l[1])
            elif l[:3] in ('G0 ', 'G1 '):
                v = dict(r.findall(l.split(';')[0])); nx = float(v.get('X', x)); ny = float(v.get('Y', y)); z = float(v.get('Z', z)); e = float(v.get('E', 0))
                if on and e > 0 and (nx != x or ny != y): o.append((x, y, z, nx, ny, e * 2.40528 / math.hypot(nx - x, ny - y) / .3 / 2, t))
                x, y = nx, ny
        np.save(c, np.array(o, np.float32))
    q = np.load(c); q = q[~((q[:, 0] > 195) & (q[:, 1] > 200)) & (q[:, 1] < 232)] if bash else q; q = q.copy(); q[:, [0, 3]] -= cx; q[:, [1, 4]] -= cy; return q
def sob(q, m): return np.c_[q[:, 0], q[:, 1], q[:, 2] - .15, q[:, 3], q[:, 4], np.clip(q[:, 5] + .02, .15, .45), np.full(len(q), .17), m].astype(np.float32)
if __name__ == '__main__':
    n = int(A[1]); W, HH, spp = [int(v) for v in A[6:9]] or (520, 760, 14); cv = CV[n]; b = seg(A[2], *CEN.get(n, (106., 100.)), True); bez = n == 3 or n > 10; niz = 0. if bez else 24.9
    if n == 3: mx = (b[:, 0] + b[:, 3]) / 2; b = b[~((mx > -7.5) & (mx < 26) & (b[:, 2] < 92) & ~((mx > 23.4) & (b[:, 2] > 86)))]; b[b[:, 2] < 15, 6] = 3      # опора под сводом вынимается, низ ног серый
    f = np.clip((np.sin(np.arctan2(b[:, 1] + b[:, 4], b[:, 0] + b[:, 3]) * 2 + .6) + 1) / 2 * ND, 0, ND - 1).astype(int); m = np.zeros(len(b), int)
    for t, c in enumerate(cv[:4]): s = b[:, 6] == t; m[s] = [p.IDX['d%d' % j] for j in f[s]] if c == 'dva' else p.IDX['p_' + c]
    b[:, 2] += niz; Q = [sob(b, m)]; o = seg(A[4], 128., 128.); o[:, 2] += niz + (243.3 if V5 else 238.2 if bez else 213.3); Q.append(sob(o, np.full(len(o), p.IDX['t_' + cv[4]])))
    if not bez: o = seg(A[3], 128., 128.); o[:, 2] = 25.2 - o[:, 2]; o[:, [1, 4]] *= -1; Q.append(sob(o, np.full(len(o), p.IDX['t_ser'])))
    p.snimok(np.vstack(Q), (0, -1500, 300), (0, 0, 206), 3.1 * HH, W, HH, spp, (), .95, 5.0, (.80, .79, .76), (.74, .73, .70)).save(A[5])
