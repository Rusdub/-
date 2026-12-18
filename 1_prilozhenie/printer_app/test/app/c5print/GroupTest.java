package app.c5print;
import java.io.*;
import java.util.*;
/** 7.5: отделить / объединить / сохранить 3MF; копии стола — одна сетка на все (память), нарезка 20 копий. */
public class GroupTest {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }
  static Item item(List<MeshIO.Mesh> ms, String name) { Item it = new Item(); it.name = name; it.parts = ms; it.plan = ColorPlan.build(ms); it.measure(); return it; }
  /** Два кубика рядом в одной сетке + маленький кубик внутри большого (полость). */
  static MeshIO.Mesh cubes() {
    MeshIO.FloatList v = new MeshIO.FloatList(); MeshIO.IntList t = new MeshIO.IntList(); MeshIO.IntList c = new MeshIO.IntList();
    int[][] f = {{0,2,1},{0,3,2},{4,5,6},{4,6,7},{0,1,5},{0,5,4},{1,2,6},{1,6,5},{2,3,7},{2,7,6},{3,0,4},{3,4,7}};
    double[][] boxes = {{0, 0, 0, 20, 20, 20, 1}, {40, 0, 0, 55, 15, 10, 1}, {5, 5, 5, 15, 15, 15, -1}};
    int[] cols = {0xFFFF0000, 0xFF0000FF, 0xFFFF0000};
    for (int b = 0; b < boxes.length; b++) {
      double[] q = boxes[b]; int base = v.size() / 3;
      double[][] p = {{q[0],q[1],q[2]},{q[3],q[1],q[2]},{q[3],q[4],q[2]},{q[0],q[4],q[2]},{q[0],q[1],q[5]},{q[3],q[1],q[5]},{q[3],q[4],q[5]},{q[0],q[4],q[5]}};
      for (double[] pp : p) for (double x : pp) v.add((float) x);
      for (int[] tr : f) { if (q[6] > 0) { t.add(base + tr[0]); t.add(base + tr[1]); t.add(base + tr[2]); } else { t.add(base + tr[0]); t.add(base + tr[2]); t.add(base + tr[1]); } c.add(cols[b]); }
    }
    MeshIO.Mesh m = new MeshIO.Mesh(); m.v = v.toArray(); m.t = t.toArray(); m.tc = c.toArray(); m.name = "cubes"; return m;
  }
  public static void main(String[] a) throws Exception {
    Item it = item(new ArrayList<>(Collections.singletonList(cubes())), "кубики");
    it.x = 100; it.y = 120; it.rot = 90;
    List<Item> sep = Item.separate(it);
    check(sep.size() == 2, "отделить: 2 куска (полость осталась в большом), получилось " + sep.size());
    if (sep.size() == 2) {
      check(sep.get(0).parts.get(0).tris() == 24 && sep.get(1).parts.get(0).tris() == 12, "большой кубик — с полостью (24 треуг.), маленький — 12");
      // места: центр габарита куска на столе — там же, где был
      double[] b0 = sep.get(1).box(), all = it.box();
      check(b0[0] >= all[0] - 0.01 && b0[2] <= all[2] + 0.01 && b0[1] >= all[1] - 0.01 && b0[3] <= all[3] + 0.01, "куски стоят на своих местах");
      Item back = Item.merge(sep);
      double[] bb = back.box();
      check(Math.abs(bb[0] - all[0]) < 0.05 && Math.abs(bb[3] - all[3]) < 0.05 && back.parts.size() == 2, "объединить: снова одна деталь на том же месте");
      int ext0 = it.plan.groups.get(0).ext;
      check(back.plan.groups.size() == it.plan.groups.size(), "цвета те же (" + back.plan.groups.size() + ")");
    }
    check(Item.separate(item(new ArrayList<>(Collections.singletonList(MeshCut.pin(0, 0, 0, 5, -1, 6, 3.5))), "шип")).isEmpty(), "цельная деталь — отделять нечего");
    // 3MF: сохранить и открыть снова
    File f = File.createTempFile("save", ".3mf");
    try (OutputStream os = new BufferedOutputStream(new FileOutputStream(f))) { Model3mf.write(os, Collections.singletonList(it), new int[]{0xFFFFFFFF, 0, 0, 0}); }
    List<MeshIO.Mesh> rd = MeshIO.read(f, "save.3mf");
    int tris = 0; Set<Integer> cs = new HashSet<>();
    for (MeshIO.Mesh m : rd) { tris += m.tris(); if (m.tc != null) for (int x : m.tc) cs.add(x | 0xFF000000); }
    check(tris == 36 && cs.contains(0xFFFF0000) && cs.contains(0xFF0000FF), "3MF: 36 треуг., красный и синий на месте (" + tris + ", цветов " + cs.size() + ")");
    float[] rb = rd.get(0).bounds(); double[] ib = it.box();
    check(Math.abs(rb[0] - ib[0]) < 0.05 && Math.abs(rb[4] - ib[3]) < 0.05 && Math.abs(rb[2]) < 0.01, "3MF: на том же месте стола, низ на 0");
    // память: 20 копий тяжёлой модели — сетки общие
    if (a.length >= 2) {
      List<MeshIO.Mesh> ms = MeshIO.read(new File(a[1]), a[1]);
      Item big = item(ms, "big");
      big.scale = 18 / Math.max(big.w, Math.max(big.d, big.h));
      List<Item> plate = new ArrayList<>();
      for (int i = 0; i < 20; i++) { Item c = big.copy(); c.x = 30 + (i % 5) * 45; c.y = 30 + (i / 5) * 45; plate.add(c); }
      Runtime rt = Runtime.getRuntime(); System.gc(); long u0 = rt.totalMemory() - rt.freeMemory();
      List<SliceJob.Part> parts = Item.partsFor(plate);
      System.gc(); long u1 = rt.totalMemory() - rt.freeMemory();
      Set<MeshIO.Mesh> uniq = Collections.newSetFromMap(new IdentityHashMap<>());
      for (SliceJob.Part p : parts) uniq.add(p.mesh);
      int perItem = parts.size() / 20;
      System.out.printf(Locale.ROOT, "    20 копий «%s» (%d треуг.): частей %d, разных сеток %d, память +%.0f МБ%n", new File(a[1]).getName(), big.parts.get(0).tris(), parts.size(), uniq.size(), (u1 - u0) / 1048576.0);
      check(uniq.size() == perItem, "у 20 копий общие сетки (" + uniq.size() + " на всех)");
      SliceJob.Result r = SliceJob.run(new File(a[0]), new org.json.JSONObject(new String(java.nio.file.Files.readAllBytes(new File("assets/slicer/pack.json").toPath()), "UTF-8")),
          new SliceJob.Options(), parts, java.nio.file.Files.createTempDirectory("g20").toFile(), "g.gcode", null);
      String g = new String(java.nio.file.Files.readAllBytes(r.gcode.toPath()), "UTF-8");
      double minX = 1e9, maxX = -1e9;
      java.util.regex.Matcher mm = java.util.regex.Pattern.compile("G1 .*X([0-9.]+) Y([0-9.]+) E").matcher(g);
      while (mm.find()) { double x = Double.parseDouble(mm.group(1)); minX = Math.min(minX, x); maxX = Math.max(maxX, x); }
      System.out.printf(Locale.ROOT, "    нарезка: %d мин, %.1f г, X %.0f…%.0f%n", r.seconds / 60, r.totalGrams, minX, maxX);
      check(r.totalGrams > 0 && maxX - minX > 150, "20 копий нарезаны и разложены по столу");
    }
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
    if (fails > 0) System.exit(1);
  }
}
