"""
Бесплатные модели с Printables → проверка → нарезка под Creator 5 Pro → пакеты каталога по категориям.

  python3 catalog/printables.py              # все категории
  python3 catalog/printables.py vases toys   # только эти

Лицензия каждой модели сохраняется: «можно продавать» (CC0, CC-BY, CC-BY-SA, GPL, MIT…)
или «только для себя» (NC, ND, Standard Digital File License и прочие). Автор и ссылка — в описании.
Загрузка вежливая: пауза между запросами, только самые популярные модели категории.
"""
import io
import json
import os
import re
import shutil
import sys
import time
import zipfile

import numpy as np
import requests
import trimesh
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "studio"))
import check  # noqa: E402
from build import ffp_module  # noqa: E402

G = "https://api.printables.com/graphql/"
H = {"User-Agent": "Mozilla/5.0 (PechatC5 catalog)"}
WORK = os.path.join(HERE, "out", "printables")
PETG = "Flashforge PETG Pro @FF C5P"
MAX_FILE = 60e6          # файлы больше — пропуск (огромные сетки слайсер режет часами)
MAX_HOURS, MAX_GRAMS, PER_CAT = 14, 350, 15

CATEGORIES = {   # ключ: (название, [поисковые запросы], [слова, одно из которых должно быть в названии модели])
    "vases": ("Вазы и кашпо", ["vase", "planter", "flower pot"], ["vase", "planter", "pot"]),
    "home": ("Для дома", ["wall hook", "phone stand", "headphone stand", "key holder", "coaster"],
             ["hook", "stand", "holder", "hanger", "coaster", "shelf", "bracket"]),
    "organizers": ("Органайзеры", ["desk organizer", "drawer organizer", "cable organizer", "storage box"],
                   ["organiz", "drawer", "box", "storage", "tray", "bin", "gridfinity"]),
    "kitchen": ("Кухня", ["kitchen", "bag clip", "spice rack", "cookie cutter"],
                ["kitchen", "clip", "spice", "cutter", "cup", "bottle", "jar", "lid", "sponge", "utensil", "knife", "funnel"]),
    "toys": ("Игрушки", ["flexi", "articulated", "fidget"], ["flexi", "articulated", "fidget", "toy", "dragon", "spinner", "puzzle"]),
    "decor": ("Декор и подарки", ["decoration", "ornament", "lamp shade", "sculpture"],
              ["decor", "ornament", "lamp", "shade", "sculpture", "statue", "bust", "art", "frame", "candle"]),
    "garden": ("Сад и балкон", ["garden", "plant label", "bird feeder", "hose"],
               ["garden", "plant", "bird", "hose", "seed", "label", "feeder", "watering"]),
    "tools": ("Мастерская", ["tool holder", "screwdriver holder", "workshop", "clamp"],
              ["tool", "screwdriver", "wrench", "clamp", "workshop", "bit", "drill", "vise", "pliers"]),
    "gadgets": ("Гаджеты", ["phone holder", "charger stand", "controller holder", "cable clip"],
                ["phone", "charger", "controller", "cable", "headphone", "airpods", "watch", "tablet", "laptop", "usb"]),
    "test": ("Тест и калибровка", ["calibration", "benchy", "test print"], ["calibrat", "benchy", "test", "cube", "tower"]),
}
SELL_OK = {"CC0", "CC-BY", "CC-BY-SA", "GPL 2.0", "GPL 3.0", "LGPL", "MIT", "BSD", "CC-PD", "PD"}


def gql(query, variables):
    for k in range(4):
        try:
            r = requests.post(G, headers=H, json={"query": query, "variables": variables}, timeout=40)
            if r.status_code == 200:
                return r.json().get("data") or {}
        except requests.RequestException:
            pass
        time.sleep(3 * (k + 1))
    return {}


def search(q, limit=20):
    d = gql("""query S($q: String!, $limit: Int) { r: searchPrints2(query: $q, printType: print, limit: $limit, ordering: popular) {
      items { id name slug downloadCount license { abbreviation name } category { name } image { filePath } user { publicUsername } } } }""",
            {"q": q, "limit": limit})
    return (d.get("r") or {}).get("items") or []


def files(model_id):
    d = gql("""query F($id: ID!) { m: print(id: $id) { summary stls { id name fileSize order } } }""", {"id": model_id})
    return d.get("m") or {}


