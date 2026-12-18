package app.c5print;
import java.io.File;
import java.util.*;
public class EditTest {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }
  public static void main(String[] a) throws Exception {
    List<MeshIO.Mesh> ms = MeshIO.read(new File(a[0]), "relief.3mf");
    Item it = new Item(); it.parts.addAll(ms); it.plan = ColorPlan.build(ms); it.measure(); it.x = 128; it.y = 128;
    final int RED = 0xFFCC2222, BROWN = 0xFF4D2415;
    PaintEditor ed = new PaintEditor(it, 0xFFFFFFFF);
    // вид спереди: экран 800×800, 6 пикселей на мм; глубина — к зрителю (−y)
    PaintEditor.Projector front = (x, y, z, o) -> { o[0] = (float) ((x - 128) * 6 + 400); o[1] = (float) (700 - z * 6); o[2] = (float) (-(y - 128)); };
    ed.view(front, 800, 800);
    MeshIO.Mesh m = ms.get(0);
    // точка на ленте спереди: θ = −90° (перед), z = 40 + 15·sin(−90°) = 25
    float bx = 400, by = (float) (700 - 25 * 6);
    ed.begin();
    int n = ed.wand(bx, by, RED, true);
    int red = 0; for (int c : m.tc) if (c == RED) red++;
    System.out.println("    палочка по рельефу: перекрашено " + n + " (лента — 17280 треугольников)");
    check(n > 12000 && n < 19000, "палочка по рельефу берёт всю ленту по кругу, без фона");
    ed.begin();
    int nb = ed.brush(400, 300, 30, 0xFF00AA00);
    int back = 0; for (int t = 0; t < m.tris(); t++) if (m.tc[t] == 0xFF00AA00) { double y = 0; for (int q = 0; q < 3; q++) y += m.v[m.t[t * 3 + q] * 3 + 1]; if (y / 3 > 128) back++; }
    check(nb > 50 && back == 0, "кисть красит только видимую сторону: " + nb + " треуг., сзади " + back);
    ed.begin();
    int nl = ed.lasso(new float[]{300, 100, 500, 100, 500, 200, 300, 200}, BROWN);
    check(nl > 100, "контур перекрасил область: " + nl);
    // копия при правке: снимок до кисти остаётся прежним (на нём держится история ↶ ↷)
    int[] beforeBrush = m.tc;
    ed.begin(); ed.brush(400, 300, 30, 0xFF0000EE);
    int greenOld = 0; for (int c : beforeBrush) if (c == 0xFF0000EE) greenOld++;
    check(beforeBrush != m.tc && greenOld == 0, "старый снимок цветов не тронут — отмена вернёт его");
    it.plan = ColorPlan.build(it.parts); it.recolorPreview();
    check(it.plan.groups.size() >= 2, "показ обновлён без пересчёта сетки, цветов: " + it.plan.groups.size());
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
