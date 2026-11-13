"""
Готовый проект Flash Studio / OrcaSlicer для Flashforge Creator 5 Pro (сопло 0,4):
  стол 1 — внешняя ваза: бордовый PETG + золотой PETG (кант), смена головки только в слоях выреза;
  стол 2 — внутренний сосуд: PETG шампань, одним цветом — без смен головки.
Все три пластика — PETG: свариваются между собой и печатаются при одной температуре стола.

Запуск: python3 bud_vase/flashforge_project.py [путь к resources/profiles OrcaSlicer]
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ffp", os.path.join(HERE, "..", "vase", "flashforge_project.py"))
ffp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ffp)

OUT = os.path.join(HERE, "out")
ffp.FILAMENTS = [
    ("Flashforge PETG Pro @FF C5P", "#7C1D2B"),    # 1 — бордовый
    ("Flashforge PETG Pro @FF C5P", "#D1A24A"),    # 2 — золото
    ("Flashforge PETG Pro @FF C5P", "#CFC4AE"),    # 3 — шампань
]
ffp.PROCESS_OVERRIDES = {
    "wall_loops": "2",                  # стенка 1,6 мм — две линии, без заполнения
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "4",
    "bottom_shell_layers": "4",
    "enable_support": "1",              # только под завитком в вырезе
    "support_type": "tree(auto)",
    "support_threshold_angle": "35",
    "support_on_build_plate_only": "0",
    "brim_type": "no_brim",
    "enable_prime_tower": "1",
    "prime_volume": "15",               # было 40 мм³ на смену
    "prime_tower_width": "20",
}
INNER = {"wall_loops": "2", "bottom_shell_layers": "5", "enable_support": "0"}   # держит воду

if __name__ == "__main__":
    ffp.build(
        [("Ваза «Капля»", [("Бордовый", os.path.join(OUT, "outer_burgundy.stl"), 1),
                           ("Золотой кант", os.path.join(OUT, "outer_gold.stl"), 2)], 1, 1, {}, None),
         ("Внутренний сосуд", os.path.join(OUT, "inner_champagne.stl"), 3, 2, INNER, None)],
        {1: "Ваза — бордовый + золото", 2: "Внутренний сосуд — шампань"},
        os.path.join(OUT, "bud_vase_Creator5Pro_FlashStudio.3mf"), "Ваза Капля — Creator 5 Pro")
