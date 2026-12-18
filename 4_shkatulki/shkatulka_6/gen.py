"""Шкатулка №6 (красная с зелёными листьями и ромбами) — G-код художественной печати.
Техника: ЗВЁЗДНОЕ ПЛЕТЕНИЕ + БИСЕР.
Наружная нить — звезда (зубцы ~3.9 мм, глубина 2.2 мм), каждые 4 мм полоса повёрнута на ползубца —
зубцы соседних полос сцепляются, вид плетения. Узор модели (листья, ромбы, пояса) — цветом зубцов.
Бусины, гирлянда, цветки — выпуклые капли «змейкой» поверх звезды. Изнутри — 2 гладких красных кольца (прочность).
Чаша и крышка печатаются вместе; под макушкой крышки — съёмная опора; ушко с подпоркой; защёлка.
Запуск: python3 gen.py [диаметр_мм] [выход.gcode]
"""
import json, math, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
DIAM = float(sys.argv[1]) if len(sys.argv) > 1 else 85.0
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'shkatulka6_%dmm.gcode' % DIAM)
PACK = json.load(open(os.path.join(HERE, '..', '..', '1_prilozhenie', 'printer_app', 'assets', 'slicer', 'pack.json')))
GR = 2
PROF = json.load(open(os.path.join(HERE, 'profil.json')))

Y, WH, RED = 0, 1, 3               # слоты: 1 жёлтый, 3 зелёный, 4 красный
H = 0.3                            # слой
W = 0.9                            # ширина нити
NT = 720                           # точек на круг
S = DIAM / 2 / 96.0                # мм на единицу модели (наибольший радиус чаши с шишками ≈ 96)
NOZ, BED = 232, 75
UP_OUT = 0.42                      # насколько стенка может уйти наружу за слой (≈54°)
UP_IN = 0.6                        # и внутрь
TH = 0.6                           # с какой высоты шишки кладём красную нить (половина нити на стенке)
TS = 2.2                           # глубина зубца звезды
PITCH = 3.9                        # шаг зубца на самом широком месте
BAND = 4.0                         # высота полосы плетения
CLR = 0.3                          # зазор воротник-крышка
SNAP = 0.25                        # валик и поясок защёлки (радиально)
FIRM = 1.8                         # высота плотного кольца-упора у края, мм


def interp(a, i):
    i = max(0.0, min(len(a) - 1.001, i)); k = int(i); t = i - k
    return a[k] * (1 - t) + a[k + 1] * t


def stitch(th, z, ncol):
    """Вязка крючком: столбики стежков «V» рельефом ±0.3 мм."""
    cu = (th * ncol / (2 * math.pi)) % 1.0; cv = (z / 2.1) % 1.0
    d = abs(abs(cu - 0.5) * 2 - cv)
    return 0.5 * max(0.0, 1 - d / 0.35) - 0.2


def ell(dz, dth, a, b):
    q = (dz / a) ** 2 + (dth / b) ** 2
    return math.sqrt(1 - q) if q < 1 else -1


class Part:
    """Форма части: rb(z) — основа, bump(z,θ) — выпуклость шишки, red(z,θ) — красный."""
    def __init__(self, name, cx, cy):
        self.name, self.cx, self.cy = name, cx, cy


