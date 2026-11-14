"""
Цикл доработки модели: собрать → проверить печатность → сравнить с фото → записать попытку.
Каждая попытка лежит в studio/runs/<проект>/NNN/ (лист, цифры, параметры); history.tsv — вся история.
Параметры передаются генератору через переменную окружения STUDIO_PARAMS (JSON).

  python3 studio/loop.py studio/projects/bud_vase.json                    # одна попытка с параметрами по умолчанию
  python3 studio/loop.py studio/projects/bud_vase.json --set width=1.08   # попытка с изменённым параметром
  python3 studio/loop.py studio/projects/bud_vase.json --sweep width=1.0,1.04,1.08 --slice
  python3 studio/loop.py studio/projects/bud_vase.json --approve           # лист на утверждение по лучшей попытке
"""
import argparse
import itertools
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import check  # noqa: E402
import compare  # noqa: E402


def score(rep):
    """Одно число для сравнения попыток: силуэт + рисунок; брак сетки — сразу ноль."""
    if any(p["проблемы"] and any("замкнута" in x or "ребру" in x or "стол" in x for x in p["проблемы"]) for p in rep["печатность"]):
        return 0.0
    c = rep["сравнение"]
    det = [d["совпадение"] for d in c["детали"].values()]
    return round(0.5 * c["силуэт_IoU"] + 0.5 * (sum(det) / len(det) if det else c["силуэт_IoU"]), 4)


def attempt(cfg, params, do_slice=False, note=""):
    runs = os.path.join(HERE, "runs", cfg["name"])
    os.makedirs(runs, exist_ok=True)
    n = 1 + max([int(d) for d in os.listdir(runs) if d.isdigit()] or [0])
    out = os.path.join(runs, "%03d" % n)
    os.makedirs(out)
    env = dict(os.environ, STUDIO_PARAMS=json.dumps(params))
    t = time.time()
    for cmd in cfg["build"]:
        p = subprocess.run(cmd, shell=True, cwd=ROOT, env=env, capture_output=True, text=True)
        if p.returncode:
            open(os.path.join(out, "error.txt"), "w").write(p.stdout + p.stderr)
            print("сборка упала: %s\n%s" % (cmd, (p.stdout + p.stderr)[-1500:]))
            return None
    rep = {"попытка": n, "параметры": params, "заметка": note, "сборка_с": round(time.time() - t)}
    rep["печатность"] = [check.check_mesh(os.path.join(ROOT, p["file"]), p.get("material", "PETG")) for p in cfg["print_parts"]]
    parts = [(os.path.join(ROOT, p["file"]), p["color"], p["name"]) for p in cfg["compare_parts"]]
    rep["сравнение"] = compare.run(os.path.join(ROOT, cfg["ref"]), parts, os.path.join(out, "sheet.png"),
                                   tuple(cfg["box"]) if cfg.get("box") else None, cfg.get("ref_colors"), log=lambda *a: None)
    if do_slice:
        rep["нарезка"] = {str(pl): check.slice_project(os.path.join(ROOT, cfg["project"]), pl, out) for pl in cfg.get("plates", [1])}
    rep["оценка"] = score(rep)
    json.dump(rep, open(os.path.join(out, "report.json"), "w"), ensure_ascii=False, indent=1)
    hist = os.path.join(runs, "history.tsv")
    new = not os.path.exists(hist)
    with open(hist, "a") as h:
        if new:
            h.write("попытка\tоценка\tсилуэт\t" + "\t".join(p["name"] for p in cfg["compare_parts"][1:]) + "\tграммы_модели\tпараметры\tзаметка\n")
        c = rep["сравнение"]
        h.write("%d\t%.4f\t%.3f\t%s\t%.0f\t%s\t%s\n" % (n, rep["оценка"], c["силуэт_IoU"],
                "\t".join("%.3f" % c["детали"][p["name"]]["совпадение"] for p in cfg["compare_parts"][1:]),
                sum(p["масса_г"] for p in rep["печатность"]), json.dumps(params, ensure_ascii=False), note))
    probs = [p["файл"] + ": " + ", ".join(p["проблемы"]) for p in rep["печатность"] if p["проблемы"]]
    print("попытка %d  оценка %.4f  силуэт %.3f  %s%s" % (n, rep["оценка"], rep["сравнение"]["силуэт_IoU"],
          "  ".join("%s %.3f" % (k, v["совпадение"]) for k, v in rep["сравнение"]["детали"].items()),
          ("  ПРОБЛЕМЫ: " + "; ".join(probs)) if probs else ""))
    return rep


