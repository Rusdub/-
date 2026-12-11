"""Шкатулки №2, №3, №5 по модели — G-код художественной печати: ВЯЗКА + БИСЕР/ЖГУТЫ/ЦВЕТЫ рельефом.
Узор каждой шкатулки задан геометрией по модели (положения сняты с GLB и фото): ряды бусин, жгуты, цветы, звёзды.
Наружная нить — «вязка» (столбики стежков) основного цвета; узор — выпуклые капли «змейкой» поверх вязки
(у каждой выпуклости первая нить тоже вязаная); изнутри — 2 гладких кольца основного цвета.
Чаша и крышка печатаются вместе; под макушкой крышки — съёмная опора; ушко с подпоркой; защёлка.
Запуск: python3 gen.py <номер 2|3|5> [диаметр_мм] [выход.gcode]
"""
import json, math, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = int(sys.argv[1]) if len(sys.argv) > 1 else 2
DIAM = float(sys.argv[2]) if len(sys.argv) > 2 else 85.0
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, 'shkatulka%d_%dmm.gcode' % (BOX, DIAM))
import numpy as np
from scipy import ndimage as nd
PACK = json.load(open(os.path.join(HERE, '..', 'printer_app', 'assets', 'slicer', 'pack.json')))
GR = 2
PU = 1
PROF = json.load(open(os.path.join(HERE, 'profil.json')))

Y, WH, RED = 0, 1, 3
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


# сопла: Y — слот 1 жёлтый; остальные — по шкатулке
CFG = {2: dict(Y=0, P=1, G=2, R=3, main='P', slots='1 жёлтый, 2 ФИОЛЕТОВЫЙ, 3 зелёный, 4 красный',
               cols='#F2C200;#6A2C91;#1E8C3A;#C8102E'),
       3: dict(Y=0, G=2, R=3, main='G', slots='1 жёлтый, 3 зелёный, 4 красный',
               cols='#F2C200;#FFFFFF;#1E8C3A;#C8102E'),
       5: dict(Y=0, W=1, P=2, main='P', slots='1 жёлтый, 2 белый, 3 ФИОЛЕТОВЫЙ',
               cols='#F2C200;#FFFFFF;#6A2C91;#C8102E')}[BOX]
MAIN = CFG[CFG['main']]
KB = 1.3                           # бусины крупнее — как на модели
KC = 1.45                          # жгуты толще


def tl(c): return CFG[c]


