"""Шанырак по картинке владельца: 2D-рисунок лица с уровнями. Радиусы сняты с картинки (центр 561,566 px, R 515 px = 115 мм).
Орнамент сверху обведён с картинки и повторён ×4; волна — «бегущая собака» (как на картинке, 30 завитков);
каллиграфия — из модели владельца; шанырак — 2 пучка по 3 планки + золотой узел."""
import math, pickle, numpy as np
from PIL import Image, ImageFilter
from shapely.geometry import Polygon, Point, LineString, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
from skimage import measure
R = 115.0; PX = R / 515.0; CXp, CYp = 561.0, 566.0
def circ(r): return Point(0, 0).buffer(r, 512)
def ring(a, b): return circ(b).difference(circ(a))
# --- орнамент: перерисован векторно по картинке (верхний, кадр 960×600 = область x400..720, y20..220 картинки ×3)
def c2mm(u, v): X = 400 + u / 3.0; Y = 20 + v / 3.0; return ((X - CXp) * PX, (CYp - Y) * PX)
def smooth(P, n=12):
    P = np.array(P, float); out = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1]); return np.array(out)
def stroke(P, r0, r1):
    Q = smooth(P); n = len(Q)
    return unary_union([Point(*c2mm(*q)).buffer((r0 + (r1 - r0) * i / (n - 1)) * PX / 3.0, 24) for i, q in enumerate(Q)])
half = unary_union([
    stroke([(500, 215), (560, 190), (640, 185), (705, 215), (735, 265), (720, 325), (670, 365), (605, 365), (560, 325), (560, 275), (595, 250), (640, 265), (650, 300), (625, 318)], 26, 11),
    stroke([(690, 207), (760, 200), (820, 190), (858, 176)], 22, 5),
    stroke([(712, 318), (755, 340), (798, 354)], 15, 4),
    stroke([(475, 400), (515, 408), (556, 422)], 15, 5),
    stroke([(475, 175), (475, 472)], 30, 30),
    stroke([(475, 150), (475, 120), (475, 88)], 42, 5),
    Point(*c2mm(475, 140)).buffer(44 * PX / 3, 48)])
half = half.intersection(box(c2mm(475, 0)[0], -500, 500, 500))
orn = unary_union([half, affinity.scale(half, -1, 1, origin=(c2mm(475, 0)[0], 0))]).buffer(0.2).buffer(-0.2).simplify(0.05)
orn = affinity.translate(orn, -c2mm(475, 0)[0], 0)
ORN = unary_union([affinity.rotate(orn, a, origin=(0, 0)) for a in (0, 90, 180, 270)])
# --- волна «бегущая собака»
def wave(r0, r1, n=32, wl=1.9):
    """«Бегущая волна»: завиток (1,2 оборота внутрь) + хвост к следующему, по кругу."""
    rm = (r0 + r1) / 2; H = (r1 - r0) / 2; P = 2 * math.pi * rm / n; A = min(H * 0.78, P * 0.36)
    pts = []
    for k in range(n):
        c = k * P
        for s_ in np.linspace(0, 1, 24, endpoint=False):              # хвост: от низа предыдущего завитка вверх-вперёд
            x = c - 0.62 * P + 0.62 * P * s_; y = -H * 0.9 + (H * 0.9 - A) * 0 + (-A + H * 0.9) * (0.5 - 0.5 * math.cos(math.pi * s_)) * 0
            y = -H * 0.85 * (1 - s_) + (-A) * s_ - 0.35 * H * math.sin(math.pi * s_)
            pts.append((x, y))
        for s_ in np.linspace(0, 1, 70):                                # завиток против часовой, внутрь
            th = -math.pi / 2 + 2.4 * math.pi * s_; r = A * (1 - 0.72 * s_)
            pts.append((c + r * math.cos(th), r * math.sin(th)))
        segs = LineString(pts).buffer(wl / 2, cap_style=1, join_style=1); pts_all = segs
        WAVES.append(pts_all); pts = []
    U = unary_union(WAVES)
    def bend(g):
        from shapely.ops import transform
        return transform(lambda x, y, z=None: ((rm + np.asarray(y)) * np.cos(np.asarray(x) / rm), (rm + np.asarray(y)) * np.sin(np.asarray(x) / rm)), g.segmentize(0.4))
    return bend(U).buffer(0)
WAVES = []
# --- радиусы (мм)
R_DISC, R_G1, R_CAL, R_W, R_WIN, R_RIM = 36.6, 40.0, 64.8, 81.3, 105.0, 115.0
WAVE = wave(R_CAL + 2.4, R_W - 2.4).intersection(ring(R_CAL + 1.2, R_W - 1.2))
GLINES = ring(R_CAL, R_CAL + 1.2).union(ring(R_W - 1.2, R_W))
SPK = []
for c in (45, 135, 225, 315):
    for d in (-12, 0, 12):
        a = math.radians(c + d); SPK.append(affinity.rotate(box(R_W - 1, -3.6, R_WIN + 1, 3.6), c + d, origin=(0, 0)))