def bowl_part(cx, cy):
    p = Part('чаша', cx, cy)
    pr = PROF['bowl']; n = len(pr)
    p.top_u = n - 1
    p.hm = p.top_u * S                                  # высота тела чаши
    p.rb = lambda z: interp(pr, z / S) * S

    # ряды бусин: (центр u, полувысота u, число, выпуклость u, цвет)
    ROWS = ((31.0, 2.6, 40, 2.6, GR), (50.0, 2.2, 50, 2.3, Y), (95.5, 2.4, 50, 2.4, Y))
    ND = 20                                            # зелёные ромбы с жёлтой серединкой

    def feat(z, th):
        u = z / S; Rm = interp(pr, u)
        for (uc, hu, n, D, c) in ROWS:
            if abs(u - uc) <= hu:
                P = 2 * math.pi / n; s_ = ((th + P / 2) % P - P / 2) * Rm
                e = ell(u - uc, s_, hu, P * Rm * 0.45)
                if e > 0: return D * e, c, RED
        P = 2 * math.pi / ND; s_ = ((th + P / 2) % P - P / 2) * Rm; w = P * Rm / 2
        e = ell(u - 70.5, s_, 2.4, 2.4)                 # жёлтая серединка ромба
        if e > 0: return 2.6 * e, Y, GR
        if abs(u - 70.5) / 10.5 + abs(s_) / w < 1: return 0.0, None, GR
        return 0.0, None, RED
    p.bump = lambda z, th: feat(z, th)[0] * S
    p.bc = lambda z, th: feat(z, th)[1]
    p.col = lambda z, th: feat(z, th)[2]
    p.pearl = lambda z, th: 0.0
    p.prow = lambda z: False
    return p


def lid_part(cx, cy):
    p = Part('крышка', cx, cy)
    raw = PROF['lid'][:138]                            # купол и шейка; ушко строится отдельно
    pr = [sum(raw[max(0, i - 5):i + 6]) / len(raw[max(0, i - 5):i + 6]) for i in range(len(raw))]   # сгладить шум снятия формы
    pr[:3] = raw[:3]
    n = len(pr)
    p.top_u = n - 1
    p.hm = p.top_u * S
    p.rb = lambda z: interp(pr, z / S) * S
    p.pearl = lambda z, th: 0.0
    p.prow = lambda z: False

    NC = 10                                            # 10 больших веток с жёлтым цветком
    P = 2 * math.pi / NC

    def feat(z, th):
        """(выпуклость в ед. модели, цвет выпуклости, цвет зубцов) для точки крышки."""
        u = z / S
        Rm = interp(pr, u)
        k = math.floor(th / P + 0.5); v = (th - k * P) / (P / 2)        # -1..1, 0 — середина ветки
        sv = v * P * Rm / 2                                             # то же в ед. модели по дуге
        # нижний пояс: зелёный с жёлтыми бусинами
        if 20 <= u < 34:
            n = 36; Pb = 2 * math.pi / n; sb = ((th + Pb / 2) % Pb - Pb / 2) * Rm
            e = ell(u - 27, sb, 2.6, Pb * Rm * 0.42)
            if e > 0: return 2.6 * e, Y, GR
            return 0.0, None, GR
        # жёлтая гирлянда: дуги провисают между ветками
        d = 1 - abs(v); uc = 38 + 12 * d * d
        if abs(u - uc) < 2.0 and 36 <= u <= 52:
            return 2.4 * math.sqrt(1 - ((u - uc) / 2.0) ** 2), Y, Y
        # жёлтый цветок над веткой
        e = ell(u - 79, sv, 4.5, 5.0)
        if e > 0: return 3.0 * e, Y, Y
        # большая зелёная ветка-веер (шире книзу)
        if 51 + 6 * v * v <= u <= 76:
            if abs(v) < 0.22 + 0.5 * (76 - u) / 25: return 0.0, None, GR
        # малые листья между ветками (внизу и вверху)
        dv = 1 - abs(v)
        if 58 <= u <= 76 and dv < 0.22 * (1 - (u - 58) / 18): return 0.0, None, GR
        if 86 <= u <= 100 and dv < 0.16 * (1 - abs(u - 93) / 7): return 0.0, None, GR
        if 86 <= u <= 100 and abs(v) < 0.14 * (1 - abs(u - 93) / 7): return 0.0, None, GR
        # верхний пояс: зелёный, сверху — жёлтые бусины
        if 104 <= u < 117:
            n = 30; Pb = 2 * math.pi / n; sb = ((th + Pb / 2) % Pb - Pb / 2) * Rm
            e = ell(u - 114, sb, 2.4, Pb * Rm * 0.42)
            if e > 0: return 2.4 * e, Y, GR
            return 0.0, None, GR
        return 0.0, None, RED

    p.bump = lambda z, th: feat(z, th)[0] * S
    p.bc = lambda z, th: feat(z, th)[1]
    p.col = lambda z, th: feat(z, th)[2]
    return p


