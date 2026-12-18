package app.c5print;
import java.io.File;
import java.util.*;
public class MeshyTest {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }
  public static void main(String[] a) throws Exception {
    String base = "http://127.0.0.1:" + a[0] + "/openapi/v1/";
    File dir = java.nio.file.Files.createTempDirectory("meshy").toFile();
    byte[] img = new byte[30001]; new Random(5).nextBytes(img);
    String b64 = PhotoTo3D.base64(img);
    check(b64.equals(java.util.Base64.getEncoder().encodeToString(img)), "base64 — как у Java");
    PhotoTo3D api = new PhotoTo3D("msy_test", base);
    List<String> stages = new ArrayList<>();
    String[] task = new String[1];
    PhotoTo3D.Result r = api.run(img, 120000, 3, false, dir, (s, p) -> stages.add(s + " " + p), task, null);
    check("t1".equals(task[0]) && r.kind.equals("glb") && r.file.length() > 1000, "фото → задача → GLB скачан: " + r.file.length() + " байт");
    check(stages.size() >= 2, "ход работы приходит: " + stages);
    List<MeshIO.Mesh> ms = MeshIO.read(r.file, "m.glb");
    check(!ms.isEmpty() && ms.get(0).tc != null, "скачанная модель открывается с цветами");
    PhotoTo3D.Result r2 = api.run(img, 120000, 3, true, dir, null, task, null);
    check(r2.kind.equals("3mf"), "с раскраской Meshy — 3MF");
    PhotoTo3D.Result r3 = new PhotoTo3D("msy_test", base).run(null, 120000, 3, false, dir, null, new String[1], "t1");
    check(r3.kind.equals("glb"), "продолжение по номеру задачи — без повторной отправки");
    try { new PhotoTo3D("wrong", base).run(img, 120000, 3, false, dir, null, new String[1], null); check(false, "неверный ключ"); }
    catch (java.io.IOException e) { check(e.getMessage().contains("ключ"), "неверный ключ — понятная ошибка: " + e.getMessage()); }
    try { new PhotoTo3D("nocredits", base).run(img, 120000, 3, false, dir, null, new String[1], null); check(false, "кредиты"); }
    catch (java.io.IOException e) { check(e.getMessage().contains("кредиты"), "нет кредитов — понятная ошибка: " + e.getMessage()); }
    // полный путь «готовой модели»: подготовка цветов сама доводит до малого числа крошек
    Item it = new Item(); it.parts.addAll(MeshIO.read(r.file, "m.glb"));
    it.rawParts = new ArrayList<>(); for (MeshIO.Mesh m : it.parts) it.rawParts.add(Item.shallow(m));
    it.prepareColors(3);
    it.plan = ColorPlan.build(it.parts); it.measure();
    System.out.printf(Locale.ROOT, "    готово: цветов %d, крошек %.2f%%, ступень %d, опора %.0f мм²%n", it.plan.groups.size(), it.speckle * 100, it.refineLevel, it.baseArea());
    check(it.plan.groups.size() <= 3 && it.speckle < 0.01, "модель доведена до печати: ≤3 цветов, крошек < 1%");
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
