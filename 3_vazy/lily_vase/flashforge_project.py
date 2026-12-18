"""
Готовый проект Flash Studio / OrcaSlicer для Flashforge Creator 5 Pro (сопло 0,4) — ВСЁ НА ОДНОМ СТОЛЕ:
  ваза (синий PETG + зелёный PLA, за один заход на двух головках) и амулет (зелёный PLA).
Ваза сама держит землю и воду — вкладыш не нужен.

Экономия: черновая башня уменьшена (15 мм³ на смену вместо 40, ширина 20 мм),
защита от подтекания простаивающей головки включена (из профиля Creator 5 Pro).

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
    "wall_loops": "2",                  # стенка 2–2,6 мм: по 2 линии с каждой стороны — герметично
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "4",
    "bottom_shell_layers": "5",         # дно 2 мм — держит воду
    "enable_support": "0",
    "brim_type": "no_brim",
    "interlocking_beam": "1",           # зацепление PLA↔PETG на стыках цветов
    "enable_prime_tower": "1",
    "prime_volume": "15",               # было 40 мм³ на смену — меньше отхода
    "prime_tower_width": "20",
}
AMULET = {"wall_loops": "2", "sparse_infill_density": "100%"}

if __name__ == "__main__":
    ffp.build(
        [("Ваза «Лилия»", [("Корпус — синий PETG", os.path.join(OUT, "vase_blue_PETG.stl"), 1),
                           ("Ленты, край, ниши — зелёный PLA", os.path.join(OUT, "vase_green_PLA.stl"), 2)], 1, 1, {}, (100.0, 128.0)),
         ("Амулет", os.path.join(OUT, "amulet.stl"), 2, 1, AMULET, (215.0, 128.0))],
        {1: "Ваза + амулет — синий PETG и зелёный PLA"},
        os.path.join(OUT, "lily_vase_Creator5Pro_FlashStudio.3mf"), "Ваза Лилия — Creator 5 Pro")