def plen(c):
    return sum(math.hypot(c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]) for i in range(len(c) - 1))


def fill_disc(r_out, r_in=0.0):
    rings = []
    r = r_out - W / 2
    while r > r_in + W * 0.45:
        rings.append(r); r -= W * 0.95
    return rings


def build_layers(p, cupL):
    """Для каждой части: список слоёв; в слое — кольца (r[θ]) с цветом по участкам."""
    nl = int(p.hm / H) + 1
    layers = []
    ro_prev = None; ri_prev = None
    floor = 5                                           # дно / макушка: 5 сплошных слоёв (1.5 мм)
    # основа тоже не круче печатного наклона (у макушки крышки купол пологий — чуть приподнимаем)
    rbs = []
    for L in range(nl):
        v = p.rb((L + 1) * H)
        if rbs: v = min(v, rbs[-1] + 0.4)
        rbs.append(v)
    p.ncol = int(2 * math.pi * max(rbs) / 2.6)
    p.nst = max(24, round(2 * math.pi * max(rbs) / PITCH))   # зубцов звезды
    if p.name == 'крышка':                              # где купол сходится круче ~53° — дальше сплошная крыша на опоре
        p.roofL = nl
        for L in range(1, nl - 6):
            if (rbs[L] - rbs[L + 5]) / (5 * H) > 1.3 and L * H > 10: p.roofL = L; break
        p.supR = rbs[p.roofL] - 2 * W - 1.5
    # шишки: высота по модели, но сверху и снизу скруглены одинаково (≤ G за слой) — круглые, без «полочек»
    G = 99.0
    # шишка выдавлена по нормали к стенке (как на модели), а не горизонтально: на наклонной крышке иначе «полочки»
    dz = 0.05; nf = int(p.hm / dz) + 1
    r0 = [p.rb(i * dz) for i in range(nf)]
    nrm = []
    for i in range(nf):
        sl = (r0[min(nf - 1, i + 1)] - r0[max(0, i - 1)]) / (2 * dz)
        q = math.hypot(1, sl); nrm.append((1 / q, -sl / q))
    B = [[0.0] * NT for _ in range(nl)]
    BC = [[RED] * NT for _ in range(nl)]
    for t in range(NT):
        th = 2 * math.pi * t / NT
        for i in range(nf):
            d = p.bump(i * dz, th)
            if d <= 0: continue
            rr = r0[i] + d * nrm[i][0]; zz = i * dz + d * nrm[i][1]
            L = int(round(zz / H - 1))
            if 0 <= L < nl:
                v = rr - rbs[L]
                if v > B[L][t]: B[L][t] = v; c_ = p.bc(i * dz, th); BC[L][t] = RED if c_ is None else c_
    for L in range(1, nl):
        B[L] = [min(B[L][t], B[L - 1][t] + G) for t in range(NT)]
    for L in range(nl - 2, -1, -1):
        B[L] = [min(B[L][t], B[L + 1][t] + G) for t in range(NT)]
    for L in range(nl):
        z = (L + 1) * H
        rb = rbs[L]
        ro = [rb + B[L][t] for t in range(NT)]
        if ro_prev:                                     # наружу не круче печатного наклона
            ro = [min(ro[t], max(ro_prev[t] + UP_OUT, rb + TH + 0.01)) for t in range(NT)]   # первая красная нить — половиной на стенке
        ro = [ro[t] if ro[t] - rb >= TH else rb for t in range(NT)]   # тоньше нити шишку не печатаем — опора следующему слою по факту
        ri = rb - TS - W / 2 - 0.9 * W - 0.95 * W - W / 2   # звезда + 2 гладких кольца
        if p.name == 'чаша':                            # у края — плотное кольцо-упор для крышки
            shoulder = p.lid_in - CLR - 2 * W - 0.2
            zr = p.hm - z
            if zr < 6.0: ri = min(rb - 2 * W, max(shoulder, rb - 2 * W - (6.0 - zr) / H * UP_OUT))   # стенка к краю утолщается внутрь
            if zr < FIRM: ri = shoulder
        if p.name == 'крышка':                          # у края крышки — ровная внутренняя стенка под воротник
            if z < 5.0: ri = min(ri, p.lid_in)
        solid = (L < floor and p.name == 'чаша') or (p.name == 'крышка' and p.roofL <= L < p.roofL + 5)   # крыша 1.5 мм, выше стенка лежит на ней
        if p.name == 'крышка' and z / S > 119: solid = True                 # шейка под ушком — сплошная
        if not solid and ri_prev is not None and ri < ri_prev - UP_OUT:
            ri = ri_prev - UP_OUT
        ri_prev = ri
        if p.name == 'крышка' and 1.2 <= z <= 2.2: ri = p.lid_in - SNAP      # поясок защёлки
        sup = []
        if p.name == 'крышка' and L < p.roofL - 1:           # съёмная опора под макушкой: кольца через 3.5 мм
            r = 2.0
            while r <= p.supR: sup.append(r); r += 4.5
        layers.append(dict(z=z, rb=rb, ro=ro, ri=ri, solid=solid, L=L, sup=sup, ncol=p.ncol, bc=BC[L]))
        ro_prev = ro
    return layers


