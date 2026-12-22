package app.c5print;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/**
 * Скорость по слоям из G-code: средняя скорость печати (длина экструзии / время), пик и расход пластика.
 * Принтер не сообщает мм/с — берём из файла по текущему слою и умножаем на «скорость %» принтера.
 */
public final class SpeedMap {
    public final List<double[]> layers = new ArrayList<>();   // {средняя мм/с, пик мм/с, мм³/с}
    public String mode = "";                                 // fast | slow | normal | "" (не из приложения)
    public String layerH = "";
    final String path; final long mtime;

    private SpeedMap(File f) { path = f.getAbsolutePath(); mtime = f.lastModified(); }

    private static volatile SpeedMap cache;

    /** Из кэша, если тот же файл; иначе читаем (вызывать не из UI-потока). */
    public static synchronized SpeedMap of(File f) {
        if (f == null || !f.exists()) return null;
        if (cache != null && cache.path.equals(f.getAbsolutePath()) && cache.mtime == f.lastModified()) return cache;
        try { cache = parse(f); } catch (Exception e) { cache = null; }
        return cache;
    }

    public static SpeedMap cached(File f) {              // без замка: главный экран не ждёт, пока файл читается
        SpeedMap c = cache; return f != null && c != null && c.path.equals(f.getAbsolutePath()) && c.mtime == f.lastModified() ? c : null;
    }

    static SpeedMap parse(File f) throws Exception {
        SpeedMap m = new SpeedMap(f);
        final double area = Math.PI * 0.875 * 0.875;          // пруток 1,75
        double x = 0, y = 0, z = 0, e = 0, F = 1800;
        boolean relE = false, started = false;
        double len = 0, time = 0, peak = 0, vol = 0;
        boolean cura = false;                                    // есть «;LAYER:n» — «;LAYER_CHANGE» (дубль для принтера) не считаем
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) if (l.startsWith(";LAYER:")) { cura = true; break; }
        }
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (l.isEmpty()) continue;
                char c0 = l.charAt(0);
                if (c0 == ';') {
                    if (cura ? l.startsWith(";LAYER:") : l.startsWith(";LAYER_CHANGE")) {
                        if (started) m.layers.add(new double[]{time > 0 ? len / time : 0, peak, time > 0 ? vol / time : 0});
                        started = true; len = 0; time = 0; peak = 0; vol = 0;
                    } else if (l.startsWith(";C5MODE:")) m.mode = l.substring(8).trim();
                    else if (l.startsWith(";Layer height:")) m.layerH = l.substring(14).trim();
                    continue;
                }
                if (l.startsWith("M83")) { relE = true; continue; }
                if (l.startsWith("M82")) { relE = false; continue; }
                if (l.startsWith("G92")) { double ne = val(l, 'E', Double.NaN); if (!Double.isNaN(ne)) e = ne; continue; }
                if (!(l.startsWith("G1 ") || l.startsWith("G0 ") || l.startsWith("G1\t"))) continue;
                double nx = val(l, 'X', x), ny = val(l, 'Y', y), nz = val(l, 'Z', z), nf = val(l, 'F', F);
                double ev = val(l, 'E', Double.NaN);
                double de = Double.isNaN(ev) ? 0 : relE ? ev : ev - e;
                if (!Double.isNaN(ev)) e = relE ? e + ev : ev;
                F = nf;
                double d = Math.sqrt((nx - x) * (nx - x) + (ny - y) * (ny - y) + (nz - z) * (nz - z));
                x = nx; y = ny; z = nz;
                if (started && de > 0 && d > 0.05 && F > 0) {
                    double v = F / 60.0;
                    len += d; time += d / v; vol += de * area;
                    if (d > 2 && v > peak) peak = v;
                }
            }
        }
        if (started) m.layers.add(new double[]{time > 0 ? len / time : 0, peak, time > 0 ? vol / time : 0});
        if (m.mode.isEmpty() && !m.layers.isEmpty()) m.mode = "";
        return m;
    }

    private static double val(String l, char k, double def) {
        int i = l.indexOf(' ' + String.valueOf(k));
        if (i < 0) return def;
        int s = i + 2, e = s;
        while (e < l.length() && (Character.isDigit(l.charAt(e)) || l.charAt(e) == '.' || l.charAt(e) == '-')) e++;
        if (e == s) return def;
        try { return Double.parseDouble(l.substring(s, e)); } catch (NumberFormatException ex) { return def; }
    }

    /** Слой принтера (с 1) → данные слоя; null, если нет. */
    public double[] at(int printLayer) {
        if (layers.isEmpty()) return null;
        int i = Math.max(0, Math.min(layers.size() - 1, printLayer - 1));
        return layers.get(i);
    }

    public static String modeRu(String m) {
        return "fast".equals(m) ? "⚡ Быстро (топперы, тираж)" : "slow".equals(m) ? "🐢 Супер-медленно" : "normal".equals(m) ? "Обычная нарезка" : "";
    }
}
