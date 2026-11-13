"""
Готовый проект Flash Studio / OrcaSlicer для Flashforge Creator 5 Pro (сопло 0,4):
  стол 1 — корпус, синий PETG;  стол 2 — вставка, зелёный PLA;  стол 3 — амулет (отдельно).
На каждом столе один пластик: ни смен головки, ни черновой башни.
Запуск: python3 lily_vase/flashforge_project.py [путь к resources/profiles OrcaSlicer]
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ffp", os.path.join(HERE, "..", "vase", "flashforge_project.py"))
ffp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ffp)

OUT = os.path.join(HERE, "out")
ffp.FILAMENTS = [
    ("Flashforge PETG Pro @FF C5P", "#1F2D5C"),    # 1 — корпус, синий
    ("Flashforge PLA Basic @FF C5P", "#3F9A4F"),   # 2 — вставка и подвеска, зелёный
]
# общие настройки печати (корпус, стол 1)
ffp.PROCESS_OVERRIDES = {
    "wall_loops": "3",
    "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "5",
    "bottom_shell_layers": "4",
    "enable_support": "0",
    "brim_type": "no_brim",
    "enable_prime_tower": "0",
}
LINER = {"wall_loops": "4", "bottom_shell_layers": "6", "top_shell_layers": "5"}   # стенка 1,6 мм — держит воду
PENDANT = {"wall_loops": "2", "sparse_infill_density": "100%"}

if __name__ == "__main__":
    ffp.build([("Корпус — синий PETG", os.path.join(OUT, "corpus_blue_PETG.stl"), 1, 1, {}, None),
               ("Вставка — зелёный PLA", os.path.join(OUT, "liner_green_PLA.stl"), 2, 2, LINER, None),
               ("Амулет — PLA, любой цвет", os.path.join(OUT, "amulet_green_PLA.stl"), 2, 3, PENDANT, None)],
              {1: "Корпус — синий PETG", 2: "Вставка — зелёный PLA", 3: "Амулет — отдельно, любой цвет"},
              os.path.join(OUT, "lily_vase_Creator5Pro_FlashStudio.3mf"), "Ваза Лилия — Creator 5 Pro")
