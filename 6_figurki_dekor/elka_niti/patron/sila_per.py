"""Сколько гнётся лапка при вставке и какая нужна сила, по нитям файлов (из запаса posadka_per.py): python3 sila_per.py переходник.pkl подставка.pkl ёлка.pkl"""
import sys, math, pickle, numpy as np
from shapely import affinity
from shapely.geometry import box
from shapely.ops import unary_union
P, S, T = [pickle.load(open(q, 'rb')) for q in sys.argv[1:4]]; E, L, h, b = 1700., 48., 4.05, 10.        # PETG поперёк слоёв, МПа; свободная длина, толщина, ширина лапки
Z = unary_union([g for z, g in P.items() if z > 56.8]).intersection(box(85, -30, 125, 0)); f = 3 * E * b * h ** 3 / 12 / L ** 3
def glub(g):
    for d in np.arange(0, 4.05, .1):
        if affinity.translate(Z, -d, 0).intersection(g).area < .05: return d
    return 9.
a = [(glub(g), z) for z, g in S.items() if z < 54]; t = [(glub(g), round(z + 54, 1)) for z, g in T.items() if z < 3.05]; m = max(a)[0]; n = max(t)[0]
print('жёсткость лапки %.1f Н/мм; у горловины подставки гнётся на %.1f мм (z %.1f), у ёлки на %.1f мм (z %.1f)' % (f, m, max(a)[1], n, max(t)[1])); mu = .35; k = (math.tan(math.radians(43)) + mu) / (1 - mu * math.tan(math.radians(43)))
print('вдвинуть, шесть лапок: %.0f Н; изгиб у корня %.0f МПа (слои PETG держат около 25)' % (6 * f * max(m, n) * k, 3 * E * max(m, n) * h / 2 / L ** 2)); print('на месте лапка поджата на %.1f мм; зацеп за ступеньку %.1f мм' % (max(glub(g) for z, g in [(z, g) for z, g in T.items() if 3.2 < z < 6]), min(g for g, z in t)))
