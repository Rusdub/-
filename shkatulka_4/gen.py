"""Шкатулка №4 (жёлтая с красными шишками) — G-код художественной печати.
Путь сопла строится здесь, без слайсера: каждый слой — замкнутые кольца по форме модели.
Жёлтая стенка 2 нити, шишки — сплошные красные выпуклости в той же стенке.
Чаша стоит дном на столе, крышка — вверх дном (макушка на столе), печатаются вместе.
Защёлка: на чаше над ободом — воротник с валиком, в крышке у края — ответный поясок.
Запуск: python3 gen.py [диаметр_мм] [выход.gcode]
"""
import json, math, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
DIAM = float(sys.argv[1]) if len(sys.argv) > 1 else 85.0
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'shkatulka4_%dmm.gcode' % DIAM)
PACK = json.load(open(os.path.join(HERE, '..', 'printer_app', 'assets', 'slicer', 'pack.json')))
PROF = json.load(open(os.path.join(HERE, 'profil.json')))

Y, RED = 0, 3                      # слоты: 1 жёлтый, 4 красный
H = 0.3                            # слой
W = 0.9                            # ширина нити
NT = 720                           # точек на круг
S = DIAM / 2 / 96.0                # мм на единицу модели (наибольший радиус чаши с шишками ≈ 96)
NOZ, BED = 232, 75
UP_OUT = 0.42                      # насколько стенка может уйти наружу за слой (≈54°)
UP_IN = 0.6                        # и внутрь
TH = 0.6                           # с какой высоты шишки кладём красную нить (половина нити на стенке)
CLR = 0.3                          # зазор воротник-крышка
SNAP = 0.25                        # валик и поясок защёлки (радиально)
FIRM = 1.8                         # высота плотного кольца-упора у края, мм


def interp(a, i):
    i = max(0.0, min(len(a) - 1.001, i)); k = int(i); t = i - k
    return a[k] * (1 - t) + a[k + 1] * t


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

    def bump(z, th):
        u = z / S
        best = 0.0
        for (u0, u1, D) in ((28, 47, 7.0), (62, 88, 8.0)):
            if u0 <= u <= u1:
                P = 2 * math.pi / 20
                dth = (th + P / 2) % P - P / 2
                e = ell(u - (u0 + u1) / 2, dth, (u1 - u0) / 2, P * 0.56)
                if e > 0: best = max(best, D * e)
        return best * S
    p.bump = bump
    return p


def lid_part(cx, cy):
    p = Part('крышка', cx, cy)
    pr = PROF['lid'][:138]                             # без ушка (ушко над макушкой не печатается вверх дном)
    n = len(pr)
    p.top_u = n - 1
    p.hm = p.top_u * S
    # печать вверх дном: высота печати z ↔ единица модели u = top_u - z/S
    p.rb = lambda z: interp(pr, p.top_u - z / S) * S

    def bump(z, th):
        u = p.top_u - z / S
        P = 2 * math.pi / 12
        dth = (th + P / 2) % P - P / 2
        best = 0.0
        for (u0, u1) in ((48, 66), (67, 84), (85, 99), (100, 113)):     # 4 шишки в столбике
            if u0 - 1 <= u <= u1 + 1:
                k = 1 - 0.25 * (u0 - 48) / 52                         # к макушке шишки уже
                e = ell(u - (u0 + u1) / 2, dth, (u1 - u0) / 2 - 0.5, P * 0.27 * k)
                if e > 0: best = max(best, 6.0 * e)
        # гирлянда: дуги между столбиками
        dg = (th) % P - P / 2                                          # середина дуги — между столбиками
        uc = 22 + 9 * (1 - (2 * dg / P) ** 2)                          # провисает вниз к краю
        if abs(u - uc) < 2.6 and 14 <= u <= 36:
            best = max(best, 3.0 * math.sqrt(1 - ((u - uc) / 2.6) ** 2))
        return best * S
    p.bump = bump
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
    # шишки: высота по модели, но сверху и снизу скруглены одинаково (≤ G за слой) — круглые, без «полочек»
    G = 0.28
    # шишка выдавлена по нормали к стенке (как на модели), а не горизонтально: на наклонной крышке иначе «полочки»
    dz = 0.05; nf = int(p.hm / dz) + 1
    r0 = [p.rb(i * dz) for i in range(nf)]
    nrm = []
    for i in range(nf):
        sl = (r0[min(nf - 1, i + 1)] - r0[max(0, i - 1)]) / (2 * dz)
        q = math.hypot(1, sl); nrm.append((1 / q, -sl / q))
    B = [[0.0] * NT for _ in range(nl)]
    for t in range(NT):
        th = 2 * math.pi * t / NT
        for i in range(nf):
            d = p.bump(i * dz, th)
            if d <= 0: continue
            rr = r0[i] + d * nrm[i][0]; zz = i * dz + d * nrm[i][1]
            L = int(round(zz / H - 1))
            if 0 <= L < nl:
                v = rr - rbs[L]
                if v > B[L][t]: B[L][t] = v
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
        ri = rb - 2 * W                                 # внутренняя граница стенки
        if p.name == 'чаша':                            # у края — плотное кольцо-упор для крышки
            shoulder = p.lid_in - CLR - 2 * W - 0.2
            zr = p.hm - z
            if zr < 6.0: ri = min(rb - 2 * W, max(shoulder, rb - 2 * W - (6.0 - zr) / H * UP_OUT))   # стенка к краю утолщается внутрь
            if zr < FIRM: ri = shoulder
        if p.name == 'крышка':                          # у края крышки — ровная внутренняя стенка под воротник
            d = p.hm - z
            if d < 5.0: ri = min(ri, p.lid_in)
        if ri_prev is not None and ri < ri_prev - UP_OUT:
            ri = ri_prev - UP_OUT
        solid = L < floor
        if p.name == 'крышка' and p.top_u - z / S > 119: solid = True     # шейка под ушком — сплошная
        ri_prev = ri
        if p.name == 'крышка' and 1.2 <= p.hm - z <= 2.2: ri = p.lid_in - SNAP     # поясок защёлки
        layers.append(dict(z=z, rb=rb, ro=ro, ri=ri, solid=solid, L=L))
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


