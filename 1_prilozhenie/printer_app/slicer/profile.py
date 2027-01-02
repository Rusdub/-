"""
Профиль нарезки Creator 5 Pro для CuraEngine: вычисляет все формулы настроек Cura (fdmprinter.def.json)
с нашими значениями и пишет «плоские» JSON, которые движок читает как есть.

Значения взяты из официальных профилей Flashforge (OrcaSlicer): «0.20mm Standard @FF C5», «Flashforge Creator 5 Pro 0.4 nozzle»,
материалы «@FF C5P». Скорости ограничены объёмным расходом материала (мм³/с), как во Flash Studio.

  python3 slicer/profile.py out_dir [--layer 0.2] [--mat PETG,PLA,PETG,PETG] [--infill 15] [--support tree|none] ...
"""
import argparse
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))

START = """;start_gcode
M140 S{material_bed_temperature_layer_0}
M106 P101 S0
M106 P2 S0
M106 S0
M106 P3 S0
M104 S{material_print_temperature_layer_0, initial_extruder_nr} T{initial_extruder_nr}
G90
M83
G1 Z5 F2400
T{initial_extruder_nr}
M190 S{material_bed_temperature_layer_0}
M109 S{material_print_temperature_layer_0, initial_extruder_nr} T{initial_extruder_nr}
G1 X256 Y0 Z0.2 F6000
G1 E5 F250
G1 X216 E10 F250
SET_PRESSURE_ADVANCE ADVANCE={pa}
;start_gcode end"""

END = """;end_gcode
M83
G1 X150 Y150 E-1.2 F12000
M104 S0 T0
M104 S0 T1
M104 S0 T2
M104 S0 T3
M140 S0
M106 S0
M106 P101 S0
M106 P2 S0"""

MACHINE = {
    "machine_name": "Flashforge Creator 5 Pro", "machine_width": 256, "machine_depth": 256, "machine_height": 250,
    "machine_heated_bed": True, "machine_heated_build_volume": False, "machine_center_is_zero": False, "machine_extruder_count": 4,
    "machine_nozzle_size": 0.4, "machine_gcode_flavor": "RepRap (Marlin/Sprinter)", "relative_extrusion": True,
    "machine_start_gcode": START, "machine_end_gcode": END, "material_diameter": 1.75,
    "machine_max_feedrate_x": 600, "machine_max_feedrate_y": 600, "machine_max_acceleration_x": 20000, "machine_max_acceleration_y": 20000,
    "acceleration_enabled": True, "acceleration_print": 10000, "acceleration_wall_0": 5000, "acceleration_wall_x": 10000, "acceleration_travel": 10000,
    "acceleration_layer_0": 500, "acceleration_topbottom": 2000, "jerk_enabled": False,
    "retraction_amount": 0.8, "retraction_speed": 30, "retraction_hop_enabled": True, "retraction_hop": 0.4, "retraction_combing": "noskin",
    "switch_extruder_retraction_amount": 3, "machine_use_extruder_offset_to_offset_coords": False,
    "speed_travel": 500, "speed_layer_0": 50, "speed_print_layer_0": 50, "speed_travel_layer_0": 150, "speed_support": 150,
    "line_width": 0.42, "wall_line_width_0": 0.42, "wall_line_width_x": 0.45, "infill_line_width": 0.45, "initial_layer_line_width_factor": 119,
    "layer_height_0": 0.25, "wall_line_count": 2, "top_thickness": 1.0, "bottom_layers": 3, "infill_pattern": "grid", "infill_sparse_density": 15,
    "z_seam_type": "back", "support_type": "everywhere", "support_structure": "tree", "support_angle": 60, "brim_width": 5,
    "adhesion_type": "skirt", "skirt_line_count": 1, "prime_tower_size": 20, "prime_tower_min_volume": 15, "prime_tower_mode": "interleaved",
    "cool_min_layer_time": 8, "material_flow": 100, "wall_transition_length": 0.4,
    "meshfix_maximum_resolution": 0.25, "meshfix_maximum_deviation": 0.025,
    "material_bed_temp_prepend": False, "material_print_temp_prepend": False, "material_bed_temp_wait": False, "material_print_temp_wait": False,
}

