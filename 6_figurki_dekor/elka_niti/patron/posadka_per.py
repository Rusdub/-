"""Посадка переходника по G-code: python3 posadka_per.py переходник.gcode подставка.gcode. Наезд = площадь пересечения нитей, мм²."""
import sys, os; a, b = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv = ['x']; sys.path.insert(0, HERE + '/..')
import zamok, pickle, numpy as np
from multiprocessing import Pool
from shapely.ops import unary_union
from shapely import affinity
E = HERE + '/../Elka_kak_na_video_2_NIZ_slot1_PLA_shelk.gcode'; Z0 = .6
def ch(q):
    """Слои файла; разобранное хранится рядом, пока файл не изменился."""
    k = '/tmp/claude-0/s/129253375569/scratchpad/patr/%s_%d.pkl' % (os.path.basename(q[0]), os.path.getmtime(q[0]))
    if os.path.exists(k): return pickle.load(open(k, 'rb'))
    D = {round(z, 2): g.simplify(.02) for z, g in zamok.sloi(*q).items()}; pickle.dump(D, open(k, 'wb')); return D
def bl(D, z):
    k = min(D, key=lambda t: abs(t - z)); return D[k] if abs(k - z) < .2 else None
if __name__ == '__main__':
    with Pool(3) as p: P, S, T = p.map(ch, [(a, 0, 70), (b, 0, 70), (E, 0, 13)])
    print('слоёв', len(P), len(S), len(T), 'высоты', max(P), max(S))
    T = {round(z + 54, 2): g for z, g in T.items()}
    for nm, D in (('подставка', S), ('ёлка', T)):
        r = []
        for z, g in P.items():
            h = bl(D, z + Z0)
            if h is not None: x = g.intersection(h).area; d = g.distance(h); r.append((round(x, 2), round(d, 2), round(z + Z0, 1)))
        print(nm, '| наезд на своём месте, худшие:', sorted(r)[::-1][:6]); print('   зазор: наименьшие', sorted((d, z) for x, d, z in r if x == 0)[:4])
    LEG = unary_union([g.buffer(0) for z, g in P.items() if 30 < z < 55]); UZ = unary_union([g.buffer(0) for z, g in P.items() if z > 56.5])
    for nm, G in (('стойка лапки', LEG), ('зуб лапки', UZ)):
        r = sorted(((round(G.intersection(h).area, 2), round(G.distance(h), 2), z) for z, h in S.items()), reverse=True); print(nm, 'на пути вверх через подставку, наезд:', r[:4], 'мин. зазор', min(q[1] for q in r))
    r = [(z, round(UZ.intersection(h).area, 2)) for z, h in sorted(T.items()) if z < 60]; print('зуб против ёлки при вдвигании:', r[::3])