def link(file_id, model_id):
    d = gql("""mutation D($id: ID!, $m: ID!, $t: DownloadFileTypeEnum!, $s: DownloadSourceEnum!) {
      getDownloadLink(id: $id, printId: $m, fileType: $t, source: $s) { ok output { link } } }""",
            {"id": file_id, "m": model_id, "t": "stl", "s": "model_detail"})
    g = d.get("getDownloadLink") or {}
    return (g.get("output") or {}).get("link") if g.get("ok") else None


VARIANT = re.compile(r"(\d+\s?(mm|cm|%))|\b(small|medium|large|big|mini|xl|xs|v\d+)\b|_(s|m|l)\b", re.I)


def pick_files(stls):
    """Какие файлы печатать вместе. Варианты размеров — берём один (первый); набор деталей — все, если их ≤ 6."""
    ok = [f for f in stls if f["name"].lower().endswith((".stl", ".3mf")) and (f.get("fileSize") or 0) <= MAX_FILE]
    ok.sort(key=lambda f: (f.get("order") or 0, f["name"]))
    if not ok:
        return []
    if len(ok) == 1:
        return ok
    if sum(1 for f in ok if VARIANT.search(f["name"])) >= len(ok) / 2:
        return ok[:1]
    return ok if len(ok) <= 6 else ok[:1]


def to_stl(raw, name, out):
    m = trimesh.load(io.BytesIO(raw), file_type="3mf" if name.lower().endswith(".3mf") else "stl", force="mesh")
    if not isinstance(m, trimesh.Trimesh) or len(m.faces) == 0:
        raise ValueError("пустая сетка")
    if len(m.faces) > 1_500_000:
        raise ValueError("слишком подробная сетка")
    m.apply_translation([-(m.bounds[0][0] + m.bounds[1][0]) / 2, -(m.bounds[0][1] + m.bounds[1][1]) / 2, -m.bounds[0][2]])
    m.export(out)
    return m


def thumb(path_on_media, out):
    r = requests.get("https://media.printables.com/" + path_on_media, headers=H, timeout=40)
    im = Image.open(io.BytesIO(r.content)).convert("RGB")
    s = min(im.size)
    im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2)).resize((360, 360), Image.LANCZOS)
    im.save(out, quality=85, optimize=True)


def import_model(it, cat_name, ffp, out_pack):
    mid = it["id"]
    key = "pr%s" % mid
    lic = (it.get("license") or {}).get("abbreviation") or "?"
    sell = lic in SELL_OK
    info = files(mid)
    chosen = pick_files(info.get("stls") or [])
    if not chosen:
        return None, "нет подходящих файлов STL/3MF"
    d = os.path.join(WORK, key)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    stl_paths, meshes = [], []
    for f in chosen:
        u = link(f["id"], mid)
        time.sleep(0.6)
        if not u:
            return None, "нет ссылки на файл"
        raw = requests.get(u, headers=H, timeout=180).content
        p = os.path.join(d, "%d.stl" % len(stl_paths))
        try:
            meshes.append(to_stl(raw, f["name"], p))
        except Exception as e:
            return None, "файл не читается: %s" % e
        stl_paths.append(p)
    ext = np.max([m.extents for m in meshes], axis=0)
    if ext[2] > 250 or max(ext[0], ext[1]) > 250:
        return None, "не влезает на стол: %s мм" % "×".join("%.0f" % x for x in ext)
    text = ((it.get("name") or "") + " " + (info.get("summary") or "")).lower()
    spiral = "vase mode" in text or "spiral vase" in text or "vase-mode" in text
    over = {"brim_type": "auto_brim", "enable_prime_tower": "0", "enable_support": "1", "support_type": "tree(auto)",
            "support_threshold_angle": "25", "sparse_infill_density": "15%", "wall_loops": "2"}
    if spiral and len(meshes) == 1:
        over.update({"spiral_mode": "1", "wall_loops": "1", "top_shell_layers": "0", "sparse_infill_density": "0%",
                     "bottom_shell_layers": "3", "enable_support": "0"})
    ffp.FILAMENTS = [(PETG, "#3E7CB1")]
    ffp.PROCESS_OVERRIDES = over
    proj = os.path.join(d, "project.3mf")
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        ffp.build([("%s_%d" % (key, i), p, 1, 1, {}, None) for i, p in enumerate(stl_paths)], {1: it["name"][:60]}, proj, it["name"][:60])
    sl = check.slice_project(proj, 1, d, arrange=len(stl_paths) > 1)
    if "ошибка" in sl and len(stl_paths) > 1:                     # набор не разложился — печатаем первую деталь
        stl_paths = stl_paths[:1]
        with contextlib.redirect_stdout(io.StringIO()):
            ffp.build([("%s_0" % key, stl_paths[0], 1, 1, {}, None)], {1: it["name"][:60]}, proj, it["name"][:60])
        sl = check.slice_project(proj, 1, d)
    if "ошибка" in sl:
        return None, "нарезка: " + sl["ошибка"][:120]
    secs = to_seconds(sl["время"])
    if (sl["граммы"] or 0) < 0.5:
        return None, "нарезка пустая"
    if secs > MAX_HOURS * 3600 or (sl["граммы"] or 0) > MAX_GRAMS:
        return None, "слишком долго или тяжело: %s, %.0f г" % (sl["время"], sl["граммы"] or 0)
    shutil.move(sl["файл_для_печати"], os.path.join(out_pack, key + ".gcode"))
    try:
        thumb(it["image"]["filePath"], os.path.join(out_pack, key + ".jpg"))
    except Exception:
        return None, "нет картинки"
    author = (it.get("user") or {}).get("publicUsername") or "?"
    url = "https://www.printables.com/model/%s-%s" % (mid, it.get("slug") or "")
    descr = "Автор: %s. %s%s\n%s" % (author, "Режим «спиральная ваза». " if "spiral_mode" in over and over.get("spiral_mode") == "1" else "",
                                     "Набор: %d деталей на одном столе. " % len(stl_paths) if len(stl_paths) > 1 else "", url)
    return {"id": key, "name": it["name"], "category": cat_name, "description": descr, "file": key + ".gcode", "thumb": key + ".jpg",
            "seconds": secs, "grams": round(sl["граммы"] or 0, 1),
            "filaments": [{"id": 1, "type": "PETG", "color": "#3E7CB1", "grams": round(sl["граммы"] or 0, 1)}],
            "tool_changes": 0, "license": "%s — %s" % (lic, "можно продавать (укажите автора)" if sell else "только для себя, продавать нельзя"),
            "sell_ok": sell, "source": url, "downloads": it.get("downloadCount")}, None


