"""
Готовый проект для Flashforge Creator 5 Pro (сопло 0,4) и Flash Studio / OrcaSlicer.

Собирает 3MF-проект в формате Bambu/Orca:
  * стол 1 — ваза: ASA, 0,20 мм, 4 стенки, гироид 10 %, без поддержек, кайма 5 мм;
  * стол 2 — козёл: PLA (цвет — любой), 0,12 мм, 100 %, древовидные поддержки, кайма 3 мм.

Настройки берутся из системных профилей OrcaSlicer для Creator 5 Pro
(resources/profiles/Flashforge + OrcaFilamentLibrary) с раскрытым наследованием.
В проект пишутся имена системных профилей и список изменённых ключей
(different_settings_to_system): если в слайсере есть профили с такими именами,
неизменённые параметры он берёт из своих профилей, иначе — из значений в файле.

Запуск:  python3 vase/flashforge_project.py [путь к resources/profiles OrcaSlicer]
"""
import json
import math
import os
import sys
import uuid
import zipfile

import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PROFILES = sys.argv[1] if len(sys.argv) > 1 else "/home/user/softfever/orcaslicer/resources/profiles"

PRINTER = "Flashforge Creator 5 Pro 0.4 nozzle"
PROCESS = "0.20mm Standard @FF C5"
FILAMENTS = [  # (профиль, цвет в проекте)
    ("Flashforge ASA Basic @FF C5P", "#C4643F"),   # 1 — ваза (ASA держит тепло курильницы)
    ("Flashforge PLA Basic @FF C5P", "#EADCC4"),   # 2 — козёл, цвет выберите в слайсере
]

# изменения относительно системного профиля печати (для вазы, стол 1)
PROCESS_OVERRIDES = {
    "wall_loops": "4",
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "5",
    "bottom_shell_layers": "5",
    "enable_support": "0",
    "brim_type": "outer_only",
    "brim_width": "5",
    "enable_prime_tower": "0",     # на каждом столе один пластик — башня не нужна
}
# настройки объекта «Козёл» (стол 2)
GOAT_OVERRIDES = {
    "layer_height": "0.12",
    "wall_loops": "2",
    "sparse_infill_density": "100%",
    "enable_support": "1",
    "support_type": "tree(auto)",
    "support_on_build_plate_only": "1",
    "brim_type": "outer_only",
    "brim_width": "3",
}

META_KEYS = {"type", "name", "inherits", "from", "instantiation", "setting_id", "renamed_from", "description",
             "compatible_printers", "compatible_printers_condition", "compatible_prints",
             "compatible_prints_condition", "filament_id", "version", "is_custom_defined"}


def load_index():
    idx = {}
    for d in ("Flashforge", "OrcaFilamentLibrary"):
        for dp, _, fs in os.walk(os.path.join(PROFILES, d)):
            for f in fs:
                if f.endswith(".json"):
                    try:
                        j = json.load(open(os.path.join(dp, f), encoding="utf-8"))
                    except Exception:
                        continue
                    if "name" in j:
                        idx.setdefault(j["name"], os.path.join(dp, f))
    return idx


def resolve(idx, name):
    j = json.load(open(idx[name], encoding="utf-8"))
    base = resolve(idx, j["inherits"]) if j.get("inherits") else {}
    base.update(j)
    return base


def vendor_version():
    return json.load(open(os.path.join(PROFILES, "Flashforge.json"), encoding="utf-8")).get("version", "")


