"""Меньше граней (в 6 раз), отклонение до ~0,05 мм: python3 legche.py папка_из папка_в"""
import os, sys, trimesh, numpy as np, fast_simplification as fs
from scipy.spatial import cKDTree
for c in (1, 3, 4):
    if not os.path.exists(sys.argv[1] + '/c%d.stl' % c): continue
    m = trimesh.load(sys.argv[1] + '/c%d.stl' % c); v, f = fs.simplify(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.int32), .84, agg=3); q = trimesh.Trimesh(v, f); q.export(sys.argv[2] + '/c%d.stl' % c); d = cKDTree(m.vertices).query(q.vertices)[0]; print(c, len(m.faces), '->', len(q.faces), 'объём %.1f -> %.1f' % (m.volume / 1e3, q.volume / 1e3), 'сдвиг вершин макс %.2f' % d.max(), 'замкнут', q.is_watertight)
