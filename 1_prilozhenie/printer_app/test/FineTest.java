import app.c5print.*;
import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
import java.util.*;
/** Мелкие детали: при «точном контуре» маленькие элементы (полумесяцы на шпилях) печатаются, а не выкидываются. */
public class FineTest {
    static int top(File g, double zc) throws Exception {
        java.util.Set<Long> zs = new java.util.HashSet<>(); double z = 0;
        for (String l : Files.readAllLines(g.toPath())) {
            if (!l.startsWith("G1") && !l.startsWith("G0")) continue;
            int zi = l.indexOf(" Z"); if (zi > 0) { int e = l.indexOf(' ', zi + 1); z = Double.parseDouble(l.substring(zi + 2, e < 0 ? l.length() : e)); }
            if (z >= zc && l.contains(" E") && l.contains(" X")) zs.add(Math.round(z * 100));
        }
        return zs.size();
    }
    public static void main(String[] a) throws Exception {
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
        double sc = 0.3;
        MeshIO.Mesh m = MeshIO.read(new File(a[1]), "m.stl").get(0).transformed(new double[]{sc, 0, 0, 128 - 80 * sc, 0, sc, 0, 128 - 45 * sc, 0, 0, sc, 0});
        int[] layers = new int[2];
        for (int f = 0; f < 2; f++) {
            SliceJob.Options o = new SliceJob.Options(); o.fine = f == 1;
            List<SliceJob.Part> parts = new ArrayList<>(); parts.add(new SliceJob.Part(m, 0));
            SliceJob.Result r = SliceJob.run(new File(a[0]), pack, o, parts, Files.createTempDirectory("fine").toFile(), "f.gcode", null);
            layers[f] = top(r.gcode, 71 * sc);
        }
        System.out.println("    полумесяцы (модель 30%): слоёв обычно " + layers[0] + ", с мелкими деталями " + layers[1]);
        boolean ok = layers[1] >= layers[0] * 2 && layers[1] >= 8;
        System.out.println((ok ? "  ✓ " : "  ✗ ") + "мелкие детали не выкидываются при нарезке");
        System.out.println(ok ? "ВСЁ ХОРОШО" : "ОШИБОК: 1");
    }
}
