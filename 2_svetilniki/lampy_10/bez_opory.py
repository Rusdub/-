"""Арка 1.3 без опоры, для картинки: python3 bez_opory.py вход.gcode выход.gcode"""
import sys, re, os, math
os.environ['ARKA'] = '1'; A = sys.argv[:]; sys.argv = ['x', 'y', 'pla']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen as B, figury
d = figury.f3(); M = (B.ZF - B.ZO) / (d['niz'] - d['verh']); cx, a, yc, yt = d['shchel']; X0 = 114.5 + (cx - d['os']) * M
r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; o = open(A[2], 'w')
for l in open(A[1], errors='ignore'):
    if l[:3] in ('G0 ', 'G1 '):
        v = {q: float(w) for q, w in r.findall(l.split(';')[0])}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); q = d['niz'] - (z - .15) / M; h = M * (0 if q <= yt else a if q >= yc else a * math.sqrt(1 - ((yc - q) / (yc - yt)) ** 2)) - .05
        if v.get('E', 0) > 0 and h > 0 and max(abs(x - X0), abs(nx - X0)) < h and 50 < ny < 150: l = re.sub(r' E\S+', '', l)
        x, y = nx, ny
    o.write(l)
