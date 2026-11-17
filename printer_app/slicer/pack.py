"""
Пакет профилей для телефона: базовые настройки по высоте слоя, материалы по экструдерам и «поправки» переключателей.
Телефон складывает: база(слой) → заполнение → стенки → поддержки → кайма → цвета → ваза, плюс файл экструдера (слой, материал).
Проверка: случайные сочетания складываются и сравниваются с полным расчётом формул Cura.

  python3 slicer/pack.py out/pack.json [--verify 60]
"""
import itertools
import json
import random
import sys

import profile as P

LAYERS = ["0.12", "0.16", "0.2", "0.28"]
MATS = list(P.MATERIALS)
INFILL = [0, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100]
PATTERNS = ["grid", "gyroid", "lines", "triangles", "cubic", "zigzag"]
WALLS = [1, 2, 3, 4, 5]
SUPPORT = ["none", "tree", "normal"]
ADHESION = ["skirt", "brim", "none"]
BASE = {"infill": 15, "infill_pattern": "grid", "walls": 2, "support": "none", "adhesion": "skirt", "spiral": False, "mats": ["PETG"], "used": [0]}
SKIP = {"machine_start_gcode", "machine_end_gcode"}


def full(layer, **kw):
    o = dict(BASE, layer=float(layer))
    o.update(kw)
    return P.build(o)


def delta(a, b):
    return {k: v for k, v in b.items() if a.get(k) != v and k not in SKIP}


def make():
    pack = {"version": 1, "layers": LAYERS, "materials": MATS, "base": {}, "ext": {}, "delta": {},
            "start": P.START, "end": P.END, "pa": {m: P.MATERIALS[m]["pa"] for m in MATS}}
    for L in LAYERS:
        g0, e0 = full(L)
        pack["base"][L] = {k: v for k, v in g0.items() if k not in SKIP and v is not None}
        pack["ext"][L] = {}
        pack["matg"] = pack.get("matg", {})
        pack["matg"][L] = {}
        for m in MATS:
            g, e = full(L, mats=[m])
            pack["ext"][L][m] = {k: v for k, v in e[0].items() if v is not None and k not in ("extruder_nr",)}
            pack["matg"][L][m] = delta(g0, g)                 # глобальные настройки от материала первой головки (стол и т.п.)
        d = {}
        for pat in PATTERNS:
            for inf in INFILL:
                d["infill:%s:%d" % (pat, inf)] = delta(g0, full(L, infill=inf, infill_pattern=pat)[0])
        for w in WALLS:
            d["walls:%d" % w] = delta(g0, full(L, walls=w)[0])
        for s in SUPPORT:
            d["support:%s" % s] = delta(g0, full(L, support=s)[0])
        for a in ADHESION:
            d["adhesion:%s" % a] = delta(g0, full(L, adhesion=a)[0])
        for n in (2, 3, 4):
            for a in ADHESION:                                # место черновой башни зависит от каймы
                ga = full(L, adhesion=a)[0]
                d["multi:%d:%s" % (n, a)] = delta(ga, full(L, adhesion=a, mats=["PETG"] * 4, used=list(range(n)))[0])
        # «ваза» отменяет то, что включили другие переключатели: берём все настройки, которые она меняет в разных сочетаниях
        sp = full(L, spiral=True)[0]
        keys = set()
        for ctx in ({}, {"support": "tree"}, {"support": "normal"}, {"walls": 4}, {"infill": 50, "infill_pattern": "cubic"},
                    {"infill": 100}, {"adhesion": "brim"}, {"infill": 0, "infill_pattern": "gyroid"}):
            keys |= set(delta(full(L, **ctx)[0], full(L, spiral=True, **ctx)[0]))
        d["spiral"] = {k: sp[k] for k in keys if sp.get(k) is not None}
        pack["delta"][L] = d
    return pack


def compose(pack, L, infill, pattern, walls, support, adhesion, used, spiral, first_mat="PETG"):
    g = dict(pack["base"][L])
    g.update(pack["matg"][L][first_mat])
    keys = ["infill:%s:%d" % (pattern, infill), "walls:%d" % walls, "support:%s" % support, "adhesion:%s" % adhesion]
    if len(used) > 1:
        keys.append("multi:%d:%s" % (len(used), adhesion))
    if spiral:
        keys.append("spiral")
    for k in keys:
        g.update(pack["delta"][L][k])
    return g


if __name__ == "__main__":
    out = sys.argv[1]
    pk = make()
    json.dump(pk, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
    import os
    print("пакет: %.0f КБ" % (os.path.getsize(out) / 1024))
    n = int(sys.argv[sys.argv.index("--verify") + 1]) if "--verify" in sys.argv else 0
    random.seed(1)
    bad = {}
    for _ in range(n):
        L = random.choice(LAYERS); inf = random.choice(INFILL); pat = random.choice(PATTERNS); w = random.choice(WALLS)
        s = random.choice(SUPPORT); a = random.choice(ADHESION); sp = random.random() < 0.2; nu = random.choice([1, 1, 2, 3])
        mats = ["PETG"] * 4
        ref, _ = full(L, infill=inf, infill_pattern=pat, walls=w, support=s, adhesion=a, spiral=sp, mats=mats, used=list(range(nu)))
        got = compose(pk, L, inf, pat, w, s, a, list(range(nu)), sp)
        for k, v in ref.items():
            if k in SKIP or v is None:
                continue
            if got.get(k) != v and not (isinstance(v, float) and isinstance(got.get(k), float) and abs(v - got[k]) < 1e-6):
                bad.setdefault(k, []).append((L, inf, pat, w, s, a, sp, nu, got.get(k), v))
    print("проверено сочетаний: %d, расхождений по настройкам: %d" % (n, len(bad)))
    for k, v in list(bad.items())[:15]:
        print("  ", k, len(v), v[0])