def build_project_settings(idx):
    machine = resolve(idx, PRINTER)
    process = resolve(idx, PROCESS)
    fils = [resolve(idx, n) for n, _ in FILAMENTS]

    cfg = {}
    for src in (machine, process):
        for k, v in src.items():
            if k not in META_KEYS:
                cfg[k] = v
    fil_keys = sorted(set().union(*[set(f) for f in fils]) - META_KEYS)
    for k in fil_keys:
        vals = []
        for f in fils:
            v = f.get(k)
            if v is None:                       # ключа нет у этого пластика — берём у другого
                v = next(ff[k] for ff in fils if k in ff)
            vals.append(v[0] if isinstance(v, list) else v)
        cfg[k] = vals
    cfg.update(PROCESS_OVERRIDES)

    cfg["filament_colour"] = [c for _, c in FILAMENTS]
    cfg["filament_settings_id"] = [n for n, _ in FILAMENTS]
    cfg["filament_ids"] = [f.get("filament_id", "") for f in fils]
    cfg["filament_map"] = [str(i + 1) for i in range(len(FILAMENTS))]
    cfg["print_settings_id"] = PROCESS
    cfg["printer_settings_id"] = PRINTER
    cfg["printer_model"] = machine.get("printer_model", "Flashforge Creator 5 Pro")
    cfg["printer_technology"] = "FFF"
    cfg["curr_bed_type"] = "Textured PEI Plate"   # штатная пластина; с «Cool Plate» PETG не нарезается (стол 0 °C)
    # [печать, пластик 1, пластик 2, принтер] — какие ключи изменены относительно системных профилей
    cfg["different_settings_to_system"] = [";".join(sorted(PROCESS_OVERRIDES))] + [""] * len(FILAMENTS) + [""]
    cfg["inherits_group"] = [""] * (len(FILAMENTS) + 2)
    cfg["name"] = "project_settings"
    cfg["from"] = "project"
    cfg["version"] = vendor_version()
    return cfg, machine


def load_meshes(paths):
    """Загружает STL и сдвигает их ОБЩИМ смещением: центр по XY, низ на z = 0."""
    ms = [trimesh.load(p, process=True) for p in paths]
    lo = np.min([m.bounds[0] for m in ms], 0)
    hi = np.max([m.bounds[1] for m in ms], 0)
    off = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
    for m in ms:
        m.vertices -= off
    return ms


def objects_xml(meshes, start_id):
    """Один файл объекта: сетки с id start_id.. (части одного объекта).
    Номера сеток должны быть уникальны по ВСЕМУ проекту — иначе Flash Studio/Orca
    подставляет во все объекты первую сетку."""
    objs = []
    for k, m in enumerate(meshes, start=start_id):
        vs = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in m.vertices)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
        objs.append(f'  <object id="{k}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh><vertices>{vs}</vertices>'
                    f'<triangles>{ts}</triangles></mesh>\n  </object>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n'
            ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n' + "\n".join(objs) +
            '\n </resources>\n <build/>\n</model>\n')


