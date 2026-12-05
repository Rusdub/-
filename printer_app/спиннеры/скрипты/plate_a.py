import trimesh, numpy as np
N = '1_остролист 2_ёлка 3_звезда 4_воронка 5_баран 6_снежинка 7_бант 8_леденец'.split()
P = 28.0
def plate(rows, path):
    out = trimesh.Scene(); k = 0
    for r in range(rows):
        for c in range(4):
            nm = N[k % 8]; k += 1; sc = trimesh.load(f'outa/{nm}.glb')
            dx = (c - 1.5) * P; dz = (r - (rows - 1) / 2) * P
            for n, g in sc.geometry.items():
                g = g.copy(); g.apply_translation([dx, 0, dz]); out.add_geometry(g, f'{nm}_{r}{c}_{n}')
    out.export(path)
plate(2, 'outa/спиннеры_8_на_одном_столе.glb'); plate(4, 'outa/спиннеры_16_на_одном_столе.glb')
