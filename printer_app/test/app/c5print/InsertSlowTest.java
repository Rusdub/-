package app.c5print;

import org.json.JSONObject;

import java.io.File;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;

/** 7.7: закладные (гнездо + остановка в G-коде), супер-медленный режим мелких деталей (обдув, температура, скорость), оболочки. */
public class InsertSlowTest {
    static int bad = 0;

    static void ok(boolean c, String s) { System.out.println((c ? "  ✓ " : "  ✗ ") + s); if (!c) bad++; }

    static MeshIO.Mesh cube(double sx, double sy, double sz) {
        return Insert.prism(new double[][]{{-sx / 2, -sy / 2}, {sx / 2, -sy / 2}, {sx / 2, sy / 2}, {-sx / 2, sy / 2}}, 0, sz);
    }

    static SliceJob.Result run(File engine, JSONObject pack, SliceJob.Options o, MeshIO.Mesh body, List<MeshIO.Mesh> holes) throws Exception {
        List<SliceJob.Part> parts = new ArrayList<>();
        double[] at = {1, 0, 0, 128, 0, 1, 0, 128, 0, 0, 1, 0};
        parts.add(new SliceJob.Part(body, 0, at));
        for (MeshIO.Mesh h : holes) { SliceJob.Part p = new SliceJob.Part(h, 0, at); p.hole = true; parts.add(p); }
        return SliceJob.run(engine, pack, o, parts, Files.createTempDirectory("ins").toFile(), "t.gcode", null);
    }

    /** Выдавливание у центра (128,128) на высоте z: есть ли ход с E, проходящий ближе r к центру. */
    static boolean extrudesNearCenter(List<String> g, double zWant, double r) {
        double x = 0, y = 0, z = 0;
        for (String l : g) {
            if (!l.startsWith("G1") && !l.startsWith("G0")) continue;
            double nx = x, ny = y; boolean e = false;
            for (String tk : l.split(";")[0].split(" ")) {
                if (tk.length() < 2) continue;
                char c = tk.charAt(0);
                try {
                    if (c == 'X') nx = Double.parseDouble(tk.substring(1)); else if (c == 'Y') ny = Double.parseDouble(tk.substring(1));
                    else if (c == 'Z') z = Double.parseDouble(tk.substring(1)); else if (c == 'E' && Double.parseDouble(tk.substring(1)) > 0) e = true;
                } catch (NumberFormatException ignored) { }
            }
            if (e && l.startsWith("G1") && Math.abs(z - zWant) < 0.11) {
                for (int k = 0; k <= 10; k++) {
                    double px = x + (nx - x) * k / 10, py = y + (ny - y) * k / 10;
                    if (Math.hypot(px - 128, py - 128) < r) return true;
                }
            }
            x = nx; y = ny;
        }
        return false;
    }

