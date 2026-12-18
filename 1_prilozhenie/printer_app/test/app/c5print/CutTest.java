package app.c5print;
import java.io.File;
import java.util.*;
public class CutTest {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }
  static double vol(MeshIO.Mesh m) { double v = 0; for (int i = 0; i < m.t.length; i += 3) { int a = m.t[i] * 3, b = m.t[i + 1] * 3, c = m.t[i + 2] * 3;
    v += (m.v[a] * (m.v[b + 1] * m.v[c + 2] - m.v[b + 2] * m.v[c + 1]) - m.v[a + 1] * (m.v[b] * m.v[c + 2] - m.v[b + 2] * m.v[c]) + m.v[a + 2] * (m.v[b] * m.v[c + 1] - m.v[b + 1] * m.v[c])) / 6; } return v; }
  static int open(MeshIO.Mesh m) {
    int[] w = Topo.weld(m.v); Map<Long, Integer> e = new HashMap<>(); long N = w[w.length - 1] + 1;
    for (int i = 0; i < m.t.length; i += 3) for (int k = 0; k < 3; k++) { long a = w[m.t[i + k]], b = w[m.t[i + (k + 1) % 3]]; e.merge(a * N + b, 1, Integer::sum); }
    int bad = 0; for (Map.Entry<Long, Integer> x : e.entrySet()) { long a = x.getKey() / N, b = x.getKey() % N; if (x.getValue() != 1 || !e.containsKey(b * N + a)) bad++; } return bad; }
  public static void main(String[] a) throws Exception {
    String engine = null;
    List<String> models = new ArrayList<>();
    for (String f : a) if (f.matches("(?i).*\\.(stl|3mf|glb|obj|zip)$")) models.add(f); else engine = f;
    for (String f : models) {
      List<MeshIO.Mesh> ms = MeshIO.read(new File(f), f);
      MeshIO.Mesh m = ms.get(0);
      float[] b = m.bounds();
      int axis = b[3] - b[0] >= b[4] - b[1] ? 0 : 1;
      double c = (b[axis] + b[axis + 3]) / 2 + 0.37;
      long t0 = System.currentTimeMillis();
      MeshCut.Result r = MeshCut.cut(m, axis, c);
      double v0 = vol(m), v1 = vol(r.lo), v2 = vol(r.hi);
      System.out.printf(Locale.ROOT, "    %s: %d треуг., разрез %s=%.2f за %d мс → %d + %d треуг., контуров %d; объём %.0f = %.0f + %.0f; открытых рёбер исходно %d, после %d / %d%n",
        new File(f).getName(), m.tris(), axis == 0 ? "x" : "y", c, System.currentTimeMillis() - t0, r.lo.tris(), r.hi.tris(), r.loops.size(), v0, v1, v2, open(m), open(r.lo), open(r.hi));
      check(Math.abs(v1 + v2 - v0) < Math.abs(v0) * 0.002 && v1 > 0 && v2 > 0, "объём частей = объёму целого");
      if (open(m) == 0) check(open(r.lo) == 0 && open(r.hi) == 0, "части замкнутые (срез закрыт крышкой)");
      float[] bl = r.lo.bounds(), bh = r.hi.bounds();
      check(bl[axis + 3] <= c + 1e-3 && bh[axis] >= c - 1e-3, "части по разные стороны разреза");
      // шип-ромб
      MeshIO.Mesh p = MeshCut.pin(axis, c, 0, 5, c - 1, c + 6, 3.5);
      check(open(p) == 0 && vol(p) > 0, "шип замкнутый, нормали наружу");
    }
    // коробка с внутренней полостью (на срезе — контур с дыркой)
    MeshIO.Mesh box = new MeshIO.Mesh();
    MeshIO.FloatList v = new MeshIO.FloatList(); MeshIO.IntList t = new MeshIO.IntList();
    int[][] f = {{0,2,1},{0,3,2},{4,5,6},{4,6,7},{0,1,5},{0,5,4},{1,2,6},{1,6,5},{2,3,7},{2,7,6},{3,0,4},{3,4,7}};
    for (int k = 0; k < 2; k++) {
      double lo = k == 0 ? 0 : 10, hi = k == 0 ? 40 : 30;
      double[][] q = {{lo,lo,lo},{hi,lo,lo},{hi,hi,lo},{lo,hi,lo},{lo,lo,hi},{hi,lo,hi},{hi,hi,hi},{lo,hi,hi}};
      int base = v.n / 3;
      for (double[] x : q) { v.add((float) x[0]); v.add((float) x[1]); v.add((float) x[2]); }
      for (int[] tr : f) { if (k == 0) { t.add(base + tr[0]); t.add(base + tr[1]); t.add(base + tr[2]); } else { t.add(base + tr[0]); t.add(base + tr[2]); t.add(base + tr[1]); } }
    }
    box.v = v.toArray(); box.t = t.toArray();
    MeshCut.Result rb = MeshCut.cut(box, 0, 17.3);
    System.out.printf(Locale.ROOT, "    коробка с полостью: объём %.0f = %.0f + %.0f, контуров %d, открытых рёбер %d / %d%n", vol(box), vol(rb.lo), vol(rb.hi), rb.loops.size(), open(rb.lo), open(rb.hi));
    check(Math.abs(vol(rb.lo) + vol(rb.hi) - 56000) < 1 && open(rb.lo) == 0 && open(rb.hi) == 0 && rb.loops.size() == 2, "срез с дыркой закрыт правильно");
    check(MeshCut.solid(rb.loops, 5, 5) && !MeshCut.solid(rb.loops, 20, 20), "материал среза: стенка — да, полость — нет");
    // разрезать деталь на 3 части с шипами
    List<MeshIO.Mesh> rm = MeshIO.read(new File(models.get(0)), "relief.3mf");
    Item it = new Item(); it.parts.addAll(rm); it.plan = ColorPlan.build(rm); it.measure();
    long t0 = System.currentTimeMillis();
    Split.Plan sp = Split.plan(Split.local(it), 3);
    List<Item> parts = Split.split(it, sp, true);
    double vs = 0; for (Item x : parts) for (MeshIO.Mesh m : x.parts) vs += vol(m);
    double v0 = 0; for (MeshIO.Mesh m : Split.local(it)) v0 += vol(m);
    int holes = 0; for (Item x : parts) holes += x.holes.size();
    System.out.printf(Locale.ROOT, "    на 3 части: разрезы %s, частей %d, шипов %d, гнёзд %d, объём %.0f → %.0f (+шипы), %d мс%n", Arrays.toString(sp.cuts), parts.size(), sp.pins, holes, v0, vs, System.currentTimeMillis() - t0);
    check(parts.size() == 3 && sp.pins >= 2 && holes == sp.pins && vs > v0 && vs < v0 * 1.02, "3 части, шипы на одной стороне стыка, гнёзда — на другой");
    float[] b1 = null; for (MeshIO.Mesh m : parts.get(0).parts) { float[] bb = m.bounds(); b1 = b1 == null ? bb : new float[]{0,0,0, Math.max(b1[3], bb[3]), Math.max(b1[4], bb[4]), 0}; }
    double reach = (sp.axis == 0 ? b1[3] : b1[4]) - sp.cuts[0];
    check(Math.abs(reach - Split.OUT) < 0.05, String.format(Locale.ROOT, "шипы выступают за срез на %.1f мм", reach));
    if (engine != null) {
      org.json.JSONObject pack = new org.json.JSONObject(new String(java.nio.file.Files.readAllBytes(new File("assets/slicer/pack.json").toPath()), "UTF-8"));
      for (int i = 0; i < parts.size(); i++) {
        Item x = parts.get(i); x.x = 128; x.y = 128;
        List<Item> one = new ArrayList<>(); one.add(x);
        SliceJob.Result r = SliceJob.run(new File(engine), pack, new SliceJob.Options(), Item.partsFor(one), java.nio.file.Files.createTempDirectory("cut").toFile(), "p.gcode", null);
        System.out.printf(Locale.ROOT, "    часть %d: %.1f г, %d мин%n", i + 1, r.totalGrams, r.seconds / 60);
        check(r.totalGrams > 1, "часть " + (i + 1) + " режется движком");
      }
    }
    // поперёк: верх / низ (relief_test — ваза с толстой стенкой)
    {
      Split.Plan hp = Split.plan(Split.local(it), 2, true);
      List<Item> hv = Split.split(it, hp, true);
      int oe = 0; for (Item x : hv) for (MeshIO.Mesh m : x.parts) oe += open(m);
      double hv0 = 0; for (Item x : hv) for (MeshIO.Mesh m : x.parts) hv0 += vol(m);
      System.out.printf(Locale.ROOT, "    поперёк: разрез на высоте %.1f мм, частей %d, шипов %d, открытых рёбер %d, верх %.0f мм высотой%n", hp.cuts[0], hv.size(), hp.pins, oe, hv.get(1).h);
      check(hp.axis == 2 && hv.size() == 2 && oe == 0 && hv0 > 0, "разрез поперёк: низ и верх замкнуты");
      check(hv.get(1).zmin >= hp.cuts[0] - 0.5, "верх стоит срезом вниз (печатается без поддержек)");
    }
    // модель из наложенных кусков (купола в крыше, минареты в основании): каждый кусок закрыт своей крышкой
    String obj = System.getenv("MOSQUE_OBJ");
    if (obj != null && new File(obj).exists()) {
      List<MeshIO.Mesh> mm = MeshIO.read(new File(obj), "mosque.obj");
      Item mo = new Item(); mo.parts.addAll(mm); mo.plan = ColorPlan.build(mm); mo.measure();
      Split.Plan mp = Split.plan(Split.local(mo), 3);
      List<Item> mps = Split.split(mo, mp, true);
      int openE = 0; for (Item x : mps) for (MeshIO.Mesh m : x.parts) openE += open(m);
      System.out.printf(Locale.ROOT, "    мечеть-образец: частей %d, шипов %d, открытых рёбер %d%n", mps.size(), mp.pins, openE);
      check(mps.size() == 3 && mp.pins >= 2 && openE == 0, "наложенные куски закрыты, шипы на месте");
    }
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
