"""Цвета: слот 1 — зелёный PLA (полосы), слот 2 — медный шёлк PLA (корпус). PLA 225°, стол 60°.
Подставка «трубки» под плафон 191 PLA, который напечатан с замком 236 (отверстие Ø101, язычки Ø93,6). Гнездо под патрон E27 сверху; второй E27 снизу гнезда на общей трубке M10 (смотрит вниз), вставляется через люк Ø60 в дне.
 Полая оболочка: снаружи звёздное плетение, изнутри гладкое кольцо.
Шары — коричневый PETG (слот 2), 2 пояса между шарами — розовый PETG (слот 1). Низ шаров «луковкой» 45°, верх — не круче 45°
(стенка оболочки нигде не висит). Снизу сзади вырез под провод «домиком». Замок и площадка под патрон — потом, сверху (ZTOP)."""
import math, re, sys, numpy as np
from shapely.geometry import Point, LineString, box
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from shapely import affinity
from shapely.geometry import Polygon
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, "geoms") else [g]) if not x.is_empty]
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
TUBES = [(0.0, 38.2, 57.8, 51.8, 10.2), (38.2, 72.2, 51.8, 44.2, 8.5), (72.2, 102.0, 44.2, 35.7, 7.6)]   # ×0,85
RINGS = [(36.0, 40.4), (70.0, 74.4), (99.8, 104.2)]
NECK = [(102.0, 35.7), (108.0, 32.0), (124.0, 32.0), (152.0, 57.0)]   # раструб шире: воротник замка Ø102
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
o = Out(); o.tool = BROWN; o.ch = 0; TPU = -1
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = math.hypot(reg.bounds[2] - reg.bounds[0], reg.bounds[3] - reg.bounds[1]) / 2 + 2;'))
def tool(t, z):
    if t == o.tool: return
    n = o.ch; px = 224 + (n % 5) * 5.5; py = 28
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S180 T%d\nT%d\nM109 S225 T%d' % (z + 3, o.tool, t, t))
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
# ---- верх: замок (как пробник) + держатель патрона E27 ----
SX = 156 / 124.5; _z, PL_T, RC, RG = np.load('../lock3.npy')   # замок как в напечатанном плафоне (lock3: Ø101); язычки плафона шириной 11×1,253
LOCK_DR = 0.45                   # по примерке пробника Ø81,4: свободно ~1 мм → воротник шире
RC += 0.04; RG += 0.0           # зазоры с запасом на «слоновью ногу» плафона: воротник 0,45 мм до отверстия, шейка 0,4 мм до язычков
RI = RG - 1.2; SH = 0.6; GT = PL_T + 0.6; TOPL = SH + GT + (RC - RG) + 0.6
RT = RI + 0.6                    # трубка-опора
R_HOLE, NFIN = 5.25, 36                 # отверстие Ø10,5 под трубку патрона и провод
R_CUP, CUP_T, CUP_D, FLOOR = 22.5, 1.8, 15.0, 1.5   # гнездо E27: внутри Ø40,8, стенка 1,8, глубина 15, дно 1,5
from shapely.ops import unary_union as _uu
def _ring(a_, b_): return Point(CX, CY).buffer(b_, 256).difference(Point(CX, CY).buffer(a_, 256))
ENT = _uu([affinity.rotate(box(CX + RG - 0.2, CY - 7.3 * SX, CX + RC + 3, CY + 7.3 * SX), k * 120, origin=(CX, CY)) for k in range(3)])
def lock_region(zl):
    if zl < SH: return _ring(RI, ZR_TOP - 0.2)          # заплечик Ø104,6 лежит на зубцах плетения
    z_ = zl - SH
    if z_ < GT: return _ring(RI, RG)
    if zl < TOPL: return _ring(RI, min(RC, RG + (z_ - GT))).difference(ENT).union(_ring(RI, RG))
    return None