    public static void main(String[] a) throws Exception {
        File engine = new File(a[0]);
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("assets/slicer/pack.json").toPath()), "UTF-8"));

        System.out.println("— закладная: магнит Ø6×3 в кубике 20×20×10");
        Insert m = Insert.preset(2);
        m.x = 0; m.y = 0; m.z = 1.25;
        SliceJob.Options o = new SliceJob.Options();
        o.mats[0] = "PLA";
        List<Insert> ins = new ArrayList<>(); ins.add(m);
        Item fake = new Item(); fake.inserts = ins;
        List<Item> its = new ArrayList<>(); its.add(fake);
        o.pauses = Item.pausesFor(its, 180);
        ok(o.pauses.size() == 1 && Math.abs(o.pauses.get(0).zTop - 4.45) < 0.03, "одна остановка, верх гнезда 4.45 мм (" + (o.pauses.isEmpty() ? "-" : o.pauses.get(0).zTop) + ")");
        List<MeshIO.Mesh> holes = new ArrayList<>(); holes.add(m.pocket());
        SliceJob.Result r = run(engine, pack, o, cube(20, 20, 10), holes);
        List<String> g = Files.readAllLines(r.gcode.toPath());
        int starts = 0, at = -1;
        for (int i = 0; i < g.size(); i++) if (g.get(i).equals(";INSERT_PAUSE_START")) { starts++; at = i; }
        ok(starts == 1, "в файле одна остановка");
        String layerAfter = "";
        for (int i = at; i < g.size() && at >= 0; i++) if (g.get(i).startsWith(";Z:")) { layerAfter = g.get(i); break; }
        double zAfter = layerAfter.isEmpty() ? -1 : Double.parseDouble(layerAfter.substring(3));
        ok(zAfter > 4.45 - 0.1 && zAfter < 4.45 + 0.25, "остановка перед слоем, закрывающим гнездо (" + layerAfter + ")");
        boolean dwell = false, back = false;
        for (int i = at; i < at + 20 && at >= 0; i++) { if (g.get(i).equals("G4 S180")) dwell = true; if (g.get(i).startsWith("G1 Z") && g.get(i).contains("F900") && i > at + 8) back = true; }
        ok(dwell, "ждёт 180 с (G4 S180)");
        ok(back, "возвращается на высоту слоя");
        ok(r.pauseLayers.size() == 1, "результат знает слой остановки: " + (r.pauseLayers.isEmpty() ? "-" : r.pauseLayers.get(0)[0]));
        ok(!extrudesNearCenter(g, 3.05, 2.5), "на высоте 3 мм в центре гнездо (пусто)");
        ok(extrudesNearCenter(g, 6.05, 2.5), "выше гнезда центр закрыт пластиком");
        ok(extrudesNearCenter(g, 0.85, 2.5), "под гнездом — дно");

        System.out.println("— супер-медленно (PLA, PETG)");
        for (String mat : new String[]{"PLA", "PETG"}) {
            SliceJob.Options s = new SliceJob.Options();
            s.mats[0] = mat; s.slowSmall = true; s.layer = "0.12";
            SliceJob.Result rs = run(engine, pack, s, cube(8, 8, 6), new ArrayList<>());
            List<String> gs = Files.readAllLines(rs.gcode.toPath());
            int fanMax = 0; double fOuter = 0; String type = ""; int temp = 0;
            for (String l : gs) {
                if (l.startsWith(";TYPE:")) type = l.substring(6);
                if (l.startsWith("M106") && l.contains(" S") && !l.contains(" P")) fanMax = Math.max(fanMax, (int) Double.parseDouble(l.substring(l.indexOf(" S") + 2).split(" ")[0]));
                if (l.startsWith("M104 S") && !l.startsWith("M104 S0") && type.length() > 0) temp = (int) Double.parseDouble(l.substring(6).split(" ")[0]);
                if (type.equals("WALL-OUTER") && l.startsWith("G1") && l.contains(" F") && l.contains(" E")) {
                    for (String tk : l.split(" ")) if (tk.startsWith("F")) fOuter = Math.max(fOuter, Double.parseDouble(tk.substring(1)));
                }
            }
            int wantFan = mat.equals("PLA") ? 255 : (int) Math.round(70 * 2.55);
            System.out.println("    " + mat + ": обдув до " + fanMax + "/255, наружная стенка до " + fOuter / 60 + " мм/с, сопло " + temp + "°");
            ok(fanMax <= wantFan + 1 && fanMax >= (mat.equals("PLA") ? 250 : 120), mat + ": обдув под пластик");
            ok(Math.abs(temp - (mat.equals("PLA") ? 205 : 240)) <= 4, mat + ": сопло ~5° ниже профиля, Cura подстраивает по расходу (" + temp + "°)");
            ok(fOuter > 0 && fOuter <= 15.5 * 60, mat + ": наружная стенка не быстрее 15 мм/с");
        }

        System.out.println("— оболочки");
        for (String sh : new String[]{"outer", "strong", "thin", "solid"}) {
            SliceJob.Options s = new SliceJob.Options();
            s.shell = sh; s.topBottom = 4; s.seam = "sharpest_corner";
            SliceJob.Result rs = run(engine, pack, s, cube(15, 15, 5), new ArrayList<>());
            ok(rs.gcode.length() > 2000, "оболочка «" + sh + "» режется (" + rs.seconds + " с, " + String.format(java.util.Locale.ROOT, "%.2f", rs.totalGrams) + " г)");
        }
        System.out.println(bad == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + bad);
    }
}
