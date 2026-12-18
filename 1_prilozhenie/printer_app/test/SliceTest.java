import app.c5print.*;
import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
import java.util.*;

public class SliceTest {
    static int fails = 0;
    static void check(boolean ok, String what) { System.out.println((ok ? "  ✓ " : "  ✗ ") + what); if (!ok) fails++; }

    public static void main(String[] a) throws Exception {
        File engine = new File(a[0]);
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
        File work = Files.createTempDirectory("slice").toFile();

        // 1. STL, одна головка
        List<MeshIO.Mesh> ms = MeshIO.read(new File(a[1]), "mini");
        check(ms.size() == 1 && ms.get(0).tris() > 100, "STL прочитан: " + ms.get(0).tris() + " треугольников");
        check(SliceJob.arrange(ms, 5), "раскладка на столе");
        float[] b = ms.get(0).bounds();
        check(b[0] > 0 && b[3] < 256 && Math.abs(b[2]) < 1e-3, String.format("модель на столе: x %.0f..%.0f, низ z=%.2f", b[0], b[3], b[2]));
        SliceJob.Options o = new SliceJob.Options();
        List<SliceJob.Part> parts = new ArrayList<>();
        parts.add(new SliceJob.Part(ms.get(0), 0));
        int[] stages = {0};
        long t0 = System.currentTimeMillis();
        SliceJob.Result r = SliceJob.run(engine, pack, o, parts, work, "mini.gcode", (s, n, name) -> stages[0] = Math.max(stages[0], s));
        String g = new String(Files.readAllBytes(r.gcode.toPath()), "UTF-8");
        System.out.printf("    %d с нарезки, печать %d мин, %.1f г%n", (System.currentTimeMillis() - t0) / 1000, r.seconds / 60, r.totalGrams);
        check(r.seconds > 600 && r.totalGrams > 5, "время и граммы получены");
        check(stages[0] >= 4, "прогресс шёл по этапам: " + stages[0]);
        check(g.contains("; estimated printing time (normal mode) = ") && g.contains("; total filament used [g] = "), "шапка как у Orca");
        check(g.contains("M190 S85") && g.contains("M109 S") && g.contains("SET_PRESSURE_ADVANCE"), "нагрев стола PETG 85 и PA");
        check(!g.contains("{") && !g.contains("M141"), "нет неподставленных {…} и M141");
        SliceInfo si = SliceInfo.read(r.gcode, "mini.gcode");
        check(si.seconds == r.seconds && si.grams > 5 && si.filaments.size() == 1 && si.filaments.get(0).type.equals("PETG"), "SliceInfo: " + si.seconds + " с, " + si.grams + " г, пластиков " + si.filaments.size());
        Gcode.Model gm = Gcode.parse(r.gcode, 400000);
        check(gm.x0 > b[0] - 12 && gm.x0 < b[0] + 1 && gm.x1 < b[3] + 12 && gm.x1 > b[3] - 1 && gm.y0 > b[1] - 12 && gm.y1 < b[4] + 12,
                String.format("печать там же, где модель на столе: x %.0f..%.0f, y %.0f..%.0f", gm.x0, gm.x1, gm.y0, gm.y1));
        check(gm != null && gm.layers.size() > 20, "Gcode.parse видит слои: " + (gm == null ? 0 : gm.layers.size()));

        // 1б. сдвинутая к краю модель печатается у края
        parts.clear();
        parts.add(new SliceJob.Part(ms.get(0).transformed(new double[]{1,0,0,-80, 0,1,0,60, 0,0,1,0}), 2));
        r = SliceJob.run(engine, pack, o, parts, work, "edge.gcode", null);
        Gcode.Model ge = Gcode.parse(r.gcode, 400000);
        check(Math.abs(ge.x0 - (b[0] - 80)) < 1 && Math.abs(ge.y1 - (b[4] + 60)) < 1, String.format("сдвиг сохраняется: x %.0f..%.0f, y %.0f..%.0f", ge.x0, ge.x1, ge.y0, ge.y1));
        check(new String(Files.readAllBytes(r.gcode.toPath()), "UTF-8").contains("\nT2"), "печатает головка 3");

        // 2. 3MF проекта, две головки (части) — разные цвета
        if (a.length > 2) {
            List<MeshIO.Mesh> m3 = MeshIO.read(new File(a[2]), "proj");
            System.out.println("    3MF: " + m3.size() + " частей");
            check(!m3.isEmpty(), "3MF прочитан");
            List<SliceJob.Part> p2 = new ArrayList<>();
            for (int i = 0; i < m3.size(); i++) p2.add(new SliceJob.Part(m3.get(i), i % 2));
            if (m3.size() == 1) { p2.add(new SliceJob.Part(m3.get(0).transformed(new double[]{1,0,0,60, 0,1,0,0, 0,0,1,0}), 1)); }
            o.mats[1] = "PLA"; o.layer = "0.28"; o.infill = 10; o.adhesion = "brim";
            r = SliceJob.run(engine, pack, o, p2, work, "two.gcode", null);
            g = new String(Files.readAllBytes(r.gcode.toPath()), "UTF-8");
            System.out.printf("    печать %d мин, %.1f + %.1f г%n", r.seconds / 60, r.grams[0], r.grams[1]);
            check(r.grams[0] > 0 && r.grams[1] > 0, "обе головки расходуют пластик");
            check(g.contains("\nT1") && g.contains("; filament: 1,2"), "смена головки и список пластиков");
            check(g.contains("; filament_type = PETG;PLA;"), "типы пластиков в хвосте");
        }
        System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
        System.exit(fails == 0 ? 0 : 1);
    }
}
