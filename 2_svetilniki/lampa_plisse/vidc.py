import re, sys, math
from PIL import Image, ImageDraw
F, OUT = sys.argv[1], sys.argv[2]; EL = math.radians(float(sys.argv[3]) if len(sys.argv) > 3 else 15)
import os; FL = float(os.environ.get("FLIP", 0)); S = float(sys.argv[4]) if len(sys.argv) > 4 else 12; ZC = float(sys.argv[5]) if len(sys.argv) > 5 else 0; x = y = z = 0; segs = []
for l in open(F):
    m = re.match(r'G([01]) X([\d.]+) Y([\d.]+)(?: Z([\d.]+))?(?: E([\d.]+))?', l)
    if l.startswith('G0 Z') or l.startswith('G1 Z'): z = float(l.split('Z')[1].split()[0]); continue
    if m:
        nx, ny = float(m[2]), float(m[3]); nz = float(m[4]) if m[4] else z
        if m[1] == '1' and m[5] and float(m[5]) > 0: segs.append((x, y, FL - z if FL else z, nx, ny, FL - nz if FL else nz))
        x, y, z = nx, ny, nz
SEC = os.environ.get("SECOND")
if SEC:
    f2, fl2, off = SEC.split(':'); fl2 = float(fl2); off = float(off); x = y = z = 0
    for l in open(f2):
        m = re.match(r'G([01]) X([\d.]+) Y([\d.]+)(?: Z([\d.]+))?(?: E([\d.]+))?', l)
        if l.startswith('G0 Z') or l.startswith('G1 Z'): z = float(l.split('Z')[1].split()[0]); continue
        if m:
            nx, ny = float(m[2]), float(m[3]); nz = float(m[4]) if m[4] else z
            if m[1] == '1' and m[5] and float(m[5]) > 0: segs.append((x, y, off + fl2 - z, nx, ny, off + fl2 - nz))
            x, y, z = nx, ny, nz
def pr(px, py, pz):
    X, Y = px - 128, py - 128
    d = Y * math.cos(EL) - pz * math.sin(EL) * 0     # глубина: от камеры по -Y
    return X, -(pz * math.cos(EL) + Y * math.sin(EL)), -Y
W, Hh = 860, 700; im = Image.new('RGB', (W, Hh), (245, 245, 242)); d = ImageDraw.Draw(im)
L = []
for s in segs:
    a = pr(*s[:3]); b = pr(*s[3:]); mx, my = (s[0] + s[3]) / 2 - 128, (s[1] + s[4]) / 2 - 128
    r = math.hypot(mx, my) or 1; dx, dy = s[3] - s[0], s[4] - s[1]; ln = math.hypot(dx, dy) or 1
    nx_, ny_ = dy / ln, -dx / ln
    if nx_ * mx + ny_ * my < 0: nx_, ny_ = -nx_, -ny_          # нормаль наружу
    lit = 0.15 + 0.85 * max(0.0, -ny_ * 0.75 + nx_ * 0.55)
    L.append(((a[2] + b[2]) / 2, a, b, lit))
L.sort(key=lambda t: t[0])
for depth, a, b, lit in L:
    c = int(60 + 170 * lit); col = (c, int(c * 0.55), int(c * 0.32))
    d.line([(W / 2 + a[0] * S, Hh / 2 + (a[1] + ZC) * S), (W / 2 + b[0] * S, Hh / 2 + (b[1] + ZC) * S)], fill=col, width=max(2, int(0.65 * S)))
im.save(OUT)
