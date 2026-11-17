import app.c5print.*;
import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
import java.util.*;
public class ResumeTest {
    static int fails = 0;
    static void check(boolean ok, String what) { System.out.println((ok ? "  ✓ " : "  ✗ ") + what); if (!ok) fails++; }
    public static void main(String[] a) throws Exception {
        File engine = new File(a[0]);
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
        File work = Files.createTempDirectory("res").toFile();
        List<MeshIO.Mesh> ms = MeshIO.read(new File(a[1]), "solid.stl");
        SliceJob.Options o = new SliceJob.Options();
        List<SliceJob.Part> parts = new ArrayList<>();
        parts.add(new SliceJob.Part(ms.get(0), 0));
        SliceJob.Result first = SliceJob.run(engine, pack, o, parts, work, "first.gcode", null);   // «напечатанный» файл
        List<Double> zs = Resume.layerZ(first.gcode);
        int printLayer = 150;                                       // принтер показывал «слой 150»
        double zDone = zs.get(printLayer - 2);
        System.out.printf(Locale.ROOT, "    слоёв %d, остановились на слое %d → готово до Z=%.2f%n", zs.size(), printLayer, zDone);
        // новая нарезка: покрасили по фото в 3 цвета, без башни (её не было внизу)
        java.awt.image.BufferedImage im = javax.imageio.ImageIO.read(new File(a[2]));
        int w = 300, h = im.getHeight() * 300 / im.getWidth();
        java.awt.image.BufferedImage sm = new java.awt.image.BufferedImage(w, h, java.awt.image.BufferedImage.TYPE_INT_ARGB);
        sm.getGraphics().drawImage(im, 0, 0, w, h, null);
        Painter.paint(ms, 0, sm.getRGB(0, 0, w, h, null, 0, w), w, h, 3);
        ColorPlan p = ColorPlan.build(ms);
        o.noTower = true;
        SliceJob.Result second = SliceJob.run(engine, pack, o, p.sliceParts(ms), work, "second.gcode", null);
        File out = new File(work, "resume.gcode");
        Resume.Info info = Resume.cut(second.gcode, out, zDone, 1.27);
        String g = new String(Files.readAllBytes(out.toPath()), "UTF-8");
        List<Double> rz = Resume.layerZ(out);
        System.out.printf(Locale.ROOT, "    продолжение: слоёв %d (с Z=%.2f), %.0f мин, %.1f/%.1f/%.1f г%n", rz.size(), rz.get(0), info.seconds / 60, info.grams[0], info.grams[1], info.grams[2]);
        check(Math.abs(rz.get(0) - zDone) < 0.01, "начинается со слоя, на котором остановились");
        List<Double> z2 = Resume.layerZ(second.gcode);
        int from = 0; while (z2.get(from) < zDone - 0.01) from++;
        check(rz.size() == z2.size() - from, "остальные слои все на месте: " + rz.size());
        check(g.contains("M190 S85") && g.contains("M109 S235 T"), "нагрев PETG: стол 85, сопло 235");
        Gcode.Model gm = Gcode.parse(out, 10_000_000);
        check(gm.z.get(0) >= zDone - 0.01, "внизу ничего не печатается заново");
        // первая линия продолжения — точно на высоте слоя (а не на безопасной высоте в воздухе)
        String body = g.substring(g.indexOf(";start_gcode end"));
        double z = 0; boolean ok = false;
        for (String l : body.split("\n")) {
            java.util.regex.Matcher mz = java.util.regex.Pattern.compile("^G[01] .*Z([\\d.]+)").matcher(l);
            if (mz.find()) z = Double.parseDouble(mz.group(1));
            if (l.startsWith("G1 ") && l.contains(" E") && (l.contains(" X") || l.contains(" Y"))) { ok = Math.abs(z - zDone) < 0.01; break; }
        }
        check(ok, String.format(Locale.ROOT, "первая линия продолжения на высоте слоя %.2f (а не в воздухе): %.2f", zDone, z));
        int iStart = g.indexOf(";start_gcode\n"), iEnd = g.indexOf(";start_gcode end");
        String st = g.substring(iStart, iEnd);
        System.out.println(st.replace("\n", " | "));
        check(st.indexOf("G1 Z" + String.format(Locale.ROOT, "%.2f", zDone + 5)) < st.indexOf("G1 X256"), "сначала стол вниз на " + String.format(Locale.ROOT, "%.1f", zDone + 5) + " мм, потом ходы");
        check(st.contains("M106 ") , "вентилятор обдува включён, как был к этому слою");
        check(!g.contains("PRIME-TOWER"), "без башни очистки");
        check(g.contains("\nT1") && g.contains("\nT2"), "печать в 3 цвета");
        check(g.contains("; estimated printing time (normal mode) = ") && info.seconds < second.seconds, "время пересчитано (меньше полной)");
        Files.copy(out.toPath(), new File(a[1] + ".resume.gcode").toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
    }
}
