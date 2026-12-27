"""Ёлка из натянутых нитей, как на видео владельца 25.12.2026: python3 gen_elka.py niz|verh выход.gcode [слот=4] [legk] [pla] [zvezda]
zvezda — верх под отдельную звезду (zvezda/gen_zvezda.py): на 7 ступенек короче, в макушке гнездо под штырь, внизу карманы под язычки нижней части.
pla — под PLA шёлк (сопло 230, стол 60, как на видео), без него PETG (240/80). Нити те же, меняются только нагрев и подписи.
legk — облегчённая: только наружный зигзаг звезды (24 коротких нити), без нитей внутри; пластика и времени почти вдвое меньше.
Каждая ступенька — звезда {12/2}: два шестиугольника из прямых нитей, от луча к лучу по воздуху; NL одинаковых слоёв стопкой,
потом звезда поворачивается на DEL и уменьшается. Стенок и заливки нет. Стык: у низа сверху 6 язычков за рёбрами, верх на них надевается
(сплошное кольцо на просвет давало тёмный пояс).
На видео: 12 лучей (нить через луч), поворот около 3° за ступеньку, рёбра через 21-23 мм при ширине 209 мм, PLA 230/60, сопло толще нашего."""
import math, sys, numpy as np
NA, KL = 12, 2; D30 = math.radians(30); H = .3; NL = 10; DEL = math.radians(3.3); W = .42; C0 = 128.
SN, SV = 83, 81                                                   # ступенек в нижней и верхней части
R0, R1, Z1 = 119., 125., 35.                                        # низ чуть подобран внутрь, как на видео; самое широкое место на 35 мм
ZS = SN * NL * H; ZC = ZS + SV * NL * H; RC = 5.5                    # стык; где кончаются лучи; их радиус там
SL = (R1 - RC) / (ZC - Z1)
NV, ZAZ, NK = 15, .5, 24                                            # язычки над стыком, слоёв; зазор до верхней части, мм; макушка, слоёв
N0 = 2 * NL - 2; AZ = 5. / 60.                                      # корень язычка растёт внутрь на последних N0 слоях решётки; половина ширины язычка, рад
FIL = 2.40528; T0 = 240; BED = 80; RO = 1.27; PA = '0.0325'; MAT = 'PETG'; QM = 99.   # QM — подача не больше, мм³/с
if 'pla' in sys.argv: T0, BED, RO, PA, MAT, QM = 230, 60, 1.24, '0.025', 'PLA', 8.   # шёлк на большой подаче хуже склеивается и теряет блеск
def Rz(z): return R1 - (R1 - R0) * (1 - z / Z1) ** 2 if z < Z1 else R1 - SL * (z - Z1)
LG, ROTM = False, 1e9                                               # облегчённая; предел поворота (для язычков)
def step(s):                                                        # луч, поворот; у облегчённой s = ступенька + слой / NL: внутри ступеньки звезда плавно сужается, поворот скачком
    return (Rz((s + .5) * NL * H), s * DEL) if not LG else (Rz((s + .5 / NL) * NL * H), min(math.floor(s + 1e-6), ROTM) * DEL)
OFF = 0.                                                            # вторая нить вплотную изнутри: первые два слоя низа, чтобы держался за стол
def rin(s): return step(s)[0] * math.cos(D30 * KL / 2) - OFF              # до середины нити
TL = math.tan(D30 * KL / 2)                                         # полдлины нити = rin * TL
def P(s, c, t):
    r, f = rin(s), step(s)[1] + D30 * (c + KL / 2); return C0 + r * math.cos(f) - t * math.sin(f), C0 + r * math.sin(f) + t * math.cos(f)
def poly(s, th):                                                    # внутренний 12-угольник ступеньки
    a = (np.asarray(th) - step(s)[1] - D30 * KL / 2 + D30 / 2) % D30 - D30 / 2; return rin(s) / np.cos(a)
