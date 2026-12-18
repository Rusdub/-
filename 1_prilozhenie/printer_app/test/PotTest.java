import app.c5print.*;
import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
import java.util.*;
public class PotTest {
    static int fails = 0;
    static void check(boolean ok, String what) { System.out.println((ok ? "  ✓ " : "  ✗ ") + what); if (!ok) fails++; }
    static double minR(float[] seg) {
        double m = 1e9;
        for (int i = 0; i < seg.length; i += 2) m = Math.min(m, Math.hypot(seg[i] - 128, seg[i + 1] - 128));
        return m;
    }

    public static void main(String[] a) throws Exception {
        File engine = new File(a[0]);
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
        File work = Files.createTempDirectory("pot").toFile();
        List<MeshIO.Mesh> ms = MeshIO.read(new File(a[1]), "solid.stl");
        SliceJob.Options o = new SliceJob.Options();
        List<SliceJob.Part> parts = new ArrayList<>();
        parts.add(new SliceJob.Part(ms.get(0), 0));
        SliceJob.Result solid = SliceJob.run(engine, pack, o, parts, work, "solid.gcode", null);
        Cavity c = new Cavity();
        c.wall = 3; c.bottom = 4; c.drain = 8;
        Cavity.Shape sh = c.build(ms);
        System.out.printf(Locale.ROOT, "    полость: уровней %d, от z=%.1f, радиус вверху %.1f мм (наружный ~32), частей %d%n", sh.z.length, sh.z[0], sh.r[sh.r.length - 1][0], sh.meshes.size());
        check(Math.abs(sh.z[0] - 4) < 0.01, "дно 4 мм");
        check(Math.abs(sh.r[sh.r.length / 2][0] - (32 + 8 + 2 * 0 - 3)) < 4, "стенка ≈ 3 мм посередине: r=" + String.format(Locale.ROOT, "%.1f", sh.r[sh.r.length / 2][0]));
        check(sh.inside(128, 128, 50) && !sh.inside(128 + 39.5, 128, 45) && !sh.inside(128, 128, 2), "точки внутри/снаружи полости");
        for (MeshIO.Mesh hm : sh.meshes) { SliceJob.Part hp = new SliceJob.Part(hm, 0); hp.hole = true; parts.add(hp); }
        SliceJob.Result pot = SliceJob.run(engine, pack, o, parts, work, "pot.gcode", null);
        System.out.printf(Locale.ROOT, "    сплошная: %.1f г %d мин; горшок: %.1f г %d мин%n", solid.totalGrams, solid.seconds / 60, pot.totalGrams, pot.seconds / 60);
        check(pot.totalGrams < solid.totalGrams * 0.8, "горшок легче сплошной детали");
        String g = new String(Files.readAllBytes(pot.gcode.toPath()), "UTF-8");
        Gcode.Model gm = Gcode.parse(pot.gcode, 10_000_000);
        double mid = minR(gm.layers.get(220)), bot = minR(gm.layers.get(3));
        check(mid > 30, String.format(Locale.ROOT, "середина пустая: ближайший пластик в %.1f мм от оси", mid));
        check(bot > 3.5 && bot < 6, String.format(Locale.ROOT, "в дне дренаж: пластик начинается в %.1f мм от оси", bot));
        check(!g.contains("\nT1"), "полость не включает вторую головку");
        Files.copy(pot.gcode.toPath(), new File(a[1] + ".pot.gcode").toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        // максимальная полость (стенка 1,2, дно 1,0) и вкладыш-горшок под неё — оба режутся движком
        Cavity mx = new Cavity(); mx.wall = 1.2; mx.bottom = 1.0; mx.drain = 6;
        Cavity.Shape msh = mx.build(ms);
        List<SliceJob.Part> mparts = new ArrayList<>();
        mparts.add(new SliceJob.Part(ms.get(0), 0));
        for (MeshIO.Mesh hm : msh.meshes) { SliceJob.Part hp = new SliceJob.Part(hm, 0); hp.hole = true; mparts.add(hp); }
        SliceJob.Result thin = SliceJob.run(engine, pack, o, mparts, work, "thin.gcode", null);
        System.out.printf(Locale.ROOT, "    максимальная полость: %.1f г (горшок со стенкой 3 мм — %.1f г)%n", thin.totalGrams, pot.totalGrams);
        double tmid = minR(Gcode.parse(thin.gcode, 10_000_000).layers.get(220));
        check(thin.totalGrams > 1 && thin.totalGrams < pot.totalGrams * 0.9 && tmid > mid + 1.3, String.format(Locale.ROOT, "стенка 1,2 мм — легче, полость шире: пластик с %.1f мм (было %.1f)", tmid, mid));
        MeshIO.Mesh ins = Cavity.insert(msh, 0.5, 1.6, 1.2, 6);
        check(ins != null, "вкладыш построен");
        MeshIO.Mesh insPlaced = ins.transformed(new double[]{1, 0, 0, 128, 0, 1, 0, 128, 0, 0, 1, 0});
        List<SliceJob.Part> ip = new ArrayList<>();
        ip.add(new SliceJob.Part(insPlaced, 0));
        SliceJob.Result ir = SliceJob.run(engine, pack, o, ip, work, "insert.gcode", null);
        Gcode.Model im = Gcode.parse(ir.gcode, 10_000_000);
        double imid = minR(im.layers.get(im.layers.size() / 2)), ibot = minR(im.layers.get(2));
        float[] ib = ins.bounds();
        System.out.printf(Locale.ROOT, "    вкладыш: Ø%.0f × %.0f мм, %.1f г, %d мин; середина пустая до %.1f мм, дренаж %.1f мм%n", ib[3] - ib[0], ib[5], ir.totalGrams, ir.seconds / 60, imid, ibot);
        check(ir.totalGrams > 1 && imid > 10, "вкладыш режется и внутри пустой");
        check(ibot > 2.5 && ibot < 4.5, "в дне вкладыша дренаж");
        System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
    }
}
