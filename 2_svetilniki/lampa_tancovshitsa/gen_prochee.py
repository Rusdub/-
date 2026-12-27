"""Остальные детали «Танцовщицы»: python3 gen_prochee.py podstavka|abazhur выход.gcode слот. PETG 240/80.
podstavka — всё чёрное одним столом: подставка (лицом вниз, снизу открыта под груз), крышка на щелчке, кольцо-замок к нижнему камню, 4 штырька (нужно 2), шейка с гнездом E14.
abazhur — конус Ø255→206×162, полотно волной, втулка с лепестками на стаканчик шейки."""
import sys, os, math, numpy as np
A = sys.argv; import gen_kamen as K, zamok as Z; from gen_kamen import M, B, G, LH, W, PI2, Polygon, LineString, Point, unary_union, krug, okr, mama, papa, truba, shtrih, SHT
from shapely.geometry import box; import shapely; puti = G.puti; NT = 64; SX, SY = 66., 36.
def rez(Q, g):
    """Вырезать место g из нитей."""
    o = []
    for a, P, w in Q:
        L = LineString(np.vstack([P, P[:1]]) if a == 'ring' else P)
        o += [(a, P, w)] if not L.intersects(g) else [('l', l, w) for l in B.lin(shapely.line_merge(L.difference(g)))]
    return o
class Pod:
    def __init__(s): f = s.f = M.podstavka(); s.NZ = f.NZ; s.p = Polygon(f.kont[5][0]).buffer(0); s.vnu = s.p.buffer(-B.GLB - W * 1.0)
    def plan(s, k):
        f = s.f; P, N, c, u, S = f.kont[k]; g = np.full(len(P), B.GLB); z0 = np.zeros(len(P)); O = [('ring', B.vnutri(P, N, z0, g, u, S, f.NZub, k)[:-1], W)] + [('l', l, W) for _, l in B.zub(P, N, z0, f.cv[k], g, u, S, f.NZub, k)]
        sh = [Point(-x, y).buffer(2.75, 24) for x, y in SHT]
        if k < 4: q = s.vnu.difference(unary_union([krug(17.), *sh])); O += B.kolca(q, 2) + shtrih(q.buffer(-1.85 * W), 45 if k % 2 else 135)
        elif k < 6: O += [x for x_, y in SHT for x in shtrih(Point(-x_, y).buffer(4.6).difference(krug(17.2)), 45 if k % 2 else 135)]
        if k < NT:
            T = mama(k) if k < 28 else mama(NT - 1 - k) if k >= NT - 28 else [truba(k)]; O += rez(T, box(-5.5, 0, 5.5, 30)) if k >= 34 else T; O += [x for a in (-SX, SX) for b in (-SY, SY) for x in B.kolca(Point(a, b).buffer(4.).difference(Point(a, b).buffer(2.6)), 3)]
        if 4 <= k < 50: O += [('l', np.array([[a * math.cos(t) - b * math.sin(t), a * math.sin(t) + b * math.cos(t)] for a, b in ((r, -.22), (27., -.22), (27., .22), (r, .22))]), W) for r in [16.1 if 24 <= k < 40 else 17.5] for t in np.radians(22.5 + 45 * np.arange(8))]      # рёбрышки держат трубу за середину, концы-замки свободны
        return rez(O, box(-3.6, 38, 3.6, 60)) if k >= 47 else O
class Kryshka:
    def __init__(s, p): s.g = p.buffer(-B.GLB - 2 * W - .35); s.NZ = 4 + Z.NM
    def plan(s, k): return B.kolca(s.g, 2) + shtrih(s.g.buffer(-1.85 * W), 45 if k % 2 else 135) if k < 4 else rez(papa(k - 4), box(-5.5, 0, 5.5, 30))
class Kolco:
    NZ = 2 * Z.NM
    def plan(s, k): return papa(k - Z.NM if k >= Z.NM else Z.NM - 1 - k)
class Shtyr:
    NZ = 6
    def plan(s, k): return B.kolca(Point(0, 0).buffer(2.35 - .12 * (k in (0, 5)), 24), 6)