# материал: температуры, стол (текстурная PEI), вентилятор, расход
MATERIALS = {
    "PETG": dict(pa=0.0325, t=235, t0=240, bed=85, bed0=85, fan_min=40, fan_max=70, fan_layer=3, flow=15, density=1.27, flowpct=98, min_time=8, min_speed=15),
    "PLA": dict(pa=0.025, t=210, t0=205, bed=60, bed0=55, fan_min=70, fan_max=100, fan_layer=1, flow=18, density=1.24, flowpct=100, min_time=8, min_speed=20),
    "ABS": dict(pa=0.03, t=260, t0=260, bed=100, bed0=100, fan_min=10, fan_max=30, fan_layer=3, flow=16, density=1.04, flowpct=100, min_time=8, min_speed=20),
    "ASA": dict(pa=0.03, t=260, t0=260, bed=100, bed0=100, fan_min=10, fan_max=30, fan_layer=3, flow=16, density=1.07, flowpct=100, min_time=8, min_speed=20),
    "TPU": dict(pa=0.06, t=230, t0=230, bed=55, bed0=55, fan_min=50, fan_max=80, fan_layer=1, flow=4, density=1.21, flowpct=100, min_time=10, min_speed=10),
}
BASE_SPEED = {"speed_wall_0": 200, "speed_wall_x": 300, "speed_infill": 270, "speed_topbottom": 200, "speed_print": 250}


def material_settings(name, layer):
    m = MATERIALS[name]
    s = {"material_type": name, "material_print_temperature": m["t"], "material_print_temperature_layer_0": m["t0"],
         "material_initial_print_temperature": m["t"], "material_final_print_temperature": m["t"], "default_material_print_temperature": m["t"],
         "material_bed_temperature": m["bed"], "material_bed_temperature_layer_0": m["bed0"],
         "cool_fan_speed_min": m["fan_min"], "cool_fan_speed_max": m["fan_max"], "cool_fan_speed": m["fan_min"], "cool_fan_full_layer": m["fan_layer"] + 1,
         "cool_min_layer_time": m["min_time"], "cool_min_speed": m["min_speed"], "material_flow": m["flowpct"], "material_density": m["density"]}
    # скорость не выше объёмного расхода материала: v = расход / (ширина линии × высота слоя)
    for k, v in BASE_SPEED.items():
        lw = 0.42 if k == "speed_wall_0" else 0.45
        s[k] = round(min(v, m["flow"] / (lw * layer)))
    return s


class Defs:
    def __init__(self):
        self.d = {}
        for f in ("fdmprinter.def.json", "fdmextruder.def.json"):
            j = json.load(open(os.path.join(HERE, "defs", f)))
            self._walk(j["settings"])

    def _walk(self, node):
        for k, v in node.items():
            if "type" in v and v["type"] != "category":
                self.d.setdefault(k, v)
            if "children" in v:
                self._walk(v["children"])


class Stack:
    """Вычисление значения настройки в глобальном стеке (ext=None) или в стеке экструдера ext."""

    def __init__(self, defs, glob, ext):
        self.defs, self.glob, self.ext = defs, glob, ext       # glob — переопределения, ext — {номер: переопределения}
        self.cache = {}

    def value(self, key, e=None):
        ck = (key, e)
        if ck in self.cache:
            return self.cache[ck]
        self.cache[ck] = None                                  # защита от зацикливания
        d = self.defs.d.get(key)
        if d is None:
            return None
        per = d.get("settable_per_extruder", False)
        if e is not None and per and key in self.ext.get(e, {}):
            v = self.ext[e][key]
        elif key in self.glob:
            v = self.glob[key]
        elif "value" in d:
            try:
                v = self.eval(d["value"], e if per else e)
            except Exception:
                v = d.get("default_value")
        else:
            v = d.get("default_value")
        v = self.coerce(d, v)
        self.cache[ck] = v
        return v

    @staticmethod
    def coerce(d, v):
        t = d.get("type")
        try:
            if t == "float":
                return float(v)
            if t == "int":
                return int(round(float(v)))
            if t == "bool":
                return v if isinstance(v, bool) else str(v).lower() == "true"
        except Exception:
            return d.get("default_value")
        return v

    def eval(self, expr, e):
        st = self
        n = st.value("machine_extruder_count") if expr.find("machine_extruder_count") < 0 else None

        class Env(dict):
            def __missing__(self, k):
                if k in st.defs.d:
                    return st.value(k, e)
                raise KeyError(k)
        env = Env()
        count = int(self.glob.get("machine_extruder_count", 1))
        used = sorted(self.ext.keys()) or [0]
        env.update({
            "math": math, "max": max, "min": min, "round": round, "int": int, "float": float, "abs": abs, "len": len, "sum": sum,
            "any": any, "all": all, "map": map, "str": str, "bool": bool, "list": list, "True": True, "False": False, "None": None,
            "extruderValue": lambda ex, k: st.value(k, int(ex) if int(ex) >= 0 else 0),
            "extruderValues": lambda k: [st.value(k, i) for i in used],
            "resolveOrValue": lambda k: st.resolve(k),
            "defaultExtruderPosition": lambda: str(used[0]),
            "anyExtruderWithMaterial": lambda k: any(st.value(k, i) for i in used),
            "anyExtruderNrWithOrDefault": lambda k: st.value(k),
            "valueFromContainer": lambda *a: None,
        })
        return eval(expr, {"__builtins__": {}}, env)

    def resolve(self, key):
        d = self.defs.d.get(key, {})
        if "resolve" in d:
            try:
                return self.coerce(d, self.eval(d["resolve"], None))
            except Exception:
                pass
        return self.value(key)


