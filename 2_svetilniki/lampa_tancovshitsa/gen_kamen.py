"""Камень лампы «Танцовщица» на печать: python3 gen_kamen.py 1..5 выход.gcode. PETG 240/80; слоты: 1 чёрный, 2 красный, 3 зелёный, 4 белый.
Снаружи и изнутри плетение, внутри пусто: труба плетением под провод (внизу она — кольцо замка) и рёбрышки в одну нить, растущие от стенок под верх. Под круглым низом — опора, отламывается."""
import sys, os, math, numpy as np
A = sys.argv; import kamen as M, zamok as Z, karta as K; from kamen import B, LH, W, GLB, GLM, PI2, nd, Polygon, LineString
import shapely; from shapely.geometry import Point, MultiPoint; from shapely.ops import unary_union
G = B.G; TOOL = dict(k=0, r=1, g=2, w=3); O0 = Point(0, 0); krug = lambda r: O0.buffer(r, 64); SHT = [(-21., 0.), (24., 0.)]; NVER = 4; NNIZ = 3; DR = 5.5; NAK = .6; VTR = 12; SOS = 6
def okr(r, w=W, a=0., b=None):
    if b is None: t = np.linspace(0, PI2, 145)[:-1]; return ('ring', np.c_[r * np.cos(t), r * np.sin(t)], w)
    t = np.linspace(a, b, max(3, int(abs(b - a) * r / .5))); return ('l', np.c_[r * np.cos(t), r * np.sin(t)], w)
def mama(m, dy=None):
    r = Z.mama(m); return [okr(r + W * (i + .5)) for i in range(2)]
def papa(m):
    v = Z.valik(m); r = Z.papa(m); t = np.radians(np.arange(0, 360, 1.25)); a = np.min([np.abs((np.degrees(t) - q + 180) % 360 - 180) for q in Z.LOB], 0); f = np.clip((13 - a) / 5, 0, 1); R = r + np.maximum(v - r, 0) * f if v else np.full(len(t), r); o = []
    for i in range(3): q = R - W * (i + .5) if i == 0 else np.minimum(R - W * (i + .5), r - W * (i + .5) + np.maximum(v - r, 0) * f * (1 - i / 3) if v else 9e9); o.append(('ring', np.c_[q * np.cos(t), q * np.sin(t)], W))
    return o