SPOKES = unary_union(SPK).intersection(ring(R_W, R_WIN))
BARS = []
for ang in (45, -45):
    for off in (-7.5, 0.0, 7.5): BARS.append(affinity.rotate(box(-R_DISC - 1, off - 2.3, R_DISC + 1, off + 2.3), ang, origin=(0, 0)))
BARS = unary_union(BARS).intersection(circ(R_DISC))
P2 = pickle.load(open('parts2d.pkl', 'rb'))
def tr(g): return affinity.scale(g, 1, -1, origin=(0, 0))
cal = tr(P2['Relief lid 3']); cal = unary_union([p for p in getattr(cal, 'geoms', [cal]) if p.centroid.distance(Point(0, 0)) > 14])
_r = [math.hypot(*xy) for p in cal.geoms for xy in p.exterior.coords]; r0, r1 = min(_r), max(_r)
k = (R_CAL - 2.0 - (R_G1 + 2.0)) / (r1 - r0)                         # каллиграфия — по ширине кольца (радиально)
def radmap(g):
    def f(x, y, z=None):
        r = math.hypot(x, y); t = math.atan2(y, x); r2 = R_G1 + 2.0 + (r - r0) * k; return (r2 * math.cos(t), r2 * math.sin(t))
    from shapely.ops import transform
    return transform(lambda xs, ys, zs=None: tuple(zip(*[f(a, b) for a, b in zip(xs, ys)])) if False else (np.array([f(a, b)[0] for a, b in zip(xs, ys)]), np.array([f(a, b)[1] for a, b in zip(xs, ys)])), g.segmentize(0.3))
CAL = radmap(cal).buffer(0)
ros = tr(P2['Relief lid 2']); ros = unary_union([p for p in getattr(ros, 'geoms', [ros]) if p.centroid.distance(Point(0, 0)) < 6 and p.area < 60])
_rb = max(math.hypot(*xy) for p in getattr(ros, 'geoms', [ros]) for xy in p.exterior.coords)
KNOT = affinity.scale(ros, 11.0 / _rb, 11.0 / _rb, origin=(0, 0)).buffer(0.3).buffer(-0.3)
D = dict(
    white=unary_union([ring(R_W, R_WIN).difference(SPOKES), circ(R_DISC).difference(BARS)]).difference(ORN),
    glow=CAL,
    gold_lo=unary_union([ring(R_DISC, R_G1), WAVE, GLINES]).difference(ORN),       # средний уровень (2,4)
    black_mid=ring(R_CAL, R_W).difference(WAVE).difference(GLINES),             # кольцо с волной (2,4)
    black_cal=ring(R_G1, R_CAL).difference(CAL),                                # фон каллиграфии (низ 1,2)
    bars=BARS.difference(KNOT),                                                 # планки шанырака (3,0)
    knot=KNOT,                                                                  # золотой узел (3,4)
    frame=unary_union([ring(R_WIN, R_RIM), SPOKES]).difference(ORN),           # рама и спицы (3,6)
    orn=ORN.intersection(circ(R_RIM)))                                           # орнаменты (4,0)
HGT = dict(white=1.2, glow=1.2, black_cal=1.2, gold_lo=2.4, black_mid=2.4, bars=3.0, knot=3.4, frame=3.6, orn=4.0)
COL = dict(white='W', glow='G', black_cal='K', gold_lo='Y', black_mid='K', bars='K', knot='Y', frame='K', orn='Y')
if __name__ == '__main__':
    for kk, v in D.items(): print(kk, round(v.area), HGT[kk])
    pickle.dump((D, HGT, COL), open('risunok.pkl', 'wb'))
    import shapely
    Sx = 4; Rr = 118; N = 2 * Rr * Sx
    xs = (np.arange(N) + 0.5) / Sx - Rr; X, Y = np.meshgrid(xs, -xs)
    img = np.full((N, N, 3), 245, np.uint8)
    cols = dict(W=(235, 232, 220), G=(110, 215, 255), K=(30, 28, 30), Y=(205, 160, 50))
    for kk in sorted(D, key=lambda q: HGT[q]):
        m = shapely.contains_xy(D[kk], X, Y); sh = 0.75 + 0.25 * HGT[kk] / 4.0
        img[m] = [int(c * sh) for c in cols[COL[kk]]]
    Image.fromarray(img).save('shanyrak_risunok.png')