class Out:
    def __init__(s): s.b = []; s.x, s.y, s.z = 216., 0., .2; s.t = 0.; s.vol = 0.; s.f = 0; s.nl = 0; s.fan = 0; s.w = W; s.rep = []
    def _f(s, v):
        f = int(round(v * 60)); r = '' if f == s.f else ' F%d' % f; s.f = f; return r
    def raw(s, l, t=0.): s.b.append(l); s.t += t
    def blow(s, v):
        if v != s.fan: s.raw('M106 S%d' % v); s.fan = v
    def layer(s, z): s.raw(';LAYER:%d\n;TIME_ELAPSED:%.1f' % (s.nl, s.t)); s.nl += 1; s.zl = z
    def ext(s, x, y, k, v, w=None):
        d = math.hypot(x - s.x, y - s.y)
        if d < .004: return
        a = (w or s.w) * H * k; v = min(v, QM / a); s.raw('G1 X%.3f Y%.3f E%.5f%s' % (x, y, d * a / FIL, s._f(v)), d / v); s.vol += d * a; s.x, s.y = x, y
    def go(s, pts, hop=.4, back=1.0):
        """Переезд по точкам pts над готовыми нитями: отвод, подъём, путь, спуск, возврат нити."""
        L = 0.; a = (s.x, s.y)
        for q in pts: L += math.hypot(q[0] - a[0], q[1] - a[1]); a = q
        if L < .05 and abs(s.z - s.zl) < 1e-6: return
        far = L > 2.5
        if far: s.raw('G1 E-%.2f%s' % (back, s._f(40)), .05); s.raw('G0 Z%.2f%s' % (s.zl + hop, s._f(20)), .08)
        for q in pts: d = math.hypot(q[0] - s.x, q[1] - s.y); s.raw('G0 X%.3f Y%.3f%s' % (q[0], q[1], s._f(200)), d / 200 + .02); s.x, s.y = q
        if far or abs(s.z - s.zl) > 1e-6: s.raw('G0 Z%.2f%s' % (s.zl, s._f(20)), .08); s.z = s.zl
        if far: s.raw('G1 E%.2f%s' % (back, s._f(35)), .05)
_op = {}
def opory(s):
    """Где хорда ступеньки s лежит на нитях прошлой ступеньки: зоны (t0, t1) и пролёты по воздуху [(t0, t1, длина)] — у луча пролёт идёт через угол на следующую хорду."""
    if s in _op: return _op[s]
    r, r1 = rin(s), rin(s - 1); T, T1 = r * TL, r1 * TL; z = []
    for m in range(NA):
        f = m * D30 - DEL; sf, cf = math.sin(f), math.cos(f)
        if abs(sf) < .01: continue
        t = (r1 - r * cf) / sf; g = .3 / abs(sf)
        if abs(-r * sf + t * cf) < T1 + .3 and -T - g < t < T + g: z.append((max(-T, t - g), min(T, t + g)))
    z.sort(); Z = []
    for a, b in z:
        if Z and a < Z[-1][1] + .5: Z[-1] = (Z[-1][0], max(b, Z[-1][1]))
        else: Z.append((a, b))
    if not Z: Z = [(-.01, .01)]
    w = Z[0][0] + T + T - Z[-1][1]; G = [(-T, Z[0][0], w)] + [(a[1], b[0], b[0] - a[1]) for a, b in zip(Z, Z[1:])] + [(Z[-1][1], T, w)]; _op[s] = Z, G; return _op[s]
def vozd(L, n):
    """Скорость и подача нити по воздуху на пролёте L мм (по пробам мостов владельца: одиночная нить PETG — 8-12 мм/с, подача 75-85 %)."""
    v = min(22., max(10., 10. + (24. - L) * .75)); return (v, .80 if L > 8 else .9) if n == 0 else (2. * v, .95) if n == 1 else (4. * v, 1.)
def chord(o, s, c, ta, tb, pr, v, vt, tz, pause, kf, slow, blk=None, n=9):
    """Кусок хорды c от ta до tb: на пересечении с уже положенной в этом слое нитью подача меньше; у луча медленнее; pause — постоять на луче."""
    r = rin(s); T = r * TL; sg = 1 if tb > ta else -1; cuts = {ta, tb}; X = []
    for m in [m for m in range(1 - KL, KL) if m]:
        b = (c + m) % NA; t = r * math.tan(m * D30 / 2)
        if any(lo - .01 <= -t <= hi + .01 for lo, hi in pr.get(b, ())):
            g = .5 * o.w / math.sin(abs(m) * D30); e = OFF / math.sin(abs(m) * D30); a, b1 = (t - g, t + g + e) if m > 0 else (t - g - e, t + g); X.append((a, b1)); cuts |= {a, b1}
    for e in (-T + tz, T - tz): cuts.add(e)
    B = blk.get(c) if blk else None
    if B: B = (B[0] + .3, B[1] - .3); cuts |= set(B)
    Z, G = opory(s) if n < 3 and s > 0 else ((), ())
    for a, b in Z: cuts |= {a, b}
    q = sorted(t for t in cuts if min(ta, tb) - 1e-9 <= t <= max(ta, tb) + 1e-9)[::sg]
    for a, b in zip(q, q[1:]):
        if abs(b - a) < 1e-6: continue
        m = (a + b) / 2
        if B and B[0] < m < B[1]: x, y = P(s, c, b); o.raw('G1 E-0.60%s' % o._f(40), .03); o.raw('G0 X%.3f Y%.3f%s' % (x, y, o._f(150)), .1); o.raw('G1 E0.60%s' % o._f(35), .03); o.x, o.y = x, y; continue
        va, ka = v, 1.
        for lo, hi, L in G:
            if lo <= m <= hi and L > 3: va, ka = vozd(L, n); break
        k = .25 if any(lo < m < hi for lo, hi in X) else ka; o.ext(*P(s, c, b), k * kf, (min(vt, va) if abs(m) > T - tz else va) * slow)
    pr.setdefault(c, []).append((min(ta, tb), max(ta, tb)))
    if pause and abs(tb) > T - .01: o.raw('G4 P%d' % pause, pause / 1000)