def seg_d(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


class Feat:
    """Узор в координатах (x — по дуге, ед. модели, от середины повтора; u — высота, ед. модели).
    Каждый элемент даёт (высота, цвет); берётся самый высокий."""
    def __init__(self): self.best = (0.0, None)

    def put(self, h, c):
        if c is None: return
        if h > self.best[0]: self.best = (h, c)

    def bead(self, x, u, bx, bu, r, h, c, flat=0.5):
        r *= KB; h *= KB
        e = 1 - ((x - bx) / r) ** 2 - ((u - bu) / r) ** 2
        if e > 0: self.put(h * e ** flat, c)

    def cord(self, x, u, pts, hw, h, c):                # жгут по ломаной pts (x, u)
        hw *= KC
        d = min(seg_d(x, u, *pts[i], *pts[i + 1]) for i in range(len(pts) - 1))
        if d < hw: self.put(h * math.sqrt(1 - (d / hw) ** 2), c)


def phase(th, n):
    q = th * n / (2 * math.pi) + 0.5
    return q - math.floor(q) - 0.5                       # -0.5..0.5, 0 — середина повтора


def row(F, th, u, R, uc, n, r, h, c, off=0.0):          # ряд бусин по кругу
    if abs(u - uc) < r:
        s = phase(th + off * 2 * math.pi / n, n); F.bead(s * 2 * math.pi * R / n, u, 0, uc, r, h, c)


def feat_2(part, u, th, R):
    F = Feat(); Y, G, Rd = tl('Y'), tl('G'), tl('R')
    if part == 'lid':
        row(F, th, u, R, 25.5, 64, 2.6, 2.6, Rd)
        n = 10; Pa = 2 * math.pi * R / n; x = phase(th, n) * Pa
        X = lambda s_: s_ * Pa
        F.bead(x, u, 0, 40, 3.0, 3.0, Y); F.bead(x, u, 0, 46, 2.6, 2.8, Rd)          # подвеска
        F.cord(x, u, [(X(-.5), 74), (0, 52), (X(.5), 74)], 1.8, 2.2, Y)                 # жёлтый зигзаг
        F.cord(x, u, [(0, 68), (X(.5), 79), (0, 90), (X(-.5), 79), (0, 68)], 1.6, 2.0, G)   # зелёный ромб
        for (bx, bu) in ((X(.5), 79), (X(-.5), 79), (0, 90), (0, 68)): F.bead(x, u, bx, bu, 2.2, 2.6, G)
        F.bead(x, u, 0, 77, 2.4, 2.7, Rd); F.bead(x, u, 0, 82.6, 2.4, 2.7, Rd)       # 2 красные бусины в ромбе
        if u > 88:                                                                       # жёлтая сетка к шейке
            F.cord(x, u, [(0, 90), (0, 116)], 1.6, 2.0, Y)
            F.cord(x, u, [(X(-.5), 104), (0, 90), (X(.5), 104)], 1.6, 2.0, Y)
        if u > 78:
            for sx in (-.5, .5): F.cord(x, u, [(X(sx), 80), (X(sx), 116)], 1.6, 2.0, Y)
    else:
        row(F, th, u, R, 18, 60, 2.3, 2.5, Rd); row(F, th, u, R, 26, 22, 2.4, 2.6, Y)
        row(F, th, u, R, 37.5, 64, 2.0, 2.3, Y); row(F, th, u, R, 43, 64, 2.3, 2.5, Rd)
        row(F, th, u, R, 92, 64, 2.4, 2.6, Rd)
        n = 11; Pa = 2 * math.pi * R / n; x = phase(th, n) * Pa; X = lambda s_: s_ * Pa
        F.cord(x, u, [(X(-.5), 55), (0, 75), (X(.5), 55)], 3.2, 2.0, Y)                # жёлтый зигзаг-лента
        F.cord(x, u, [(X(-.5), 48.5), (0, 68.5), (X(.5), 48.5)], 1.4, 1.8, G)          # зелёная нить под ним
        F.bead(x, u, 0, 58, 2.4, 2.6, Rd)
        for sx in (-.5, .5): F.bead(x, u, X(sx), 72, 2.4, 2.6, Rd)
    return F.best


def flower(F, x, u, cx_, cu, k, Rd, Y):                 # красный цветок 5 лепестков + жёлтая серединка
    for i in range(5):
        a = math.pi / 2 + i * 2 * math.pi / 5
        F.bead(x, u, cx_ + 8.5 * k * math.cos(a), cu + 8.5 * k * math.sin(a), 5.8 * k, 3.0, Rd, 0.25)   # лепестки — пухлые до края
    F.bead(x, u, cx_, cu, 3.8 * k, 3.6, Y)


def leaf(F, x, u, cx_, cu, ang, L, Wd, G):
    ca, sa = math.cos(ang), math.sin(ang)
    a_ = ((x - cx_) * ca + (u - cu) * sa) / L; b_ = (-(x - cx_) * sa + (u - cu) * ca) / Wd
    e = 1 - a_ * a_ - b_ * b_
    if e > 0: F.put(2.8 * e ** 0.3 + 0.5 * (abs(b_) < 0.18), G)        # прожилка по середине


def feat_3(part, u, th, R):
    F = Feat(); Y, G, Rd = tl('Y'), tl('G'), tl('R')
    if part == 'lid':
        row(F, th, u, R, 24, 64, 2.3, 2.5, Rd); row(F, th, u, R, 30, 64, 2.2, 2.4, Y)
        n = 6; Pa = 2 * math.pi * R / n; x = phase(th, n) * Pa; X = lambda s_: s_ * Pa
        if 36 < u < 110:
            flower(F, x, u, 0, 54, 1.0, Rd, Y)                                   # нижний ряд — 6 больших цветов
            for sx in (-.5, .5): flower(F, x, u, X(sx), 84, 0.85, Rd, Y)        # верхний ряд — со сдвигом
            for sg in (-1, 1):                                                   # листья — выпуклые, с прожилкой
                leaf(F, x, u, sg * 13, 40, -sg * 0.7, 9.0, 4.0, G)
                leaf(F, x, u, sg * 21, 56, sg * 1.2, 9.0, 4.0, G)
            for sx in (-.5, .5):
                leaf(F, x, u, X(sx), 66, math.pi / 2, 9.0, 4.0, G)
                leaf(F, x, u, X(sx) - 13, 97, -0.5, 7.0, 3.2, G); leaf(F, x, u, X(sx) + 13, 97, 0.5, 7.0, 3.2, G)
    else:
        row(F, th, u, R, 93, 64, 2.4, 2.6, Rd)
        n = 9; Pa = 2 * math.pi * R / n; x = phase(th, n) * Pa; X = lambda s_: s_ * Pa
        if 66 < u <= 81.5:                                                   # жёлтые веера-фестоны во весь повтор
            ex_, eu_ = x / (Pa * 0.48), (81 - u) / 14.0
            if ex_ * ex_ + eu_ * eu_ < 1:
                a = math.atan2(81 - u, x)
                F.put(2.2 + 0.7 * math.cos(14 * a) * (ex_ * ex_ + eu_ * eu_ > 0.08), Y)
        for sx in (-.5, .5): F.bead(x, u, X(sx), 80.5, 2.2, 2.6, Rd)
        row(F, th, u, R, 56, 18, 2.0, 2.4, Rd, off=0.5)
        row(F, th, u, R, 51, 64, 2.3, 2.5, Rd); row(F, th, u, R, 45, 64, 2.0, 2.3, Y)
        row(F, th, u, R, 30, 22, 2.6, 2.8, Rd)
    return F.best


def feat_5(part, u, th, R):
    F = Feat(); Y, Wt = tl('Y'), tl('W')
    if part == 'lid':
        row(F, th, u, R, 22, 70, 1.8, 2.2, Wt); row(F, th, u, R, 27, 64, 2.2, 2.5, Y); row(F, th, u, R, 32, 70, 1.8, 2.2, Wt)
        n = 4; Pa = 2 * math.pi * R / n; x = phase(th, n) * Pa
        cu = 76.0; dx, du = x, u - cu; rr = math.hypot(dx, du); a = math.atan2(du, dx)
        if rr < 42:
            m = (a - math.pi / 2) % (math.pi / 3); m = abs(m - math.pi / 6) / (math.pi / 6)     # 0 у кончика, 1 между
            rs = 34 - 17 * m                                                  # граница шестилучевой звезды
            if rr < rs: F.put(1.6, Y)                                          # звезда — выпуклая золотом
            if abs(rr - rs) < 1.5: F.put(2.4 * math.sqrt(1 - ((rr - rs) / 1.5) ** 2), Y)   # обводка
            for i in range(6):                                                 # белые лучи от середины
                ta = math.pi / 2 + i * math.pi / 3
                F.cord(x, u, [(5 * math.cos(ta), cu + 5 * math.sin(ta)), (28 * math.cos(ta), cu + 28 * math.sin(ta))], 0.9, 2.6, Wt)
                F.bead(x, u, 6.5 * math.cos(ta + math.pi / 6), cu + 6.5 * math.sin(ta + math.pi / 6), 1.4, 2.7, Wt)
                F.bead(x, u, 23 * math.cos(ta + math.pi / 6), cu + 23 * math.sin(ta + math.pi / 6), 1.6, 2.3, Wt)
            F.bead(x, u, 0, cu, 3.4, 3.4, Y)
    else:
        row(F, th, u, R, 96, 70, 1.8, 2.2, Wt); row(F, th, u, R, 91, 64, 2.2, 2.5, Y); row(F, th, u, R, 86, 70, 1.8, 2.2, Wt)
        row(F, th, u, R, 46, 70, 1.8, 2.2, Wt); row(F, th, u, R, 41, 64, 2.2, 2.5, Y); row(F, th, u, R, 36, 70, 1.8, 2.2, Wt)
        n = 12; Pa = 2 * math.pi * R / n; x = phase(th, n) * Pa; X = lambda s_: s_ * Pa
        if 50 < u < 80:
            for i in range(8):                                                 # золотой цветок-звёздочка 8 лучей
                ta = i * math.pi / 4
                F.cord(x, u, [(3.5 * math.cos(ta), 65 + 3.5 * math.sin(ta)), (12.5 * math.cos(ta), 65 + 12.5 * math.sin(ta))], 1.7, 2.4, Y)
            F.bead(x, u, 0, 65, 3.4, 3.2, Y)
            for sx in (-.5, .5): F.bead(x, u, X(sx), 65, 1.5, 2.2, Wt)
    return F.best


FEAT = {2: feat_2, 3: feat_3, 5: feat_5}[BOX]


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

    def f(z, th): u = z / S; return FEAT('bowl', u, th, interp(pr, u))
    p.bump = lambda z, th: f(z, th)[0] * S
    p.bc = lambda z, th: f(z, th)[1]
    p.col = lambda z, th: (lambda r_: r_[1] if r_[0] > 0 and r_[1] is not None else MAIN)(f(z, th))   # под узором и наружная нить его цвета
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

    def f(z, th): u = z / S; return FEAT('lid', u, th, interp(pr, u))
    p.bump = lambda z, th: f(z, th)[0] * S
    p.bc = lambda z, th: f(z, th)[1]
    p.col = lambda z, th: (lambda r_: r_[1] if r_[0] > 0 and r_[1] is not None else MAIN)(f(z, th))   # под узором и наружная нить его цвета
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
    BC = [[MAIN] * NT for _ in range(nl)]
    for t in range(NT):
        th = 2 * math.pi * t / NT
        for i in range(nf):
            d = p.bump(i * dz, th)
            if d <= 0: continue
            rr = r0[i] + d * nrm[i][0]; zz = i * dz + d * nrm[i][1]
            L = int(round(zz / H - 1))
            if 0 <= L < nl:
                v = rr - rbs[L]
                if v > B[L][t]: B[L][t] = v; c_ = p.bc(i * dz, th); BC[L][t] = MAIN if c_ is None else c_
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
        ri = rb - W / 2 - 2 * 0.95 * W - W / 2          # вязаная нить + 2 гладких кольца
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
        paths.append((MAIN, pts, 'in'))
    if layer['pil']:
        paths.append((MAIN, [(p.cx, p.cy - T / 2 + W / 2), (p.cx, p.cy + T / 2 - W / 2)], 'in'))
    return paths


def rings_for(layer, p, collar=False):
    """Возвращает список (цвет, путь точек) для слоя части."""
    paths = []
    cx, cy = p.cx, p.cy
    if 'loop' in layer: return loop_paths(layer, p)
    if collar:
        for r in (layer['ro'] - W / 2, layer['ri'] + W / 2):
            pts = [(cx + r * math.cos(2 * math.pi * t / 360), cy + r * math.sin(2 * math.pi * t / 360)) for t in range(361)]
            paths.append((MAIN, pts, 'in'))
        return paths
    ro, ri, rb = layer['ro'], layer['ri'], layer['rb']

    def circle(r):
        seg = max(36, int(2 * math.pi * r / 1.0))
        return [(cx + r * math.cos(2 * math.pi * t / seg), cy + r * math.sin(2 * math.pi * t / seg)) for t in range(seg + 1)]
    # наружная нить — ВЯЗКА (столбики стежков), цвет — по модели; участки короче 2.5 мм сливаются с соседом
    z = layer['z']; nc = layer['ncol']
    smooth = (p.name == 'крышка' and z < 3.6) or (p.name == 'чаша' and z > p.hm - 4.0)
    r = rb - W / 2
    cl = [p.col(z, 2 * math.pi * t / NT) for t in range(NT)]
    minpts = max(1, int(2.5 / (2 * math.pi * r / NT)))
    for _ in range(2):                                  # убрать короткие кусочки цвета (сопли и лишние смены)
        runs = []; t = 0
        while t < NT:
            t0 = t
            while t < NT and cl[t] == cl[t0]: t += 1
            runs.append([t0, t, cl[t0]])
        for i, (t0, t1, c) in enumerate(runs):
            if t1 - t0 < minpts and len(runs) > 1:
                nb = runs[i - 1][2]
                for q in range(t0, t1): cl[q] = nb
    kn = []
    for t in range(NT + 1):
        a = 2 * math.pi * t / NT
        d = 0.0 if smooth else stitch(a, z, nc)
        kn.append((cl[t % NT], cx + (r + d) * math.cos(a), cy + (r + d) * math.sin(a)))
    i0 = next((i for i in range(NT) if kn[i][0] != kn[i - 1][0]), 0)
    seq = kn[i0:NT] + kn[:i0 + 1]
    cur = [seq[0]]
    for q in seq[1:]:
        if q[0] != cur[-1][0]:
            paths.append((cur[0][0], [(x, y) for _, x, y in cur] + [(q[1], q[2])], 'out')); cur = [q]
        else: cur.append(q)
    if len(cur) > 1: paths.append((cur[0][0], [(x, y) for _, x, y in cur], 'out'))
    r -= W * 0.95
    while r >= ri + W / 2 - 0.05:
        paths.append((MAIN, circle(r), 'in')); r -= W * 0.95
    if r + W * 0.95 - (ri + W / 2) > 0.3: paths.append((MAIN, circle(ri + W / 2), 'in'))
    if layer['solid']:
        for r in fill_disc(ri):
            paths.append((MAIN, circle(r), 'in'))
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

    g = []; st = dict(t=0.0, e=0.0, tool=MAIN, e0=0.0, e1=0.0, e2=0.0, e3=0.0, ch=0, x=128, y=128, z=0)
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
        px = 128 + 118 * math.cos(a); py = 128 + 118 * math.sin(a)
        px = max(6, min(250, px)); py = max(6, min(250, py))
        if 40 < py < 216: py = 8 if py < 128 else 248          # капля прочистки — у края стола, подальше от изделий
        g.append('G1 E-3 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d\nSET_PRESSURE_ADVANCE ADVANCE=%s' % (z + 3, NOZ - 45, fr, to, NOZ, to, pa))
        g.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F1200\nG1 E3.0 F300\nG4 P600\nG1 E-1.5 F2700\nG4 P300\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000\nG1 Z%.3f F1500' % (px, py, min(250, px + 4), py, max(6, px - 4), py, z + 3))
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
        order = [st['tool']] + [c for c in (0, 1, 2, 3) if c != st['tool']]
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
    gs = [st['e%d' % i] * fil / 1000 * dens for i in range(4)]
    used = sorted({v for k_, v in CFG.items() if len(k_) == 1})
    start = (PACK['start'].replace('{pa}', str(pa)).replace('{material_bed_temperature_layer_0}', str(BED))
             .replace('{material_print_temperature_layer_0, initial_extruder_nr}', str(NOZ)).replace('{initial_extruder_nr}', str(MAIN)))
    with open(OUT, 'w') as o:
        o.write('; HEADER_BLOCK_START\n; generated by Pechat C5 — shkatulka %d po modeli: vyazka + relief\n' % BOX)
        o.write('; estimated printing time (normal mode) = %dh %dm %ds\n' % (t // 3600, t % 3600 // 60, t % 60))
        o.write('; filament: %s\n; total layer number: %d\n; HEADER_BLOCK_END\n;C5MODE:slow\n' % (','.join(str(i + 1) for i in used), nl))
        o.write(''.join('M104 S%d T%d\n' % (NOZ - 45, i) for i in used if i != MAIN))
        o.write(start + '\n' + '\n'.join(g) + '\n' + PACK['end'] + '\n')
        o.write('; filament used [g] = %s\n; total filament used [g] = %.2f\n' % (','.join('%.2f' % x for x in gs), sum(gs)))
        o.write('; filament_type = PETG;PETG;PETG;PETG\n; filament_colour = %s\n; printer_model = Flashforge Creator 5 Pro\n' % CFG['cols'])
    print('файл', OUT)
    print('время ≈ %dч %dмин, по слотам г: %s, всего %.0f г, смен цвета %d, слоёв %d' % (t // 3600, t % 3600 // 60, ' '.join('%d:%.1f' % (i + 1, gs[i]) for i in used), sum(gs), st['ch'], nl))
    print('заправка:', CFG['slots'])
    print('чаша: высота %.1f мм + воротник %.1f; крышка: высота %.1f мм + ушко; край крышки r=%.1f, воротник r=%.1f; крыша с %.1f мм, опора r≤%.1f' % (bowl.hm, len(CL) * H, lid.hm, lid_rim, bowl.lid_in - CLR, lid.roofL * H, lid.supR))


if __name__ == '__main__':
    main()