def rings_for(layer, p, collar=False):
    """Возвращает список (цвет, путь точек) для слоя части."""
    paths = []
    cx, cy = p.cx, p.cy
    if collar:
        for r in (layer['ro'] - W / 2, layer['ri'] + W / 2):
            pts = [(cx + r * math.cos(2 * math.pi * t / 360), cy + r * math.sin(2 * math.pi * t / 360)) for t in range(361)]
            paths.append((Y, pts))
        return paths
    ro, ri, rb = layer['ro'], layer['ri'], layer['rb']

    def circle(r):
        seg = max(36, int(2 * math.pi * r / 1.0))
        return [(cx + r * math.cos(2 * math.pi * t / seg), cy + r * math.sin(2 * math.pi * t / seg)) for t in range(seg + 1)]
    # жёлтая стенка: сплошные кольца от основы внутрь (у края чаши — толще, упор для крышки)
    r = rb - W / 2
    # наружное кольцо — «вязка»: мелкая волна, соседние слои в противофазе (стежки кирпичиком, как крючком)
    n = max(12, int(2 * math.pi * r / 3.2)); ph = math.pi * (layer.get('L', 0) % 2)
    seg = n * 8
    kn = [(cx + (r + 0.25 * math.sin(n * 2 * math.pi * t / seg + ph)) * math.cos(2 * math.pi * t / seg),
           cy + (r + 0.25 * math.sin(n * 2 * math.pi * t / seg + ph)) * math.sin(2 * math.pi * t / seg)) for t in range(seg + 1)]
    paths.append((Y, kn)); r -= W * 0.95
    while r >= ri + W / 2 - 0.05:
        paths.append((Y, circle(r))); r -= W * 0.95
    if r + W * 0.95 - (ri + W / 2) > 0.3: paths.append((Y, circle(ri + W / 2)))
    if layer['solid']:
        for r in fill_disc(ri):
            paths.append((Y, circle(r)))
    # красные шишки: снаружи стенки, каждая — одним проходом «змейкой» по кольцам
    bump = [ro[t] - rb for t in range(NT)]
    t = 0
    intervals = []
    while t < NT:
        if bump[t] >= TH:
            t0 = t
            while t < NT and bump[t] >= TH: t += 1
            intervals.append((t0, t))
        t += 1
    if len(intervals) > 1 and intervals[0][0] == 0 and intervals[-1][1] == NT:     # через 0°
        a0, a1 = intervals.pop(); b0, b1 = intervals.pop(0); intervals.append((a0, b1 + NT))
    for (t0, t1) in intervals:
        pts = []; k = 0; fwd = True
        while True:
            off = W / 2 + k * W * 0.95
            seg = [q for q in range(t0, t1) if ro[q % NT] - off >= rb + W / 2 - TH - 0.01]
            if not seg: break
            if not fwd: seg = seg[::-1]
            for q in seg:
                a = 2 * math.pi * q / NT; rr = ro[q % NT] - off
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            fwd = not fwd; k += 1
            if k > 30: break
        cur = []
        for q in pts:                                   # переход между кольцами дальше 1.2 мм — переезд, не нить
            if cur and math.hypot(q[0] - cur[-1][0], q[1] - cur[-1][1]) > 1.2:
                if plen(cur) > 0.8: paths.append((RED, cur))
                cur = []
            cur.append(q)
        if plen(cur) > 0.8: paths.append((RED, cur))     # точки короче 2 мм не ставим — только сопли
    return paths


