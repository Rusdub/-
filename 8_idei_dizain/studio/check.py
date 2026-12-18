"""
Проверка печатности деталей: замкнутость сетки, касания по ребру, размер стола, нависания без опоры,
тонкие стенки, объём и граммы. По желанию — настоящая нарезка в слайсере (время и граммы как у принтера).

  python3 studio/check.py деталь.stl ...                          # быстрые проверки
  python3 studio/check.py --slice проект.3mf --plate 1            # + нарезка, файл для печати → studio/out/
"""
import argparse
import json
import os
import re
import shutil
import subprocess

import numpy as np
import trimesh

BED = (256.0, 256.0, 256.0)
DENSITY = {"PETG": 1.27, "PLA": 1.24}
HERE = os.path.dirname(os.path.abspath(__file__))
SLICER = os.environ.get("ORCA", "/home/user/slicer/squashfs-root/AppRun")


def pinch_edges(m):
    v = np.round(m.vertices, 5)
    _, inv = np.unique(v, axis=0, return_inverse=True)
    f = inv.ravel()[m.faces]
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return int((c != 2).sum())


def overhangs(m, angle=50.0, min_area=4.0):
    """Нависания круче angle от вертикали, смотрящие вниз и не лежащие на столе: площадь и высоты."""
    n = m.face_normals
    down = n[:, 2] < -np.cos(np.radians(90 - angle))
    z = m.triangles_center[:, 2]
    off_bed = z > m.bounds[0][2] + 0.6
    sel = down & off_bed
    area = float(m.area_faces[sel].sum())
    zs = z[sel]
    return {"площадь_мм2": round(area, 1), "высоты_мм": [round(float(np.percentile(zs, q)), 1) for q in (5, 50, 95)] if len(zs) else [],
            "нужна_поддержка": area > min_area}


def thin_walls(m, limit=0.8, samples=4000):
    """Толщина стенки по лучу внутрь из случайных точек поверхности. Меньше limit мм принтер не напечатает надёжно."""
    pts, fi = trimesh.sample.sample_surface(m, samples, seed=1)
    n = m.face_normals[fi]
    loc, ray, _ = m.ray.intersects_location(pts - n * 0.01, -n, multiple_hits=False)
    if len(ray) == 0:
        return {}
    t = np.linalg.norm(loc - pts[ray], axis=1)
    return {"мин_мм": round(float(np.percentile(t, 1)), 2), "медиана_мм": round(float(np.median(t)), 2),
            "доля_тоньше_%.1f_мм" % limit: round(float((t < limit).mean()), 3)}


def check_mesh(path, material="PETG"):
    m = trimesh.load(path)
    size = (m.bounds[1] - m.bounds[0]).round(1).tolist()
    r = {"файл": os.path.basename(path), "размер_мм": size, "влезает_на_стол": all(s <= b for s, b in zip(size, BED)),
         "замкнута": bool(m.is_watertight), "касаний_по_ребру": pinch_edges(m), "тел": len(m.split(only_watertight=False)),
         "объём_см3": round(m.volume / 1000, 2), "масса_г": round(m.volume / 1000 * DENSITY[material], 1),
         "нависания": overhangs(m), "стенки": thin_walls(m)}
    problems = []
    if not r["замкнута"]: problems.append("сетка не замкнута")
    if r["касаний_по_ребру"]: problems.append("касания по ребру: %d" % r["касаний_по_ребру"])
    if not r["влезает_на_стол"]: problems.append("не влезает на стол")
    if r["стенки"] and r["стенки"]["мин_мм"] < 0.8: problems.append("есть стенки тоньше 0,8 мм")
    r["проблемы"] = problems
    return r


def slice_project(project, plate=1, out_dir=None, arrange=False):
    """Нарезка проекта в слайсере. Возвращает время, граммы и путь к простому .gcode (его принтер принимает по сети)."""
    out_dir = os.path.abspath(out_dir or os.path.join(HERE, "out"))
    project = os.path.abspath(project)
    tmp = os.path.join(out_dir, "_slice")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    p = subprocess.run([SLICER] + (["--arrange", "1"] if arrange else []) + ["--slice", str(plate), "--outputdir", tmp, project],
                       capture_output=True, text=True, timeout=1800, cwd=tmp)
    res = json.load(open(os.path.join(tmp, "result.json"))) if os.path.exists(os.path.join(tmp, "result.json")) else {}
    g = os.path.join(tmp, "plate_%d.gcode" % plate)
    if res.get("return_code") != 0 or not os.path.exists(g):
        tail = (p.stdout + p.stderr).strip().splitlines()[-3:]
        return {"ошибка": res.get("error_string") or " / ".join(tail)}
    head = open(g, encoding="utf-8", errors="ignore").read(4000)
    tail = open(g, encoding="utf-8", errors="ignore").read()[-400000:]
    t = re.search(r"estimated printing time \(normal mode\) = (.*)", head)
    grams = re.search(r"^; total filament used \[g\] = ([\d.]+)", tail, re.M)
    per = re.search(r"^; filament used \[g\] = (.*)$", tail, re.M)
    changes = len(re.findall(r"^T\d", open(g, encoding="utf-8", errors="ignore").read(), re.M))
    name = os.path.splitext(os.path.basename(project))[0] + "_plate%d.gcode" % plate
    final = os.path.join(out_dir, name)
    shutil.move(g, final)
    shutil.rmtree(tmp, ignore_errors=True)
    return {"время": t.group(1).strip() if t else "?", "граммы": float(grams.group(1)) if grams else None,
            "граммы_по_пластикам": per.group(1).strip() if per else "", "смен_головки": max(0, changes - 1), "файл_для_печати": final}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("meshes", nargs="*")
    ap.add_argument("--slice")
    ap.add_argument("--plate", type=int, default=1)
    a = ap.parse_args()
    out = [check_mesh(p) for p in a.meshes]
    if a.slice:
        out.append({"нарезка": slice_project(a.slice, a.plate)})
    print(json.dumps(out, ensure_ascii=False, indent=1))
