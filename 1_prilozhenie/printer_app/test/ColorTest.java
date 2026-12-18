import app.c5print.*;
import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
import java.util.*;

public class ColorTest {
    static int fails = 0;
    static void check(boolean ok, String what) { System.out.println((ok ? "  ✓ " : "  ✗ ") + what); if (!ok) fails++; }

    public static void main(String[] a) throws Exception {
        File engine = new File(a[0]);
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
        File work = Files.createTempDirectory("color").toFile();
        for (int fi = 1; fi < a.length; fi++) {
            File f = new File(a[fi]);
            System.out.println(f.getName() + ":");
            List<MeshIO.Mesh> ms = MeshIO.read(f, f.getName());
            check(ms.size() == 1 && ms.get(0).tc != null, "цвета треугольников прочитаны");
            ColorPlan p = ColorPlan.build(ms);
            StringBuilder sb = new StringBuilder();
            for (ColorPlan.Group g : p.groups) sb.append(String.format(Locale.ROOT, " [головка %d: #%06X %.0f%%]", g.ext + 1, g.rgb & 0xFFFFFF, g.amount / p.total * 100));
            System.out.println("    группы:" + sb);
            check(p.groups.size() == Math.min(4, f.getName().startsWith("seven") ? 7 : 3), "цветов → головок: " + p.groups.size());
            boolean desc = true;
            for (int i = 1; i < p.groups.size(); i++) desc &= p.groups.get(i - 1).amount >= p.groups.get(i).amount;
            check(desc && p.groups.get(0).ext == 0, "больше пластика → меньший номер головки");
            List<SliceJob.Part> parts = p.sliceParts(ms);
            int cut = 0;
            for (SliceJob.Part sp : parts) if (sp.cutting) cut++;
            check(cut == p.groups.size() - 1, "оболочек для доп. цветов: " + cut);
            SliceJob.Options o = new SliceJob.Options();
            long t0 = System.currentTimeMillis();
            SliceJob.Result r = SliceJob.run(engine, pack, o, parts, work, "c.gcode", null);
            String g = new String(Files.readAllBytes(r.gcode.toPath()), "UTF-8");
            System.out.printf(Locale.ROOT, "    %d с нарезки, печать %d мин, граммы %.1f / %.1f / %.1f / %.1f%n", (System.currentTimeMillis() - t0) / 1000, r.seconds / 60, r.grams[0], r.grams[1], r.grams[2], r.grams[3]);
            boolean all = true;
            for (int i = 0; i < p.groups.size(); i++) all &= r.grams[i] > 0.05 && g.contains("\nT" + i);
            check(all, "каждая головка печатает");
            check(r.grams[0] > r.grams[1], "головка 1 расходует больше всех");
            Files.copy(r.gcode.toPath(), new File(f.getPath() + ".gcode").toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        }
        System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
        System.exit(fails == 0 ? 0 : 1);
    }
}
