"""Общее круглое основание Ø120×25 для всех корпусов: python3 gen_osnova.py выход.gcode [слот=1] [petg]. Печатается верхом вниз.
Бок — звёздное плетение с гладкими кромками. Внутри пусто: чашка под гипс или песок с клеем, чтобы лампа не падала. Три столбика под саморезы 4×16 (R17,5), середина и канал вбок — под провод: выход справа, если смотреть на лицо лампы (просьба владельца, 29.12.2026; раньше канал выходил вперёд, под лицо)."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv; sys.argv = ['x', 'y', 'petg' if 'petg' in A else 'pla']; sys.path[:0] = [HERE, HERE + '/../../6_figurki_dekor/elka_niti']
import gen_elka as E
if 'petg' not in A: E.T0, E.BED, E.PA, E.MAT, E.RO, E.QM = 225, 60, '0.025', 'PLA', 1.24, 7.
from shapely.geometry import Polygon, Point, LineString, box
from shapely import ops
from shapely.ops import unary_union
LH, W, H, RB, GLB, POL, C0, PI2 = .3, .45, 24.9, 60., 2., 12, 128., 2 * math.pi; NL = int(round(H / LH)); N = int(PI2 * RB / 3.4)
SAM = [(17.5 * math.cos(q), 17.5 * math.sin(q)) for q in np.radians((330, 210, 90))]; KV = 5.5                  # зеркально корпусу: деталь лежит верхом вниз; полуширина канала под провод
KANAL = unary_union([Point(0, 0).buffer(12., 90), box(0, -KV, 80, KV), Point(SAM[0]).buffer(5.3, 48)]).buffer(1.5).buffer(-1.5)      # труба, канал вправо и место под головку ближнего самореза
def kol(r, w=W): t = np.linspace(0, PI2, 361); return np.c_[r * np.cos(t), r * np.sin(t)]
def kus(g): return [np.array(l.coords) for l in getattr(g, 'geoms', [g]) if l.geom_type == 'LineString' and l.length > .6]
def sloy(k):
    z = (k + .5) * LH; e = max(0., 1.2 - z, z - H + 1.2); R = RB - .8 * e; o = []; niz = Point(0, 0).buffer(R, 90)      # фаски сверху и снизу
    st = unary_union([Point(p).buffer(1.0 if 0 else 2.2, 32) for p in SAM]); dyr = Point(0, 0).buffer(12., 64)
    if k < 6:                                                             # верхняя плита: 1,8 мм
        o += [kol(R - (j + .5) * W) for j in range(3)] + [kol(12. + (j + .5) * W) for j in range(2)] + [np.array(p) + kol(2.2 + (j + .5) * W) for p in SAM for j in range(2)]
        g = niz.buffer(-3 * W + .05).difference(Point(0, 0).buffer(12.85, 64)).difference(unary_union([Point(p).buffer(3.05, 32) for p in SAM])); a = math.radians(45 if k % 2 else 135); u = np.array((math.cos(a), math.sin(a))); v = np.array((-u[1], u[0])); L = [s for d in np.arange(-70, 70, W) for s in kus(LineString([v * d - u * 90, v * d + u * 90]).intersection(g))]; return o, L
    kan = z > H - 7.; vyr = box(RB - 12, -3.4, RB + 5, 3.4) if kan else Polygon()                                       # выход провода сбоку, у самого стола
    bk = z < 1.8 + .1 or z > H - 1.8; S = [kol(R - (j + .5) * W) for j in range(3)] if bk else []
    if not bk:
        t = (np.arange(2 * N + 1) + (k // POL) % 2) * math.pi / N; q = np.where(np.arange(2 * N + 1) % 2, R - W / 2, R - GLB - W / 2 + .13); S = [np.c_[q * np.cos(t), q * np.sin(t)], kol(R - GLB - W / 2)]
    elif z > H - 3.: S.append(kol(R - 3.5 * W))
    if not bk: S.append(kol(R - GLB - 1.5 * W))
    o += [s for q in S for s in (kus(LineString(q).difference(vyr)) if kan else [q])]
    if k < 27: o += [np.array(p) + kol(2.2 + (j + .5) * W) for p in SAM for j in range(5)]                                # столбики 8 мм: головка самореза прячется внутри
    v = Point(0, 0).buffer(R - GLB - 1.6 * W, 90)                              # стенки трубы и канала: гипс в них не затечёт
    for j in (0, 1): o += kus(ops.linemerge([l for l in getattr(q, 'geoms', [q])]) if (q := KANAL.buffer((j + .5) * W).exterior.intersection(v)).geom_type != 'LineString' else q)
    return o, []
def main(fn, slot=1):
    o = E.Out(); o.w = W
    for k in range(NL):
        o.layer((k + 1) * LH); o.blow(0 if k == 0 else 100 if k < 3 else 200); P, L = sloy(k); v = 25. if k == 0 else 52.; go = lambda p: o.go([tuple(np.asarray(p) + C0)])
        for part in (P, L):
            part = list(part)
            while part:
                e = np.array([(l[0], l[-1]) for l in part]) + C0; j, t = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); l = part.pop(j); l = l[::-1] if t else l
                go(l[0]); [o.ext(x, y, 1., v, W) for x, y in np.array(LineString(l).simplify(.012).coords)[1:] + C0]
    g, sec = E.write(o, fn, slot, o.zl); s = open(fn).read().replace('string star tree (elka)', 'lamp base star weave'); open(fn, 'w').write(s); print('основание: %.0f г, %d ч %d мин' % (g, sec // 3600, sec % 3600 // 60))
if __name__ == '__main__': main(A[1], int(next((a for a in A[2:] if a.isdigit()), 1)))