def tcross(s):
    """Где новая нить ложится на нить прошлой ступеньки (там начало петли — есть опора): на такую же, а вверху ёлки, где та короче, — на соседнюю."""
    if s == 0: return 0.
    r, r1 = rin(s), rin(s - 1); t = lambda d: (r * math.cos(d) - r1) / math.sin(d); a = t(DEL); return a if abs(a) < .75 * r * TL else t(DEL + D30)
def speeds(n, s, first):
    if first: return 20., 14., 0, 1.12
    if n == 0 and s > 0: return 25., 12., 350, 1.                    # три первых слоя ступеньки: здесь скорость там, где нить лежит на прошлой; по воздуху — vozd()
    if n == 1 and s > 0: return 40., 18., 150, 1.
    if n == 2 and s > 0: return 60., 35., 0, 1.
    return 80., 45., 0, 1.
def star(o, s, n, gl, tmin=8., blk=None):
    v, vt, pause, kf = speeds(n, s, gl == 0); r = rin(s); E = r * TL; tz = min(4., .25 * r); L = 2 * NA * E; T = (L - 24 * tz) / v + 24 * tz / vt + 12 * pause / 1000; slow = min(1., max(T / tmin, 9. / v)); pr = {c: [(-E, E)] for c in range(NA)} if OFF else {}
    o.w = .5 if gl == 0 else W; tc = (9. if blk and n else tcross(s)) + (0 if n == 0 else 1.6 * math.sin(2.1 * n)); order = list(range(KL))[::1 if gl % 2 == 0 else -1]; d = 1 if n < 2 or n % 2 == 0 else -1
    for i, q in enumerate(order):
        a0, a1 = tc, tc + d * .8                                    # начало и конец петли; у язычка — от его боков
        if blk and q in blk: a0, a1 = (blk[q][1] - .4, blk[q][0] + .4)[::d]
        if i == 0: o.go([P(s, q, a0)])
        else:
            p = order[i - 1]; m = 1 if q > p else -1; o.go([P(s, p, m * r * math.tan(D30 / 2)), P(s, q, a0)])
        pp = pause if r > 12 else 0
        chord(o, s, q, a0, d * E, pr, v, vt, tz, pp, kf, slow, blk, n)
        for j in range(1, NA // KL): chord(o, s, (q + KL * d * j) % NA, -d * E, d * E, pr, v, vt, tz, pp, kf, slow, blk, n)
        chord(o, s, q, -d * E, a1, pr, v, vt, tz, 0, kf, slow, blk, n)
T15 = math.tan(D30 / 2)
def rho(s, th):
    """Радиус зигзага ступеньки s под углом th: впадина r/cos15°, луч r/cos30°."""
    a = (np.asarray(th) - step(s)[1] - 3 * D30 / 2 + D30 / 2) % D30 - D30 / 2; return rin(s) / np.cos(D30 / 2 + np.abs(a))
def tochka(s, i, u):
    """Точка зигзага: i — номер луча, u — путь от впадины: до луча по хорде i, от луча до следующей впадины по хорде i+2."""
    r = rin(s); E, v0 = r * TL, r * T15; l = E - v0; return P(s, i % NA, v0 + u) if u <= l else P(s, (i + 2) % NA, -E + u - l)
_oz = {}; _pl = {}
def opory_z(s):
    """Где зигзаг ступеньки s лежит на зигзаге прошлой (зоны по u за один луч) и пролёты между ними."""
    if s in _oz: return _oz[s]
    r, r1 = rin(s), rin(s - 1 / NL); E, v0, E1, v1 = r * TL, r * T15, r1 * TL, r1 * T15; l = E - v0; z = []; pl = []
    for m in range(NA):
        f = m * D30 - DEL; sf, cf = math.sin(f), math.cos(f)
        if abs(sf) < .01: continue
        t = (r1 - r * cf) / sf; q = -r * sf + t * cf; g = .3 / abs(sf)
        if v1 - .4 < abs(q) < E1 + .4:
            new = (t - v0,) if v0 - .4 < t < E + .4 else (l + t + E,) if -E - .4 < t < -v0 + .4 else ()
            for c in new: z.append((c, g)); pl.append(q - v1 if q > 0 else E1 - v1 + q + E1)
    z.sort(); Z = []
    for c, g in z:
        if Z and c - Z[-1][0] < 1.2: continue
        Z.append((c, min(g, .3 * l)))
    G = []
    for k in range(len(Z)): a = Z[k]; b = Z[(k + 1) % len(Z)]; e = b[0] - b[1] + (2 * l if k == len(Z) - 1 else 0); G.append((a[0] + a[1], e, e - a[0] - a[1]))
    _oz[s] = Z, G, l; _pl[s - 1] = pl; return _oz[s]
def zig(o, s, n, gl, tmin=8., bed=False, w0=.5):
    """Один слой облегчённой звезды: замкнутый зигзаг без единого переезда; на первом слое ступеньки в местах опоры — капли-точки, как на видео."""
    v, vt, pause, kf = speeds(n, s if not bed else 0, gl == 0); Z, G, _ = opory_z(s) if n < 3 and s > 0 and not bed else ([], [], 0); s = s + n / NL; r = rin(s); l = r * (TL - T15); tz = min(4., .25 * r); per = 2 * l; L = NA * per; air = bool(Z)
    T = (L - 24 * tz) / v + 24 * tz / vt; slow = min(1., max(T / tmin, 9. / v)); o.w = w0 if gl < 2 else W; d = 1 if n < 2 or n % 2 == 0 else -1
    if not hasattr(o, 'i'): o.i, o.u = 0, 0.
    if air and n == 0: c = min((abs(k * per + z[0] - o.i * per - o.u), k * per + z[0]) for k in range(o.i - 1, o.i + 2) for z in Z)[1]; o.i, o.u = int(c // per), c % per
    if n >= NL - 2: opory_z(int(s) + 1)
    pads = _pl[int(s)] if n >= NL - 2 else []                        # два верхних слоя ступеньки: площадки шире там, куда ляжет следующая
    near = lambda m, c: min(abs(m - c), per - abs(m - c))
    S0 = o.i * per + o.u; cuts = {0., L}
    for k in range(-1, NA + 2):
        b = (o.i + k) * per if d > 0 else (o.i - k) * per; q = [0., l, l - tz, l + tz, tz * .4, per - tz * .4]
        for c, g in Z: q += [c - g, c + g] + ([c - 1., c, c + 1.] if n < 2 else [])
        for c in pads: q += [c - 1.1, c + 1.1]
        for x in q: y = (b + x - S0) * d; cuts |= {y} if 0 < y < L else set()
    cuts = sorted(cuts); o.go([tochka(s, o.i, o.u)])
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-6: continue
        m = (S0 + d * (a + b) / 2) % per; va, ka = v, 1.
        for lo, hi, g in G:
            if (lo <= m <= hi or lo <= m + per <= hi) and g > 3: va, ka = vozd(g, n); break
        wel = n < 2 and any(near(m, c) < 1. for c, g in Z); pad = l > 3 and any(near(m, c) < 1.1 for c in pads); ka = (2.7 if n == 0 else 1.6) if wel and l > 3 else 1.8 if pad else ka
        if wel or pad: va = min(va, 10. if n == 0 else 20. if n == 1 else 25.)
        e = S0 + d * b; i, u = int(e // per), e % per
        if u < 1e-6 or per - u < 1e-6: i, u = int(round(e / per)), 0.
        x, y = tochka(s, i, u); o.ext(x, y, ka * kf, (min(vt, va) if abs(m - l) < tz else va) * slow)
        if wel and n == 0 and any(near(u, c) < 1e-4 for c, g in Z): o.raw('G4 P150', .15)   # постоять на капле: прогреть нить под ней
        if pause and r > 12 and abs(u - l) < 1e-6: o.raw('G4 P%d' % pause, pause / 1000)
    x, y = tochka(s, o.i + (1 if o.u + d * .8 >= per else -1 if o.u + d * .8 < 0 else 0), (o.u + d * .8) % per); o.ext(x, y, .6, v * slow)
def loops(o, ra, rb, v, f0, inward=True, k=1.):
    """Кольца между радиусами ra(угол) и rb(угол): ширина нити подгоняется под место."""
    th = np.linspace(0, 2 * math.pi, 181) + f0; a, b = ra(th), rb(th); n = max(1, int(round(float(np.mean(b - a)) / W))); w = (b - a) / n; idx = range(n)[::-1] if inward else range(n)
    for i in idx:
        r = a + (i + .5) * w; X = C0 + r * np.cos(th); Y = C0 + r * np.sin(th); d = math.hypot(X[0] - o.x, Y[0] - o.y)
        if d > 2.5: g0 = math.atan2(o.y - C0, o.x - C0); g1 = th[0]; dg = (g1 - g0 + math.pi) % (2 * math.pi) - math.pi; m = max(1, int(abs(dg) / .1)); R = (a + b) / 2; o.go([(C0 + float(np.interp((g0 + dg * j / m - f0) % (2 * math.pi), th - f0, R)) * math.cos(g0 + dg * j / m), C0 + float(np.interp((g0 + dg * j / m - f0) % (2 * math.pi), th - f0, R)) * math.sin(g0 + dg * j / m)) for j in range(1, m)] + [(X[0], Y[0])])
        else: o.go([(X[0], Y[0])])
        for j in range(1, len(th)): o.ext(X[j], Y[j], k, v, float(w[j] + w[j - 1]) / 2)
def rays(o, s, n, gl, rb):
    """Лучи снаружи кольца: от кольца до луча и обратно, 12 уголков."""
    v, vt, pause, kf = speeds(n, s, gl == 0); r = rin(s); tz = 4.; pr = {}; o.w = .5 if gl == 0 else W; f = step(s)[1]
    def edge(c, sg):                                                # где хорда выходит из кольца
        t = np.linspace(0, r * TL, 1500) * sg; n0 = f + D30 * (c + KL / 2); q = np.hypot(r, t); a = n0 + np.arctan2(t, r); i = int(np.argmax(q > rb(a) - .12)); return float(t[i])
    J = range(NA) if gl % 2 == 0 else range(NA)[::-1]
    for j in J:
        c0, c1 = (j - KL) % NA, j; e0, e1 = edge(c0, 1), edge(c1, -1); A = P(s, c0, e0); B = P(s, c1, e1); g0 = math.atan2(o.y - C0, o.x - C0); g1 = math.atan2(A[1] - C0, A[0] - C0); dg = (g1 - g0 + math.pi) % (2 * math.pi) - math.pi; m = max(1, int(abs(dg) / .12))
        o.go([(C0 + (rb(g0 + dg * i / m) - 1.) * math.cos(g0 + dg * i / m), C0 + (rb(g0 + dg * i / m) - 1.) * math.sin(g0 + dg * i / m)) for i in range(0, m + 1)] + [A])
        chord(o, s, c0, e0, r * TL, pr, v, vt, tz, pause, kf, 1., n=n); chord(o, s, c1, -r * TL, e1, pr, v, vt, tz, 0, kf, 1., n=n)
def fan(n, gl): return 0 if gl == 0 else 100 if gl < 7 else 255 if n in (0, 1, 2, NL - 1) else 180
def yaz(h): return rin(SN) - .24 - ZAZ - SL * math.cos(D30 * KL / 2) * h   # наружный край язычка на высоте h над стыком
def az(j): return step(SN - 2)[1] + D30 * (2 * j + KL / 2) - 6. / rin(SN - 2)      # середина язычка j по углу
def block(o, j, ra, rb, v, flip):
    """Язычок или его корень: дуги змейкой между радиусами ra и rb."""
    a = np.linspace(az(j) - AZ, az(j) + AZ, 9); A, B = ra(a), rb(a); n = max(1, int(round(float(np.mean(B - A)) / W))); w = (B - A) / n; first = True
    for i in range(n)[::-1]:
        r = A + (i + .5) * w; ix = list(range(9)); ix = ix[::-1] if (i % 2 == 0) != flip else ix; p = [(C0 + r[q] * math.cos(a[q]), C0 + r[q] * math.sin(a[q]), w[q]) for q in ix]
        if first:
            g0, g1 = math.atan2(o.y - C0, o.x - C0), a[ix[0]]; dg = (g1 - g0 + math.pi) % (2 * math.pi) - math.pi; m = max(1, int(abs(dg) / .17)); R = rin(SN) + .4
            o.go([(C0 + R * math.cos(g0 + dg * q / m), C0 + R * math.sin(g0 + dg * q / m)) for q in range(1, m)] + [p[0][:2]], back=1.2); first = False
        else: o.ext(p[0][0], p[0][1], .8, v, W)
        for x, y, u in p[1:]: o.ext(x, y, 1., v, u)
    o.raw('G1 E-0.50%s' % o._f(40), .03)                               # протереть сопло по язычку перед отлётом
    for x, y, u in p[::-1][1:4]: o.raw('G0 X%.3f Y%.3f%s' % (x, y, o._f(80)), .02); o.x, o.y = x, y
    o.raw('G1 E0.50%s' % o._f(35), .03)
def niz():
    global OFF
    o = Out(); gl = 0; k0 = SN * NL - N0; ri = yaz(0) - 3 * W
    for s in range(SN):
        for n in range(NL):
            o.layer((gl + 1) * H); o.blow(fan(n, gl))
            if LG:
                zig(o, s, n, gl)
                if gl < 2:
                    for OFF in (.47, .94): zig(o, s, n, gl)
                    OFF = 0.
            elif gl < k0:
                star(o, s, n, gl)
                if gl < 2: OFF = .47; star(o, s, n, gl); OFF = 0.
            else:
                u = (gl - k0 + 1) / N0; blk = {}
                for j in range(6):
                    q = az(j) - step(s)[1] - D30 * (2 * j + KL / 2); blk[2 * j] = (rin(s) * math.tan(q - AZ), rin(s) * math.tan(q + AZ))
                    block(o, j, lambda a: (rin(SN - 2) / np.cos(a - step(SN - 2)[1] - D30 * (2 * j + KL / 2)) - W / 2) * (1 - u) + ri * u, lambda a: rin(s) / np.cos(a - step(s)[1] - D30 * (2 * j + KL / 2)) + W / 2, 30., gl % 2 == 0)
                star(o, s, n, gl, blk=blk)
            gl += 1
    if LG:                                                           # стык: у каждого луча одна сторона растёт ещё на NL слоёв прямой стенкой, верх надевается снаружи на 12 таких стенок
        global ROTM
        ROTM = SN - 1; o.w = .6
        for k in range(NL):
            q = SN + k / NL; o.layer(ZS + (k + 1) * H); o.blow(180); r = rin(q) - .09 - .12 * max(0, k - NL + 4); E, v0 = r * TL, r * T15; t0, t1 = -E + 4.5, -v0 - 3.5
            for j in range(NA):
                a, b = (t0, t1) if k % 2 == 0 else (t1, t0); jj = j if k % 2 == 0 else NA - 1 - j; f = step(q)[1] + D30 * (jj + 1); p = lambda t: (C0 + r * math.cos(f) - t * math.sin(f), C0 + r * math.sin(f) + t * math.cos(f))
                o.go([p(a)], back=1.2); o.ext(*p(b), 1., 22.)
            gl += 1
        ROTM = 1e9; return o
    for k in range(NV):
        o.layer(ZS + (k + 1) * H); o.blow(180); e = yaz((k + 1) * H) - .12 * max(0, k - NV + 6)
        for j in range(6): block(o, j, lambda a: 0 * a + e - 3 * W, lambda a: 0 * a + e, 22., k % 2 == 0)
        gl += 1
    return o
ZVF = 'zvezda' in sys.argv; SVZ, NKZ = 74, 3                          # верх под звезду: ступенек и слоёв площадки
HX, HY, TST, GLU = 4.5, 2.95, 4 * W, 21.                            # гнездо: полуширины отверстия, стенка, глубина
RK, BZ = 57.9, 1.15                                                 # дуги между язычками: внутренний радиус; зазор кармана по бокам, мм
def pryam(o, d, v, k0=0):
    p = [(HX + d, HY + d), (-HX - d, HY + d), (-HX - d, -HY - d), (HX + d, -HY - d)]; p = p[k0:] + p[:k0]; o.go([(C0 + p[0][0], C0 + p[0][1])])
    for x, y in p[1:] + p[:1]: o.ext(C0 + x, C0 + y, 1., v, W)
RB = {}
def gnezdo(o, s, gl, z, zt):
    """Гнездо под штырь звезды: 4 ребра растут от нитей ёлки внутрь под 40° от вертикали, на них стоит трубка."""
    ux, uy = HX + TST, HY + TST; rc, fc = math.hypot(ux, uy), math.atan2(uy, ux); zb = zt - GLU; rk = rc - .5 if z > zb else math.hypot(HX, HY) + .35 + .85 * (zb - z); q = [fc, math.pi - fc, math.pi + fc, 2 * math.pi - fc]
    for f in q[::1 if gl % 2 == 0 else -1]:
        ro = float(poly(s, f)) - .3; ri = max(rk, RB.get(f, ro) - .32); RB[f] = ri      # ребро растёт внутрь не больше 0,32 мм за слой
        if ro - ri < .3: continue
        u, n = (math.cos(f), math.sin(f)), (-math.sin(f), math.cos(f)); L = [(ro, -W), (ri, -W), (ri, 0), (ro, 0), (ro, W), (ri, W)]; p = [(C0 + a * u[0] + b * n[0], C0 + a * u[1] + b * n[1]) for a, b in L]; o.go([p[0]])
        for x, y in p[1:]: o.ext(x, y, 1., 20., W)
    if z > zb:
        for k in range(4)[::-1]: pryam(o, (k + .5) * W, 14. if z < zb + .7 else 26., gl % 4)
def klyuch(o, s, v, flip, gl):
    """Изнутри первого пояса верха: дуги между язычками низа и карманы под сами язычки (зазор 0,6 мм). Верх не болтается и не проворачивается."""
    e = .15 if gl == 0 else 0.; d = AZ + (BZ + e) / yaz(0); D = []
    for j in range(6): D += [(np.linspace(az(j) - d + .0072, az(j) + d - .0072, 13), yaz(0) + .6 + e), (np.linspace(az(j) + d, az(j + 1) - d, 31), RK + e)]
    for a, ra in D[::-1 if flip else 1]:
        A, B = np.full(len(a), ra), np.maximum(poly(s, a) - W / 2 + .05, ra + .3); n = max(1, int(round(float(np.mean(B - A)) / W))); w = (B - A) / n
        for i in range(n)[::-1]:
            r = A + (i + .5) * w; ix = list(range(len(a))); ix = ix[::-1] if (i % 2 == 0) != flip else ix; p = [(C0 + r[q] * math.cos(a[q]), C0 + r[q] * math.sin(a[q]), w[q]) for q in ix]
            if i == n - 1:
                g0 = math.atan2(o.y - C0, o.x - C0); dg = (a[ix[0]] - g0 + math.pi) % (2 * math.pi) - math.pi; m = max(1, int(abs(dg) / .15)); o.go([(C0 + 59.9 * math.cos(g0 + dg * q / m), C0 + 59.9 * math.sin(g0 + dg * q / m)) for q in range(1, m)] + [p[0][:2]])
            else: o.ext(p[0][0], p[0][1], .8, v, W)
            for x, y, u in p[1:]: o.ext(x, y, 1., v, u)
def ploshchadka(o, k, gl, r):
    """Площадка макушки: два слоя прямыми нитями от стенки до гнезда (оба конца на опоре), сверху кольцами."""
    from shapely.geometry import Point, box, LineString
    o.w = W; v = 14. if k == 0 else 22.; bx, by = HX + TST, HY + TST
    for q in range(4)[::-1]: pryam(o, (q + .5) * W, 16. if k == 0 else 24., gl % 4)
    def krugom(P, m):
        d = W / 2
        for _ in range(m):
            g = P.buffer(-d, join_style=2); d += W
            if g.is_empty: break
            for h in getattr(g, 'geoms', [g]):
                for c in [h.exterior, *h.interiors]:
                    if c.length > 2:
                        c = np.array(c.coords); o.go([(C0 + c[0][0], C0 + c[0][1])])
                        for x, y in c[1:]: o.ext(C0 + x, C0 + y, 1., v, W)
    if k == NKZ - 1: krugom(Point(0, 0).buffer(r, 64).difference(box(-bx, -by, bx, by)), 99); return
    krugom(Point(0, 0).buffer(r, 64), 1); P = Point(0, 0).buffer(r - W + .06, 64).difference(box(-bx + .03, -by + .03, bx - .03, by - .03)); E = by if k == 0 else bx; n = round(2 * E / W)
    t = [-E + (i + .5) * 2 * E / n for i in range(n)]; q = [E + (i + .5) * W for i in range(int((r - W - .1 - E) / W + .5))]; t = sorted([-a for a in q] + t + q)
    for i, c in enumerate(t):
        g = LineString([(-r, c), (r, c)] if k == 0 else [(c, -r), (c, r)]).intersection(P); g = [np.array(h.coords) for h in getattr(g, 'geoms', [g]) if h.length > .7]; g = [h[::-1] for h in g[::-1]] if i % 2 else g
        for h in g: o.go([(C0 + h[0][0], C0 + h[0][1])]); o.ext(C0 + h[-1][0], C0 + h[-1][1], 1., v, W)
def verh():
    global OFF
    o = Out(); gl = 0; nv = SVZ if ZVF else SV; zt = (nv * NL + NKZ) * H
    for j in range(nv):
        s = SN + j
        for n in range(NL):
            o.layer((gl + 1) * H); o.blow(fan(n, gl))
            if LG:
                zig(o, s, n, gl, bed=j == 0, w0=.65)
            elif j == 0:
                ra = lambda a: poly(s, a) - W / 2; rb = lambda a: poly(s, a) + 1.5 * W; loops(o, ra, rb, 20. if gl == 0 else 45., .7 * gl, k=1.1 if gl == 0 else 1.); (klyuch(o, s, 20. if gl == 0 else 40., gl % 2 == 1, gl) if ZVF else None); rays0(o, s, n, gl, rb)
            else: star(o, s, n, gl) if j > 0 else None
            if ZVF: gnezdo(o, s, gl, (gl + .5) * H, zt)
            gl += 1
    if ZVF:
        for k in range(NKZ): o.layer((gl + 1) * H); o.blow(255); ploshchadka(o, k, gl, step(SN + nv - 1)[0] * .93); gl += 1
        return o
    ro0 = step(SN + SV - 1)[0] * .86; ri0 = rin(SN + SV - 1) - .3
    if LG: ro0 = step(SN + SV - 1 / NL)[0]; ri0 = ro0 * math.cos(D30) / math.cos(D30 / 2) - .05   # кольцо макушки лежит на последнем зигзаге
    for k in range(NK):
        o.layer((gl + 1) * H); o.blow(255); u = k / NK; ro = ro0 * math.sqrt(1 - u ** 2.2); ri = max(0., ri0 - .21 * k); n = max(1, int(round((ro - ri) / W))); w = (ro - ri) / n; L = sum(2 * math.pi * (ri + (i + .5) * w) for i in range(n)); v = max(9., min(22., L / 9.))
        for i in range(n)[::-1]:
            r = ri + (i + .5) * w; m = max(8, int(r * 14)); f0 = .9 * k
            if i == n - 1 or r < .2: o.go([(C0 + r * math.cos(f0), C0 + r * math.sin(f0))])
            for q in range(0, m + 1): a = f0 + 2 * math.pi * q / m; o.ext(C0 + r * math.cos(a), C0 + r * math.sin(a), 1., v, w)
        if L / v < 8:                                                # макушка мала: отойти в сторону и дать остыть
            p = 8 - L / v; hx, hy = o.x, o.y; o.go([(hx, hy + 14)], 1.); o.raw('G4 P%d' % (p * 1000), p)
        gl += 1
    return o
def rays0(o, s, n, gl, rb): rays(o, s, 3 if gl else 0, gl, rb)      # низ верхней части лежит на столе: пауз и медленных кусков нет
def write(o, fn, slot, zmax):
    G = open('/home/user/-/3_vazy/vaza_kally/gen.py').read(); HEAD = G.split('HEAD = """')[1].split('"""')[0]; TAIL = G.split('TAIL = """')[1].split('"""')[0]; t = slot - 1; sec = int(o.t + 200); g = o.vol / 1000 * RO; gs = ['0.00'] * 4; gs[t] = '%.2f' % g
    HEAD = HEAD.replace('star weave (vaza kally)', 'string star tree (elka)').replace('C5MODE:slow', 'C5MODE:normal').replace('S236', 'S%d' % T0).replace('S85', 'S%d' % BED); assert 'S%d T{t}' % T0 in HEAD and 'M190 S%d' % BED in HEAD and 'ADVANCE=0.0325' in HEAD and 'PETG' in HEAD + TAIL; HEAD, TAIL = (q.replace('ADVANCE=0.0325', 'ADVANCE=' + PA).replace('PETG', MAT) for q in (HEAD, TAIL))
    TAIL = TAIL.replace('G91\nG1 Z10 F600\nG90\n', 'G0 Z%.2f F600\nG0 X128 Y250 F9000\n' % max(min(zmax + 3, 254.5), zmax + .6)); assert 'G91' not in TAIL
    with open(fn, 'w') as f: f.write(HEAD.format(hms='%dh %dm %ds' % (sec // 3600, sec % 3600 // 60, sec % 60), slot=slot, t=t) + '\n'.join(o.b) + '\n' + TAIL.format(t=t, g=','.join(gs), gt=g))
    return g, sec
if __name__ == '__main__':
    part, fn = sys.argv[1:3]; LG = 'legk' in sys.argv; slot = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 4; o = niz() if part == 'niz' else verh(); zm = o.zl; g, sec = write(o, fn, slot, zm)
    print('%s: высота %.1f мм, слоёв %d, %.0f г, %.1f ч (без разгонов); луч внизу %.1f, на стыке %.1f, вся ёлка %.1f мм; поворот %.0f°' % (part, zm, o.nl, g, sec / 3600, R0, Rz(ZS), ZC + NK * H, math.degrees((SN + SV) * DEL)))