def to_seconds(t):
    m = re.match(r"(?:(\d+)d )?(?:(\d+)h )?(?:(\d+)m )?(\d+)s", t.strip())
    return sum(int(v or 0) * k for v, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0


def main(keys):
    ffp = ffp_module()
    os.makedirs(WORK, exist_ok=True)
    seen = set()
    for key in keys:
        cat, queries, words = CATEGORIES[key]
        pack = os.path.join(HERE, "out", "pack_" + key)
        os.makedirs(pack, exist_ok=True)
        idx = os.path.join(pack, "index.json")
        items = json.load(open(idx))["items"] if os.path.exists(idx) else []
        have = {i["id"] for i in items}
        seen |= have
        cands = []
        for q in queries:
            for it in search(q, 30):
                nm = (it.get("name") or "").lower()
                if not any(w in nm for w in words):
                    continue
                if it["id"] not in {c["id"] for c in cands}:
                    cands.append(it)
            time.sleep(1)
        cands.sort(key=lambda it: -(it.get("downloadCount") or 0))
        print("== %s: кандидатов %d" % (cat, len(cands)), flush=True)
        for it in cands:
            if len(items) >= PER_CAT:
                break
            if ("pr" + it["id"]) in seen:
                continue
            seen.add("pr" + it["id"])
            t = time.time()
            try:
                rec, why = import_model(it, cat, ffp, pack)
            except Exception as e:
                rec, why = None, "ошибка: %s" % e
            if rec:
                items.append(rec)
                json.dump({"pack": "Printables — " + cat, "version": 1, "items": items}, open(idx, "w"), ensure_ascii=False, indent=1)
                print("  + %-50s %5.1f ч %4.0f г  %s  (%.0f с)" % (it["name"][:50], rec["seconds"] / 3600, rec["grams"],
                                                                 rec["license"].split(" — ")[0], time.time() - t), flush=True)
            else:
                print("  - %-50s %s" % (it["name"][:50], why), flush=True)
        z = os.path.join(HERE, "out", "PechatC5_printables_%s.zip" % key)
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as f:
            f.write(idx, "index.json")
            for i in items:
                f.write(os.path.join(pack, i["file"]), i["file"])
                f.write(os.path.join(pack, i["thumb"]), i["thumb"])
        print("   пакет %s: %d моделей, %.1f МБ" % (os.path.basename(z), len(items), os.path.getsize(z) / 1e6), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(CATEGORIES))
