"""Проба: звёздное плетение + бусины того же цвета, что и полоса (без лишних смен головки).
Стаканчик Ø44 × 32 мм, 8 полос по 4 мм (жёлтый / зелёный / красный по кругу).
Полосы 1–4 (низ): бусина-ВЫПУКЛОСТЬ — кончик зубца выдавлен наружу на 5 слоёв (до 1.5 мм) с прибавкой пластика.
Полосы 5–8 (верх): бусина-КАПЛЯ — на кончике зубца сопло на миг останавливается и выдавливает каплю.
Бусины — через зубец, в соседних полосах со сдвигом (шахматка). Сравнить, какие красивее.
Запуск: python3 gen.py [выход.gcode]
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'proba_zvezda_biser.gcode')
PACK = json.load(open(os.path.join(HERE, '..', '..', '1_prilozhenie', 'printer_app', 'assets', 'slicer', 'pack.json')))
H, W = 0.3, 0.75                       # слой, ширина нити (как в «Звёздном плетении» приложения)
R0, HT, BAND = 22.0, 32.0, 4.0         # радиус по кончикам, высота, полоса
TS, PITCH = 2.2, 3.9                   # глубина и шаг зубца
N = 2 * round(math.pi * R0 / PITCH)  # зубцов (чётное — шахматка без сбоя на шве)
COLS = [0, 2, 3]                       # слоты 1 жёлтый, 3 зелёный, 4 красный
NOZ, BED = 232, 75
CX = CY = 128.0
SEG = 8                                # точек на зубец

g = []; st = dict(t=0.0, e=[0.0] * 4, tool=COLS[0], ch=0, x=CX, y=CY)
fil = math.pi * 0.875 ** 2
epm = W * H / fil * 1.05


def mv(x, y, z):
    g.append('G1 E-0.8 F2700\nG1 Z%.3f F1200\nG0 X%.3f Y%.3f F9000\nG1 Z%.3f F1200\nG1 E0.8 F1800' % (z + 0.6, x, y, z))
    st['t'] += math.hypot(x - st['x'], y - st['y']) / 150 + 0.6; st['x'], st['y'] = x, y


def ex(x, y, z, sp, k=1.0):
    d = math.hypot(x - st['x'], y - st['y'])
    if d < 1e-3: return
    e = d * epm * k
    g.append('G1 X%.3f Y%.3f E%.5f F%d' % (x, y, e, sp * 60))
    st['t'] += d / sp; st['e'][st['tool']] += e; st['x'], st['y'] = x, y


pa = PACK['pa']['PETG']


def change(to, z):
    fr = st['tool']; a = 0.9 * st['ch']
    px = max(6, min(250, CX + 110 * math.cos(a))); py = 8 if math.sin(a) < 0 else 248
    g.append('G1 E-3 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=%s' % (z + 3, NOZ - 45, fr, to, NOZ, to, pa))
    g.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F1200\nG1 E3.0 F300\nG4 P600\nG1 E-1.5 F2700\nG4 P300\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000\nG1 Z%.3f F1500\nG1 E1.4 F1800' % (px, py, min(250, px + 4), py, max(6, px - 4), py, z + 3))
    st['t'] += 35; st['tool'] = to; st['ch'] += 1; st['e'][to] += 6.5; st['x'], st['y'] = px, py


nl = int(HT / H)
for L in range(nl):
    z = (L + 1) * H
    g.append(';LAYER:%d' % L)
    if L == 2: g.append('M106 S130')
    band = int((z - 1e-6) / BAND); col = COLS[band % len(COLS)]
    if col != st['tool']: change(col, z)
    sp = 12 if L == 0 else 24
    zin = z - band * BAND                                       # высота внутри полосы
    ph = 0.5 * (band % 2)
    if band > 0 and zin < H * 0.99: ph = 0.25                   # поворот полосы в 2 слоя
    floor = L < 4
    # дно: сплошные кольца
    if floor:
        r = R0 - TS - W * 1.4 - W
        first = True
        while r > W * 0.5:
            pts = [(CX + r * math.cos(2 * math.pi * k / max(24, int(r * 6))), CY + r * math.sin(2 * math.pi * k / max(24, int(r * 6)))) for k in range(max(24, int(r * 6)) + 1)]
            mv(*pts[0], z)
            for p in pts[1:]: ex(*p, z, sp * 1.3, 1.1 if L == 0 else 1.0)
            r -= W * 0.95
    # внутреннее гладкое кольцо — держит зубцы изнутри
    rin = R0 - TS - W * 1.4
    pts = [(CX + rin * math.cos(2 * math.pi * k / 360), CY + rin * math.sin(2 * math.pi * k / 360)) for k in range(361)]
    mv(*pts[0], z)
    for p in pts[1:]: ex(*p, z, sp * 1.5)
    # звезда + бусины
    bulge_band = band < 4 and not floor
    mid = int(BAND / 2 / H)                                      # средний слой полосы
    Lmid = int((band * BAND + BAND / 2) / H)                     # средний слой этой полосы
    blobs = []
    first = True
    for i in range(N * SEG + 1):
        u = i / (N * SEG); a = 2 * math.pi * u
        q = N * u + ph; f = q - math.floor(q)
        tip = round(q)                                           # ближайший кончик
        bead = (tip + band) % 2 == 0                             # через зубец, шахматкой
        rr = R0 - W / 2 - TS * (1 - abs(2 * f - 1))
        k = 1.0
        if bulge_band and bead:
            dk = L - Lmid                                      # -2..+1 → выпуклость 4 слоя
            if -3 <= dk <= 1:
                prof = [0.4, 0.85, 1.3, 1.5, 1.0][dk + 3]          # 5 слоёв, наружу ≤0.45 мм за слой
                w_ = max(0.0, 1 - abs(q - tip) / 0.45) ** 0.7     # шире, круглее
                rr += prof * w_; k = 1 + 0.7 * w_ * prof
        x, y = CX + rr * math.cos(a), CY + rr * math.sin(a)
        if first: mv(x, y, z); first = False; continue
        ex(x, y, z, sp * (0.6 if k > 1.05 else 1.0), k)
        if not bulge_band and not floor and bead and L == Lmid and abs(q - tip) < 1e-6:   # капля на кончике
            g.append('G1 X%.3f Y%.3f F600' % (CX + (rr + 0.35) * math.cos(a), CY + (rr + 0.35) * math.sin(a)))
            g.append('G1 E0.8 F150\nG4 P300')                   # ≈ 1.9 мм³
            st['t'] += 1.1; st['e'][st['tool']] += 0.8
            g.append('G1 X%.3f Y%.3f F600' % (x, y))

t = int(st['t'] + 300)
gs = [e * fil / 1000 * 1.27 for e in st['e']]
start = (PACK['start'].replace('{pa}', str(pa)).replace('{material_bed_temperature_layer_0}', str(BED))
         .replace('{material_print_temperature_layer_0, initial_extruder_nr}', str(NOZ)).replace('{initial_extruder_nr}', str(COLS[0])))
with open(OUT, 'w') as o:
    o.write('; HEADER_BLOCK_START\n; generated by Pechat C5 — proba: zvezdnoe pletenie + biser\n')
    o.write('; estimated printing time (normal mode) = %dh %dm %ds\n' % (t // 3600, t % 3600 // 60, t % 60))
    o.write('; filament: 1,3,4\n; total layer number: %d\n; HEADER_BLOCK_END\n;C5MODE:slow\n' % nl)
    o.write('M104 S%d T2\nM104 S%d T3\n' % (NOZ - 45, NOZ - 45))
    o.write(start + '\n' + '\n'.join(g) + '\n' + PACK['end'] + '\n')
    o.write('; filament used [g] = %s\n; total filament used [g] = %.2f\n' % (','.join('%.2f' % x for x in gs), sum(gs)))
    o.write('; filament_type = PETG;PETG;PETG;PETG\n; filament_colour = #F2C200;#FFFFFF;#1E8C3A;#C8102E\n; printer_model = Flashforge Creator 5 Pro\n')
print('время ≈ %dч %dмин, %.1f г, смен головки %d, зубцов %d, слоёв %d' % (t // 3600, t % 3600 // 60, sum(gs), st['ch'], N, nl))
