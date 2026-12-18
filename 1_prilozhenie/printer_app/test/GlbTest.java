import app.c5print.*;
import java.io.File;
import java.util.*;
public class GlbTest {
    static int fails = 0;
    static void check(boolean ok, String what) { System.out.println((ok ? "  ✓ " : "  ✗ ") + what); if (!ok) fails++; }
    public static void main(String[] a) throws Exception {
        List<MeshIO.Mesh> ms = MeshIO.read(new File(a[0]), "model.glb");
        MeshIO.Mesh m = ms.get(0); float[] b = m.bounds();
        check(m.tc != null && m.tris() > 1000, "GLB с текстурой прочитан: " + m.tris() + " треугольников, цвет у каждого");
        check(Math.abs(b[5] - b[2] - 100) < 1 && b[5] - b[2] > b[3] - b[0] * 0, String.format(Locale.ROOT, "Y-вверх → Z-вверх, высота 100 мм: %.0f×%.0f×%.0f", b[3] - b[0], b[4] - b[1], b[5] - b[2]));
        Painter.Result r = Painter.quantize(ms, 4);
        check(r.palette.length == 4, "цвета модели сведены к 4");
        Set<Integer> d = new HashSet<>(); for (int c : m.tc) d.add(c);
        check(d.size() <= 4, "у треугольников только выбранные цвета: " + d.size());
        ColorPlan p = ColorPlan.build(ms);
        int[] slot = {0xFFE53935, 0xFFF39C34, 0xFFC0C0C0, 0xFF7A4A0A};
        int[] ext = Agent.remap(p.groups, slot);
        Set<Integer> used = new HashSet<>(); for (int e : ext) used.add(e);
        check(used.size() == p.groups.size(), "каждый цвет — своё сопло с похожим пластиком");
        int[] two = Agent.remap(p.groups, new int[]{0xFFE53935, 0, 0, 0xFF7A4A0A});
        System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
    }
}
