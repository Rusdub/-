"""Лампа в сборе по нитям из файлов: python3 vid_sbor.py низ.gcode абажур.gcode номер цвет_абажура(MAT) выход.png [путей] [свет]"""
import sys, numpy as np; A = sys.argv[:]; sys.argv = ['x', 'y']
import vid_g as v; p = v.p; O = v.O
N = v.niti(A[1], v.SL[int(A[3])]); S = v.niti(A[2], {}, 128., 128.) if False else None
import re
def ab(fn, m):
    r = re.compile(r'([XYE])(-?\d*\.?\d+)'); k = -1; x = y = 0.; o = []
    for l in open(fn):
        if l.startswith(';LAYER:'): k += 1
        elif l.startswith(';end_gcode'): break
        elif l[:3] in ('G0 ', 'G1 '):
            q = dict(r.findall(l)); nx, ny = float(q.get('X', x)), float(q.get('Y', y)); e = float(q.get('E', 0))
            if k >= 0 and e > 0 and (nx != x or ny != y): o.append((x - 128, y - 128, k * .3 + .15 + 238.2, nx - 128, ny - 128, .25, .17, p.IDX[m]))
            x, y = nx, ny
    return np.array(o, np.float32)
Q = np.vstack([N, ab(A[2], A[4])]); L = [(0, 0, 296., 22.)] if len(A) > 7 else (); W, H = 640, 900
im = p.snimok(Q, (0, -1700, 330), (0, 0, 205), 3.6 * H, W, H, int(A[6]) if len(A) > 6 else 20, L, *((.05, .3, (.02, .018, .017), (.16, .12, .09), 700.) if L else (.85, 5., (.66, .60, .52), (.62, .57, .50)))); im.save(A[5])
