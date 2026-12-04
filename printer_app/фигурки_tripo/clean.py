import trimesh, glob, sys, numpy as np
for p in sorted(glob.glob('out/*.glb')) + sorted(glob.glob('prev/*_hl.glb')):
    m = trimesh.load(p, force='mesh'); c = m.visual.vertex_colors.copy()
    m = trimesh.Trimesh(m.vertices, m.faces, vertex_colors=c, process=True)  # склейка вершин
    parts = m.split(only_watertight=False)
    big = max(parts, key=lambda x: len(x.faces))
    big.update_faces(big.nondegenerate_faces()); big.remove_unreferenced_vertices()
    trimesh.repair.fix_normals(big)
    print(p, len(big.faces), 'замкнуто', big.is_watertight, 'объём', round(big.volume,1), 'тел', len(big.split(only_watertight=False)))
    trimesh.Scene([big]).export(p)
