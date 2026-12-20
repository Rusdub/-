"""Подставка «3 шара» (вариант 1 с фото) под плафон 236×236×156. Полая оболочка: снаружи звёздное плетение, изнутри гладкое кольцо.
Шары — коричневый PETG (слот 2), 2 пояса между шарами — розовый PETG (слот 1). Низ шаров «луковкой» 45°, верх — не круче 45°
(стенка оболочки нигде не висит). Снизу сзади вырез под провод «домиком». Замок и площадка под патрон — потом, сверху (ZTOP)."""
import math, sys, numpy as np
from shapely.geometry import Point, LineString, box
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
PINK, BROWN = 0, 1
W = 0.45; WS = 0.75; H = 0.3; PITCH, DEPTH, BAND = 3.9, 2.2, 3.0
def K(w, h): return w * h / (0.75 * 0.3)
CX, CY = 128.0, 128.0
# профиль: (z, r) опорные точки; между ними — сглаживание, наклон не круче 45°
def bulge(z0, rb, R, rt, Ht):
    h1 = R - rb; h3 = R - rt; mid = Ht - h1 - h3
    assert mid > 0, (rb, R, rt, Ht)
    return [(z0, rb), (z0 + h1, R), (z0 + h1 + mid, R), (z0 + Ht, rt)]
# «трубы» как у плафона: 3 мягких кольца, сужаются кверху; между ними розовые пояса; шейка и воротник под замок
TUBES = [(0.0, 45.0, 68.0, 61.0, 12.0), (45.0, 85.0, 61.0, 52.0, 10.0), (85.0, 120.0, 52.0, 42.0, 9.0)]
RINGS = [(42.5, 47.5), (82.5, 87.5), (117.5, 122.5)]
NECK = [(120.0, 42.0), (132.0, 31.0), (150.0, 30.0), (172.5, 52.5)]
ZTOP = NECK[-1][0]
zz = np.arange(0, ZTOP + 0.01, 0.05); rr = np.zeros_like(zz)
for i, z in enumerate(zz):
    for z0, z1, r0, r1, A in TUBES:
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0); rr[i] = r0 + (r1 - r0) * t + A * math.sin(math.pi * t); break
    else:
        rr[i] = np.interp(z, [p[0] for p in NECK], [p[1] for p in NECK])
for _ in range(40):
    rr[1:-1] = 0.25 * rr[:-2] + 0.5 * rr[1:-1] + 0.25 * rr[2:]
slope = np.abs(np.diff(rr)) / 0.05; print('макс. наклон стенки %.2f (1.0 = 45°)' % slope.max())
def rad(z): return float(np.interp(z, zz, rr))
def star_loop(r, band):
    L = 2 * math.pi * r; N = max(8, round(L / PITCH)); n = N * 16; ph = 0.5 * (band % 2)
    u = np.arange(n) / n * N + ph; q = u - np.floor(u); d = DEPTH * (1 - np.abs(2 * q - 1)) + WS / 2
    th = 2 * math.pi * np.arange(n) / n; R_ = r - d
    Q = np.c_[CX + R_ * np.cos(th), CY + R_ * np.sin(th)]; return np.vstack([Q, Q[:1]])
def circle(r):
    th = np.linspace(0, 2 * math.pi, 721); return np.c_[CX + r * np.cos(th), CY + r * np.sin(th)]
def notch_hw(zc):                                             # вырез под провод сзади: 10 мм шириной, «домик» 45°
    if zc >= 9.0: return 0.0
    return 5.0 if zc < 4.0 else max(0.0, 5.0 - (zc - 4.0))
NOTCH_DIR = -math.pi / 2
o = Out(); o.tool = BROWN; o.ch = 0
def tool(t, z):
    if t == o.tool: return
    n = o.ch; px = 224 + (n % 5) * 5.5; py = 28
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S200 T%d\nT%d\nM109 S240 T%d' % (z + 3, o.tool, t, t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E4.0 F1200\nG1 E3.0 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 45; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
def draw(pts, z, f, k, cut=None):
    ls = LineString(pts); pieces = [ls] if cut is None else list(getattr(ls.difference(cut), 'geoms', [ls.difference(cut)]))
    for q in pieces:
        if q.is_empty or q.length < 0.5: continue
        c = list(q.coords)
        d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
        if d > 2: o.mv(c[0][0], c[0][1], z)
        for x, y in c[1:]: o.ex(x, y, z, f, k)
zs = [round(H * (i + 1), 3) for i in range(int(ZTOP / H))]
for i, z in enumerate(zs):
    o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S120")
    zc = z - H / 2; r = rad(zc); band = int(zc // BAND)
    pink = any(a <= zc < b for a, b in RINGS)
    tool(PINK if pink else BROWN, z)
    hw = notch_hw(zc); cut = None
    if hw > 0.2:
        cut = box(-hw, -200, hw, 0)
        from shapely import affinity
        cut = affinity.translate(affinity.rotate(cut, math.degrees(NOTCH_DIR) + 90, origin=(0, 0)), CX, CY)
    fw = 600 if i == 0 else 1440
    draw(star_loop(r, band), z, fw, K(WS, H), cut)
    draw(circle(r - DEPTH - WS * 0.5 - W * 0.45), z, 900 if i == 0 else 2400, K(W, H), cut)
    if cut is not None:                                       # щёки выреза
        for s_ in (-1, 1):
            a = NOTCH_DIR; ex, ey = math.cos(a), math.sin(a); nx_, ny_ = -ey, ex; off = s_ * (hw + W / 2)
            p0 = (CX + nx_ * off + ex * (r - DEPTH - 1.6), CY + ny_ * off + ey * (r - DEPTH - 1.6)); p1 = (CX + nx_ * off + ex * (r - 0.3), CY + ny_ * off + ey * (r - 0.3))
            draw([p0, p1], z, 1200, K(W, H))
tt = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = o.e * kk
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "Svetilnik V2 stand 3 balls")
head = head.replace("M104 S240 T{t}", "M104 S240 T{t}\nM104 S200 T0")
out = "Podstavka_trubki_bez_zamka.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot="1,2", t=BROWN))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g="%.2f" % g, gt=g).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM140 S0"))
print("%s: %d ч %d мин, %.1f г, высота %.1f, слоёв %d, смен %d" % (out, tt // 3600, tt % 3600 // 60, g, ZTOP, o.L, o.ch))
np.save('profil_trubki.npy', np.c_[zz, rr])  # для вида
