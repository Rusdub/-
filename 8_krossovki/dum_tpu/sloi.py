"""Слои: многоугольники каждого цвета. python3 sloi.py [выход.pkl]; детский размер — STOPA=200 впереди."""
import sys, os, math, pickle, numpy as np
from multiprocessing import get_context
from skimage.measure import find_contours
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
import forma as f
K = f.K; ST = .3 / K; H1, H2 = .30, .28                       # шаг сетки (мм детали), слой низа и слой верха
KLN = {'S': 0, 'K': 0, 'G': 1, 'W': 2, 'R': 3}
def heights():
    z = [H1]; zc = 13.5 * K
    while z[-1] + H1 < zc: z.append(z[-1] + H1)
    while z[-1] < 112 * K: z.append(z[-1] + H2)
    return np.array(z), np.r_[z[0], np.diff(z)]
Z, H = heights(); g = f.Grid(ST)
def parts(q): return [] if q is None or q.is_empty else [p for p in getattr(q, 'geoms', [q]) if p.geom_type == 'Polygon' and p.area > 1e-3]
def polys(F, tol=.012):
    """Поле половины -> многоугольник целой детали в мм (x поперёк, y к носку)."""
    F = np.concatenate([F[:, :0:-1], F], 1); F = np.pad(F, 1, constant_values=-1.); L = []
    for c in find_contours(F, 0.):
        if len(c) < 4: continue
        P = np.c_[(c[:, 1] - 1 - (len(g.x) - 1)) * ST, g.y[0] + (c[:, 0] - 1) * ST] * K; a = .5 * float((P[:-1, 0] * P[1:, 1] - P[1:, 0] * P[:-1, 1]).sum()); q = Polygon(P).buffer(0)
        if q.area > .02: L.append((abs(a), a, q))
    if not L: return Polygon()
    L.sort(key=lambda t: -t[0]); s = np.sign(L[0][1]); R = Polygon()
    for _, a, q in L: R = R.union(q) if a * s > 0 else R.difference(q)
    return R.simplify(tol)
def opn(q, r): return q.buffer(-r).buffer(r + .01).intersection(q) if not q.is_empty else q
def protektor(w, R=13.):
    """Канавки снизу чешуёй: ряды полукругов, чтобы подошва не скользила и легче гнулась."""
    t = np.linspace(0, math.pi, 25); return unary_union([LineString(np.c_[i * 2 * R + (j % 2) * R + (R - .4) * np.cos(t), j * R + (R - .4) * np.sin(t)]).buffer(w / 2, cap_style=2) for j in range(-14, 14) for i in range(-4, 5)])
GW = (2.0, 1.35, .7); NT = len(GW); KAN = []              # клином: 3 слоя (0,9 мм), каждый уже предыдущего — крыше нечего висеть
def kanavki():
    """Протектор: сетка чешуек внутри гладкой каймы 7 мм, концы скруглены, обрывков у края нет."""
    if not KAN:
        S = polys(f.fields(g, (Z[0] - H[0] / 2) / K)['S']); A = S.buffer(9).buffer(-16); q = opn(protektor(GW[0]).intersection(A), GW[0] / 2 - .05); q = unary_union([p for p in parts(q) if p.area > 40]); KAN.extend(q.buffer(-(GW[0] - w) / 2) for w in GW)
    return KAN
