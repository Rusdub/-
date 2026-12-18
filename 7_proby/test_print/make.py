"""
Пробная печать: мини-копия вазы «Капля» одним цветом (PETG, слот 1) — проверка всей цепочки
«модель → нарезка → телефон → принтер». Масштаб подбирается под ~1 час печати.

Запуск: SCALE=0.4 python3 test_print/make.py
"""
import importlib.util
import os
import sys

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "bud_vase", "out")
OUT = os.path.join(HERE, "out")
SCALE = float(os.environ.get("SCALE", "0.4"))

spec = importlib.util.spec_from_file_location("ffp", os.path.join(HERE, "..", "vase", "flashforge_project.py"))
ffp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ffp)


def load(name):
    m = trimesh.load(os.path.join(SRC, name))
    return Manifold(Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    vase = load("outer_burgundy.stl") + load("outer_gold.stl")                        # бордовый и кант — одним телом
    parts = sorted(vase.decompose(), key=lambda m: -m.volume())
    print("тела до чистки, мм³:", [round(m.volume(), 2) for m in parts])
    vase = parts[0].scale((SCALE,) * 3)                                               # крошки на стыке цветов отбрасываем
    mesh = vase.to_mesh()
    stl = os.path.join(OUT, "mini_vase.stl")
    trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)).export(stl)
    b = vase.bounding_box()
    print("мини-ваза: %.0f × %.0f × %.0f мм, %.1f см³, тел: %d" % (b[3] - b[0], b[4] - b[1], b[5] - b[2], vase.volume() / 1000, len(vase.decompose())))

    ffp.FILAMENTS = [("Flashforge PETG Pro @FF C5P", "#4B3A8C")]     # слот 1 — фиолетовый PETG
    ffp.PROCESS_OVERRIDES = {
        "wall_loops": "2",
        "sparse_infill_density": "10%",
        "enable_support": "1",              # только под завитком
        "support_type": "tree(auto)",
        "support_threshold_angle": "30",
        "brim_type": "outer_only",          # маленькое основание — кайма для сцепления
        "brim_width": "4",
        "enable_prime_tower": "0",          # один цвет — башня не нужна
    }
    ffp.build([("Мини-ваза (тест)", stl, 1, 1, {}, None)], {1: "Тест — мини-ваза, один цвет"},
              os.path.join(OUT, "mini_vase_project.3mf"), "Тест печати — Creator 5 Pro")