def build(opts):
    layer = float(opts.get("layer", 0.2))
    mats = opts.get("mats", ["PETG"])
    glob = dict(MACHINE)
    glob["layer_height"] = layer
    glob["infill_sparse_density"] = float(opts.get("infill", 15))
    if opts.get("infill_pattern"):
        glob["infill_pattern"] = opts["infill_pattern"]
    glob["wall_line_count"] = int(opts.get("walls", 2))
    sup = opts.get("support", "tree")
    glob["support_enable"] = sup != "none"
    glob["support_structure"] = "tree" if sup == "tree" else "normal"
    glob["adhesion_type"] = opts.get("adhesion", "skirt")
    if opts.get("spiral"):
        glob.update({"magic_spiralize": True, "wall_line_count": 1, "top_layers": 0, "infill_sparse_density": 0, "support_enable": False,
                     "bottom_layers": 4, "adhesion_type": "skirt" if opts.get("adhesion", "skirt") == "skirt" else opts.get("adhesion")})
    used = list(range(len(mats)))
    glob["machine_extruder_count"] = 4
    glob["extruders_enabled_count"] = len(set(opts.get("used", [0])))
    glob["prime_tower_enable"] = len(set(opts.get("used", [0]))) > 1
    ext = {}
    for i, m in enumerate(mats):
        ext[i] = material_settings(m, layer)
        ext[i]["extruder_nr"] = i
        ext[i]["machine_nozzle_size"] = 0.4
        ext[i]["machine_extruder_start_code"] = "SET_PRESSURE_ADVANCE ADVANCE=%s" % MATERIALS[m]["pa"]
        ext[i]["machine_extruder_end_code"] = ""
    for k in ("material_print_temperature", "material_print_temperature_layer_0", "material_bed_temperature", "material_bed_temperature_layer_0"):
        glob[k] = ext[0][k] if k in ext[0] else glob.get(k)
    glob.update({k: v for k, v in ext[0].items() if k.startswith("speed_")})
    stack = Stack(Defs(), glob, ext)
    gl = {k: stack.value(k) for k in stack.defs.d}
    # подстановка {настройка} и {настройка, экструдер} в стартовый/конечный код — в Cura это делает оболочка, не движок
    import re
    first = min(opts.get("used", [0]))

    def sub(text):
        def rep(m):
            k = m.group(1).strip()
            e = m.group(2)
            if k == "initial_extruder_nr":
                return str(first)
            if k == "pa":
                return str(MATERIALS[mats[first]]["pa"])
            e = first if e is not None and e.strip() == "initial_extruder_nr" else (int(e) if e is not None else None)
            v = stack.value(k, e if e is not None else first)
            if isinstance(v, float) and v.is_integer():
                v = int(v)
            return str(v)
        return re.sub(r"\{([a-z_0-9]+)(?:,\s*([a-z_0-9]+))?\}", rep, text)
    gl["machine_start_gcode"] = sub(gl["machine_start_gcode"])
    gl["machine_end_gcode"] = sub(gl["machine_end_gcode"])
    exts = []
    for i in used:
        exts.append({k: stack.value(k, i) for k, d in stack.defs.d.items() if d.get("settable_per_extruder")})
    return gl, exts


def write(out, gl, exts):
    os.makedirs(out, exist_ok=True)

    def dump(path, s):
        json.dump({"settings": {k: {"default_value": v} for k, v in s.items() if v is not None}}, open(path, "w"), ensure_ascii=False)
    dump(os.path.join(out, "global.json"), gl)
    for i, e in enumerate(exts):
        dump(os.path.join(out, "e%d.json" % i), e)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--layer", default="0.2")
    ap.add_argument("--mat", default="PETG")
    ap.add_argument("--infill", default="15")
    ap.add_argument("--support", default="none")
    ap.add_argument("--adhesion", default="skirt")
    ap.add_argument("--spiral", action="store_true")
    a = ap.parse_args()
    gl, exts = build({"layer": a.layer, "mats": a.mat.split(","), "infill": a.infill, "support": a.support, "adhesion": a.adhesion, "spiral": a.spiral})
    write(a.out, gl, exts)
    print("настроек: глобальных %d, на экструдер %d" % (len(gl), len(exts[0])))
    for k in ("layer_height", "infill_line_distance", "top_layers", "bottom_layers", "speed_wall_0", "speed_infill", "material_print_temperature",
              "support_enable", "magic_spiralize", "cool_fan_speed_max", "skirt_brim_line_width"):
        print("  ", k, gl.get(k), exts[0].get(k))
