package app.c5print;
import java.io.*;
import java.nio.file.Files;
import java.util.*;
public class OutageTest {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }
  public static void main(String[] a) throws Exception {
    File g = new File(a[0]);
    byte[] all = Files.readAllBytes(g.toPath());
    long target = (long) (all.length * 0.43);
    // слой, на котором стоит байт target (как сообщил бы принтер)
    int layer = 0; boolean body = false;
    String txt = new String(all, 0, (int) target, "UTF-8");
    for (String l : txt.split("\n")) { if (l.startsWith(";start_gcode end")) body = true; if (body && l.startsWith(";LAYER:") && !l.startsWith(";LAYER:-")) layer++; }
    long t0 = System.currentTimeMillis();
    Resume.Point p = Resume.locate(g, target, layer);
    System.out.printf(Locale.ROOT, "    обрыв: байт %d из %d, слой %d → точка: байт %d, слой %d, X%.2f Y%.2f Z%.2f, T%d, стол %.0f°, сопла %s (%s), %d мс%n",
        target, all.length, layer, p.offset, p.layer, p.x, p.y, p.z, p.tool, p.bed, p.temps, p.note, System.currentTimeMillis() - t0);
    check(p.offset >= target && p.offset - target < 4000 && p.layer == layer, "точка — первый ход сразу после места обрыва, тот же слой");
    String atLine = new String(all, (int) p.offset, Math.min(80, all.length - (int) p.offset), "UTF-8");
    check(atLine.startsWith("G1 ") || atLine.startsWith("G0 "), "продолжение начинается с хода: " + atLine.split("\n")[0]);
    // место сопла = последняя точка перед обрывом
    double x = 0, y = 0, z = 0; int tool = 0;
    for (String l : new String(all, 0, (int) p.offset, "UTF-8").split("\n")) {
      String c = l.contains(";") ? l.substring(0, l.indexOf(';')).trim() : l.trim();
      if (c.matches("T\\d")) tool = c.charAt(1) - '0';
      if (c.startsWith("G1 ") || c.startsWith("G0 ")) { x = Resume.num(c, 'X', x); y = Resume.num(c, 'Y', y); z = Resume.num(c, 'Z', z); }
    }
    check(Math.abs(x - p.x) < 1e-6 && Math.abs(y - p.y) < 1e-6 && Math.abs(z - p.z) < 1e-6 && tool == p.tool, "место сопла, высота и головка — точно как в файле");
    File out = File.createTempFile("cont", ".gcode");
    Resume.writeFrom(g, p, out);
    byte[] o = Files.readAllBytes(out.toPath());
    String os = new String(o, "UTF-8");
    int se = os.indexOf(";start_gcode end\n") + ";start_gcode end\n".length();
    String rest = new String(Arrays.copyOfRange(o, os.substring(0, se).getBytes("UTF-8").length, o.length), "UTF-8");
    String orig = new String(Arrays.copyOfRange(all, (int) p.offset, all.length), "UTF-8");
    String[] ra = rest.split("\n", -1), oa = orig.split("\n", -1);
    boolean same = ra.length == oa.length;
    for (int i = 0; same && i < ra.length; i++) if (!ra[i].equals(oa[i]) && !oa[i].startsWith("; ") && !oa[i].startsWith(";TIME")) same = false;
    check(same, "дальше файл без изменений (кроме сводки остатка), строк " + ra.length);
    SliceInfo si0 = SliceInfo.read(g, "x.gcode"), si1 = SliceInfo.read(out, "x_prodolzhenie.gcode");
    System.out.printf(Locale.ROOT, "    сводка: время %d → %d мин, пластик %.1f → %.1f г%n", si0.seconds / 60, si1.seconds / 60, si0.grams, si1.grams);
    check(si1.seconds < si0.seconds && si1.grams < si0.grams * 0.9 && si1.grams > 0, "время и граммы — на остаток");
    String start = os.substring(os.indexOf(";start_gcode\n"), se);
    check(start.contains(String.format(Locale.ROOT, "G1 X%.3f Y%.3f", p.x, p.y)) && start.contains(String.format(Locale.ROOT, "G1 Z%.3f F600", p.z)) && start.contains("T" + p.tool + "\n"), "старт: нагрев, прочистка, подвод сверху к месту обрыва");
    check(!start.contains("G28"), "без поиска высоты по столу из файла (модель на столе)");
    check(SliceInfo.read(out, "x_prodolzhenie.gcode").sliced, "принтер примет файл как нарезанный");
    // доля неточная (не тот слой) — берём начало сообщённого слоя
    Resume.Point q = Resume.locate(g, (long) (all.length * 0.10), layer);
    check(q.layer == layer && q.note.contains("начала слоя"), "доля не сходится со слоем — с начала слоя " + layer);
    // по времени внутри слоя: прошлый слой шёл столько, сколько пишет Cura; в начале слоя — у начала, позже — дальше
    double tPrev = 0, tCur = 0; { double el = 0, prevEl = 0; int L = 0; boolean b2 = false;
      for (String l : new String(all, "UTF-8").split("\n")) { if (l.startsWith(";start_gcode end")) b2 = true; if (!b2) continue;
        if (l.startsWith(";LAYER:") && !l.startsWith(";LAYER:-")) L++;
        if (l.startsWith(";TIME_ELAPSED:")) { el = Double.parseDouble(l.substring(14).trim()); if (L == layer - 1) tPrev = el - prevEl; if (L == layer) tCur = el - prevEl; prevEl = el; } } }
    Resume.Point a0 = Resume.locateByTime(g, layer, 0, tPrev), a1 = Resume.locateByTime(g, layer, tCur * 0.5, tPrev), a2 = Resume.locateByTime(g, layer, tCur * 0.95, tPrev);
    System.out.printf(Locale.ROOT, "    по времени: слой %d (прошлый %.0f с, этот %.0f с): начало → байт %d, середина → %d, конец → %d%n", layer, tPrev, tCur, a0.offset, a1.offset, a2.offset);
    check(a0 != null && a1 != null && a2 != null && a0.layer == layer && a2.layer == layer && a0.offset < a1.offset && a1.offset < a2.offset, "место по времени идёт по слою вперёд");
    // разметка файла и ходы слоя — для места сопла каждую секунду
    long ti = System.currentTimeMillis();
    Resume.Index ix = Resume.index(g);
    long ti2 = System.currentTimeMillis();
    Resume.Timeline tl = Resume.timeline(g, ix, layer);
    String atL = new String(all, (int) ix.off[layer - 1], 12, "UTF-8");
    System.out.printf(Locale.ROOT, "    разметка: слоёв %d за %d мс; слой %d — ходов %d, расчёт %.0f с, за %d мс%n", ix.layers, ti2 - ti, layer, tl.t.length, tl.total, System.currentTimeMillis() - ti2);
    boolean mono = true; for (int i = 1; i < tl.t.length; i++) if (tl.t[i] < tl.t[i - 1]) mono = false;
    check(atL.startsWith(";LAYER:") && tl.t.length > 10 && mono && Math.abs(tl.total - ix.est[layer - 1]) < 1e-3 + tl.total * 0.01, "разметка слоёв и ходы по времени сходятся");
    out.delete();
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