def main():
    bowl = bowl_part(128 - 48, 128)
    lid = lid_part(128 + 48, 128)
    lid_rim = lid.rb(lid.hm)
    lid.lid_in = lid_rim - 2 * W
    bowl.lid_in = lid.lid_in
    LB = build_layers(bowl, True)
    LL = build_layers(lid, False)
    CL = collar_layers(bowl, LB[-1]['z'])
    nl = max(len(LB) + len(CL), len(LL))
    ZT = float(os.environ.get('TEST_Z', '0'))             # проба: только низ чаши до этой высоты (мм), без крышки
    if ZT > 0: LL = []; CL = []; nl = min(len(LB), int(ZT / H))

    g = []; st = dict(t=0.0, e=0.0, tool=Y, eY=0.0, eR=0.0, ch=0, x=128, y=128, z=0)
    epm = W * H / (math.pi * 0.875 ** 2) * 1.05

    def mv(x, y, z, f=9000):
        g.append('G1 Z%.3f F1200\nG0 X%.3f Y%.3f F%d\nG1 Z%.3f F1200' % (z + 0.6, x, y, f, z))
        st['t'] += math.hypot(x - st['x'], y - st['y']) / 150 + 0.4; st['x'], st['y'], st['z'] = x, y, z

    def ex(x, y, z, sp, k=1.0):
        d = math.hypot(x - st['x'], y - st['y'])
        if d < 1e-3: return
        e = d * epm * k
        g.append('G1 X%.3f Y%.3f E%.5f F%d' % (x, y, e, sp * 60))
        st['t'] += d / sp; st['e'] += e; st['eY' if st['tool'] == Y else 'eR'] += e; st['x'], st['y'] = x, y

    pa = PACK['pa']['PETG']
    def change(to, z):
        fr = st['tool']; a = 0.6 * st['ch']
        px = 128 + 118 * math.cos(a); py = 128 + 118 * math.sin(a)
        px = max(6, min(250, px)); py = max(6, min(250, py))
        if 40 < py < 216: py = 8 if py < 128 else 248          # капля прочистки — у края стола, подальше от изделий
        g.append('G1 E-3 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=%s' % (z + 3, NOZ - 45, fr, to, NOZ, to, pa))
        g.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F1200\nG1 E3.0 F300\nG4 P600\nG1 E-1.5 F2700\nG4 P300\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000\nG1 Z%.3f F1500' % (px, py, min(250, px + 4), py, max(6, px - 4), py, z + 3))
        st['t'] += 35; st['tool'] = to; st['ch'] += 1; st['e'] += 6.5; st['eY' if to == Y else 'eR'] += 6.5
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
        order = [st['tool']] + [c for c in (Y, RED) if c != st['tool']]
        for c in order:
            mine = [pt for col, pt in jobs if col == c]
            if not mine: continue
            if c != st['tool']: change(c, z)
            for pts in mine:
                mv(pts[0][0], pts[0][1], z)
                for (x, y) in pts[1:]:
                    ex(x, y, z, sp * (0.7 if c == RED else 1.0), 1.12 if L == 0 else 1.0)
                g.append('G1 E-0.8 F2700'); g.append('G1 E0.8 F1800')

    t = int(st['t'] + 300)
    dens = 1.27; fil = math.pi * 0.875 ** 2
    gy = st['eY'] * fil / 1000 * dens; gr = st['eR'] * fil / 1000 * dens
    start = (PACK['start'].replace('{pa}', str(pa)).replace('{material_bed_temperature_layer_0}', str(BED))
             .replace('{material_print_temperature_layer_0, initial_extruder_nr}', str(NOZ)).replace('{initial_extruder_nr}', str(Y)))
    with open(OUT, 'w') as o:
        o.write('; HEADER_BLOCK_START\n; generated by Pechat C5 — shkatulka 4 art\n')
        o.write('; estimated printing time (normal mode) = %dh %dm %ds\n' % (t // 3600, t % 3600 // 60, t % 60))
        o.write('; filament: 1,4\n; total layer number: %d\n; HEADER_BLOCK_END\n;C5MODE:slow\n' % nl)
        o.write('M104 S%d T%d\n' % (NOZ - 45, RED))
        o.write(start + '\n' + '\n'.join(g) + '\n' + PACK['end'] + '\n')
        o.write('; filament used [g] = %.2f,0.00,0.00,%.2f\n; total filament used [g] = %.2f\n' % (gy, gr, gy + gr))
        o.write('; filament_type = PETG;PETG;PETG;PETG\n; filament_colour = #F2C200;#FFFFFF;#1E8C3A;#C8102E\n; printer_model = Flashforge Creator 5 Pro\n')
    print('файл', OUT)
    print('время ≈ %dч %dмин, жёлтый %.1f г, красный %.1f г, смен цвета %d, слоёв %d' % (t // 3600, t % 3600 // 60, gy, gr, st['ch'], nl))
    print('чаша: высота %.1f мм + воротник %.1f; крышка: высота %.1f мм; край крышки r=%.1f, воротник r=%.1f' % (bowl.hm, len(CL) * H, lid.hm, lid_rim, bowl.lid_in - CLR))


if __name__ == '__main__':
    main()