def collar_layers(p, z0):
    """Воротник чаши: 2 нити, валик на середине, скос сверху для лёгкого надевания."""
    out = []
    hc = 4.8
    r_o = p.lid_in - CLR
    n = int(hc / H)
    for k in range(n):
        h = (k + 1) * H
        bump = SNAP * max(0.0, 1 - abs(h - 3.0) / 0.75)
        cham = max(0.0, h - (hc - 1.0)) * 0.5
        out.append(dict(z=z0 + h, ro=r_o + bump - cham, ri=r_o - 2 * W - cham))
    return out


def loop_layers(p, z0):
    """Ушко: кольцо стоя (в плоскости XZ) толщиной 3.2 мм на шейке; в дырке — тонкая подпорка до 0.3 мм под верх."""
    Ro, Ri, T = 3.8, 2.0, 3.2
    zc = z0 + Ro - 0.9
    out = []
    z = z0 + H
    while z <= zc + Ro - 0.15:
        dz = z - zc
        ao = math.sqrt(max(0.0, Ro * Ro - dz * dz))
        iv = [(-ao, ao)]
        if abs(dz) < Ri:
            ai = math.sqrt(Ri * Ri - dz * dz); iv = [(-ao, -ai), (ai, ao)]
        pil = abs(dz) < Ri - 0.45 and dz > -Ri + 0.3                    # подпорка в дырке
        out.append(dict(z=z, loop=iv, T=T, pil=pil))
        z += H
    return out


def loop_paths(layer, p):
    paths = []
    T = layer['T']
    for (x0, x1) in layer['loop']:
        if x1 - x0 < 0.5: continue
        pts = []
        x = x0 + W / 2; k = 0
        if x1 - x0 < W * 1.5: x = (x0 + x1) / 2
        while x <= x1 - W / 2 + 0.01 or not pts:
            ys = (-T / 2 + W / 2, T / 2 - W / 2)
            if k % 2: ys = ys[::-1]
            pts += [(p.cx + x, p.cy + ys[0]), (p.cx + x, p.cy + ys[1])]
            x += W * 0.95; k += 1
            if x1 - x0 < W * 1.5: break
        paths.append((RED, pts, 'in'))
    if layer['pil']:
        paths.append((RED, [(p.cx, p.cy - T / 2 + W / 2), (p.cx, p.cy + T / 2 - W / 2)], 'in'))
    return paths


