package app.c5print;

import java.io.File;
import java.util.*;

/** Готовые цветные GLB-игрушки: читаются, все детали стоят на столе, каждый цвет → своё сопло, режутся без поддержек. */
public class ToppersTest {
  public static void main(String[] a) throws Exception {
    int fails = 0;
    for (int i = 1; i < a.length; i++) {
      File f = new File(a[i]);
      List<MeshIO.Mesh> ms = MeshIO.read(f, f.getName());
      double zmin = 1e9; Set<Integer> cols = new TreeSet<>();
      for (MeshIO.Mesh m : ms) { zmin = Math.min(zmin, m.bounds()[2]); if (m.tc != null) for (int c : m.tc) cols.add(c & 0xffffff); }
      double[] bb = {1e9, 1e9, 1e9, -1e9, -1e9, -1e9};
      for (MeshIO.Mesh m : ms) { float[] q = m.bounds(); for (int k = 0; k < 3; k++) { bb[k] = Math.min(bb[k], q[k]); bb[k + 3] = Math.max(bb[k + 3], q[k + 3]); } }
      System.out.printf(Locale.ROOT, "%s: деталей %d, цветов %d, %.1f×%.1f×%.1f мм, низ %.2f%n", f.getName(), ms.size(), cols.size(), bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2], zmin);
      boolean ok = Math.abs(zmin) < 0.01 && cols.size() >= 1 && cols.size() <= 4;
      if (a[0].length() > 0) {
        Item it = new Item(); it.name = f.getName(); it.parts = ms; it.plan = ColorPlan.build(ms); it.measure();
        List<Item> one = new ArrayList<>(); one.add(it);
        SliceJob.Result sr = SliceJob.run(new File(a[0]), new org.json.JSONObject(new String(java.nio.file.Files.readAllBytes(new File("assets/slicer/pack.json").toPath()), "UTF-8")),
            new SliceJob.Options(), Item.partsFor(one), java.nio.file.Files.createTempDirectory("top").toFile(), "t.gcode", null);
        String gc = new String(java.nio.file.Files.readAllBytes(sr.gcode.toPath()), "UTF-8");
        int used = 0; for (int e = 0; e < 4; e++) if (sr.grams[e] > 0.01) used++;
        System.out.printf(Locale.ROOT, "    нарезка: %d мин, %.2f г, сопел %d, поддержки %s%n", sr.seconds / 60, sr.totalGrams, used, gc.contains(";TYPE:SUPPORT") ? "ЕСТЬ" : "нет");
        ok &= used == cols.size() && !gc.contains(";TYPE:SUPPORT");
      }
      System.out.println(ok ? "    ✓" : "    ✗"); if (!ok) fails++;
    }
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
    if (fails > 0) System.exit(1);
  }
}