def best_run(cfg):
    runs = os.path.join(HERE, "runs", cfg["name"])
    reps = []
    for d in sorted(os.listdir(runs)):
        f = os.path.join(runs, d, "report.json")
        if os.path.exists(f):
            reps.append((json.load(open(f)), os.path.join(runs, d)))
    return max(reps, key=lambda r: r[0]["оценка"]) if reps else (None, None)


def approval_sheet(cfg, rep, folder, out):
    """Лист на утверждение: сравнение с фото + таблица цифр (печатность, нарезка, совпадение)."""
    from PIL import Image, ImageDraw, ImageFont
    sheet = Image.open(os.path.join(folder, "sheet.png"))
    W = sheet.width
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    lines = [("%s — попытка %d, оценка %.0f%%" % (cfg["title"], rep["попытка"], rep["оценка"] * 100), bold)]
    c = rep["сравнение"]
    lines.append(("Совпадение с фото: силуэт %.0f%%, " % (c["силуэт_IoU"] * 100)
                  + ", ".join("%s %.0f%%" % (k, v["совпадение"] * 100) for k, v in c["детали"].items())
                  + ";  ширина/высота: фото %.3f, модель %.3f" % (c["пропорции_ширина_к_высоте"]["фото"], c["пропорции_ширина_к_высоте"]["модель"]), font))
    for p in rep["печатность"]:
        lines.append(("%s: %s мм, %.0f г, нависания %s мм², стенки от %s мм%s" % (
            p["файл"], "×".join("%.0f" % s for s in p["размер_мм"]), p["масса_г"], p["нависания"]["площадь_мм2"],
            p["стенки"].get("мин_мм", "?"), ("  — " + ", ".join(p["проблемы"])) if p["проблемы"] else "  — в порядке"), font))
    for pl, s in (rep.get("нарезка") or {}).items():
        lines.append(("Стол %s: %s" % (pl, s["ошибка"] if "ошибка" in s else "%s, %.0f г (%s), смен головки %d" % (
            s["время"].replace("0d ", ""), s["граммы"], s["граммы_по_пластикам"], s["смен_головки"])), font))
    if rep.get("параметры"):
        lines.append(("Параметры: " + json.dumps(rep["параметры"], ensure_ascii=False), font))
    h = 30 + 36 * len(lines)
    img = Image.new("RGB", (W, sheet.height + h), (24, 26, 30))
    img.paste(sheet, (0, 0))
    d = ImageDraw.Draw(img)
    y = sheet.height + 16
    for t, f in lines:
        d.text((16, y), t, fill=(235, 235, 235), font=f)
        y += 36
    img.save(out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--set", action="append", default=[], help="параметр=значение")
    ap.add_argument("--sweep", action="append", default=[], help="параметр=v1,v2,... — перебор")
    ap.add_argument("--slice", action="store_true", help="нарезать в слайсере (дольше, зато время и граммы как у принтера)")
    ap.add_argument("--approve", action="store_true", help="лист на утверждение по лучшей попытке")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    cfg = json.load(open(a.project))

    def val(v):
        try: return json.loads(v)
        except Exception: return v

    base = {k: val(v) for k, v in (s.split("=", 1) for s in a.set)}
    if a.approve:
        rep, folder = best_run(cfg)
        if rep is None:
            sys.exit("попыток ещё нет")
        if "нарезка" not in rep:
            print("лучшая попытка без нарезки — пересобираю её с нарезкой")
            rep = attempt(cfg, rep["параметры"], True, "утверждение")
            folder = os.path.join(HERE, "runs", cfg["name"], "%03d" % rep["попытка"])
        out = os.path.join(HERE, "out", cfg["name"] + "_на_утверждение.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        print(approval_sheet(cfg, rep, folder, out))
        sys.exit()
    grid = [[(k, val(x)) for x in v.split(",")] for k, v in (s.split("=", 1) for s in a.sweep)]
    for combo in itertools.product(*grid):
        attempt(cfg, dict(base, **dict(combo)), a.slice, a.note)
