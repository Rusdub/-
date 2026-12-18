package app.c5print;

import org.json.JSONObject;
import java.io.File;
import java.nio.file.Files;
import java.util.*;

/** «Спектрум»: пластина 64 рецептов режется движком, каждая головка печатает свои слои; считывание цветов с фото; подбор рецептов. */
public class SpectrumTest {
    static int fails = 0;
    static void check(boolean ok, String what) { System.out.println((ok ? "  ✓ " : "  ✗ ") + what); if (!ok) fails++; }

    public static void main(String[] a) throws Exception {
        check(Math.abs(Spectrum.de2000(new double[]{50, 2.6772, -79.7751}, new double[]{50, 0, -82.7485}) - 2.0425) < 1e-3, "CIEDE2000 по эталону");
        Item it = Spectrum.plate();
        List<MeshIO.Mesh> placed = new ArrayList<>();
        for (MeshIO.Mesh m : it.parts) { MeshIO.Mesh q = new MeshIO.Mesh(); q.v = m.v.clone(); q.t = m.t; for (int i = 0; i < q.v.length; i += 3) { q.v[i] += 80; q.v[i + 1] += 170; } placed.add(q); }
        List<SliceJob.Part> parts = it.plan.sliceParts(placed);
        int cut = 0; for (SliceJob.Part p : parts) if (p.cutting) cut++;
        check(cut == 9, "оболочек спектрума (3 слоя × 3 цветные головки): " + cut);
        // фото: квадраты цвета расчёта с тёплым оттенком лампы
        int W = 800, H = 800; int[] px = new int[W * H]; Arrays.fill(px, 0xFF202020);
        for (int k = 0; k < 64; k++) { int c = Spectrum.rgb(Spectrum.predict(k));
            int cc = 0xFF000000 | (int) (((c >> 16) & 255) * 0.95) << 16 | (int) (((c >> 8) & 255) * 0.85) << 8 | (int) ((c & 255) * 0.7);
            int cx = 100 + (k % 8) * 80, cy = 120 + (k / 8) * 80;
            for (int y = cy - 30; y < cy + 30; y++) for (int x = cx - 30; x < cx + 30; x++) px[y * W + x] = cc; }
        double de = Spectrum.accept(Spectrum.extract(px, W, H, new float[]{100, 120, 660, 120, 660, 680, 100, 680}));
        check(de < 1.5, String.format(Locale.ROOT, "фото → цвета с балансом по белому, ΔE %.2f", de));
        Spectrum.load(Spectrum.save());
        check(Spectrum.calibrated(), "калибровка сохраняется");
        int r = Spectrum.best(0xFF00A0E0, null);
        check(Spectrum.outer(r) == 0, "голубой → наружный слой голубой: " + Spectrum.name(r));
        if (a.length > 0) {
            JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
            SliceJob.Options o = new SliceJob.Options(); o.layer = "0.12";
            long t0 = System.currentTimeMillis();
            SliceJob.Result res = SliceJob.run(new File(a[0]), pack, o, parts, Files.createTempDirectory("spec").toFile(), "s.gcode", null);
            String g = new String(Files.readAllBytes(res.gcode.toPath()), "UTF-8");
            System.out.printf(Locale.ROOT, "    %d с нарезки, печать %d мин, граммы %.1f / %.1f / %.1f / %.1f%n", (System.currentTimeMillis() - t0) / 1000, res.seconds / 60, res.grams[0], res.grams[1], res.grams[2], res.grams[3]);
            boolean all = true;
            for (int e = 0; e < 4; e++) all &= res.grams[e] > 0.05 && g.contains("\nT" + e);
            check(all, "все 4 головки печатают");
            Files.copy(res.gcode.toPath(), new File("/tmp/claude-0/-home-user--/ad066143-3e20-5ec4-8667-cc54b6dff996/scratchpad/spectrum_plate.gcode").toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        }
        System.out.println(fails == 0 ? "СПЕКТРУМ: ВСЁ ХОРОШО" : "СПЕКТРУМ: ОШИБОК " + fails);
        System.exit(fails == 0 ? 0 : 1);
    }
}