def build(parts, plate_names, out_name, title, plate_meta=None):
    """parts: [(имя, stl | [(имя части, stl, филамент), …], филамент, стол, настройки объекта, (x, y) или None)]
    plate_meta: {стол: {ключ: значение}} — например {"spiral_mode": "true"}"""
    plate_meta = plate_meta or {}
    idx = load_index()
    cfg, machine = build_project_settings(idx)
    bed_w = float(machine["printable_area"][1].split("x")[0])
    bed_d = float(machine["printable_area"][2].split("x")[1])
    stride = bed_w * 1.2                   # шаг столов в Orca (зазор 1/5 ширины стола)

    files, objs_main, items, cfg_objs, plates, assemble, rels = {}, [], [], [], {}, [], []
    next_id = 1                                         # сквозная нумерация сеток по проекту
    for i, (name, stl, ext, plate, overrides, pos) in enumerate(parts):
        subs = stl if isinstance(stl, list) else [(name, stl, ext)]
        first = next_id
        next_id += len(subs)
        sub_path = f"/3D/Objects/object_{i + 1}.model"
        meshes = load_meshes([sp for _, sp, _ in subs])
        files[sub_path[1:]] = objects_xml(meshes, first)
        rels.append(sub_path)
        comps = "".join(f'    <component p:path="{sub_path}" objectid="{k}" p:UUID="{uuid.uuid4()}" '
                        f'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n' for k in range(first, first + len(subs)))
        obj_id = next_id                                # id объекта-сборки — тоже уникальный
        next_id += 1
        objs_main.append(f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
                         f'{comps}   </components>\n  </object>')
        px, py = pos if pos else (bed_w / 2, bed_d / 2)
        # столы в Orca идут сеткой: столбцов = ceil(√n) (как compute_colum_count), шаг — стол × 1,2
        n_pl = max(p[3] for p in parts)
        cols = int(round(math.sqrt(n_pl)))
        if math.sqrt(n_pl) > cols:
            cols += 1
        row, col = (plate - 1) // cols, (plate - 1) % cols
        tx = col * stride + px
        ty = -row * bed_d * 1.2 + py
        tr = f"1 0 0 0 1 0 0 0 1 {tx:.3f} {ty:.3f} 0"
        items.append(f'  <item objectid="{obj_id}" p:UUID="{uuid.uuid4()}" transform="{tr}" printable="1"/>')
        meta = [f'    <metadata key="name" value="{name}"/>', f'    <metadata key="extruder" value="{ext}"/>']
        meta += [f'    <metadata key="{k}" value="{v}"/>' for k, v in overrides.items()]
        part_xml = "".join(f'    <part id="{k}" subtype="normal_part">\n'
                           f'      <metadata key="name" value="{sn}"/>\n'
                           f'      <metadata key="extruder" value="{se}"/>\n'
                           f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                           f'      <mesh_stat edges_fixed="0" degenerate_facets="0" facets_reversed="0" backwards_edges="0"/>\n'
                           f'    </part>\n' for k, (sn, _, se) in enumerate(subs, start=first))
        cfg_objs.append(f'  <object id="{obj_id}">\n' + "\n".join(meta) + "\n" + part_xml + '  </object>')
        plates.setdefault(plate, []).append((obj_id, 1000 + i))
        assemble.append(f'   <assemble_item object_id="{obj_id}" instance_id="0" transform="{tr}" offset="0 0 0"/>')

    plate_xml = []
    for p, insts in sorted(plates.items()):
        s = (f'  <plate>\n    <metadata key="plater_id" value="{p}"/>\n'
             f'    <metadata key="plater_name" value="{plate_names[p]}"/>\n    <metadata key="locked" value="false"/>\n')
        s += "".join(f'    <metadata key="{k}" value="{v}"/>\n' for k, v in plate_meta.get(p, {}).items())
        for obj_id, ident in insts:
            s += (f'    <model_instance>\n      <metadata key="object_id" value="{obj_id}"/>\n'
                  f'      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="{ident}"/>\n'
                  f'    </model_instance>\n')
        plate_xml.append(s + '  </plate>')

    main_model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                  '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                  'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
                  'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n'
                  ' <metadata name="Application">BambuStudio-02.03.01.51</metadata>\n'
                  ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                  f' <metadata name="Title">{title}</metadata>\n'
                  ' <metadata name="Designer"></metadata>\n'
                  ' <resources>\n' + "\n".join(objs_main) + '\n </resources>\n'
                  f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(items) + '\n </build>\n</model>\n')
    model_settings = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(cfg_objs) + "\n" +
                      "\n".join(plate_xml) + '\n  <assemble>\n' + "\n".join(assemble) + '\n  </assemble>\n</config>\n')
    ctypes = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
              ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
              ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
              ' <Default Extension="png" ContentType="image/png"/>\n'
              ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
    root_rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
                 ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
                 '</Relationships>\n')
    model_rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n' +
                  "".join(f' <Relationship Target="{r}" Id="rel-{k + 1}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
                          for k, r in enumerate(rels)) + '</Relationships>\n')

    out = out_name
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ctypes)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("3D/3dmodel.model", main_model)
        z.writestr("3D/_rels/3dmodel.model.rels", model_rels)
        for p, x in files.items():
            z.writestr(p, x)
        z.writestr("Metadata/project_settings.config", json.dumps(cfg, ensure_ascii=False, indent=4))
        z.writestr("Metadata/model_settings.config", model_settings)
    print("готово:", out)
    print("  принтер:", PRINTER, "| печать:", PROCESS, "| пластики:", [n for n, _ in FILAMENTS])
    print("  ключей в project_settings:", len(cfg))


def main():
    build([("Ваза", os.path.join(OUT, "vase.stl"), 1, 1, {}, None),
           ("Козёл", os.path.join(OUT, "goat.stl"), 2, 2, GOAT_OVERRIDES, None)],
          {1: "Ваза — ASA", 2: "Козёл — PLA, любой цвет"},
          os.path.join(OUT, "goat_vase_Creator5Pro_FlashStudio.3mf"), "Ваза Козёл на скале — Creator 5 Pro")


if __name__ == "__main__":
    main()