class Sheika:
    NF = 5; ZL = 27.3; ZS = ZL - 1.5; ZN = ZL + 11.7; NZ = int(round(ZN / LH)); RD = 5.5
    def plan(s, k):
        z = (k + .5) * LH; n = Z.NM; ri = max(s.RD, 13.04 - .32 * k); O = []
        if k < n:
            O = papa(n - 1 - k); q = krug(13.5 - max(0, .0)).difference(krug(ri)); O += B.kolca(krug(Z.papa(n - 1 - k) - 3 * W).difference(krug(ri)), 30) if ri < 12.6 else []
            if k < n - 1: r0 = krug(18.6).difference(krug(16.3)); O += [(a, p, .42) for a, p, w in B.kolca(r0, 1)] + ([('l', np.array([[a * math.cos(t), a * math.sin(t)] for a in (16.8, 18.1)]), .42) for t in np.arange(36) * PI2 / 36])
            return O
        if k < n + s.NF: return B.kolca(krug(18.5).difference(krug(s.RD)), 60)
        if z < s.ZL: r = float(np.clip(20.4 - (s.ZL - .6 - z) * 1.2, 8., 20.4)); O = B.kolca(krug(r).difference(krug(s.RD if z < s.ZS else G.RT)), 60)
        else: r = 18.3 + .45 * max(0., 1 - abs(z - s.ZN + 2.4) / .7) - .5 * max(0., z - s.ZN + .7); O = B.kolca(krug(r).difference(krug(G.RT)), 12)
        if z < s.ZS: return O
        e = 12.6 + 2.35 * max(0., 1 - (z - s.ZS) / 5.) + max(0., z - s.ZN + 2.6) * .85; th = np.linspace(0, 1, 14)
        for q in range(6): u = np.radians(60 * q + 30 + 38 * th); rr = G.RT + .1 + (e - G.RT - .1) * np.sin(th * math.pi / 2); O.append(('l', np.c_[rr * np.cos(u), rr * np.sin(u)], .42))
        return O
def pechat(D, fn, slot, imya):
    """D — [(деталь, x, y)]; один цвет, детали рядом, по слоям."""
    o = puti.Out(slot - 1); n = max(d.NZ for d, *_ in D)
    for k in range(n):
        o.layer((k + 1) * LH, LH); o.blow(0 if k < 2 else 70 if k < 5 else 110)
        Q0 = [([(a, np.asarray(P) + (x, y), w) for a, P, w in d.plan(k) if len(P) > 1], (x, y)) for d, x, y in D if k < d.NZ]; L_ = sum(G.length(P) * w * LH / 8 for Q, _ in Q0 for a, P, w in Q); o.slow = 1. if L_ > 12 or k == 0 else max(.35, L_ / 12)
        while Q0:
            i = min(range(len(Q0)), key=lambda i: min(((np.asarray(P) - (o.x, o.y)) ** 2).sum(1).min() for a, P, w in Q0[i][0])); Q = Q0.pop(i)[0]
            while Q:
                c = np.array([o.x, o.y]); j = min(range(len(Q)), key=lambda j: ((Q[j][1] - c) ** 2).sum(1).min() if Q[j][0] == 'ring' else min(((Q[j][1][e] - c) ** 2).sum() for e in (0, -1))); a, P, w = Q.pop(j); v = 20. if k == 0 else 50.
                if a == 'ring': i0 = int(((P - c) ** 2).sum(1).argmin()); R = np.vstack([P[i0:], P[:i0 + 1]]); e = np.hypot(*(R[-1] - R[-2])); R[-1] += (R[-2] - R[-1]) * min(.8, .15 / max(e, .01)); o.ext(np.array(LineString(R).simplify(.012).coords), w, v, wipe=3.)
                else: P = P[::-1] if ((P[-1] - c) ** 2).sum() < ((P[0] - c) ** 2).sum() else P; P = np.array(LineString(P).simplify(.012).coords); o.ext(P, w, v, wipe=min(2.5, G.length(P) / 3) if G.length(P) > 2 else 0)
    o.retract(); G.finish(o, fn, str(slot), int(o.t)); sys.argv = ['x']; import vremya; T, tc = vremya.est(fn); q = sum(T.values()) + 60; g = G.finish(o, fn, str(slot), int(q)); print('%s: слоёв %d, время %d ч %02d мин, %.0f г, МБ %.1f' % (imya, n, q // 3600, q % 3600 // 60, sum(g) * 1.27 / 1.22, os.path.getsize(fn) / 1e6))
if __name__ == '__main__':
    fn, slot = A[2], int(A[3])
    if A[1] == 'podstavka':
        p = Pod(); G.golova.HEAD = G.golova.HEAD.replace('table lamp body', 'star weave lamp plinth'); pechat([(p, 84., 62.), (Kryshka(p.p), 84., 160.), (Kolco(), 200., 60.)] + [(Shtyr(), 185. + 10 * i, 95.) for i in range(4)] + [(Sheika(), 200., 150.)], fn, slot, 'подставка и мелочи')
    else:
        import gen_abazhur as Ab; Ab.HA = 162.; pl = Ab.plan
        def plan(k): Ab.R0 = 125.6 - 24.4 * (k + .5) * LH / 162.; return pl(k)
        Ab.plan = plan; Ab.main(fn, slot, 'petg')
