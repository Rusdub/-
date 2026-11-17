package app.c5print;
import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
import java.util.*;
public class AgentTest {
  static int fails = 0;
  static void check(boolean ok, String what) { System.out.println((ok ? "  ✓ " : "  ✗ ") + what); if (!ok) fails++; }
  public static void main(String[] a) throws Exception {
    AiWatch.BASE = "http://127.0.0.1:" + a[3];
    byte[] jpg = Files.readAllBytes(new File(a[2]).toPath());
    Agent.Verdict v = Agent.check("k", AiWatch.HAIKU, jpg, jpg, jpg, null, "слой 100");
    check(v.mismatch && v.fix.equals("remap") && v.reason.contains("картинок 3"), "вердикт агента: " + v.reason);
    // цвета: золото, красный, серый; в соплах: красный, оранжевый, серебро, коричневый
    List<ColorPlan.Group> g = new ArrayList<>();
    int[] cols = {0xFFE0AB53, 0xFF8B190C, 0xFF716F6D}; double[] am = {60, 30, 10};
    for (int i = 0; i < 3; i++) { ColorPlan.Group x = new ColorPlan.Group(); x.rgb = cols[i]; x.amount = am[i]; x.ext = i; g.add(x); }
    int[] slot = {0xFFE53935, 0xFFF39C34, 0xFFC0C0C0, 0xFF7A4A0A};
    int[] r = Agent.remap(g, slot);
    check(r[0] == 1 && r[1] == 0 && r[2] == 2, "цвета → сопла по пластику: золото→" + (r[0] + 1) + ", красный→" + (r[1] + 1) + ", серый→" + (r[2] + 1));
    int[] two = {0xFFE53935, 0, 0xFFC0C0C0, 0};
    int[] r2 = Agent.remap(g, two);
    check(Arrays.equals(r2, new int[]{0, 1, 2}), "пластика меньше, чем цветов — оставить как было");
    // перенарезка без экрана
    List<MeshIO.Mesh> ms = MeshIO.read(new File(a[1]), "x.stl");
    java.awt.image.BufferedImage im = javax.imageio.ImageIO.read(new File(a[2]));
    int w = 300, h = im.getHeight() * 300 / im.getWidth();
    java.awt.image.BufferedImage sm = new java.awt.image.BufferedImage(w, h, java.awt.image.BufferedImage.TYPE_INT_ARGB);
    sm.getGraphics().drawImage(im, 0, 0, w, h, null);
    Painter.paint(ms, 0, sm.getRGB(0, 0, w, h, null, 0, w), w, h, 3);
    SliceActivity.Item it = new SliceActivity.Item(); it.name = "тюльпан"; it.parts.addAll(ms); it.plan = ColorPlan.build(ms); it.measure();
    it.x = 128; it.y = 128;
    File dir = Files.createTempDirectory("ag").toFile(), scene = new File(dir, "scene");
    Scene.save(scene, Collections.singletonList(it), new SliceJob.Options(), "tyulpan_02.gcode");
    JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("assets/slicer/pack.json").toPath()), "UTF-8"));
    long t0 = System.currentTimeMillis();
    Agent.Fix f = Agent.reslice(scene, new File(a[0]), pack, slot, new String[]{"PETG", "PETG", "PETG", "PETG"}, 20.05, true, dir);
    List<Double> z = Resume.layerZ(f.file);
    System.out.printf("    перенарезка %d с: %s, %s%n", (System.currentTimeMillis() - t0) / 1000, f.name, f.report);
    check(f.name.equals("tyulpan_02_prodolzhenie.gcode") && Math.abs(z.get(0) - 20.05) < 0.01, "продолжение с 20.05 мм: " + z.get(0));
    check(Scene.output(scene).equals(f.name), "стол пересохранён под новый файл (следующая супер-пауза по нему)");
    int[] t = Agent.expectedTemps(f.file);
    check(t[0] == 85 && t[1] >= 235, "ожидаемые температуры из файла: стол " + t[0] + ", сопло 1 " + t[1]);
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