ZR_TOP = 57.0
ZFIN = RI - R_CUP                # рёбра 45° сходятся к стенке гнезда
ZEND = ZTOP + ZFIN + FLOOR + CUP_D
zs = [round(H * (i + 1), 3) for i in range(int(ZEND / H))]
for i, z in enumerate(zs):
    o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S200")   # PLA
    zc = z - H / 2
    if zc >= ZTOP:
        tool(BROWN, z); zl = zc - ZTOP
        R_ = lock_region(zl)
        if R_ is not None:
            rest = concentric(R_, z, 3600, K(W, H)); lines(rest.buffer(-W * 0.3), z, math.radians(45 + 90 * i), 3600, K(W, H))
        rin = max(R_CUP, RI - zl); rout = RI + 0.3 if zl < TOPL else max(rin + 2.0, RI - (zl - TOPL))
        if zl < ZFIN:
            for k in range(NFIN):
                a_ = 2 * math.pi * k / NFIN; ca, sa = math.cos(a_), math.sin(a_)
                for off in (-0.22, 0.22):
                    p0 = (CX + rin * ca - off * sa, CY + rin * sa + off * ca); p1 = (CX + rout * ca - off * sa, CY + rout * sa + off * ca)
                    q0, q1 = (p0, p1) if k % 2 == 0 else (p1, p0)
                    dd = math.hypot(q0[0] - o.x, q0[1] - o.y)
                    if dd > 15: o.mv(q0[0], q0[1], z)
                    elif dd > 0.01:
                        o.b.append('G0 X%.3f Y%.3f F12000' % q0); o.t += dd / 200; o.x, o.y = q0
                    o.ex(q1[0], q1[1], z, 2400, K(W, H))
        for m in range(4):                                       # стенка гнезда: кольцо — только когда под ним уже есть концы рёбер
            rm = R_CUP + W / 2 + m * W
            if RI - zl <= rm + 0.25: draw(circle(rm), z, 1800, K(W, H))
        if zl >= ZFIN + FLOOR:                                   # 6 пружинящих рёбер: держат патрон Ø40…44
            for k_ in range(6):
                a0 = 2 * math.pi * k_ / 6; a1 = a0 + 0.17
                draw([(CX + (R_CUP + 0.1) * math.cos(a0), CY + (R_CUP + 0.1) * math.sin(a0)), (CX + 19.9 * math.cos(a1), CY + 19.9 * math.sin(a1))], z, 1200, K(W, H))
        if ZFIN - 0.01 <= zl < ZFIN + 0.29:                      # дно гнезда, 1-й слой — паутинка от стенки внутрь
            rho = R_CUP - 0.05
            while rho > R_HOLE + 0.2:
                c_ = circle(rho); o.mv(c_[0][0], c_[0][1], z); draw(c_, z, 600 if rho > R_CUP - 4 else 900, K(W, H)); rho -= 0.42
        elif ZFIN + 0.29 <= zl < ZFIN + FLOOR:
            fl = _ring(R_HOLE, R_CUP + 0.1)
            rest = concentric(fl, z, 1800, K(W, H)); lines(rest.buffer(-W * 0.3), z, math.radians(45 + 90 * i), 1800, K(W, H))
        continue
    r = rad(zc); band = int(zc // BAND)
    pink = any(a <= zc < b for a, b in RINGS)
    tool(PINK if pink else BROWN, z)
    hw = notch_hw(zc); cut = None
    if hw > 0.2:
        cut = box(-hw, -200, hw, 0)
        from shapely import affinity
        cut = affinity.translate(affinity.rotate(cut, math.degrees(NOTCH_DIR) + 90, origin=(0, 0)), CX, CY)
    fw = 600 if i == 0 else 1800
    _sl = star_loop(r, band)[:-1]; _n = len(_sl); _N = max(8, round(2 * math.pi * r / PITCH))
    _sh = ((i * 37) % _N) * (_n // _N)                 # начало слоя каждый раз в другом зубце — нет вертикального шва
    _sl = np.roll(_sl, -_sh, axis=0); _sl = np.vstack([_sl, _sl[:1]])
    draw(_sl, z, fw, K(WS, H), cut)
    _a0 = 2 * math.pi * _sh / _n
    if zc > 124:                   # опора замка: кольца от RT до внутренней стенки раструба, каждое встаёт на стенку
        rin_w = r - DEPTH - WS * 0.5 - W * 0.45
        rho = RT
        while rho <= rin_w - 0.3:
            draw(circle(rho), z, 2400, K(W, H)); rho += 0.45
    if i < 3:                                                 # дно: 3 тонких слоя (внутри гладкой стенки нет — только плетение)
        dno = Point(CX, CY).buffer(r - DEPTH - WS * 0.5 + 0.1, 256).difference(Point(CX, CY).buffer(30.0, 256))   # люк Ø60 — вставить нижний патрон и лампу G45
        rest = concentric(dno, z, 900 if i == 0 else 2400, K(W, H)); lines(rest.buffer(-W * 0.3), z, math.radians(45 + 90 * i), 900 if i == 0 else 2400, K(W, H))
    if cut is not None:                                       # щёки выреза
        for s_ in (-1, 1):
            a = NOTCH_DIR; ex, ey = math.cos(a), math.sin(a); nx_, ny_ = -ey, ex; off = s_ * (hw + W / 2)
            p0 = (CX + nx_ * off + ex * (r - DEPTH - 1.6), CY + ny_ * off + ey * (r - DEPTH - 1.6)); p1 = (CX + nx_ * off + ex * (r - 0.3), CY + ny_ * off + ey * (r - 0.3))
            draw([p0, p1], z, 1200, K(W, H))
tt = int(o.t + 240)
ZTOP = ZEND; kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = o.e * kk
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S225").replace("M140 S85", "M140 S60").replace("M190 S85", "M190 S60").replace("star weave (vaza kally)", "Svetilnik V2 stand E27")
head = head.replace("M104 S225 T{t}", "M104 S225 T{t}\nM104 S180 T0")
out = "Podstavka_pod_plafon191_2xE27.gcode"
GT = [0.0, 0.0]; _t = None                     # расход по головам (слот 1, слот 2) — иначе приложение пишет 0 г у второго
for _l in o.b:
    if _l[:1] == 'T' and _l[1:2].isdigit(): _t = int(_l[1])
    elif _l.startswith('G1') and _t is not None and ' E' in _l:
        _m = re.search(r' E(-?[\d.]+)', _l)
        if _m and _t < 2: GT[_t] += float(_m.group(1))
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot="1,2", t=BROWN))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=",".join("%.2f" % (e * math.pi * (FIL / 2) ** 2 / 1000 * 1.27) for e in GT), gt=g).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM140 S0").replace("PETG", "PLA"))
print("%s: %d ч %d мин, %.1f г, высота %.1f, слоёв %d, смен %d" % (out, tt // 3600, tt % 3600 // 60, g, ZTOP, o.L, o.ch))
np.save('profil_trubki.npy', np.c_[zz, rr])  # для вида
