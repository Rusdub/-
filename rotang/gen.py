"""Ротанг (венское плетение): поднос — ажурное дно и борт с восьмиугольными дырочками, как плетёная мебель.
Дно: 4 направления нитей по слоям (вдоль, поперёк, две диагонали через середины клеток) — диагонали срезают углы
квадратов, остаются восьмиугольные дырочки. Борт: та же сетка на цилиндре — каждый слой печатается дугами только там,
где проходит нить сетки (2 нити рядом — борт 1 мм). Низ и верх борта — сплошной обод.
Запуск: python3 gen.py [диаметр] [высота борта] [выход.gcode]"""
import math, sys
sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/vaza_kally')
from gen3 import Out, HEAD, TAIL, EMM, FIL

D = float(sys.argv[1]) if len(sys.argv) > 1 else 100.0
HW = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0
OUT = sys.argv[3] if len(sys.argv) > 3 else "rotang_%.0fx%.0f.gcode" % (D, HW)
CX = CY = 128.0
H = 0.25                       # слой
W = 0.6                        # ширина нити
P = 5.0                        # шаг сетки, мм
RIM = 3.0                      # ширина сплошного обода по краю дна, мм
K = W * H / (0.75 * 0.3)       # поправка к подаче gen3 (там нить 0.75 × 0.3)
R = D / 2

def seg_circle(x0, y0, dx, dy, r):
    """отрезок прямой (точка, направление) внутри круга радиуса r: (t0, t1) или None"""
    b = x0 * dx + y0 * dy; c = x0 * x0 + y0 * y0 - r * r; q = b * b - c
    if q <= 0: return None
    s = math.sqrt(q); return -b - s, -b + s

def bottom_layer(o, L, z):
    """слой дна: нити одного направления (L % 4), змейкой; плюс сплошной обод"""
    f = 900 if L == 0 else 1800
    kind = L % 4
    if kind < 2: dx, dy, offs = (1, 0, 0.0) if kind == 0 else (0, 1, 0.0)
    else:
        s2 = math.sqrt(0.5); dx, dy = (s2, s2) if kind == 2 else (s2, -s2); offs = 0.5
    nx, ny = -dy, dx                                   # нормаль: сдвиг между нитями
    step = P if kind < 2 else P * math.sqrt(0.5)       # диагонали: через середины рёбер клеток
    rin = R - RIM + W / 2
    n = int(rin / step) + 2
    flip = False
    for k in range(-n, n + 1):
        c = (k + offs) * step
        x0, y0 = c * nx, c * ny
        t = seg_circle(x0, y0, dx, dy, rin)
        if not t or t[1] - t[0] < 1.0: continue
        a, b = (t[1], t[0]) if flip else t
        o.mv(CX + x0 + a * dx, CY + y0 + a * dy, z)
        o.ex(CX + x0 + b * dx, CY + y0 + b * dy, z, f, K * (1.15 if L == 0 else 1.0))
        flip = not flip
    ring(o, z, R - W / 2, R - RIM, f)

def ring(o, z, r_out, r_in, f):
    """сплошной обод кольцами от r_out внутрь до r_in"""
    r = r_out
    while r >= r_in - 1e-6:
        n = max(64, int(2 * math.pi * r / 0.8))
        o.mv(CX + r, CY, z)
        for i in range(1, n + 1):
            a = 2 * math.pi * i / n; o.ex(CX + r * math.cos(a), CY + r * math.sin(a), z, f, K)
        r -= W * 0.9

def solid_at(s, zz):
    """на развёртке борта (s — длина по окружности, zz — высота от низа сетки): есть ли нить сетки"""
    hw = W / 2 + 0.05
    def grid(v): v = v % P; return min(v, P - v) < hw                       # нить вдоль/поперёк
    def diag(v): v = v % P; return abs(v - P / 2) / math.sqrt(2) < hw        # диагональ через середины рёбер (расстояние по нормали)
    return grid(zz) or grid(s) or diag(s - zz) or diag(s + zz)

def wall_layer(o, z, zz, rr):
    """слой борта: две окружности (r и r − W) дугами только там, где есть нить сетки"""
    for r in (rr, rr - W * 0.95):
        L = 2 * math.pi * r
        N = int(P * round(L / P / 1)) or 1                 # целое число клеток по кругу — шов не виден
        npts = max(400, int(L / 0.25))
        sol = [solid_at(i / npts * N, zz) for i in range(npts)]
        if all(sol):
            o.mv(CX + r, CY, z)
            for i in range(1, npts + 1):
                a = 2 * math.pi * i / npts; o.ex(CX + r * math.cos(a), CY + r * math.sin(a), z, 1500, K)
            continue
        i0 = sol.index(False)
        i = 0
        while i < npts:
            j = (i0 + i) % npts
            if sol[j]:
                run = []
                while i < npts and sol[(i0 + i) % npts]: run.append((i0 + i) % npts); i += 1
                if len(run) * L / npts < 0.4: continue
                a = 2 * math.pi * run[0] / npts
                o.mv(CX + r * math.cos(a), CY + r * math.sin(a), z)
                for q in run[1:] + [(run[-1] + 1) % npts]:
                    a = 2 * math.pi * q / npts; o.ex(CX + r * math.cos(a), CY + r * math.sin(a), z, 1200, K)
            else: i += 1

def build():
    o = Out(); o.b.append("M104 S236 T0")
    nb = 8                                              # дно: 2 полных цикла по 4 направления = 2 мм
    z = H; L = 0
    for L in range(nb):
        o.layer(z); bottom_layer(o, L, z)
        if L == 1: o.b.append("M106 S200")
        z = round(z + H, 3)
    band = 1.5                                          # сплошная полоса у дна и у верха борта
    zw0 = z
    while z <= nb * H + HW + 1e-6:
        o.layer(z); zz = z - zw0
        if zz < band or zz > HW - band: ring(o, z, R - W / 2, R - W / 2 - W * 0.95, 1500)
        else: wall_layer(o, z, zz - band, R - W / 2)
        z = round(z + H, 3)
    return o

if __name__ == "__main__":
    o = build()
    t = int(o.t + 120); g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.27
    head = HEAD.replace(";ART_MODE:12", ";ART_MODE:16").replace("star weave (vaza kally)", "rotang (cane weave)")
    with open(OUT, "w") as fh:
        fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot=1, t=0))
        fh.write("\n".join(o.b) + "\n")
        fh.write(TAIL.format(t=0, g="%.2f,0.00,0.00,0.00" % g, gt=g))
    import pickle; pickle.dump(o.pts, open("/tmp/claude-0/s/129253375569/scratchpad/rot_pts.pkl", "wb"))
    print("%s: %d мин, %.1f г, слоёв %d" % (OUT, t // 60, g, o.L))
