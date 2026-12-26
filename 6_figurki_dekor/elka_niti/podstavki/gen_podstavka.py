"""Подставка под ёлку с поворотным замком, звёздное плетение, одна деталь без опор: python3 gen_podstavka.py выход.gcode [слот=1] pla
Ёлку опускают в паз и поворачивают по часовой стрелке (сверху) на 6-7 мм: 6 крюков изнутри заходят над её нижней ступенькой (высота 3 мм) и клином прижимают к полочкам.
Стенка — одна нить зубцами внутрь, каждые 3 мм зубцы сдвигаются на полшага, ряды связаны кольцом изнутри; сзади внизу вырез под провод."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..')
import gen_elka as G
from shapely.geometry import Polygon, LineString, box
from shapely import affinity
HF, HB, HY, LH, C0 = 54., 1.8, 5.7, .3, 128.                        # пол паза, борт и крюки над ним, слой, середина стола
H = HF + HB; NL = int(round(H / LH)); NF = int(round(HF / LH)); NT, DEPTH, BAND, W, WK = 180, 2.2, 10, .55, .45; T = DEPTH + W + WK - .1; NKR = 4
D15, D30 = math.radians(15), math.radians(30); PL = G.DEL if G.DEL < 1 else math.radians(G.DEL)      # луч шириной в поворот одной ступеньки ёлки: борт обходит две её нижние ступеньки
ZAZ = .7; R0, R1 = G.rin(0) + .25, G.rin(1) + .21                   # зазор борта; край нитей двух нижних ступенек ёлки
RB, TAL, NAK = 106.5, 9., .93                                       # низ, талия, самый большой наклон стенки (1 = 45°)
WK_ = .45; A0, NB_, TH, GS, GB, KR, ZK = 102.7, 10, 2.25, .2, .35, .85, 11.7      # внутренний край нитей нижней ступеньки ёлки (от середины до нити) и её слоёв; ножка крюка: толщина и зазор; зазор носика при опускании; наклон корня; на сколько ниже пола он начинается
NOS = {-3: .3, -2: .55, -1: .6, 0: .9, 1: 1.2}                     # вылет носика по слоям от верха ступеньки: сам верх накрыт на 0,1-0,2 мм, выше — на всю нить
def ss(t): t = min(1., max(0., t)); return t * t * (3 - 2 * t)
def r_(z):
    if z >= HF: return R0 + ZAZ + T + (R1 - R0) * ss((z - HF) / 3.)
    u = z / HF; return RB + (R0 + ZAZ + T - RB) * ss(u) - TAL * math.sin(math.pi * u) ** 2
_z = np.linspace(0, H, 1201); _r = np.array([r_(q) for q in _z])
_t = np.array([0. if q >= HF else 1 - ss((q - HF + 7) / 7) for q in _z]) * np.maximum(0, NAK - np.abs(np.gradient(_r, _z))) / (_r * math.tan(D30)); _tw = np.r_[0, np.cumsum((_t[1:] + _t[:-1]) / 2 * np.diff(_z))]; _tw = _tw[-1] - _tw
def tw(z): return float(np.interp(z, _z, _tw))                      # закрутка от борта вниз: столько, сколько оставляет талия до наклона NAK
def kont(th, z):
    """Край подставки под углом th: звезда ёлки, у которой лучи шириной PL."""
    x = (np.asarray(th) + tw(z)) % D30; return r_(z) / np.cos(D30 - np.where(x <= PL, 0., np.minimum(x - PL, D30 - x)))
def xy(R, th): return np.c_[C0 + R * np.cos(th), C0 + R * np.sin(th)]
def krug(i): k = (i * 37) % NT; return np.arange(NT * 6 + 1) / 6. + k + .5      # начало круга — на внутреннем кончике зубца, снаружи шва не видно
def zvezda(z, band, i):
    u = krug(i); th = (u - .5 * (band % 2)) / NT * 2 * math.pi; q = u % 1; n = i % BAND
    return xy(kont(th, z) - (DEPTH + {BAND - 3: .18, BAND - 2: .36}.get(n, 0.)) * (1 - np.abs(2 * q - 1)) - W / 2, th)      # под кольцом кончики зубцов чуть длиннее: кольцо ложится на них
def obruch(z, i): th = krug(i) / NT * 2 * math.pi; return xy(kont(th, z) - T + WK / 2, th)
KA = np.arange(1440) / 1440 * 2 * math.pi
def kolca(z, n, w): P = Polygon(xy(kont(KA, z), KA)); return [np.array(P.buffer(-(j + .5) * w, join_style=2).exterior.coords) for j in range(n)]
VYR = math.radians(90) - (math.radians(90) + tw(2.)) % D30 + PL / 2 + D15      # вырез под провод — во впадине сзади
def vyrez(z):
    h = 5. if z < 4 else 5. - (z - 4.)
    return None if h <= .1 else affinity.rotate(box(C0 + 80, C0 - h, C0 + 127.5, C0 + h), VYR, origin=(C0, C0), use_radians=True)
def liniya(o, P, v, w, k=1., cut=None):
    ls = LineString(P)
    if cut is not None and ls.intersects(cut):
        g = [np.array(q.coords) for q in getattr(ls.difference(cut), 'geoms', [ls.difference(cut)]) if q.length > 1]
        if len(g) > 1 and np.hypot(*(g[0][0] - g[-1][-1])) < .05: g = [np.vstack([g[-1], g[0][1:]])] + g[1:-1]
    else: g = [np.asarray(P)]
    for q in g:
        o.go([tuple(q[0])])
        for x, y in q[1:]: o.ext(x, y, k, v, w)
OS = [D15 + PL + j * 2 * D30 for j in range(6)]; _k = {}              # куда смотрит крюк: угол внутреннего 12-угольника ёлки в тот миг, когда её опускают; потом она поворачивается на PL назад
VL, VR = -4., 9.                                                    # крюк вбок от своей оси, мм
def polu(f, a, d=1):
    """Полуплоскость: точки, у которых расстояние вдоль направления f не больше a (d = -1: не меньше)."""
    n, t = np.array([math.cos(f), math.sin(f)]), np.array([-math.sin(f), math.cos(f)]); return Polygon(C0 + np.array([n * a + t * 300, n * a - t * 300, n * (a - 300 * d) - t * 300, n * (a - 300 * d) + t * 300]))
def vbok(j, a, b): return polu(OS[j] + math.pi / 2, b).intersection(polu(OS[j] + math.pi / 2, a, -1))
def kr(j): return OS[j] + D15 - PL                                  # нормаль к нити ёлки, которая после поворота встаёт перед крюком
def kryuk(j, h):
    """Крюк j на высоте h над полом: внутренняя и наружная граница вдоль kr(j) и область, где можно класть нить."""
    k = int(h / LH) - NB_; e = A0 - GS + (NOS[k] if k in NOS else 0. if k < 0 else 1.5); v = A0 - GB - max(0., h - HY + .9) * 1.3      # ножка, носик растёт наружу под 45° и ложится на верх ступеньки (3 мм), сверху скос
    return A0 - GS - TH, e, polu(OS[j] + D15, v).intersection(polu(OS[j] - D15, v)).intersection(vbok(j, VL, VR))
def konchiki(z): return Polygon(xy(kont(KA, z) - T + WK - .1, KA))  # линия кончиков зубцов
def koren(j, i):
    """Корень крюка j в слое i: растёт от точки на стенке во все стороны не больше чем на KR*LH за слой и к полу занимает всю полочку."""
    if (j, i) in _k: return _k[j, i]
    if (i + 1) * LH <= HF - ZK + 1e-6: return None
    z = (i + .5) * LH; P = konchiki(z); cel = P.intersection(polu(kr(j), A0 - GS - TH, -1)).intersection(vbok(j, VL - 1.5, VR + 1.5)).intersection(polu(OS[j], 60., -1)); f = OS[j] + .022; os_ = LineString([(C0 + q * math.cos(f), C0 + q * math.sin(f)) for q in (90, 126)])
    zat = os_.buffer(1.6).intersection(P.exterior.buffer(.3)); pr = koren(j, i - 1); g = zat if pr is None else pr.union(zat)
    _k[j, i] = g.buffer(KR * LH).intersection(cel).buffer(-.02).buffer(.02); return _k[j, i]
def yaz(j, i, z):
    """Нити крюка j в слое i: [(точки, ширина)]. Выше пола — вдоль нити ёлки, ниже — корень, нити вдоль стенки, от неё к середине."""
    if z > HF:
        a, b, D = kryuk(j, z - HF); n = max(1, int(round((b - a) / WK))); w = (b - a) / n; f = kr(j); nv, tv = np.array([math.cos(f), math.sin(f)]), np.array([-math.sin(f), math.cos(f)]); o = []; D = D.difference(polu(f, A0 - GS).difference(koren(j, NF - 1).buffer(.12))).buffer(-w / 2 + .02)      # ножка стоит только там, где под ней полочка
        for k in range(n):
            q = a + (k + .5) * w; c = LineString(C0 + np.array([nv * q - tv * 60, nv * q + tv * 60])).intersection(D)
            if not c.is_empty and c.length > 1.2: o.append((np.array(c.coords), w))
        return o
    g = koren(j, i)
    if g is None or g.is_empty: return []
    q = g.union(konchiki(z).exterior.buffer(.3)).buffer(-WK / 2 + .06); P = konchiki(z).buffer(.1); o = []; okno = vbok(j, VL - 1.5, VR + 1.5).intersection(polu(OS[j], 60., -1)).buffer(-WK / 2)
    for k in range(30):
        c = P.buffer(-(k + .5) * WK, join_style=2).exterior.intersection(q).intersection(okno)
        if c.is_empty: break
        from shapely.ops import linemerge
        c = linemerge(c) if c.geom_type == 'MultiLineString' else c; o += [(np.array(h.coords), WK) for h in getattr(c, 'geoms', [c]) if h.geom_type == 'LineString' and h.length > .8]
    return o
def yazychki(o, i, z, v):
    for j in (range(6) if i % 2 else range(6)[::-1]):
        for k, (P, w) in enumerate(yaz(j, i, z)): liniya(o, P[::1 if (k + i) % 2 else -1], v, w)
def main(fn, slot):
    o = G.Out(); o.w = W
    for i in range(NL):
        z = (i + 1) * LH; zc = z - LH / 2; o.layer(z); o.blow(0 if i == 0 else 120 if i < 4 else 255 if z > HF - ZK or i % BAND == 0 else 200); cut = vyrez(zc)
        if i < 2:
            for P in kolca(zc, 5, .5): liniya(o, P, 20. if i == 0 else 42., .5, 1.1 if i == 0 else 1., cut)
        elif i >= NL - NKR:
            for P in kolca(zc, 6 if i < NL - 2 else 5, WK)[::1 if i % 2 else -1]: liniya(o, P, 30. if i == NL - NKR else 45., WK)
        else:
            if i % BAND in (0, BAND - 1) or z > HF: liniya(o, obruch(zc, i)[::-1 if i % 2 else 1], 48., WK, 1., cut)      # кольцо раньше зубцов: первые зубцы ряда опираются на него сбоку
            liniya(o, zvezda(zc, i // BAND, i), 30. if i % BAND == 0 else 48., W, 1., cut)
        if z > HF - ZK: yazychki(o, i, zc, 30.)
    for i in range(NL, NF + int(round(HY / LH))): z = (i + 1) * LH; o.layer(z); yazychki(o, i, z - LH / 2, 24.)
    g, sec = G.write(o, fn, slot, o.zl); return o, g, sec
if __name__ == '__main__':
    fn = sys.argv[1]; slot = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1; o, g, sec = main(fn, slot)
    zz = np.arange(.15, H, .3); K = np.array([kont(KA, z) for z in zz]); sl = np.abs(np.diff(K, axis=0)) / .3; 
    print('высота %.1f мм (борт до %.0f, пол паза %.0f), Ø до %.0f, %.0f г, %.2f ч; наклон стенки по лучу до %.2f (1 = 45°), талия Ø%.0f; закрутка %.0f°' % (o.zl, H, HF, 2 * K.max(), g, sec / 3600, sl.max(), 2 * K.max(1).min(), math.degrees(tw(0))))
