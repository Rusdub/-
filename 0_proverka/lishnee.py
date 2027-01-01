"""Лишний пластик: кольца ближе друг к другу, чем их ширина (обод абажура «Мукарнас» v5, 31.12.2026: три кольца на месте двух, на печати разошёлся нитями).
python3 -I lishnee.py файл.gcode [x0,x1,y0,y1 башня]. Считает в слое: сколько пластика выдавлено / сколько места под нитями. Больше 1,25 подряд от 1 мм высоты — СТОП."""
import re, sys, numpy as np
from shapely import linestrings, buffer, union_all
F = sys.argv[1]; T = [float(q) for q in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
A = np.pi * 1.75 ** 2 / 4; L = []; x = y = z = 0.; e = 0.; rel = True; c = None
P = re.compile(r'([XYZE])(-?[\d.]+)')
for l in open(F, errors='ignore'):
    if l.startswith(';LAYER:'): c = []; L.append([z, c]); continue
    if l.startswith('M82'): rel = False
    elif l.startswith('M83'): rel = True
    elif l.startswith('G92'): e = 0.
    if l[:3] not in ('G1 ', 'G0 '): continue
    d = dict(P.findall(l.split(';')[0])); a = float(d.get('X', x)); b = float(d.get('Y', y)); z = float(d.get('Z', z)); q = 0.
    if 'E' in d: v = float(d['E']); q = v if rel else v - e; e = v
    if c is not None and q > 0 and (a != x or b != y) and not (T and T[0] <= a <= T[1] and T[2] <= b <= T[3]):
        if not c: L[-1][0] = z
        c.append((x, y, a, b, q))
    x, y = a, b
L = [q for q in L if q[1]]; n = len(L); step = max(1, n // 110); R = []
I = sorted(set(range(1, min(n, 45), 3)) | set(range(45, n, step)))
for i in I:
    h = L[i][0] - L[i - 1][0]
    if not .05 < h < .6: continue
    c = np.array(L[i][1]); d = np.hypot(c[:, 2] - c[:, 0], c[:, 3] - c[:, 1]); k = d > .02; c, d = c[k], d[k]
    if d.sum() < 30: continue
    V = c[:, 4].sum() * A; w = np.clip(c[:, 4] * A / d / h, .2, 1.2)
    S = union_all(buffer(linestrings(c[:, :4].reshape(-1, 2, 2)), w / 2, quad_segs=2)).area; R.append((L[i][0], V / h / S))
bad = []; a = None
for z, q in R + [(1e9, 0)]:
    if q > 1.25: a = a or [z, z, q]; a[1] = z; a[2] = max(a[2], q)
    elif a: bad += [a] if a[1] - a[0] >= 1. else []; a = None
print('%s: лишний пластик: ' % F.split('/')[-1] + ('; '.join('СТОП z %.1f–%.1f, в %.2f раза больше места' % tuple(q) for q in bad) if bad else 'нет, самое большое %.2f' % max([q for _, q in R] or [0])))
