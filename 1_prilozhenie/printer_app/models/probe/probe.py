"""Пробники пробки: овал стоя (как на калибровочной пластине), номер вдавлен снизу (зеркально — читается, если перевернуть)."""
import numpy as np, manifold3d as mf, trimesh
SIZES = [(7.8, 12.0), (8.2, 12.0), (8.55, 12.0),
         (7.8, 12.4), (8.2, 12.4), (8.55, 12.4),
         (7.8, 12.8), (8.2, 12.8), (8.55, 12.8)]
PH, BH = 2.2, 1.6            # высота пробки, толщина плитки
TW, TL = 13.0, 17.0          # плитка
SEG = {0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg'}

def box(x0, y0, x1, y1, z0, z1):
    return mf.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))

def digit(n, w=5.0, h=8.0, t=1.1, depth=0.5):
    S = {'a': (0, h - t, w, h), 'g': (0, h / 2 - t / 2, w, h / 2 + t / 2), 'd': (0, 0, w, t),
         'f': (0, h / 2, t, h), 'b': (w - t, h / 2, w, h), 'e': (0, 0, t, h / 2), 'c': (w - t, 0, w, h / 2)}
    m = None
    for s in SEG[n]:
        x0, y0, x1, y1 = S[s]; x0, x1 = w - x1, w - x0       # зеркально: снизу читается правильно
        b = box(x0, y0, x1, y1, -1, depth); m = b if m is None else m + b
    return m.translate((-w / 2, -h / 2, 0))

def oval(a, b, n=72):
    u = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return mf.CrossSection([np.c_[a / 2 * np.cos(u), b / 2 * np.sin(u)]])

def piece(k, w, l):
    tile = mf.CrossSection.square((TW, TL), True).offset(-1.5, mf.JoinType.Round).offset(1.5, mf.JoinType.Round).extrude(BH)
    plug = mf.Manifold.batch_hull([oval(w, l).extrude(PH - 0.4).translate((0, 0, BH - 0.01)),
                                   oval(w - 0.4, l - 0.4).extrude(0.01).translate((0, 0, BH + PH - 0.01))])
    return tile + plug - digit(k)

sc = trimesh.Scene(); cols = 3
for i, (w, l) in enumerate(SIZES):
    m = piece(i + 1, w, l).translate(((i % cols - 1) * (TW + 5), (1 - i // cols) * (TL + 5), 0))
    me = m.to_mesh(); t = trimesh.Trimesh(me.vert_properties[:, :3], me.tri_verts, process=True)
    assert t.is_watertight
    t.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(baseColorFactor=[176, 28, 20, 255]))
    v = t.vertices.copy(); t.vertices = np.c_[v[:, 0], v[:, 2], -v[:, 1]]      # Z вверх → Y вверх (glTF)
    sc.add_geometry(t, node_name=f'пробник {i+1}: {w}×{l}', geom_name=f'пробник {i+1}: {w}×{l}')
    print(i + 1, w, l)
sc.export('/home/user/-/1_prilozhenie/printer_app/пробники_пробки_1-9.glb')
