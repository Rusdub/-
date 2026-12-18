package app.c5print;
import java.io.File;
import java.util.*;
/** Спиннер «печать в сборе»: замкнутые тела, габариты, нависания ≤ 45°, зазор между подвижным и подиумом, нарезка. */
public class KineticTest {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }
  static double vol(MeshIO.Mesh m) { double v = 0; for (int i = 0; i < m.t.length; i += 3) { int a = m.t[i] * 3, b = m.t[i + 1] * 3, c = m.t[i + 2] * 3;
    v += (m.v[a] * (m.v[b + 1] * m.v[c + 2] - m.v[b + 2] * m.v[c + 1]) - m.v[a + 1] * (m.v[b] * m.v[c + 2] - m.v[b + 2] * m.v[c]) + m.v[a + 2] * (m.v[b] * m.v[c + 1] - m.v[b + 1] * m.v[c])) / 6; } return v; }
  static int open(MeshIO.Mesh m) {
    int[] w = Topo.weld(m.v); Map<Long, Integer> e = new HashMap<>(); long N = w[w.length - 1] + 1;
    for (int i = 0; i < m.t.length; i += 3) for (int k = 0; k < 3; k++) { long a = w[m.t[i + k]], b = w[m.t[i + (k + 1) % 3]]; e.merge(a * N + b, 1, Integer::sum); }
    int bad = 0; for (Map.Entry<Long, Integer> x : e.entrySet()) { long a = x.getKey() / N, b = x.getKey() % N; if (x.getValue() != 1 || !e.containsKey(b * N + a)) bad++; } return bad; }
  static boolean inside(MeshIO.Mesh m, double x, double y, double z) {
    double dx = 0.8371, dy = 0.5123, dz = 0.1917; int n = 0;
    for (int i = 0; i < m.t.length; i += 3) {
      int a = m.t[i] * 3, b = m.t[i + 1] * 3, c = m.t[i + 2] * 3;
      double e1x = m.v[b] - m.v[a], e1y = m.v[b + 1] - m.v[a + 1], e1z = m.v[b + 2] - m.v[a + 2], e2x = m.v[c] - m.v[a], e2y = m.v[c + 1] - m.v[a + 1], e2z = m.v[c + 2] - m.v[a + 2];
      double px = dy * e2z - dz * e2y, py = dz * e2x - dx * e2z, pz = dx * e2y - dy * e2x, det = e1x * px + e1y * py + e1z * pz;
      if (Math.abs(det) < 1e-12) continue;
      double tx = x - m.v[a], ty = y - m.v[a + 1], tz = z - m.v[a + 2], u = (tx * px + ty * py + tz * pz) / det;
      if (u < 0 || u > 1) continue;
      double qx = ty * e1z - tz * e1y, qy = tz * e1x - tx * e1z, qz = tx * e1y - ty * e1x, v = (dx * qx + dy * qy + dz * qz) / det;
      if (v < 0 || u + v > 1) continue;
      if ((e2x * qx + e2y * qy + e2z * qz) / det > 0) n++;
    }
    return n % 2 == 1;
  }
  static double ptTri(double[] p, float[] v, int a, int b, int c) {     // расстояние точка — треугольник
    double[] A = {v[a], v[a + 1], v[a + 2]}, B = {v[b], v[b + 1], v[b + 2]}, C = {v[c], v[c + 1], v[c + 2]};
    double[] ab = sub(B, A), ac = sub(C, A), ap = sub(p, A);
    double d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) return len(ap);
    double[] bp = sub(p, B); double d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) return len(bp);
    double vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) { double t = d1 / (d1 - d3); return len(sub(p, add(A, mul(ab, t)))); }
    double[] cp = sub(p, C); double d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) return len(cp);
    double vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) { double t = d2 / (d2 - d6); return len(sub(p, add(A, mul(ac, t)))); }
    double va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { double t = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return len(sub(p, add(B, mul(sub(C, B), t)))); }
    double den = 1 / (va + vb + vc), vv = vb * den, ww = vc * den; return len(sub(p, add(A, add(mul(ab, vv), mul(ac, ww)))));
  }
  static double[] sub(double[] a, double[] b) { return new double[]{a[0] - b[0], a[1] - b[1], a[2] - b[2]}; }
  static double[] add(double[] a, double[] b) { return new double[]{a[0] + b[0], a[1] + b[1], a[2] + b[2]}; }
  static double[] mul(double[] a, double t) { return new double[]{a[0] * t, a[1] * t, a[2] * t}; }
  static double dot(double[] a, double[] b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  static double len(double[] a) { return Math.sqrt(dot(a, a)); }
  static double gap(MeshIO.Mesh p, MeshIO.Mesh q) {
    double best = 1e9;
    for (int i = 0; i < p.v.length; i += 3) { double[] pt = {p.v[i], p.v[i + 1], p.v[i + 2]}; for (int j = 0; j < q.t.length; j += 3) best = Math.min(best, ptTri(pt, q.v, q.t[j] * 3, q.t[j + 1] * 3, q.t[j + 2] * 3)); }
    return best;
  }
  public static void main(String[] a) throws Exception {
    for (double cl : new double[]{0.4, 0.25}) {
      Kinetic.Params p = new Kinetic.Params(); p.clearance = cl; p.seg = 48;
      Kinetic.Result r = Kinetic.spinner(p);
      System.out.println("    зазор " + cl + ": " + r.note);
      float[] bb = {1e9f, 1e9f, 1e9f, -1e9f, -1e9f, -1e9f};
      for (MeshIO.Mesh m : r.parts) { float[] b = m.bounds(); for (int k = 0; k < 3; k++) { bb[k] = Math.min(bb[k], b[k]); bb[k + 3] = Math.max(bb[k + 3], b[k + 3]); }
        check(open(m) == 0 && vol(m) > 0, m.name + ": замкнутое тело, " + m.tris() + " треуг."); }
      check(Math.abs(bb[2]) < 1e-4 && bb[5] <= 25.01 && bb[3] - bb[0] <= 20.01 && bb[4] - bb[1] <= 20.01,
          String.format(Locale.ROOT, "габарит %.1f × %.1f × %.1f мм, низ на 0", bb[3] - bb[0], bb[4] - bb[1], bb[5]));
      // нависания: вниз круче 45° — только на столе или на своём же материале
      int bad = 0; String where = "";
      for (MeshIO.Mesh m : r.parts) for (int i = 0; i < m.t.length; i += 3) {
        int A = m.t[i] * 3, B = m.t[i + 1] * 3, C = m.t[i + 2] * 3;
        double ux = m.v[B] - m.v[A], uy = m.v[B + 1] - m.v[A + 1], uz = m.v[B + 2] - m.v[A + 2], wx = m.v[C] - m.v[A], wy = m.v[C + 1] - m.v[A + 1], wz = m.v[C + 2] - m.v[A + 2];
        double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, l = Math.sqrt(nx * nx + ny * ny + nz * nz);
        if (l < 1e-12 || nz / l > -0.7072) continue;
        double cx = (m.v[A] + m.v[B] + m.v[C]) / 3, cy = (m.v[A + 1] + m.v[B + 1] + m.v[C + 1]) / 3, cz = (m.v[A + 2] + m.v[B + 2] + m.v[C + 2]) / 3;
        if (cz < 0.01) continue;
        boolean sup = false;
        for (MeshIO.Mesh o : r.parts) if (inside(o, cx, cy, cz - 0.05)) { sup = true; break; }
        if (!sup) { bad++; where = String.format(Locale.ROOT, "%s z=%.2f r=%.2f", m.name, cz, Math.hypot(cx, cy)); }
      }
      check(bad == 0, "нависаний круче 45° без опоры нет" + (bad > 0 ? " (" + bad + ", напр. " + where + ")" : ""));
      MeshIO.Mesh pod = r.parts.get(0);
      double g = 1e9;
      for (int k = 1; k < 4; k++) { g = Math.min(g, gap(r.parts.get(k), pod)); g = Math.min(g, gap(pod, r.parts.get(k))); }
      check(g >= cl * 0.9, String.format(Locale.ROOT, "между подиумом и вращающимися частями зазор ≥ %.2f мм (наименьший %.3f)", cl, g));
      check(r.collarOverlap >= 0.4, String.format(Locale.ROOT, "ось не вынуть: воротник шире горла на %.2f мм", r.collarOverlap));
      if (a.length > 0 && cl == 0.4) {
        Item it = new Item(); it.name = "spinner"; it.parts = r.parts; it.plan = ColorPlan.build(r.parts);
        for (int k = 0; k < 4; k++) it.plan.groups.get(it.plan.partGroup[k]).ext = k;
        it.measure();
        List<Item> one = new ArrayList<>(); one.add(it);
        SliceJob.Result sr = SliceJob.run(new File(a[0]), new org.json.JSONObject(new String(java.nio.file.Files.readAllBytes(new File("assets/slicer/pack.json").toPath()), "UTF-8")),
            new SliceJob.Options(), Item.partsFor(one), java.nio.file.Files.createTempDirectory("kin").toFile(), "k.gcode", null);
        String gc = new String(java.nio.file.Files.readAllBytes(sr.gcode.toPath()), "UTF-8");
        int used = 0; for (int e = 0; e < 4; e++) if (sr.grams[e] > 0.01) used++;
        System.out.printf(Locale.ROOT, "    нарезка: %d мин, %.2f г, сопел %d%n", sr.seconds / 60, sr.totalGrams, used);
        check(used == 4 && !gc.contains("support"), "нарезано 4 цветами");
      }
    }
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
    if (fails > 0) System.exit(1);
  }
}
