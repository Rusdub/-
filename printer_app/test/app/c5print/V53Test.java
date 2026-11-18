package app.c5print;
import java.io.*;
import java.util.*;
import java.util.zip.*;
public class V53Test {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }

  static double volume(MeshIO.Mesh m) {
    double v = 0;
    for (int i = 0; i < m.t.length; i += 3) {
      int a = m.t[i] * 3, b = m.t[i + 1] * 3, c = m.t[i + 2] * 3;
      v += (m.v[a] * (m.v[b + 1] * m.v[c + 2] - m.v[b + 2] * m.v[c + 1]) - m.v[a + 1] * (m.v[b] * m.v[c + 2] - m.v[b + 2] * m.v[c]) + m.v[a + 2] * (m.v[b] * m.v[c + 1] - m.v[b + 1] * m.v[c])) / 6;
    }
    return v;
  }

  static boolean closed(MeshIO.Mesh m) {
    Map<Long, Integer> e = new HashMap<>();
    for (int i = 0; i < m.t.length; i += 3) for (int k = 0; k < 3; k++) {
      long a = m.t[i + k], b = m.t[i + (k + 1) % 3];
      e.merge(a * 10000000L + b, 1, Integer::sum);
    }
    for (Map.Entry<Long, Integer> x : e.entrySet()) {
      long a = x.getKey() / 10000000L, b = x.getKey() % 10000000L;
      if (x.getValue() != 1 || !e.containsKey(b * 10000000L + a)) return false;
    }
    return true;
  }

  /** Площадь, покрашенная не тем цветом относительно плоскости z = cut (красный выше). */
  static double boundaryError(MeshIO.Mesh m, double cut) {
    double e = 0;
    int N = 8;
    for (int t = 0; t < m.tris(); t++) {
      int c = m.tc[t];
      boolean red = ((c >> 16) & 255) > (c & 255);
      int a0 = m.t[t * 3] * 3, b0 = m.t[t * 3 + 1] * 3, c0 = m.t[t * 3 + 2] * 3;
      int bad = 0, all = 0;
      for (int i = 0; i <= N; i++) for (int j = 0; i + j <= N; j++) {          // точки по всему треугольнику
        double w1 = i / (double) N, w2 = j / (double) N, w0 = 1 - w1 - w2;
        double z = w0 * m.v[a0 + 2] + w1 * m.v[b0 + 2] + w2 * m.v[c0 + 2];
        all++;
        if (red != (z > cut)) bad++;
      }
      e += ColorPlan.area(m.v, m.t, t * 3) * bad / all;
    }
    return e;
  }

  public static void main(String[] a) throws Exception {
    List<MeshIO.Mesh> ms = MeshIO.read(new File(a[0]), "relief.3mf");
    Item it = new Item(); it.parts.addAll(ms); it.plan = ColorPlan.build(ms); it.measure(); it.x = 128; it.y = 128;
    long t0 = System.currentTimeMillis();
    List<Variants.V> vs = Variants.build(it, new int[]{0xFFFFFFFF, 0xFFCC2222, 0xFF202020, 0});
    for (Variants.V v : vs) v.px = Variants.render(it, v.tc, 300, 300, 25, 30, 0xFFF1F3F4);
    System.out.println("    вариантов " + vs.size() + " за " + (System.currentTimeMillis() - t0) + " мс");
    check(vs.size() >= 4, "варианты: как в модели, целиком, фон+рельеф, контур");
    for (Variants.V v : vs) {
      Set<Integer> cs = new HashSet<>(); for (int[] x : v.tc) for (int c : x) cs.add(c);
      int bgPx = 0; for (int p : v.px) if (p == 0xFFF1F3F4) bgPx++;
      System.out.println("    " + v.name + ": цветов " + cs.size() + ", закрашено пикселей " + (v.px.length - bgPx));
      check(v.px.length - bgPx > 10000, v.name + " — картинка нарисована");
    }
    Variants.V two = null; for (Variants.V v : vs) if (v.name.equals("Фон + рельеф")) two = v;
    Set<Integer> cs2 = new HashSet<>(); for (int[] x : two.tc) for (int c : x) cs2.add(c);
    check(cs2.size() == 2, "«Фон + рельеф» — ровно 2 цвета");
    // фон+рельеф: лента рельефа — рельефный цвет, большая часть — фон
    int[] tc = two.tc[0]; MeshIO.Mesh m = ms.get(0);
    Map<Integer, Integer> cnt = new HashMap<>(); for (int c2 : tc) cnt.merge(c2, 1, Integer::sum);
    int relief = Collections.min(cnt.values());
    System.out.println("    рельефом покрашено " + relief + " из " + tc.length);
    check(relief > 8000 && relief < tc.length / 2, "рельеф найден и не залил всё");
    if (a.length > 1) {
      for (Variants.V v : vs) {
        java.awt.image.BufferedImage bi = new java.awt.image.BufferedImage(300, 300, java.awt.image.BufferedImage.TYPE_INT_ARGB);
        bi.setRGB(0, 0, 300, 300, v.px, 0, 300);
        javax.imageio.ImageIO.write(bi, "png", new File(a[1], "var_" + vs.indexOf(v) + ".png"));
      }
    }

    // «Довести» по ступеням: каждое нажатие сильнее, пока есть что чистить
    {
      List<MeshIO.Mesh> r2 = MeshIO.read(new File(a[0]), "relief.3mf");
      int n1 = Painter.refine(r2, 1), n2 = Painter.refine(r2, 2), n3 = Painter.refine(r2, 3);
      System.out.println("    ступени доводки: " + n1 + " → " + n2 + " → " + n3);
      check(n1 > 0 && n1 + n2 + n3 > n1, "ступени доводки меняют покраску");
    }
    // тонкие границы: деление треугольников на границе цвета — сетка целая, новых цветов нет
    {
      List<MeshIO.Mesh> r3 = MeshIO.read(new File(a[0]), "relief.3mf");
      MeshIO.Mesh m3 = r3.get(0);
      Painter.refine(r3, 1);
      Set<Integer> before = new HashSet<>(); for (int c2 : m3.tc) before.add(c2);
      double vol0 = volume(m3);
      int nt0 = m3.tris();
      int add = Subdiv.refine(m3, 2, 2_000_000, 0.25, false);
      Set<Integer> after = new HashSet<>(); for (int c2 : m3.tc) after.add(c2);
      System.out.println("    границы: " + nt0 + " → " + m3.tris() + " треуг.");
      check(add > 0 && closed(m3), "после деления сетка замкнутая, без щелей");
      check(Math.abs(volume(m3) - vol0) < Math.abs(vol0) * 1e-4, "объём не изменился");
      check(before.containsAll(after), "новых цветов не появилось");
      check(m3.orig != null && m3.orig.length == m3.tris(), "каждый новый треугольник помнит исходный");
    }
    // граница по текстуре: шар с цветом вершин (красный верх / синий низ), граница — плоскость; после деления — точнее
    {
      StringBuilder obj = new StringBuilder();
      int R = 10, C = 14;
      for (int i = 0; i <= R; i++) for (int j = 0; j < C; j++) {
        double th = Math.PI * i / R, ph = 2 * Math.PI * j / C;
        double x = Math.sin(th) * Math.cos(ph), y = Math.cos(th), z = Math.sin(th) * Math.sin(ph);
        double f = Math.max(0, Math.min(1, (y - 0.23) * 3 + 0.5));      // плавный переход у y = 0.23
        obj.append(String.format(Locale.ROOT, "v %.5f %.5f %.5f %.3f 0 %.3f%n", x, y, z, f, 1 - f));
      }
      for (int i = 0; i < R; i++) for (int j = 0; j < C; j++) {
        int a0 = i * C + j + 1, b0 = i * C + (j + 1) % C + 1, c0 = (i + 1) * C + (j + 1) % C + 1, d0 = (i + 1) * C + j + 1;
        obj.append("f ").append(a0).append(' ').append(d0).append(' ').append(c0).append('\n');
        obj.append("f ").append(a0).append(' ').append(c0).append(' ').append(b0).append('\n');
      }
      File of = File.createTempFile("ball", ".obj");
      java.nio.file.Files.write(of.toPath(), obj.toString().getBytes("UTF-8"));
      List<MeshIO.Mesh> bm = MeshIO.read(of, "ball.obj");
      of.delete();
      MeshIO.Mesh m4 = bm.get(0);
      check(m4.sampler != null, "у OBJ с цветом вершин есть цвет в любой точке");
      Painter.quantize(bm, 2);
      float[] bb = m4.bounds();
      double zCut = bb[2] + (bb[5] - bb[2]) * (0.23 + 1) / 2;           // плоскость границы в мм
      double err0 = boundaryError(m4, zCut);
      Subdiv.refine(m4, 3, 2_000_000, 0.05, true);
      double err1 = boundaryError(m4, zCut);
      System.out.printf(Locale.ROOT, "    ошибка границы: %.1f мм² → %.1f мм²%n", err0, err1);
      check(err1 < err0 * 0.6, "граница по текстуре стала точнее");
    }
    // пояс в редакторе: полоса по кругу на заданной высоте
    {
      List<MeshIO.Mesh> r5 = MeshIO.read(new File(a[0]), "relief.3mf");
      Item i5 = new Item(); i5.parts.addAll(r5); i5.plan = ColorPlan.build(r5); i5.measure(); i5.x = 128; i5.y = 128;
      PaintEditor ed = new PaintEditor(i5, 0xFFFFFFFF);
      ed.begin();
      int nb5 = ed.band(10, 20, 0xFF00AA00);
      boolean ok = true; double[] mt = i5.matrix();
      MeshIO.Mesh m5 = r5.get(0);
      for (int t = 0; t < m5.tris(); t++) {
        double z = 0; for (int q = 0; q < 3; q++) { int i = m5.t[t * 3 + q] * 3; z += mt[8] * m5.v[i] + mt[9] * m5.v[i + 1] + mt[10] * m5.v[i + 2] + mt[11]; }
        z /= 3;
        if ((z >= 10 && z <= 20) != (m5.tc[t] == 0xFF00AA00)) { ok = false; break; }
      }
      check(nb5 > 1000 && ok, "пояс 10–20 мм покрашен по кругу: " + nb5 + " треуг.");
    }
    // горшок: максимальная полость + вкладыш
    Cavity c = new Cavity(); c.wall = 1.2; c.bottom = 1.0; c.drain = 6;
    List<MeshIO.Mesh> local = new ArrayList<>();
    for (MeshIO.Mesh pm : it.parts) local.add(pm.transformed(it.localMatrix()));
    Cavity.Shape sh = c.build(local);
    check(sh.z != null && sh.z.length > 10, "максимальная полость построена, глубина " + (sh.z == null ? 0 : Math.round(sh.top - 1 - sh.z[0])) + " мм");
    MeshIO.Mesh ins = Cavity.insert(sh, 0.5, 1.6, 1.2, 6);
    check(ins != null, "вкладыш построен");
    MeshIO.Mesh ins0 = Cavity.insert(sh, 0.5, 1.6, 1.2, 0);
    for (MeshIO.Mesh im : new MeshIO.Mesh[]{ins, ins0}) {
      double vol = volume(im);
      float[] b = im.bounds();
      System.out.printf(Locale.ROOT, "    вкладыш: %.0f × %.0f × %.0f мм, объём %.1f см³%n", b[3] - b[0], b[4] - b[1], b[5] - b[2], vol / 1000);
      check(vol > 0 && closed(im), "вкладыш замкнутый, нормали наружу");
      check(Math.abs(b[2]) < 1e-3, "низ вкладыша на столе");
    }
    // вкладыш влезает: в каждом направлении на каждом уровне не дальше полости минус зазор
    boolean fits = true;
    for (int i = 0; i < ins.v.length; i += 3) {
      double x = ins.v[i] + sh.cx, y = ins.v[i + 1] + sh.cy, z = ins.v[i + 2] + sh.z[0] + 0.5;
      double r = Math.hypot(ins.v[i], ins.v[i + 1]);
      if (r < 1) continue;
      double sx = sh.cx + ins.v[i] * (r - 0.3) / r, sy = sh.cy + ins.v[i + 1] * (r - 0.3) / r;
      if (!sh.inside(sx, sy, Math.min(z, sh.top - 1.01))) { fits = false; break; }
    }
    check(fits, "вкладыш помещается в полость");

    // 3MF с текстурой: texture2dgroup + tex2coord
    File f = File.createTempFile("tex", ".3mf");
    java.awt.image.BufferedImage img = new java.awt.image.BufferedImage(2, 2, java.awt.image.BufferedImage.TYPE_INT_RGB);
    img.setRGB(0, 0, 0xFF0000); img.setRGB(1, 0, 0x00FF00); img.setRGB(0, 1, 0x0000FF); img.setRGB(1, 1, 0xFFFF00);
    ByteArrayOutputStream png = new ByteArrayOutputStream(); javax.imageio.ImageIO.write(img, "png", png);
    String model = "<?xml version=\"1.0\"?><model unit=\"millimeter\" xmlns=\"http://schemas.microsoft.com/3dmanufacturing/core/2015/02\" xmlns:m=\"http://schemas.microsoft.com/3dmanufacturing/material/2015/02\"><resources>"
      + "<m:texture2d id=\"5\" path=\"/3D/Textures/t.png\" contenttype=\"image/png\"/>"
      + "<m:texture2dgroup id=\"6\" texid=\"5\"><m:tex2coord u=\"0.25\" v=\"0.75\"/><m:tex2coord u=\"0.75\" v=\"0.25\"/></m:texture2dgroup>"
      + "<m:colorgroup id=\"7\"><m:color color=\"#FF0000\"/><m:color color=\"#0000FF\"/></m:colorgroup>"
      + "<object id=\"1\" type=\"model\"><mesh><vertices><vertex x=\"0\" y=\"0\" z=\"0\"/><vertex x=\"10\" y=\"0\" z=\"0\"/><vertex x=\"0\" y=\"10\" z=\"0\"/><vertex x=\"0\" y=\"0\" z=\"10\"/></vertices><triangles>"
      + "<triangle v1=\"0\" v2=\"2\" v3=\"1\" pid=\"6\" p1=\"0\" p2=\"0\" p3=\"0\"/><triangle v1=\"0\" v2=\"1\" v3=\"3\" pid=\"6\" p1=\"1\" p2=\"1\" p3=\"1\"/>"
      + "<triangle v1=\"0\" v2=\"3\" v3=\"2\" pid=\"7\" p1=\"0\" p2=\"1\" p3=\"1\"/><triangle v1=\"1\" v2=\"2\" v3=\"3\" pid=\"7\" p1=\"0\"/></triangles></mesh></object></resources>"
      + "<build><item objectid=\"1\"/></build></model>";
    try (ZipOutputStream z = new ZipOutputStream(new FileOutputStream(f))) {
      z.putNextEntry(new ZipEntry("3D/3dmodel.model")); z.write(model.getBytes("UTF-8")); z.closeEntry();
      z.putNextEntry(new ZipEntry("3D/Textures/t.png")); z.write(png.toByteArray()); z.closeEntry();
    }
    List<MeshIO.Mesh> tm = MeshIO.read(f, "tex.3mf");
    int[] t = tm.get(0).tc;
    System.out.printf("    цвета: %08X %08X %08X %08X%n", t == null ? 0 : t[0], t == null ? 0 : t[1], t == null ? 0 : t[2], t == null ? 0 : t[3]);
    check(t != null && t[0] == 0xFFFF0000 && t[1] == 0xFFFFFF00, "текстура 3MF прочитана (u,v → пиксель, v снизу)");
    check(t != null && t[2] == 0xFF5500AA && t[3] == 0xFFFF0000, "цвет по вершинам — среднее, один p1 — свой цвет");
    check(MeshIO.warning.isEmpty(), "без предупреждений");
    f.delete();
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
