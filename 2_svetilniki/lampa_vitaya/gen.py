"""ОСТАНОВЛЕНО владельцем 30.12.2026, не продолжать без его просьбы; файл на печать не дан, проверка целиком не закончена. Корпус лампы с витыми рёбрами под жёлтый абажур Ø200 на защёлке (картинка владельца 30.12.2026).
python3 gen.py выход.gcode. Одна деталь: дно на три самореза (общая подставка), тело в одну нить звёздным
плетением, конус-крыша, горлышко-защёлка и гнездо патрона как у старых корпусов. Синий — слот 1, жёлтый — слот 4, PETG."""
import sys, os, math, numpy as np
T_ = os.path.dirname(os.path.abspath(__file__)); A = sys.argv; sys.argv = ['x', 'y']; sys.path[:0] = [T_ + '/../lampy_4']
import gen_figura as G
from gen_figura import kolca, setka, lin, LH
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from scipy.interpolate import PchipInterpolator as PCH

SIN, ZHEL = 0, 3
H, NR, AMP, W = 190., 34, 3.6, .55                      # тело до крыши, рёбер, глубина рёбер, нить стенки
R = PCH([0, 10, 29, 57, 96, 118, 138, 161, 175, H], [54, 57, 60.5, 53, 33, 28.5, 36, 51, 54.5, 50])
ZR = H + 36.; ZS, ZL, ZN = ZR + 3., ZR + 8.1, ZR + 19.8  # крыша, полка патрона, плечико абажура, верх горлышка
RT, RH, NT = 15.5, 6.5, 2400
T = np.linspace(0, 2 * math.pi, NT, endpoint=False)
SAM = [(17.5 * math.cos(q), 17.5 * math.sin(q)) for q in np.radians((30, 150, 270))]; DYR = unary_union([Point(q).buffer(1.6, 24) for q in SAM])

def faza(z): q = np.clip((z - 38.) / 132., 0, 1); return math.radians(105.) * q * q * (3 - 2 * q)

def stenka(z, k):
    """Наружная нить слоя: точки и признак «жёлтый»."""
    r0 = float(R(z)); c = np.cos(NR * (T - faza(z))); a = AMP * min(1., r0 / 45.)
    b, j = k // 5, k % 5; am = (.4, .7, 1., 1., 1.)[j] if k > 4 else 0.              # переплетение: полосы по 1,5 мм со сдвигом на ползубца
    f = ((T - faza(z)) * NR * 3 / (2 * math.pi) + .5 * (b % 2)) % 1                   # три зубца на ребро
    am *= min(1., max(0., (H - z) / 8.))                                              # к крыше плетение сходит на нет
    r = r0 + a * (((c + 1) / 2) ** .7 * 2 - 1) + am * (.36 * np.abs(2 * f - 1) - .18)
    w = min(1., max(0., (z - 43.) / 24.)) * min(1., max(0., (168. - z) / 24.))
    return np.c_[r * np.cos(T), r * np.sin(T)], (c < -1 + 1.3 * w) & (w > .4)

def kuski(P, m):
    """Замкнутую нить делит на куски одного цвета: [(жёлтый?, точки)], короче 3 мм не красит."""
    m = m.copy(); d = np.hypot(*np.diff(np.vstack([P, P[:1]]), axis=0).T)
    if m.all() or not m.any(): return None
    s = int(np.argmax(~m)); m, P, d = np.roll(m, -s), np.roll(P, -s, 0), np.roll(d, -s); e = np.flatnonzero(np.diff(np.r_[m, False].astype(int)))
    for i, j in zip(e[::2] + 1, e[1::2] + 1):
        if d[i:j].sum() < 3.: m[i:j] = False
    if not m.any(): return None
    e = np.flatnonzero(np.diff(np.r_[m, m[0]].astype(int))) + 1; Q = np.vstack([P, P]); out = []
    for n, i in enumerate(e):
        j = e[(n + 1) % len(e)]; j += NT if j <= i else 0; out.append((bool(m[i % NT]), Q[i:j + 1]))
    return out

def krug(r, w=.45): t = np.linspace(0, 2 * math.pi, 241)[:-1]; return ('ring', np.c_[r * np.cos(t), r * np.sin(t)], w)

