"""Упаковывает STL из vase/out в компактный JSON (base64, индексированная сетка) для веб-страницы."""
import base64, json, os, sys
import numpy as np, trimesh
here = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(here, "..", "out")
dst = os.path.join(here, "models")
os.makedirs(dst, exist_ok=True)
for name in ["body_terracotta", "body_red", "stripe_beige", "smoke_channel_beige", "line_ochre", "goat_beige"]:
    m = trimesh.load(os.path.join(src, name + ".stl"), process=True)
    v = np.asarray(m.vertices, np.float32).round(2)
    f = np.asarray(m.faces, np.uint32)
    data = {"v": base64.b64encode(v.tobytes()).decode(), "f": base64.b64encode(f.tobytes()).decode()}
    path = os.path.join(dst, name + ".json")
    with open(path, "w") as fh:
        json.dump(data, fh)
    print(name, len(v), "verts", len(f), "tris", os.path.getsize(path) // 1024, "KB")