def rings_for(layer, p, collar=False):
    """Возвращает список (цвет, путь точек) для слоя части."""
    paths = []
    cx, cy = p.cx, p.cy
    if 'loop' in layer: return loop_paths(layer, p)
    if collar:
        for r in (layer['ro'] - W / 2, layer['ri'] + W / 2):
            pts = [(cx + r * math.cos(2 * math.pi * t / 360), cy + r * math.sin(2 * math.pi * t / 360)) for t in range(361)]
            paths.append((RED, pts, 'in'))
        return paths
    ro, ri, rb = layer['ro'], layer['ri'], layer['rb']

    def circle(r):
        seg = max(36, int(2 * math.pi * r / 1.0))
        return [(cx + r * math.cos(2 * math.pi * t / seg), cy + r * math.sin(2 * math.pi * t / seg)) for t in range(seg + 1)]
    # наружная нить — ЗВЁЗДНОЕ ПЛЕТЕНИЕ: зубцы, полоса через 4 мм повёрнута на ползубца; цвет — по зубцу
    z = layer['z']; N = p.nst
    smooth = (p.name == 'крышка' and z < 3.6) or (p.name == 'чаша' and z > p.hm - 4.0)   # гладкие ободки, как на фото
    ph = 0.5 * (int(z / BAND) % 2)
    if int(z / BAND) > 0 and z % BAND < H * 0.99: ph = 0.25          # поворот полосы в 2 слоя: кончик зубца нависает ≤ ~1 мм
    ramp = 1.0 if p.name == 'крышка' else max(0.0, min(1.0, (z - 1.5) / 1.5))     # у дна чаши зубцы плавно
    kn = []
    for t in range(NT + 1):
        a = 2 * math.pi * t / NT
        if smooth:
            kn.append((RED, cx + (rb - W / 2) * math.cos(a), cy + (rb - W / 2) * math.sin(a))); continue
        q = N * t / NT + ph; f = q - math.floor(q)
        under = p.bump(z, a) > 0 or p.bump(z + 0.45, a) > 0 or p.bump(z + 0.9, a) > 0   # под бусиной — гладко, ей есть на что лечь
        rr = rb - W / 2 - (0.0 if under else TS * ramp * (1 - abs(2 * f - 1)))
        ac = 2 * math.pi * (round(q) - ph) / N                      # середина (кончик) этого зубца
        kn.append((p.col(z, (a + ac) / 2), cx + rr * math.cos(a), cy + rr * math.sin(a)))   # цвет — по пол-зубца: рисунок чётче
    i0 = next((i for i in range(NT) if kn[i][0] != kn[i - 1][0]), 0)
    seq = kn[i0:NT] + kn[:i0 + 1]
    cur = [seq[0]]
    for q in seq[1:]:
        if q[0] != cur[-1][0]:
            paths.append((cur[0][0], [(x, y) for _, x, y in cur] + [(q[1], q[2])], 'out')); cur = [q]
        else: cur.append(q)
    if len(cur) > 1: paths.append((cur[0][0], [(x, y) for _, x, y in cur], 'out'))
    r = rb - W / 2 - (0 if smooth else TS * ramp) - 0.9 * W + 0.95 * W     # первое гладкое кольцо внутри впадин
    r -= W * 0.95
    while r >= ri + W / 2 - 0.05:
        paths.append((RED, circle(r), 'in')); r -= W * 0.95
    if r + W * 0.95 - (ri + W / 2) > 0.3: paths.append((RED, circle(ri + W / 2), 'in'))
    if layer['solid']:
        for r in fill_disc(ri):
            paths.append((RED, circle(r), 'in'))
    for r in layer.get('sup', []):
        paths.append((RED, circle(r), 'in'))
    # рельеф (жгуты, бусины): снаружи стенки, каждая выпуклость — одним проходом «змейкой» по кольцам
    bump = [ro[t] - rb for t in range(NT)]
    t = 0
    intervals = []
    while t < NT:
        if bump[t] >= TH:
            t0 = t; c0 = layer['bc'][t]
            while t < NT and bump[t] >= TH and layer['bc'][t] == c0: t += 1
            intervals.append((t0, t)); continue
        t += 1
    if len(intervals) > 1 and intervals[0][0] == 0 and intervals[-1][1] == NT and layer['bc'][0] == layer['bc'][NT - 1]:     # через 0°
        a0, a1 = intervals.pop(); b0, b1 = intervals.pop(0); intervals.append((a0, b1 + NT))
    for (t0, t1) in intervals:
        bc = layer['bc'][(t0 + t1) // 2 % NT]
        pts = []; k = 0; fwd = True
        while True:
            off = W / 2 + k * W * 0.95
            seg = [q for q in range(t0, t1) if ro[q % NT] - off >= rb + W / 2 - TH - 0.01]
            if not seg: break
            if not fwd: seg = seg[::-1]
            for q in seg:
                a = 2 * math.pi * q / NT; rr = ro[q % NT] - off + (0.8 * stitch(a, layer['z'], layer['ncol'] * 2) if k == 0 else 0)
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            fwd = not fwd; k += 1
            if k > 30: break
        cur = []
        for q in pts:                                   # переход между кольцами дальше 1.2 мм — переезд, не нить
            if cur and math.hypot(q[0] - cur[-1][0], q[1] - cur[-1][1]) > 1.2:
                if plen(cur) > 0.8: paths.append((bc, cur, 'bump'))
                cur = []
            cur.append(q)
        if plen(cur) > 0.8: paths.append((bc, cur, 'bump'))     # точки короче 0.8 мм не ставим — только сопли
    return paths


def main():
    bowl = bowl_part(128 - 48, 128)
    lid = lid_part(128 + 48, 128)
    lid_rim = lid.rb(0.0)
    lid.lid_in = lid_rim - 2 * W
    bowl.lid_in = lid.lid_in
    LB = build_layers(bowl, True)
    LL = build_layers(lid, False)
    CL = collar_layers(bowl, LB[-1]['z'])
    LL = LL + loop_layers(lid, LL[-1]['z'])
    nl = max(len(LB) + len(CL), len(LL))
    ZT = float(os.environ.get('TEST_Z', '0'))             # проба: только низ чаши до этой высоты (мм), без крышки
    if ZT > 0: LL = []; CL = []; nl = min(len(LB), int(ZT / H))

    g = []; st = dict(t=0.0, e=0.0, tool=RED, e0=0.0, e1=0.0, e2=0.0, e3=0.0, ch=0, x=128, y=128, z=0)
    epm = W * H / (math.pi * 0.875 ** 2) * 1.05

    def mv(x, y, z, f=9000):
        g.append('G1 Z%.3f F1200\nG0 X%.3f Y%.3f F%d\nG1 Z%.3f F1200' % (z + 0.6, x, y, f, z))
        st['t'] += math.hypot(x - st['x'], y - st['y']) / 150 + 0.4; st['x'], st['y'], st['z'] = x, y, z

    def ex(x, y, z, sp, k=1.0):
        d = math.hypot(x - st['x'], y - st['y'])
        if d < 1e-3: return
        e = d * epm * k
        g.append('G1 X%.3f Y%.3f E%.5f F%d' % (x, y, e, sp * 60))
        st['t'] += d / sp; st['e'] += e; st['e%d' % st['tool']] += e; st['x'], st['y'] = x, y

    pa = PACK['pa']['PETG']
    def change(to, z):
        fr = st['tool']; a = 0.6 * st['ch']
        # мусор внутрь: прочистка над серединой чаши (там пусто) — капли и нитки падают на её дно, снаружи чисто
        px = 80 + 4 * math.cos(a); py = 128 + 4 * math.sin(a)
        wx, wy = 3 * math.cos(a + 1.57), 3 * math.sin(a + 1.57)
        g.append('G1 E-3 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=%s' % (z + 3, NOZ - 45, fr, to, NOZ, to, pa))
        g.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F1200\nG1 E3.0 F300\nG4 P600\nG1 E-1.5 F2700\nG4 P300\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000\nG1 Z%.3f F1500' % (px, py, px + wx, py + wy, px - wx, py - wy, z + 3))
        st['t'] += 35; st['tool'] = to; st['ch'] += 1; st['e'] += 6.5; st['e%d' % to] += 6.5
        st['x'], st['y'] = px, py
        g.append('G1 E1.4 F1800')

    for L in range(nl):
        z = (L + 1) * H
        g.append(';LAYER:%d' % L)
        if L == 2: g.append('M106 S130')
        sp = 15 if L == 0 else 30
        jobs = []                                      # (цвет, путь)
        if L < len(LB): jobs += rings_for(LB[L], bowl)
        elif L - len(LB) < len(CL): jobs += rings_for(CL[L - len(LB)], bowl, collar=True)
        if L < len(LL): jobs += rings_for(LL[L], lid)
        if not jobs: continue
        order = [st['tool']] + [c for c in (Y, GR, RED) if c != st['tool']]
        for c in order:
            mine = [(pt, kd) for col, pt, kd in jobs if col == c]
            if not mine: continue
            if c != st['tool']: change(c, z)
            mine.sort(key=lambda m: {'in': 0, 'out': 1, 'bump': 2}[m[1]])   # сначала опора, потом лицевая нить, потом рельеф
            for pts, kd in mine:
                mv(pts[0][0], pts[0][1], z)
                k_sp = 1.5 if (kd == 'in' and L > 0) else 0.7 if kd == 'bump' else 1.0
                for (x, y) in pts[1:]:
                    ex(x, y, z, sp * k_sp, 1.12 if L == 0 else 1.0)
                g.append('G1 E-0.8 F2700'); g.append('G1 E0.8 F1800')

    t = int(st['t'] + 300)
    dens = 1.27; fil = math.pi * 0.875 ** 2
    gy = st['e0'] * fil / 1000 * dens; gr = st['e3'] * fil / 1000 * dens; gw = st['e2'] * fil / 1000 * dens
    start = (PACK['start'].replace('{pa}', str(pa)).replace('{material_bed_temperature_layer_0}', str(BED))
             .replace('{material_print_temperature_layer_0, initial_extruder_nr}', str(NOZ)).replace('{initial_extruder_nr}', str(RED)))
    with open(OUT, 'w') as o:
        o.write('; HEADER_BLOCK_START\n;ART_MODE:12\n; generated by Pechat C5 — shkatulka 6 star weave + beads\n')
        o.write('; estimated printing time (normal mode) = %dh %dm %ds\n' % (t // 3600, t % 3600 // 60, t % 60))
        o.write('; filament: 1,3,4\n; total layer number: %d\n; HEADER_BLOCK_END\n;C5MODE:slow\n' % nl)
        o.write('M104 S%d T%d\nM104 S%d T%d\n' % (NOZ - 45, RED, NOZ - 45, GR))
        o.write(start + '\n' + '\n'.join(g) + '\n' + PACK['end'] + '\n')
        o.write('; filament used [g] = %.2f,0.00,%.2f,%.2f\n; total filament used [g] = %.2f\n' % (gy, gw, gr, gy + gw + gr))
        o.write('; filament_type = PETG;PETG;PETG;PETG\n; filament_colour = #F2C200;#FFFFFF;#1E8C3A;#C8102E\n; printer_model = Flashforge Creator 5 Pro\n')
    print('файл', OUT)
    print('время ≈ %dч %dмин, жёлтый %.1f г, зелёный %.1f г, красный %.1f г, смен цвета %d, слоёв %d' % (t // 3600, t % 3600 // 60, gy, gw, gr, st['ch'], nl))
    print('чаша: высота %.1f мм + воротник %.1f; крышка: высота %.1f мм + ушко; край крышки r=%.1f, воротник r=%.1f; крыша с %.1f мм, опора r≤%.1f' % (bowl.hm, len(CL) * H, lid.hm, lid_rim, bowl.lid_in - CLR, lid.roofL * H, lid.supR))


if __name__ == '__main__':
    main()
