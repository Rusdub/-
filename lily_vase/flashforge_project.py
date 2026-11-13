"""
Готовый проект Flash Studio / OrcaSlicer для Flashforge Creator 5 Pro (сопло 0,4).

  стол 1 — ваза: одна деталь из двух частей (синий PETG + зелёный PLA), печать за один заход
           на двух головках; включено межматериальное «зацепление» (interlocking_beam).
  стол 2 — горшок-вкладыш для растения: дно-«горка» с дренажом, резервуар, трубка уровня воды.
  стол 3 — амулет (отдельно, любой цвет).

Запуск: python3 lily_vase/flashforge_project.py [путь к resources/profiles OrcaSlicer]
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ffp", os.path.join(HERE, "..", "vase", "flashforge_project.py"))
ffp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ffp)

OUT = os.path.join(HERE, "out")
ffp.FILAMENTS = [
    ("Flashforge PETG Pro @FF C5P", "#1C2550"),    # 1 — синий
    ("Flashforge PLA Basic @FF C5P", "#46A35A"),   # 2 — зелёный («золото»)
]
ffp.PROCESS_OVERRIDES = {
    "wall_loops": "2",                  # стенка вазы 2 мм — две линии с каждой стороны
    "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "4",
    "bottom_shell_layers": "4",
    "enable_support": "0",
    "brim_type": "no_brim",
    "interlocking_beam": "1",           # зацепление PLA↔PETG на стыках цветов
}
PLANTER = {"wall_loops": "3", "bottom_shell_layers": "6", "top_shell_layers": "4"}   # стенка 1,3 мм — держит воду
AMULET = {"wall_loops": "2", "sparse_infill_density": "100%"}

if __name__ == "__main__":
    ffp.build(
        [("Ваза «Лилия»", [("Корпус — синий PETG", os.path.join(OUT, "vase_blue_PETG.stl"), 1),
                           ("Ленты, край, фон — зелёный PLA", os.path.join(OUT, "vase_green_PLA.stl"), 2)], 1, 1, {}, None),
         ("Горшок-вкладыш", os.path.join(OUT, "planter.stl"), 2, 2, PLANTER, None),
         ("Амулет", os.path.join(OUT, "amulet.stl"), 2, 3, AMULET, None)],
        {1: "Ваза — синий PETG + зелёный PLA", 2: "Горшок-вкладыш — PLA", 3: "Амулет — любой цвет"},
        os.path.join(OUT, "lily_vase_Creator5Pro_FlashStudio.3mf"), "Ваза Лилия — Creator 5 Pro")