def one(k):
    z = (Z[k] - H[k] / 2) / K; r = f.fields(g, z); O = {}; S = polys(r['S']) if r['S'] is not None else Polygon(); S = opn(S.difference(kanavki()[k]) if k < NT else S, .22); clean = lambda: {n: q for n, q in O.items() if not q.is_empty and q.area > .3}; O['S'] = S
    if r['U'] is None or not (r['U'] > 0).any(): return clean()
    U = opn(polys(r['U']).difference(S), .22)
    if U.is_empty: return clean()
    O['U'] = U; O['G'] = U
    if r['W'] is not None and (np.minimum(r['W'], r['U']) > 0).any():
        cut = lambda n: polys(np.minimum(r[n], r['U'])).intersection(U)
        big = lambda q, a=1.6: unary_union([p for p in parts(q) if p.area > a]) if not q.is_empty else q; R = big(opn(cut('R'), .3), 3.); Kk = big(opn(cut('K').difference(R), .3), 3.); W = big(opn(cut('W').difference(unary_union([R, Kk])), .3)); G = opn(U.difference(unary_union([R, Kk, W])), .3); C = {'R': R, 'K': Kk, 'W': W, 'G': G}
        def kuda(p):
            """Чей обрезок: по месту на лице и по соседям; отдельный островок мельче 1,2 мм² не печатаем (None)."""
            q = p.buffer(.06); c = p.representative_point(); x, y = abs(c.x) / K, c.y / K; at = lambda M: float(f.look(M, np.array([x]), np.array([f.fb(y, z)]))[0]) if y > 40 else -9.
            A = {n: q.intersection(C[n]).area for n in C}; dm, dk = at(f.DMS), at(f.DKK)
            if dk > 0 and A['K'] > .02: return 'K'
            if max(A.values()) > .02: return max(A, key=A.get)
            return None if p.area < 1.2 else 'K' if dk > 0 else 'W' if dm > .3 else 'G'
        for p in parts(C['W']):                                                          # белый островок у стыка цветов — соседу
            q = p.buffer(.06); A = {n: q.intersection(C[n]).area for n in 'KRG'}; n = max(A, key=A.get)
            if p.area < 5. and A[n] > .02: C['W'] = C['W'].difference(p.buffer(.02)); C[n] = C[n].union(p.buffer(.015)).intersection(U)
        for p in parts(U.difference(unary_union(list(C.values()))).buffer(0)):          # узкие обрезки
            if p.area < .02: continue
            n = kuda(p)
            if n: C[n] = C[n].union(p.buffer(.015)).intersection(U)
        for p in parts(C['G']):                                                          # зелёные крошки внутри маски
            c = p.representative_point(); y = c.y / K; dm = float(f.look(f.DMS, np.array([abs(c.x) / K]), np.array([f.fb(y, z)]))[0]) if y > 40 else -9.
            if p.area < 3. or (p.area < 25 and dm > .3):
                C['G'] = C['G'].difference(p.buffer(.02)); n = kuda(p)
                if n: C[n] = C[n].union(p.buffer(.015)).intersection(U)
        O['R'] = C['R']; O['K'] = C['K'].difference(O['R']); O['W'] = C['W'].difference(unary_union([O['R'], O['K']])); O['G'] = C['G'].difference(unary_union([O['R'], O['K'], O['W']]))
    return clean()
def every():
    with get_context('fork').Pool(4) as p: L = p.map(one, range(len(Z)), chunksize=4)
    while L and not L[-1]: L.pop()
    return L
if __name__ == '__main__':
    L = every(); out = sys.argv[1] if len(sys.argv) > 1 else 'sloi.pkl'; pickle.dump((Z[:len(L)], H[:len(L)], L), open(out, 'wb'))
    v = {n: sum(L[k][n].area * H[k] for k in range(len(L)) if n in L[k]) / 1000 for n in 'SGWKR'}; b = [l['S'].bounds for l in L if 'S' in l]
    print('слоёв', len(L), 'верх %.2f' % Z[len(L) - 1], 'см³', {n: round(x, 1) for n, x in v.items()}, 'габарит %.1f…%.1f × %.1f…%.1f' % (min(q[0] for q in b), max(q[2] for q in b), min(q[1] for q in b), max(q[3] for q in b)))
    n = [sum(1 for c in ({'S', 'K'}, {'G'}, {'W'}, {'R'}) if any(x in l for x in c)) for l in L]; print('цветов в слое:', {i: n.count(i) for i in set(n)}, 'смен не меньше', sum(i - 1 for i in n) + sum(1 for a, b in zip(L, L[1:]) if not ({'S': 0, 'K': 0, 'G': 1, 'W': 2, 'R': 3}.keys() & set(a) & set(b))))
    for c, t in (('K', 'чёрное в маске'), ('R', 'глаза'), ('W', 'белое'), ('G', 'зелёное')): i = [k for k, l in enumerate(L) if c in l]; print(t, 'z %.1f…%.1f' % (Z[i[0]], Z[i[-1]]), 'слоёв', len(i), 'кусков', sum(len(parts(L[k][c])) for k in i), 'самый мелкий %.1f мм²' % min(p.area for k in i for p in parts(L[k][c])))