def plan(k):
    z = (k + .5) * LH; O = {SIN: [], ZHEL: []}; o = O[SIN]
    if z < H:
        P, m = stenka(z, k); q = kuski(P, m)
        if q is None: o.append(('ring', P[::2], W))
        else:
            for y, L in q: O[ZHEL if y else SIN].append(('l', L, W))
        if k < 4:                                                       # дно: кольца по контуру, сетка, отверстия
            s = Polygon(P).buffer(-.4); d = s.difference(Point(0, 0).buffer(12, 64)).difference(DYR)
            o += kolca(s, 4) + [('ring', _r, .45) for _r in [np.c_[(12.25 + .45 * i) * np.cos(T[::10]), (12.25 + .45 * i) * np.sin(T[::10])] for i in (0, 1, 2)]] + setka(d.buffer(-1.6), k, .45)
        if k < 47:                                                      # стаканчики под саморезы 4×16
            for p in SAM: o += kolca(Point(p).buffer(4.7, 32).difference(Point(p).buffer(1.6, 24)), 4)
    elif z < ZR:                                                        # крыша: рёбра гаснут по всей высоте, иначе нить уходит вбок на 0,38 за слой
        u = (z - H) / (ZR - H); r0 = 50. + (20.4 - 50.) * u; a = AMP * max(0., 1 - (z - H) / 32.)
        c = np.cos(NR * (T - faza(z))); r = r0 + a * (((c + 1) / 2) ** .7 * 2 - 1); o.append(('ring', np.c_[r * np.cos(T), r * np.sin(T)][::3], W))
        if ZR - z < 13.:                                                # кольца растут от стенки внутрь: 0,13 + 0,25 наклона крыши = 0,38 мм за слой
            th = .25 + .13 * (k - int((ZR - 13.) / LH)); vnu = np.maximum(RT + .22, r - max(th, .3)); g = (r - vnu).max()
            if g < .37: q = r - (g - .075) / 2; o[-1] = ('ring', np.c_[q * np.cos(T), q * np.sin(T)][::3], W + g - .075)      # сначала сама стенка чуть шире, отдельного кольца в воздухе нет
            else:
                n = max(1, int(round((g - .075) / .45))); w = (g - .075) / n                # ширина нити ровно по свободному месту, без нахлёста
                o += [('ring', np.c_[q * np.cos(T), q * np.sin(T)][::5], w) for i in range(n) for q in [r - .275 - (r - vnu - .075) * (i + .5) / n]]
            vk = vnu
    else:                                                               # горлышко и гнездо — как у старых корпусов (абажур Ø200 на защёлке)
        ro = 20.4 if z < ZL else 18.3 + .45 * max(0., 1 - abs(z - ZN + 2.4) / .7) - .5 * max(0., z - ZN + .7)
        o += kolca(Point(0, 0).buffer(ro, 64).difference(Point(0, 0).buffer(RT, 64)), 12)
        if z >= ZS:
            e = 12.6 + 2.35 * max(0., 1 - (z - ZS) / 5.) + max(0., z - ZN + 2.6) * .85; th = np.linspace(0, 1, 14)
            for q in range(6): u = np.radians(60 * q + 30 + 38 * th); rr = RT + .1 + (e - RT - .1) * np.sin(th * math.pi / 2); o.append(('l', np.c_[rr * np.cos(u), rr * np.sin(u)], .42))
    if z < ZS:                                                          # шесть рёбер под патрон: растут от стенки внутрь под 45°
        ri = RH + (ZS - z)
        if z > 120:
            for q in range(6):
                a = math.radians(60 * q); u = np.array((math.cos(a), math.sin(a))); v = np.array((-u[1], u[0])) * .22
                if z < H: wall = float(np.hypot(*P[int(round(a / 2 / math.pi * NT)) % NT])) - .35      # до настоящей стенки в этом месте, а не до средней
                elif z < ZR: wall = float((vk + .05 if ZR - z < 13. else r - .35)[int(round(a / 2 / math.pi * NT)) % NT])
                else: wall = RT + .2
                if ri < wall - .3: o.append(('l', np.array([wall * u - v, ri * u - v, ri * u + v, wall * u + v]), .45))
    return {t: v for t, v in O.items() if v}

class F_: i = 0
G.LH = .3; G.NZ = int(round(ZN / LH)); G.ZF = ZR; G.ZO = 0.; G.PX, G.PY = 106., 100.; G.TG = ZHEL; G.VV = (G.VV[0], G.VV[0])
G.plan = plan; G.Fig = lambda _: F_; G.r.IMYA[0] = 'vitaya'; G.golova.HEAD = G.golova.HEAD.replace('table lamp body', 'twisted star weave lamp')
G.main(0, A[1])