def truba(k, r=16.35, am=.8, n=30):
    s = np.linspace(0, PI2, n * 16 + 1)[:-1]; q = r + am * (2 * np.abs(2 * ((s / PI2 * n + .5 * (k // 12 % 2)) % 1) - 1) - 1); return ('ring', np.c_[q * np.cos(s), q * np.sin(s)], .48)
def shtrih(g, a, w=W):
    a = math.radians(a); u = np.array((math.cos(a), math.sin(a))); v = np.array((-u[1], u[0])); return [('l', l, w) for d in np.arange(-130, 130, w) for l in B.lin(LineString([v * d - u * 150, v * d + u * 150]).intersection(g))]
class Kam(M.Kam):
    def __init__(s, j):
        C, Rl, lv, H, _ = K.karta(j); s.j = j; n = len(lv); z = (n - np.arange(n)) * K.P; lv = lv.copy(); T, D = (32. if j else 27.), 32.       # у стыков камень не уже замка со штырями
        for zz, q in ((H - z, T), (z, D)): e = np.maximum(0, q - np.maximum(zz - 1.2, 0) * 4); lv[:, 0] = np.minimum(lv[:, 0], -e); lv[:, 1] = np.maximum(lv[:, 1], e)
        c = int(np.argmax(lv[:, 1] - lv[:, 0])); lv[:c, 1] = np.maximum.accumulate(lv[:c, 1]); lv[:c, 0] = np.minimum.accumulate(lv[:c, 0]); lv[c:, 1] = np.maximum.accumulate(lv[c:, 1][::-1])[::-1]; lv[c:, 0] = np.minimum.accumulate(lv[c:, 0][::-1])[::-1]
        Rl = Rl.copy(); Rl[z < 4.8] = 0                                              # под круглым низом выпуклого нет: висело бы
        u = np.linspace(-1, 1, 41); super().__init__(j, C, Rl, lv, H, gl=M.GLUB * (.62 + .38 * (1 - np.abs(u) ** 2.6) ** (1 / 2.2))); s.kon()
    def kon(s):
        s.vne = [Polygon(s.kont[k][0]).buffer(0) for k in range(s.NZ)]; s.rl = [Polygon(s.kont[k][0] + s.kont[k][1] * np.maximum(s.rel[k], 0)[:, None]).buffer(0) for k in range(s.NZ)]
        s.polog = [any(s.vne[k].difference(s.vne[i]).area > .5 * s.kont[k][4] for i in (k - 1, k + 1) if 0 <= i < s.NZ) for k in range(s.NZ)]; h = s.NZ // 2; q = next((k for k in range(h, s.NZ) if s.polog[k]), s.NZ); s.polog = s.polog[:q] + [True] * (s.NZ - q)      # начались кольца под верхом — идут до самого верха
        s.g = [nd.gaussian_filter1d(np.where((s.cv[k] == 'w') & (not s.polog[k]), GLM, GLB), 6, mode='wrap') for k in range(s.NZ)]; s.vnu = [Polygon(s.kont[k][0] - s.kont[k][1] * (s.g[k] + W * 1.2)[:, None]).buffer(0) for k in range(s.NZ)]
        s.vn2 = [s.vnu[k].buffer(-SOS * W if s.polog[k] else 0) for k in range(s.NZ)]; s.rebra(); s.opora()
    def rebra(s):
        s.reb = {k: [] for k in range(s.NZ)}; s.pop = {k: [] for k in range(s.NZ)}; kr = s.NZ - NVER; R = krug(17.2)
        for a in (45, 135):                                                              # 45° — рёбрышки от стенок; 135° — только 12 слоёв под верхом, лежат на первых
            par = a == 45
            a = math.radians(a); u = np.array((math.cos(a), math.sin(a))); v = np.array((-u[1], u[0])); t = np.arange(-115, 115, .5)
            for d in np.arange(-110, 110.1, DR):
                X = v * d + u * t[:, None]; I = np.array([shapely.contains_xy(s.vn2[k], X[:, 0], X[:, 1]) for k in range(kr)]); 
                if not I.any(): continue
                tr = np.hypot(*X.T) < 17.; kt = np.where(I.any(0), kr - np.argmax(I[::-1], 0), -1).astype(float); ok = (kt > 0) & ~tr; kt = np.where((np.hypot(*X.T) < 18.2) & (s.j == 0), np.minimum(kt, s.NZ - 48), kt); h = np.full(len(t), 1e9)
                b = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])); 
                for p, q in b.reshape(-1, 2):                                          # растут от стенок (не от трубы) до середины или до трубы
                    l = tr[p - 1] if p else False; r = tr[q] if q < len(t) else False; c = p if l else q if r else (p + q) // 2
                    h[p:q] = kt[p:q]
                    m = 1e9
                    for i in range(c, q): m = min(m - .5 / NAK, kt[i]) if i > c else kt[i]; h[i] = min(h[i], m)
                    m = 1e9
                    for i in range(c - 1, p - 1, -1): m = min(m - .5 / NAK, kt[i]) if i < c - 1 else kt[i]; h[i] = min(h[i], m)
                if not par: h = np.where(ok, np.maximum(h, kt - VTR), h)
                for k in range(kr):
                    e = (k >= h)
                    if not e.any(): continue
                    g = np.flatnonzero(np.diff(np.r_[0, e.astype(int), 0])).reshape(-1, 2); L = [LineString([X[p], X[q - 1]]) for p, q in g if q - p > 1]
                    if L: (s.reb if par else s.pop)[k] += [l for l in B.lin(unary_union(L).intersection(s.vnu[k].buffer(.25) if not s.polog[k] else s.vnu[k].buffer(-SOS * W + .1)).difference(krug(16.2 if 28 <= k and (s.j or s.NZ - 1 - k >= 28) else 17.3))) if np.hypot(*(l[-1] - l[0])) > .8]
        for k in range(1, kr):                                                             # поперечные — только те, что лежат на чём-нибудь
            if not s.pop[k]: continue
            su = unary_union([LineString(l) for l in s.reb[k - 1]]).buffer(.25); st = s.vnu[k - 1].buffer(-SOS * W if s.polog[k - 1] else -.2)
            for l in s.pop[k]:
                L = LineString(l); n = max(2, int(L.length / .2)); q = np.array([L.interpolate(i / n, True).coords[0] for i in range(n + 1)]); b = shapely.contains_xy(su, q[:, 0], q[:, 1]) | ~shapely.contains_xy(st, q[:, 0], q[:, 1]); i = np.flatnonzero(b)
                if len(i) and L.length > 1.8: s.reb[k].append(l)
    def opora(s):
        s.op = {}; k1 = next(k for k in range(1, s.NZ) if s.vne[k + 1].difference(s.vne[k]).area < .3 * s.kont[k][4]); E = s.vne[k1 + 1]; s.k1 = k1
        for k in range(k1 - 1):
            g = E.difference(unary_union([s.vne[k + 2].buffer(-1.), s.rl[k + 1].buffer(.1), s.rl[k].buffer(.6)])).buffer(-.35).buffer(.35)
            if k > 0 and s.op.get(k - 1) is not None: g = g.intersection(s.op[k - 1].buffer(.05))
            g = unary_union([p for p in B.chasti(g, 3.)]); 
            if g.is_empty: break
            s.op[k] = g
    def plan(s, k):
        P, N, c, u, S = s.kont[k]; O = {t: [] for t in range(4)}; O[0].append(('ring', B.vnutri(P, N, s.rel[k], s.g[k], u, S, s.NZub, k)[:-1], W)); f = 2 if s.j == 0 and k >= s.NZ - 12 else 0; m = s.NZ - 1 - k
        for t, L_ in B.zub(P, N, s.rel[k], s.cv[k], s.g[k], u, S, s.NZub, k): O[TOOL[t]].append(('l', L_, W))
        zak = s.vnu[k].buffer(-.05); sh = [Point(p).buffer(2.75, 24) for p in SHT]
        if k < NNIZ: g = zak.difference(unary_union([krug(17.), *sh])); O[0] += B.kolca(g, 2) + shtrih(g.buffer(-1.85 * W), 45 if k % 2 else 135)
        elif m < NVER: g = zak.difference(krug(17.) if s.j == 0 else krug(11.)); O[f] += B.kolca(g, 2) + shtrih(g.buffer(-1.85 * W), 45 if m % 2 else 135)
        elif s.polog[k]: O[f] += [('l', l, W) for i in range(SOS) for p in B.chasti(zak.buffer(-W * (i + .5), join_style=1)) for l in B.lin(shapely.line_merge(LineString(p.exterior.coords).difference(krug(17.5))))]
        if s.j == 0 and m < 28: O[0] += mama(m)
        elif k < 28: O[0] += mama(k)
        elif m >= NVER or s.j == 0: d = 0 if s.j == 0 else max(0, 20 - m) * .3; O[0].append(truba(k, 16.35 - d))
        if m >= NVER: O[0] += [('l', l, W) for l in s.reb[k]]
        if s.j and NVER <= m < 20:                                                      # труба сужается под дно замка: спицы держат верх вокруг неё
            r = 16.35 - (20 - m) * .3; O[0] += [('l', np.array([[a * math.cos(q), a * math.sin(q)] for a in (r, 18.4)]), W) for q in np.arange(30) * PI2 / 30]
        if k in s.op and "BEZ_OPORY" not in os.environ: g = s.op[k]; O[0] += [(a, p, .42) for a, p, w in B.kolca(g, 1)] + G.setka(g.buffer(-.3), 0, 1.8, .42)
        return O
    def verh(s, i):                                                          # над верхом: папа замка и два штыря
        o = papa(i)
        if i < 5: o += [x for p in SHT for x in B.kolca(Point(p).buffer(2.35 - .1 * (i == 4), 24), 6)]
        return {0: o}
F = None
def plan(k): return F.plan(k) if k < F.NZ else F.verh(k - F.NZ)
if __name__ == '__main__':
    j = int(A[1]) - 1; F = Kam(j); G.F = F; print('камень', j + 1, 'слоёв', F.NZ, 'опора до слоя', F.k1); G.plan = plan; G.Fig = lambda _: F; G.NZ = F.NZ + (Z.NM if j else 0); G.TG = 0; G.VV = (40., 60.); G.ZF = 1e3; G.PX, G.PY = 92., 78.
    G.r.IMYA[0] = 'камень %d' % (j + 1); G.golova.HEAD = G.golova.HEAD.replace('table lamp body', 'star weave stone lamp'); G.main(0, A[2])
