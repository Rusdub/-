"""Ваза «Каллы» v3 — ЦЕЛЬНАЯ, форма как на фото: два рукава Ø50 обвивают друг друга на полный оборот,
окно-овал, горла вверх с косым срезом. «Звезда плоскими слоями» (как режим приложения): слой 0,3,
на каждом слое оба рукава — зубцы снаружи, сдвиг полос на пол-зуба каждые 4 мм, внутри гладкая стенка.
Внизу рукава сливаются в общую ножку (между ними перегородка — крепче). Один цвет."""
import math, sys
H, W, FIL = 0.3, 0.75, 1.75
EMM = W * H / (math.pi * (FIL / 2) ** 2)
TOP = 240.0
R0 = 25.0
GAP = 0.35                      # стенки рукавов на перегородке сливаются
TURN = math.radians(240)
BX, BY = 128.0, 128.0
PITCH, DEPTH, BAND = 4.0, 2.2, 4.0

def ss(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def params(z):
    h = z / TOP
    rh = 27.0 * ss(h / 0.30) - 5.0 * math.sin(math.pi * ss((h - 0.25) / 0.5)) + 10 * ss((h - 0.66) / 0.34)          # из ножки — врозь, к горлам чуть ближе
    r = R0 + 4.0 * (1 - ss((h - 0.05) / 0.4)) - 4.0 * math.sin(math.pi * ss((h - 0.25) / 0.5)) + 9 * ss((h - 0.62) / 0.38)   # низ и верх шире, середина плавно уже   # талия, раструб
    t = max(0.0, min(1.0, (h - 0.12) / 0.76)); e = 0.3                       # полный оборот, мягкие концы, горла — прямо вверх
    f = t * t / (2 * e * (1 - e)) if t < e else (1 - (1 - t) ** 2 / (2 * e * (1 - e)) if t > 1 - e else (t - e / 2) / (1 - e))
    return r, rh, TURN * f

def contour(z, sign, M=720):
    r, rh, ang = params(z)
    a = ang + (0 if sign > 0 else math.pi)
    nx, ny = math.cos(a), math.sin(a)
    cx, cy = rh * nx, rh * ny
    o = max(rh, 0.45 * r); px, py = o * nx, o * ny
    KU = 12.0 * (1 - ss((z / TOP - 0.55) / 0.30))     # сила слияния: где трубы сходятся — плавная «шейка», где разошлись — нет
    pts = []
    for i in range(M):
        f = 2 * math.pi * i / M; ux, uy = math.cos(f), math.sin(f)
        # контур — плавное слияние двух труб (без канавки на стыке), каждый рукав берёт свою половину до перегородки
        def fld(t):
            X, Y = px + t * ux, py + t * uy
            da = math.hypot(X - cx, Y - cy) - r; db = math.hypot(X + cx, Y + cy) - r
            hh = max(KU - abs(da - db), 0.0) / KU if KU > 0 else 0.0
            return min(da, db) - hh * hh * KU / 4
        lo = 0.0
        while fld(lo + 1.0) < 0 and lo < 4 * r + 2 * rh: lo += 1.0
        hi = lo + 1.0
        for _ in range(14):
            mid = (lo + hi) / 2
            if fld(mid) < 0: lo = mid
            else: hi = mid
        t = lo; w = 0.0
        nu = nx * ux + ny * uy
        if nu < -1e-9:
            tp = (GAP - (nx * px + ny * py)) / nu
            if tp < t: t = tp; w = 1.0
        pts.append((px + t * ux, py + t * uy, f, max(0.5, t), w))
    return (px, py), (nx, ny), pts

FIL_R = 3.0                                          # радиус скругления стыка, мм
def ztop(nx, ny, f):
    c = math.cos(f) * nx + math.sin(f) * ny          # +1 — наружу от другого рукава
    return TOP - 34.0 * ((1 - c) / 2) ** 1.4           # косой срез каллы: носик снаружи, плавная ложбинка к стыку

HEAD = open(__file__.replace('gen3.py', 'gen.py')).read().split('HEAD = """')[1].split('"""')[0]
TAIL = open(__file__.replace('gen3.py', 'gen.py')).read().split('TAIL = """')[1].split('"""')[0]

class Out:
    def __init__(s): s.b = []; s.e = 0.0; s.t = 0.0; s.x = s.y = s.z = 0.0; s.pts = []; s.L = 0
    def mv(s, x, y, z, f=9000, lift=True):
        d = math.hypot(x - s.x, y - s.y)
        if lift and d > 3:
            s.b.append("G1 E-0.8 F2400"); s.b.append("G0 Z%.3f F1200" % (z + 0.4))
            s.b.append("G0 X%.3f Y%.3f F%d" % (x, y, f)); s.b.append("G0 Z%.3f F1200" % z); s.b.append("G1 E0.8 F2400")
        else: s.b.append("G0 X%.3f Y%.3f Z%.3f F%d" % (x, y, z, f))
        s.t += d / (f / 60) + (1.0 if lift and d > 3 else 0); s.x, s.y, s.z = x, y, z
    def ex(s, x, y, z, f, k=1.0):
        d = math.hypot(x - s.x, y - s.y); e = d * EMM * k
        s.b.append("G1 X%.3f Y%.3f E%.5f F%d" % (x, y, e, f)); s.e += e; s.t += d / (f / 60)
        s.pts.append((x, y, z)); s.x, s.y, s.z = x, y, z
    def layer(s, z): s.b.append(";LAYER:%d" % s.L); s.b.append(";TIME_ELAPSED:%.1f" % s.t); s.b.append("G0 Z%.3f F1200" % z); s.z = z; s.L += 1

def loops(z, sign, band):
    """контуры рукава на высоте z: (наружная звезда, внутренняя гладкая), точки + флаг «печатать» (ниже среза)"""
    (px, py), (nx, ny), pts = contour(z, sign)
    L = [0.0]
    for i in range(1, len(pts) + 1):
        a, b = pts[i - 1], pts[i % len(pts)]; L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    per = L[-1]; N = max(12, round(per / PITCH)); phase = 0.5 * (band % 2)
    outer, inner = [], []
    for i, (x, y, f, t, onp) in enumerate(pts + [pts[0]]):
        s_ = L[i] if i < len(L) else per
        u = (s_ / per * N + phase) % 1.0
        d = DEPTH * (1 - abs(2 * u - 1)) * (1 - onp)          # на стыке зубцы плавно сходят на нет
        zt = ztop(nx, ny, f); ok = z <= zt
        lip = 1.8 * ss((z - zt + 9.0) / 9.0)                    # край горла чуть отогнут наружу, как у каллы
        tt = t - d + lip
        outer.append((px + tt * math.cos(f), py + tt * math.sin(f), ok))
        ti = t - DEPTH * (1 - onp) - W * 0.95 + lip
        inner.append((px + ti * math.cos(f), py + ti * math.sin(f), ok and ti > 1.0))
    return outer, inner

def draw(o, loop, z, f, k=1.0):
    pen = False
    for (x, y, ok) in loop:
        X, Y = BX + x, BY + y
        if not ok: pen = False; continue
        if not pen: o.mv(X, Y, z); pen = True; continue
        o.ex(X, Y, z, f, k)

def build(slot, top=TOP):
    o = Out(); o.b.append("M104 S236 T%d" % slot)
    z = 0.3; L = 0
    while z <= top + 1e-6:
        o.layer(z); band = int(z // BAND)
        f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
        for sign in (1, -1):
            outer, inner = loops(z, sign, band)
            if L < 3:                                                    # дно: сплошное, вложенные контуры
                (px, py), _, pts = contour(z, sign)
                kk = 1.0
                while kk > 0.04:
                    ring = [(px + (x - px) * kk, py + (y - py) * kk, True) for (x, y, _, _, _) in pts + [pts[0]]]
                    draw(o, ring, z, f, k); kk -= W * 0.92 / max(t for (_, _, _, t, _) in pts)
            else:
                draw(o, inner, z, f, k)
                draw(o, outer, z, f, k)
        if L == 1: o.b.append("M106 S170")
        z = round(z + H, 3); L += 1
    return o

def write(o, path, slot):
    t = int(o.t + 180); hms = "%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60)
    g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.27
    gs = ["0.00"] * 4; gs[slot] = "%.2f" % g
    with open(path, "w") as fh:
        fh.write(HEAD.format(hms=hms, slot=slot + 1, t=slot)); fh.write("\n".join(o.b) + "\n")
        fh.write(TAIL.format(t=slot, g=",".join(gs), gt=g))
    return t, g

if __name__ == "__main__":
    S = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    o = build(S); t, g = write(o, "v3_kally_celnaya.gcode", S)
    print("v3_kally_celnaya.gcode: %d ч %d мин, %.1f г, слоёв %d" % (t // 3600, t % 3600 // 60, g, o.L))
    import pickle; pickle.dump(o.pts, open("/tmp/claude-0/-home-user--/ad066143-3e20-5ec4-8667-cc54b6dff996/scratchpad/kally3_pts.pkl", "wb"))
