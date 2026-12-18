"""Ваза «Каллы» v2 по форме фото: высота 240, рукава Ø70, общая ножка Ø70 (две половинки), окно между рукавами,
косые раскрытые горла. Каждый рукав — отдельно, звёздным плетением одной нитью спиралью (как в приложении).
Сечение рукава = круг ∩ своя полуплоскость (внизу — половинка общей ножки), плоскость вращается с витком (<180°:
рукава собираются сдвигом вбок). Снизу ножку стягивает кольцо-замок."""
import math, sys
H, W, FIL = 0.4, 0.75, 1.75
EMM = W * H / (math.pi * (FIL / 2) ** 2)
TOP = 240.0
R0 = 25.0                       # радиус рукава (Ø50) и ножки
GAP = 0.6                       # полузазор между половинками
TW = math.radians(175)
BX, BY = 128.0, 128.0
PITCH, DEPTH, BAND = 4.3, 2.4, 4.0

def ss(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def params(z):
    # как на фото: из общей ножки рукава расходятся (окно ~40 % высоты), сходятся на перекрёсте (~60 %),
    # потом расходятся к горлам; поворот на 175° идёт между окном и горлами
    h = z / TOP
    rh = 34.0 * ss((h - 0.05) / 0.30) - 6.0 * math.exp(-((h - 0.62) / 0.10) ** 2) + 6.0 * ss((h - 0.70) / 0.30)
    r = R0 - 2.0 * math.sin(math.pi * ss((h - 0.25) / 0.55)) + 11.0 * ss((h - 0.74) / 0.26)
    t = max(0.0, min(1.0, (h - 0.33) / 0.55)); e = 0.12          # мягкие концы витка
    f = t * t / (2 * e * (1 - e)) if t < e else (1 - (1 - t) ** 2 / (2 * e * (1 - e)) if t > 1 - e else (t - e / 2) / (1 - e))
    ang = TW * f
    return r, rh, ang

def ray(px, py, ux, uy, cx, cy, r, nx, ny):
    # выход луча из (круг ∩ полуплоскость n·x ≥ GAP)
    dx, dy = px - cx, py - cy
    b = dx * ux + dy * uy; c = dx * dx + dy * dy - r * r
    t = -b + math.sqrt(max(0.0, b * b - c))
    nu = nx * ux + ny * uy
    if nu < -1e-9: t = min(t, (GAP - (nx * px + ny * py)) / nu)
    return max(0.5, t)

def contour(z, sign, M=720):
    r, rh, ang = params(z)
    a = ang + (0 if sign > 0 else math.pi)
    nx, ny = math.cos(a), math.sin(a)
    cx, cy = rh * nx, rh * ny                       # центр круга (от оси вазы)
    o = max(rh, 0.45 * R0)                          # точка-полюс внутри сечения
    px, py = o * nx, o * ny
    pts = []
    for i in range(M):
        f = 2 * math.pi * i / M
        ux, uy = math.cos(f), math.sin(f)
        t = ray(px, py, ux, uy, cx, cy, r, nx, ny)
        pts.append((px + t * ux, py + t * uy, f, t))
    return (px, py), (nx, ny), pts

def ztop(nx, ny, x, y, px, py):
    # косой срез горла: снаружи (от другого рукава) выше, внутри ниже — как у каллы
    dx, dy = x - px, y - py; d = math.hypot(dx, dy) or 1
    c = (dx * nx + dy * ny) / d                    # +1 — наружная сторона
    return TOP - 12.0 * (1 - c)                    # 240 снаружи … 216 внутри

HEAD = open(__file__.replace('gen2.py', 'gen.py')).read().split('HEAD = """')[1].split('"""')[0]
TAIL = open(__file__.replace('gen2.py', 'gen.py')).read().split('TAIL = """')[1].split('"""')[0]

class Out:
    def __init__(s): s.b = []; s.e = 0.0; s.t = 0.0; s.x = s.y = s.z = 0.0; s.pts = []; s.L = 0
    def mv(s, x, y, z, f=9000):
        s.t += math.dist((s.x, s.y, s.z), (x, y, z)) / (f / 60)
        s.b.append("G0 X%.3f Y%.3f Z%.3f F%d" % (x, y, z, f)); s.x, s.y, s.z = x, y, z
    def ex(s, x, y, z, f, k=1.0):
        d = math.hypot(x - s.x, y - s.y); e = d * EMM * k
        s.b.append("G1 X%.3f Y%.3f Z%.3f E%.5f F%d" % (x, y, z, e, f)); s.e += e; s.t += d / (f / 60)
        s.pts.append((x, y, z)); s.x, s.y, s.z = x, y, z
    def layer(s): s.b.append(";LAYER:%d" % s.L); s.b.append(";TIME_ELAPSED:%.1f" % s.t); s.L += 1

def arm(sign, slot):
    o = Out(); o.b.append("M104 S236 T%d" % slot)
    # дно: 3 слоя, вложенные контуры (сжатие к полюсу)
    for L in range(3):
        o.layer(); z = 0.3 + 0.4 * L
        (px, py), _, pts = contour(0, sign)
        k = 1.0; first = True
        while True:
            ring = [(px + (x - px) * k, py + (y - py) * k) for (x, y, f, t) in pts]
            if max(t for (_, _, _, t) in pts) * k < W: break
            sx, sy = ring[0]
            if first: o.mv(BX + sx, BY + sy, z + 0.6); first = False
            o.mv(BX + sx, BY + sy, z, 6000)
            for (x, y) in ring[1:] + [ring[0]]: o.ex(BX + x, BY + y, z, 900 if L == 0 else 1800, 1.12 if L == 0 else 1.0)
            k -= W * 0.92 / max(t for (_, _, _, t) in pts)
            if k <= 0.03: break
        if L == 0: o.b.append("M106 S170")
    # стенка: звезда спиралью
    z = 0.3 + 0.4 * 2; first = True; SEG = 8; travelling = False
    while z < TOP + H:
        (px, py), (nx, ny), pts = contour(z, sign)
        # длина контура и зубцы по длине
        L = [0.0]
        for i in range(1, len(pts) + 1):
            a, b = pts[i - 1], pts[i % len(pts)]; L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        per = L[-1]; N = 2 * max(12, round(per / (2 * PITCH)))
        band = int(z // BAND); phase = 0.5 * (band % 2)
        o.layer()
        npt = N * SEG
        j = 0
        for i in range(npt + 1):
            s_ = per * i / npt
            while j < len(pts) - 1 and L[j + 1] < s_: j += 1
            zz = z + H * i / npt
            (qx, qy, f, t) = pts[j % len(pts)]
            u = (s_ / per * N + phase) % 1.0
            tt = t - DEPTH * (1 - abs(2 * u - 1))                     # u=0.5 — кончик
            x = px + tt * math.cos(f); y = py + tt * math.sin(f)
            above = zz > ztop(nx, ny, qx, qy, px, py)
            X, Y = BX + x, BY + y
            if first: o.mv(X, Y, zz + 0.6); o.mv(X, Y, zz, 1200); first = False; continue
            if above: travelling = True; continue
            if travelling: o.mv(X, Y, zz + 0.0, 6000); travelling = False; continue
            o.ex(X, Y, zz, 900 if zz < 2 else 1440)
        z += H
    return o

def ring(slot):
    o = Out(); o.b.append("M104 S236 T%d" % slot)
    Rin = R0 + 0.35; HR = 12.0; z = 0.3; first = True
    N = 2 * round(math.pi * (Rin + 2 * W + DEPTH) / PITCH); npt = N * 8
    while z < HR:
        o.layer(); phase = 0.5 * (int(z // BAND) % 2)
        for w in (0, 1):
            pts = []
            for i in range(npt + 1):
                f = 2 * math.pi * i / npt
                rr = Rin + W / 2 if w == 0 else Rin + W * 1.4 + DEPTH * abs(2 * ((i / npt * N + phase) % 1.0) - 1)
                pts.append((BX + rr * math.cos(f), BY + rr * math.sin(f)))
            x, y = pts[0]
            if first: o.mv(x, y, z + 0.6); o.mv(x, y, z, 1200); first = False
            else: o.mv(x, y, z, 6000)
            for (x, y) in pts[1:]: o.ex(x, y, z, 900 if z < 0.5 else 1440, 1.1 if z < 0.5 else 1.0)
        if o.L == 2: o.b.append("M106 S170")
        z += 0.4
    return o

def write(o, path, slot):
    t = int(o.t + 180); hms = "%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60)
    g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.27
    gs = ["0.00"] * 4; gs[slot] = "%.2f" % g
    with open(path, "w") as f:
        f.write(HEAD.format(hms=hms, slot=slot + 1, t=slot)); f.write("\n".join(o.b) + "\n")
        f.write(TAIL.format(t=slot, g=",".join(gs), gt=g))
    return t, g

if __name__ == "__main__":
    SA = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    SB = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    a = arm(+1, SA); b = arm(-1, SB); c = ring(SA)
    for o, n, s in ((a, "v2_rukav_A_zoloto.gcode", SA), (b, "v2_rukav_B_seryi.gcode", SB), (c, "v2_kolco_zamok.gcode", SA)):
        t, g = write(o, n, s); print("%s: %d ч %d мин, %.1f г" % (n, t // 3600, t % 3600 // 60, g))
    import pickle; pickle.dump((a.pts, b.pts, c.pts), open("/tmp/claude-0/-home-user--/ad066143-3e20-5ec4-8667-cc54b6dff996/scratchpad/kally2_pts.pkl", "wb"))
