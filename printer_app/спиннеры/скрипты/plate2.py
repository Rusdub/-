import trimesh, numpy as np
P = 34.0
PL = {'стол_А_пряник_сюрикен_леденцы': ['2_пряник', '4_сюрикен', '7_леденцы'],
      'стол_Б_рога_часы': ['5_рога_вихрь', '6_часы'], 'стол_В_кристалл': ['3_кристалл']}
for pn, items in PL.items():
    out = trimesh.Scene()
    for i, nm in enumerate(items):
        sc = trimesh.load(f'out2/{nm}.glb'); dx = (i - (len(items) - 1) / 2) * P
        for n, g in sc.geometry.items():
            g = g.copy(); g.apply_translation([dx, 0, 0]); out.add_geometry(g, nm + '_' + n)
    out.export(f'out2/{pn}.glb')
