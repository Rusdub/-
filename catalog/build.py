"""
Сборка каталога для приложения «Печать C5»: проверка → проект → нарезка → картинка → пакет.

  python3 catalog/build.py            # всё → catalog/out/PechatC5_katalog.zip
  python3 catalog/build.py vase_twist # пересобрать одну модель (остальное из прошлой сборки)

Пакет — zip: index.json + для каждой модели простой .gcode (принтер принимает его по сети) и картинка .png.
Пакет открывается в приложении: «Каталог» → «Добавить пакет» или «Открыть с помощью» из чата.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "studio"))
sys.path.insert(0, HERE)
import check  # noqa: E402
import models  # noqa: E402
from render import Scene  # noqa: E402

OUT = os.path.join(HERE, "out")
PACK = os.path.join(OUT, "pack")
PETG = "Flashforge PETG Pro @FF C5P"


def ffp_module():
    spec = importlib.util.spec_from_file_location("ffp", os.path.join(ROOT, "vase", "flashforge_project.py"))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, sys.argv[:1]              # модуль читает путь к профилям из argv — наши аргументы ему не нужны
    try:
        spec.loader.exec_module(m)
    finally:
        sys.argv = argv
    return m


# настройки печати по типам изделий (поверх профиля 0.20mm Standard @FF C5)
VESSEL = {"wall_loops": "2", "sparse_infill_density": "0%", "gap_fill_target": "nowhere", "top_shell_layers": "0", "bottom_shell_layers": "5",
          "enable_support": "0", "brim_type": "no_brim"}
SOLID = {"wall_loops": "3", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid", "enable_support": "0", "brim_type": "no_brim"}
FLAT = {"wall_loops": "2", "sparse_infill_density": "100%", "top_shell_layers": "3", "bottom_shell_layers": "3", "enable_support": "0",
        "brim_type": "no_brim"}
OVERRIDES = {"vase_twist": VESSEL, "vase_wave": VESSEL, "vase_ribbed": VESSEL, "vase_bud_small": VESSEL,
             "planter_facet": VESSEL, "planter_hex": VESSEL, "pen_holder_hex": VESSEL, "box_with_lid": VESSEL,
             "plant_labels": FLAT, "cable_clips": FLAT,
             "coasters": dict(SOLID, wall_loops="2", sparse_infill_density="15%", top_shell_layers="5", bottom_shell_layers="4"),
             "phone_stand": SOLID, "wall_hooks": dict(SOLID, sparse_infill_density="40%"), "cube20": SOLID}
DESCR = {
    "vase_twist": "Витая шестилучевая ваза для сухоцветов и цветов в воде.",
    "vase_wave": "Ваза-бутылка с косыми волнами.",
    "vase_ribbed": "Амфора с вертикальными рёбрами.",
    "vase_bud_small": "Маленькая ваза для одного цветка.",
    "planter_facet": "Гранёное кашпо на ножках с дренажным отверстием и поддоном.",
    "planter_hex": "Шестигранный горшок для суккулентов с дренажом и поддоном.",
    "plant_labels": "Пишутся маркером. 8 шт за одну печать.",
    "pen_holder_hex": "Стакан для ручек со сквозным узором.",
    "phone_stand": "Наклон 65°, бортик с вырезом под кабель. Печатается на боку, без поддержек.",
    "box_with_lid": "Шкатулка с крышкой на посадке, крышка печатается верхом вниз.",
    "coasters": "4 подставки Ø95 мм с бороздками.",
    "wall_hooks": "3 крючка под саморезы Ø4 мм.",
    "cable_clips": "10 клипс для проводов Ø5–7 мм, на двусторонний скотч.",
    "cube20": "Проверка размеров и первого слоя. Должен выйти 20×20×20 мм.",
}

# авторские проекты из этой же папки репозитория: (id, имя, категория, описание, проект, стол, цвета для картинки)
AUTHORED = [
    ("kaplya_vaza", "«Капля» — ваза (бордовый + золото)", "Авторские", "Стол 1 из 2. Пластик 1 — бордовый PETG в слоте 1, пластик 2 — золотой PETG в слоте 2.",
     "bud_vase/out/bud_vase_Creator5Pro_FlashStudio.3mf", 1,
     [("bud_vase/out/outer_burgundy.stl", "#7C1D2B"), ("bud_vase/out/outer_gold.stl", "#D1A24A")]),
    ("kaplya_sosud", "«Капля» — внутренний сосуд", "Авторские", "Стол 2 из 2. PETG цвета шампань в слоте 3.",
     "bud_vase/out/bud_vase_Creator5Pro_FlashStudio.3mf", 2, [("bud_vase/out/inner_champagne.stl", "#CFC4AE")]),
    ("liliya", "«Лилия» — кашпо + амулет", "Авторские", "Пластик 1 — синий PETG в слоте 1, пластик 2 — зелёный PLA в слоте 2.",
     "lily_vase/out/lily_vase_Creator5Pro_FlashStudio.3mf", 1,
     [("lily_vase/out/vase_blue_PETG.stl", "#1C2550"), ("lily_vase/out/vase_green_PLA.stl", "#46A35A")]),
    ("mini_test", "Мини-ваза (тест 1 час)", "Тест и калибровка", "Пробная печать: мини-копия «Капли», один цвет, слот 1.",
     "test_print/out/mini_vase_project.3mf", 1, [("test_print/out/mini_vase.stl", "#4B3A8C")]),
]


def thumb(parts, path):
    from PIL import Image
    s = Scene([(os.path.join(ROOT, p) if not os.path.isabs(p) else p, c) for p, c in parts])
    img, _ = s.render(az=-28, el=22, fov=28, size=(360, 360), bg=(236, 233, 228), ss=2)
    Image.fromarray(img).save(path, optimize=True)


def build_one(key, ffp):
    name, cat, fn, _ = models.MODELS[key]
    stl, _ = models.export(key)
    chk = check.check_mesh(stl)
    if any(("замкнута" in p) or ("ребру" in p) or ("стол" in p) for p in chk["проблемы"]):
        raise RuntimeError("%s: %s" % (key, chk["проблемы"]))
    proj = os.path.join(OUT, "projects", key + ".3mf")
    os.makedirs(os.path.dirname(proj), exist_ok=True)
    ffp.FILAMENTS = [(PETG, "#3E7CB1")]
    ffp.PROCESS_OVERRIDES = dict(OVERRIDES.get(key, SOLID), enable_prime_tower="0")
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        ffp.build([(name, stl, 1, 1, {}, None)], {1: name}, proj, name)
    return item(key, name, cat, DESCR.get(key, ""), proj, 1, [(stl, "#3E7CB1")], chk)


def item(key, name, cat, descr, proj, plate, parts, chk=None):
    sl = check.slice_project(proj, plate, PACK)
    if "ошибка" in sl:
        raise RuntimeError("%s: нарезка: %s" % (key, sl["ошибка"]))
    g = os.path.join(PACK, key + ".gcode")
    shutil.move(sl["файл_для_печати"], g)
    thumb(parts, os.path.join(PACK, key + ".png"))
    info = check.SliceInfo_from(g) if hasattr(check, "SliceInfo_from") else {}
    head = open(g, encoding="utf-8", errors="ignore").read(3000)
    tail = open(g, encoding="utf-8", errors="ignore").read()[-400000:]
    import re
    def find(rx, t):
        m = re.search(rx, t, re.M)
        return m.group(1).strip() if m else ""
    types = find(r"^; filament_type = (.*)$", tail).split(";")
    cols = find(r"^; filament_colour = (.*)$", tail).split(";")
    used = [float(x) for x in find(r"^; filament used \[g\] = (.*)$", tail).split(",") if x.strip()]
    fil = [{"id": i + 1, "type": types[i] if i < len(types) else "", "color": cols[i] if i < len(cols) else "", "grams": round(u, 1)}
           for i, u in enumerate(used) if u > 0.05]
    t = re.search(r"estimated printing time \(normal mode\) = (?:(\d+)d )?(?:(\d+)h )?(?:(\d+)m )?(\d+)s", head)
    sec = sum(int(v or 0) * k for v, k in zip(t.groups(), (86400, 3600, 60, 1))) if t else 0
    size = find(r"^; max_z_height: (.*)$", head)
    return {"id": key, "name": name, "category": cat, "description": descr, "file": key + ".gcode", "thumb": key + ".png",
            "seconds": sec, "grams": round(sum(used), 1), "filaments": fil, "tool_changes": sl["смен_головки"],
            "size_mm": chk["размер_мм"] if chk else None, "height_mm": float(size) if size else None, "license": "собственная модель — можно продавать", "sell_ok": True}


def main(only=None):
    ffp = ffp_module()
    os.makedirs(PACK, exist_ok=True)
    idx_path = os.path.join(PACK, "index.json")
    old = {i["id"]: i for i in json.load(open(idx_path))["items"]} if os.path.exists(idx_path) else {}
    items = []
    for key in models.MODELS:
        if only and key not in only and key in old:
            items.append(old[key]); continue
        print("…", key, flush=True)
        items.append(build_one(key, ffp))
        print("  %s: %s, %.0f г" % (key, models_time(items[-1]["seconds"]), items[-1]["grams"]), flush=True)
    for key, name, cat, descr, proj, plate, parts in AUTHORED:
        if only and key not in only and key in old:
            items.append(old[key]); continue
        if not os.path.exists(os.path.join(ROOT, proj)):
            print("  пропуск %s: нет %s" % (key, proj)); continue
        print("…", key, flush=True)
        items.append(item(key, name, cat, descr, os.path.join(ROOT, proj), plate, parts))
        print("  %s: %s, %.0f г" % (key, models_time(items[-1]["seconds"]), items[-1]["grams"]), flush=True)
    order = ["Вазы", "Кашпо и сад", "Для дома", "Мелочи и наборы", "Авторские", "Тест и калибровка"]
    items.sort(key=lambda i: (order.index(i["category"]) if i["category"] in order else 99, i["name"]))
    json.dump({"pack": "Каталог Печать C5", "version": 1, "printer": "Flashforge Creator 5 Pro 0.4", "items": items},
              open(idx_path, "w"), ensure_ascii=False, indent=1)
    z = os.path.join(OUT, "PechatC5_katalog.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as f:
        f.write(idx_path, "index.json")
        for i in items:
            f.write(os.path.join(PACK, i["file"]), i["file"])
            f.write(os.path.join(PACK, i["thumb"]), i["thumb"])
    print("пакет: %s, %.1f МБ, моделей: %d" % (z, os.path.getsize(z) / 1e6, len(items)))


def models_time(s):
    return "%d ч %02d мин" % (s // 3600, s % 3600 // 60)


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
