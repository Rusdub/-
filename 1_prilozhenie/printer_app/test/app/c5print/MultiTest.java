package app.c5print;
import java.io.*;
import java.util.*;
import java.util.zip.*;
public class MultiTest {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }

  static String box(double x0, double y0, double z0, double x1, double y1, double z1, int vbase, String mtl) {
    StringBuilder b = new StringBuilder();
    double[][] v = {{x0,y0,z0},{x1,y0,z0},{x1,y1,z0},{x0,y1,z0},{x0,y0,z1},{x1,y0,z1},{x1,y1,z1},{x0,y1,z1}};
    for (double[] p : v) b.append(String.format(Locale.ROOT, "v %.3f %.3f %.3f%n", p[0], p[2], -p[1]));   // OBJ: Y вверх
    if (mtl != null) b.append("usemtl ").append(mtl).append('\n');
    int[][] f = {{0,2,1},{0,3,2},{4,5,6},{4,6,7},{0,1,5},{0,5,4},{1,2,6},{1,6,5},{2,3,7},{2,7,6},{3,0,4},{3,4,7}};
    for (int[] t : f) b.append("f ").append(vbase + t[0] + 1).append(' ').append(vbase + t[2] + 1).append(' ').append(vbase + t[1] + 1).append('\n');
    return b.toString();
  }

  static byte[] stl(double x0, double y0, double z0, double x1, double y1, double z1) throws IOException {
    ByteArrayOutputStream o = new ByteArrayOutputStream();
    o.write(new byte[80]);
    double[][] v = {{x0,y0,z0},{x1,y0,z0},{x1,y1,z0},{x0,y1,z0},{x0,y0,z1},{x1,y0,z1},{x1,y1,z1},{x0,y1,z1}};
    int[][] f = {{0,2,1},{0,3,2},{4,5,6},{4,6,7},{0,1,5},{0,5,4},{1,2,6},{1,6,5},{2,3,7},{2,7,6},{3,0,4},{3,4,7}};
    java.nio.ByteBuffer bb = java.nio.ByteBuffer.allocate(4 + f.length * 50).order(java.nio.ByteOrder.LITTLE_ENDIAN);
    bb.putInt(f.length);
    for (int[] t : f) { bb.putFloat(0); bb.putFloat(0); bb.putFloat(0); for (int q : t) for (int k = 0; k < 3; k++) bb.putFloat((float) v[q][k]); bb.putShort((short) 0); }
    o.write(bb.array());
    return o.toByteArray();
  }

  public static void main(String[] a) throws Exception {
    // архив: здание (OBJ+MTL: белые стены, серое основание, маленький тёмный «полумесяц», коричневый шпиль) + две отдельные STL
    String mtl = "newmtl white\nKd 0.95 0.95 0.93\nnewmtl grey\nKd 0.45 0.47 0.5\nnewmtl dark\nKd 0.2 0.2 0.22\nnewmtl brown\nKd 0.55 0.35 0.15\n";
    String obj = "mtllib Mosque.MTL\n" + box(0, 0, 0, 80, 50, 4, 0, "grey") + box(10, 10, 4, 70, 40, 30, 8, "white")
            + box(39, 24, 30, 41, 26, 40, 16, "brown") + box(39.2, 24.8, 40, 40.8, 25.2, 42, 24, "dark");
    File z = File.createTempFile("multi", ".zip");
    try (ZipOutputStream zo = new ZipOutputStream(new FileOutputStream(z))) {
      zo.putNextEntry(new ZipEntry("model/Mosque.obj")); zo.write(obj.getBytes("UTF-8")); zo.closeEntry();
      zo.putNextEntry(new ZipEntry("model/Mosque.MTL")); zo.write(mtl.getBytes("UTF-8")); zo.closeEntry();
      zo.putNextEntry(new ZipEntry("model/fence.stl")); zo.write(stl(0, 0, 0, 30, 4, 10)); zo.closeEntry();
      zo.putNextEntry(new ZipEntry("model/gate.stl")); zo.write(stl(0, 0, 0, 12, 6, 20)); zo.closeEntry();
      zo.putNextEntry(new ZipEntry("__MACOSX/model/._gate.stl")); zo.write(new byte[]{1, 2, 3}); zo.closeEntry();
    }
    List<MeshIO.Mesh> ms = MeshIO.read(z, "mosque.zip");
    Set<Integer> groups = new HashSet<>(); for (MeshIO.Mesh m : ms) groups.add(m.group);
    System.out.println("    файлов " + MeshIO.filesInZip + ", частей " + ms.size() + ", групп " + groups.size() + " " + (MeshIO.warning.isEmpty() ? "" : MeshIO.warning));
    check(MeshIO.filesInZip == 3 && groups.size() == 3, "в архиве найдены все 3 модели (служебные файлы пропущены)");
    MeshIO.Mesh mosque = null; for (MeshIO.Mesh m : ms) if (m.name.startsWith("Mosque")) mosque = m;
    Set<Integer> cols = new HashSet<>(); if (mosque != null && mosque.tc != null) for (int c : mosque.tc) cols.add(c);
    check(mosque != null && cols.size() == 4, "цвета материалов из MTL прочитаны: " + cols.size());
    // точные цвета: 4 → 3 сопла; маленький тёмный «полумесяц» не пропадает (сливается самый похожий цвет)
    Item it = new Item(); it.parts.add(mosque);
    it.rawParts = new ArrayList<>(); it.rawParts.add(Item.shallow(mosque));
    it.prepareColors(3);
    MeshIO.Mesh pm = it.parts.get(0);
    Set<Integer> after = new HashSet<>(); for (int c : pm.tc) after.add(c);
    int top = 0; for (int t = 0; t < pm.tris(); t++) { double y = 0; for (int q = 0; q < 3; q++) y += pm.v[pm.t[t * 3 + q] * 3 + 2]; if (y / 3 > 40.5 && (pm.tc[t] & 0xFFFFFF) == 0x333338) top++; }
    int darkKept = 0; for (int c : pm.tc) if (Colors.dist(c, 0xFF333338) < 5) darkKept++;
    System.out.println("    цветов после: " + after.size() + ", тёмных треугольников: " + darkKept);
    check(after.size() == 3, "слито до 3 цветов");
    int crescent = 0, crescentWhite = 0;
    for (int t = 0; t < pm.tris(); t++) {
      double zz = 0; for (int q = 0; q < 3; q++) zz += pm.v[pm.t[t * 3 + q] * 3 + 2];
      if (zz / 3 > 40.2) { crescent++; if (Colors.dist(pm.tc[t], 0xFFF2F2ED) < 10) crescentWhite++; }
    }
    int spire = 0; for (int c : pm.tc) if (Colors.dist(c, 0xFF8C5926) < 5) spire++;
    check(crescent > 0 && crescentWhite == 0 && spire >= 10, "мелкие детали (полумесяц, шпиль) не перекрашены в цвет стен: полумесяц " + crescent + " треуг., шпиль " + spire);
    check(pm.tris() == mosque.tris(), "точные цвета не дробятся и не сглаживаются");

    // упрощение показа: тонкая деталь сохраняется
    if (a.length > 0 && new File(a[0]).exists()) {
      MeshIO.Mesh big = MeshIO.read(new File(a[0]), "mosque_test.stl").get(0);
      Object[] r = Item.preview(big.v, big.t, null, 12000);
      float[] v = (float[]) r[0]; int[] t = (int[]) r[1];
      double hi0 = 0, hi1 = 0;
      for (int i = 0; i < big.t.length; i += 3) { double z0 = (big.v[big.t[i] * 3 + 2] + big.v[big.t[i + 1] * 3 + 2] + big.v[big.t[i + 2] * 3 + 2]) / 3; if (z0 > 71) hi0 += ColorPlan.area(big.v, big.t, i); }
      for (int i = 0; i < t.length; i += 3) { double z0 = (v[t[i] * 3 + 2] + v[t[i + 1] * 3 + 2] + v[t[i + 2] * 3 + 2]) / 3; if (z0 > 71) hi1 += ColorPlan.area(v, t, i); }
      System.out.printf(Locale.ROOT, "    показ: %d → %d треуг., полумесяцы: площадь %.0f%% от исходной%n", big.tris(), t.length / 3, hi1 * 100 / hi0);
      check(t.length / 3 <= 12000 * 1.05 && hi1 > hi0 * 0.85, "при упрощении для экрана полумесяцы не пропали");
      int[] keep = (int[]) r[2];
      boolean ok = keep != null && keep.length == t.length / 3; if (ok) for (int k : keep) if (k < 0 || k >= big.tris()) ok = false;
      check(ok, "каждый показанный треугольник ссылается на исходный (цвет и редактор)");
    }
    z.delete();
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
