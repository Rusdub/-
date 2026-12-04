"""G-code → лицо спиннеров (нижние слои, вид снизу = как будет смотреться). python3 gcface.py in.gcode out.png cols"""
import sys, re, numpy as np
from PIL import Image, ImageDraw
path, out = sys.argv[1], sys.argv[2]; cols = [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in sys.argv[3].split(',')]
t = 0; x = y = z = e = 0.0; rel = False; seg = []
for ln in open(path, encoding='utf-8', errors='ignore'):
    if ln[:1] == 'T' and ln[1:2].isdigit(): t = int(ln[1:].split()[0]); continue
    if ln.startswith('M83'): rel = True
    if ln.startswith('M82'): rel = False
    if ln.startswith('G92'):
        m = re.search(r'E([-\d.]+)', ln); e = float(m.group(1)) if m else e; continue
    if not (ln.startswith('G1') or ln.startswith('G0')): continue
    p = dict(re.findall(r'([XYZE])([-\d.]+)', ln)); nx, ny, nz = float(p.get('X', x)), float(p.get('Y', y)), float(p.get('Z', z))
    de = 0
    if 'E' in p: ev = float(p['E']); de = ev if rel else ev - e; e = e if rel else ev
    if de > 0 and nz <= 0.65 and (nx != x or ny != y): seg.append((nz, t, x, y, nx, ny))
    x, y, z = nx, ny, nz
seg.sort(key=lambda s: -s[0])                      # вид снизу: нижний слой рисуется последним
a = np.array([s[2:] for s in seg]); lo = np.minimum(a[:, [0, 1]], a[:, [2, 3]]).min(0) - 2; hi = np.maximum(a[:, [0, 1]], a[:, [2, 3]]).max(0) + 2
S = 14; W, H = int((hi[0] - lo[0]) * S), int((hi[1] - lo[1]) * S)
im = Image.new('RGB', (W, H), (40, 40, 46)); dr = ImageDraw.Draw(im)
for zz, tt, x0, y0, x1, y1 in seg:
    f = lambda xx, yy: (W - (xx - lo[0]) * S, H - (yy - lo[1]) * S)        # снизу: зеркало X
    dr.line([f(x0, y0), f(x1, y1)], fill=cols[tt % len(cols)], width=int(0.42 * S))
im.save(out); print(out, len(seg))
