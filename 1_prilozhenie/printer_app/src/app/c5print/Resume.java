package app.c5print;

import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * «Супер-старт»: продолжение печати с высоты, где остановились. Из полной новой нарезки (та же деталь на том же месте)
 * берутся только слои выше сохранённой высоты; начало заменяется безопасным: поднять стол ниже уровня модели,
 * взять нужную головку, нагреть, прочистить в углу, вернуться над моделью; вентиляторы и температуры — как были
 * бы к этому слою. Без Android.
 */
public final class Resume {
    private Resume() { }

    /** Высоты слоёв файла (метки Cura «;LAYER:n» и Orca «;LAYER_CHANGE»): высота — по первому ходу с выдавливанием
     *  (первый ход слоя бывает на высоте подъёма при перемещении). */
    public static List<Double> layerZ(File f) throws IOException {
        List<Double> zs = new ArrayList<>();
        boolean pending = false;
        double z = 0;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (l.startsWith(";LAYER:") && !l.startsWith(";LAYER:-") || l.startsWith(";LAYER_CHANGE")) { pending = true; continue; }
                if (l.startsWith(";end_gcode")) break;
                if (!(l.startsWith("G1 ") || l.startsWith("G0 ") || l.startsWith("G2 ") || l.startsWith("G3 "))) continue;
                z = moveZ(l, z);
                if (pending && extrudes(l)) { zs.add(z); pending = false; }
            }
        }
        return zs;
    }

    static double moveZ(String l, double z) {
        int i = l.indexOf(" Z");
        if (i < 0 || (l.indexOf(';') >= 0 && i > l.indexOf(';'))) return z;
        int j = i + 2;
        while (j < l.length() && (Character.isDigit(l.charAt(j)) || l.charAt(j) == '.' || l.charAt(j) == '-')) j++;
        try { return Double.parseDouble(l.substring(i + 2, j)); } catch (NumberFormatException e) { return z; }
    }

    static boolean extrudes(String l) {
        if (!(l.startsWith("G1 ") || l.startsWith("G2 ") || l.startsWith("G3 "))) return false;
        int c = l.indexOf(';');
        String cmd = c >= 0 ? l.substring(0, c) : l;
        int i = cmd.indexOf(" E");
        if (i < 0 || !(cmd.contains(" X") || cmd.contains(" Y"))) return false;
        int j = i + 2;
        while (j < cmd.length() && (Character.isDigit(cmd.charAt(j)) || cmd.charAt(j) == '.' || cmd.charAt(j) == '-')) j++;
        try { return Double.parseDouble(cmd.substring(i + 2, j)) > 0; } catch (NumberFormatException e) { return false; }
    }

    /** Была ли в напечатанной части (ниже z) башня очистки. */
    public static boolean towerBelow(File f, double z) throws IOException {
        double cz = 0;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (l.startsWith("G0 ") || l.startsWith("G1 ")) { cz = moveZ(l, cz); if (extrudes(l) && cz > z + 0.01) return false; }
                if (l.startsWith(";TYPE:PRIME-TOWER") || l.startsWith("; FEATURE: Prime tower") || l.startsWith(";TYPE:Prime tower")) return true;
            }
        }
        return false;
    }

    /** Номер слоя (с нуля), который печатался, когда принтер прошёл долю fraction файла (если сам принтер слой не сообщает). */
    public static int layerAt(File f, double fraction) throws IOException {
        long target = (long) (f.length() * Math.max(0, Math.min(1, fraction))), pos = 0;
        int layer = -1;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null && pos <= target) {
                if (l.startsWith(";LAYER:") && !l.startsWith(";LAYER:-") || l.startsWith(";LAYER_CHANGE") && false) layer++;
                pos += l.getBytes(StandardCharsets.UTF_8).length + 1;
            }
        }
        return Math.max(0, layer);
    }

    public static final class Info { public int layers; public double seconds; public double[] grams = new double[4]; public boolean tower; }

    /**
     * full — новая полная нарезка; zDone — высота последнего напечатанного слоя (слой, на котором остановились,
     * печатается заново). Результат — файл, начинающийся со слоя выше zDone − 0,01 мм.
     */
    public static Info cut(File full, File out, double zDone, double density) throws IOException {
        List<String> head = new ArrayList<>();
        List<String> body = new ArrayList<>();
        List<String> tail = new ArrayList<>();
        // состояние к нужному слою: вентиляторы, температуры, головка, давление
        Map<String, String> state = new LinkedHashMap<>();
        String tool = "T0", bed = null;
        Map<String, String> temps = new LinkedHashMap<>();
        double elapsedAtCut = 0, totalTime = 0;
        double[] e = new double[4];
        boolean started = false, inStart = false, done = false, keep = false, towerBefore = false;
        int layers = 0, curTool = 0;
        double lastElapsed = 0, curZ = 0;
        List<String> layer = new ArrayList<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(full), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (!started) {
                    if (l.startsWith(";start_gcode") && !l.startsWith(";start_gcode end")) { inStart = true; continue; }
                    if (inStart) {
                        if (l.startsWith(";start_gcode end")) { inStart = false; started = true; continue; }
                        String c = l.contains(";") ? l.substring(0, l.indexOf(';')).trim() : l.trim();   // нагрев и головка из старта
                        if (c.matches("T\\d")) { tool = c; curTool = c.charAt(1) - '0'; }
                        else if (c.startsWith("M140") || c.startsWith("M190")) { Matcher s = Pattern.compile("S([\\d.]+)").matcher(c); if (s.find()) bed = s.group(1); }
                        else if (c.startsWith("M104") || c.startsWith("M109")) {
                            Matcher m = Pattern.compile("T(\\d)").matcher(c), s = Pattern.compile("S([\\d.]+)").matcher(c);
                            if (s.find()) temps.put(m.find() ? m.group(1) : String.valueOf(curTool), s.group(1));
                        }
                        continue;
                    }
                    head.add(l);
                    continue;
                }
                if (done) { tail.add(l); continue; }
                if (l.startsWith(";end_gcode")) { done = true; flushLayer(layer, body, keep); layer.clear(); tail.add(l); continue; }
                if (l.startsWith(";LAYER:")) {
                    flushLayer(layer, body, keep);
                    layer.clear();
                    if (!keep) {                                   // решаем по высоте нового слоя — заглянем в его первый ход с Z
                        layer.add(l);
                        continue;
                    }
                }
                if (l.startsWith("G0 ") || l.startsWith("G1 ")) curZ = moveZ(l, curZ);
                if (!keep && !layer.isEmpty() && layer.get(0).startsWith(";LAYER:") && extrudes(l) && curZ > zDone - 0.01) {
                    keep = true;                                   // слой решаем по высоте первого хода с выдавливанием
                    elapsedAtCut = lastElapsed;
                    // высота слоя могла быть задана ещё до метки слоя (в отрезанной части) — опуститься явно перед первой линией,
                    // иначе первый слой пойдёт в воздухе на безопасной высоте
                    layer.add(String.format(Locale.ROOT, "G1 Z%.3f F600 ; к высоте слоя", curZ));
                }
                if (l.startsWith(";TIME_ELAPSED:")) { try { lastElapsed = Double.parseDouble(l.substring(14).trim()); } catch (NumberFormatException ignored) { } }
                if (!keep) {                                       // пропускаем, но запоминаем состояние
                    if (l.startsWith(";TYPE:PRIME-TOWER")) towerBefore = true;
                    String c = l.contains(";") ? l.substring(0, l.indexOf(';')).trim() : l.trim();
                    if (c.matches("T\\d")) { tool = c; curTool = c.charAt(1) - '0'; }
                    else if (c.startsWith("M106") || c.startsWith("M107")) { Matcher m = Pattern.compile("P(\\d+)").matcher(c); state.put("fan" + (m.find() ? m.group(1) : ""), c); }
                    else if (c.startsWith("M104") || c.startsWith("M109")) {
                        Matcher m = Pattern.compile("T(\\d)").matcher(c);
                        String t = m.find() ? m.group(1) : String.valueOf(curTool);
                        Matcher s = Pattern.compile("S([\\d.]+)").matcher(c);
                        if (s.find()) temps.put(t, s.group(1));
                    } else if (c.startsWith("M140") || c.startsWith("M190")) { Matcher s = Pattern.compile("S([\\d.]+)").matcher(c); if (s.find()) bed = s.group(1); }
                    else if (c.startsWith("SET_PRESSURE_ADVANCE") || c.startsWith("M204") || c.startsWith("M205") || c.startsWith("SET_VELOCITY_LIMIT")) state.put(c.split(" ")[0], c);
                    if (layer.isEmpty() || !layer.get(0).startsWith(";LAYER:")) continue;
                    layer.add(l);                                  // слой ещё может оказаться нужным — держим до решения
                    continue;
                }
                layer.add(l);
            }
        }
        flushLayer(layer, body, keep);
        for (String l : body) if (l.startsWith(";LAYER:")) layers++;
        // время: Cura пишет «;TIME:» всего и «;TIME_ELAPSED:» после каждого слоя
        for (String l : head) if (l.startsWith(";TIME:")) try { totalTime = Double.parseDouble(l.substring(6).trim()); } catch (NumberFormatException ignored) { }
        // пластик по головкам в оставшейся части (выдавливание относительное)
        int t = curTool;                                           // головка, что стоит к месту продолжения
        for (String l : body) {
            if (l.matches("^T\\d.*")) t = l.charAt(1) - '0';
            if ((l.startsWith("G1 ") || l.startsWith("G2 ") || l.startsWith("G3 ")) && l.contains(" E") && (l.contains(" X") || l.contains(" Y"))) {
                Matcher m = Pattern.compile(" E(-?[\\d.]+)").matcher(l);
                if (m.find()) { double v = Double.parseDouble(m.group(1)); if (v > 0 && t < 4) e[t] += v; }
            }
        }
        Info info = new Info();
        info.layers = layers;
        info.seconds = Math.max(0, totalTime - elapsedAtCut) + 180;
        info.tower = towerBefore;
        double total = 0;
        for (int k = 0; k < 4; k++) { info.grams[k] = e[k] * Math.PI * 0.875 * 0.875 / 1000 * density; total += info.grams[k]; }
        if (body.isEmpty()) throw new IOException("выше " + String.format(Locale.ROOT, "%.2f", zDone) + " мм у новой нарезки нет слоёв — модель уже допечатана или ниже");

        double safe = zDone + 5;
        String active = tool;
        String tAct = temps.getOrDefault(active.substring(1), "220");
        if (bed == null) bed = "60";
        try (BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            int h = (int) info.seconds / 3600, mi = (int) info.seconds % 3600 / 60, se = (int) info.seconds % 60;
            for (String l : head) {
                if (l.startsWith("; estimated printing time (normal mode) = ")) l = String.format(Locale.ROOT, "; estimated printing time (normal mode) = %dh %dm %ds", h, mi, se);
                if (l.startsWith(";TIME:")) l = ";TIME:" + (int) info.seconds;
                w.write(l); w.write('\n');
            }
            w.write(";start_gcode\n");
            w.write(String.format(Locale.ROOT, "; ПРОДОЛЖЕНИЕ ПЕЧАТИ с высоты %.2f мм (Печать C5, супер-старт)\n", zDone));
            w.write("M140 S" + bed + "\n");
            for (Map.Entry<String, String> te : temps.entrySet()) w.write("M104 S" + te.getValue() + " T" + te.getKey() + "\n");
            w.write("M106 S0\nG90\nM83\n");
            w.write(String.format(Locale.ROOT, "G1 Z%.2f F600\n", safe));                     // стол ниже модели — потом любые ходы
            w.write(active + "\n");
            w.write("M190 S" + bed + "\n");
            w.write("M109 S" + tAct + " " + active + "\n");
            w.write("G1 X256 Y0 F6000\n");                                                   // угол прочистки свободен от моделей
            w.write("G1 E8 F250\nG4 P2000\nG1 X236 F3000\n");                         // прочистка в воздухе над углом (стол не поднимаем)
            for (String s : state.values()) { w.write(s); w.write('\n'); }
            w.write(";start_gcode end\n");
            for (String l : body) { w.write(l); w.write('\n'); }
            for (String l : tail) {
                if (l.startsWith("; filament used [g] = ")) l = String.format(Locale.ROOT, "; filament used [g] = %.2f,%.2f,%.2f,%.2f", info.grams[0], info.grams[1], info.grams[2], info.grams[3]);
                if (l.startsWith("; total filament used [g] = ")) l = String.format(Locale.ROOT, "; total filament used [g] = %.2f", total);
                w.write(l); w.write('\n');
            }
        }
        return info;
    }

    /**
     * «Закончить с ободом»: остановились на высоте zDone — допечатать сверху гладкий обод из rings слоёв
     * (кольца от впадин стенки изнутри до середины зубцов), тем же цветом, что печатался. Форма края берётся
     * из самого файла: последние витки ниже zDone. Начало — как у супер-старта (стол ниже модели, нагрев, прочистка в углу).
     * Возвращает примерное время, с.
     */
    public static double rim(File full, File out, double zDone, int rings) throws IOException {
        // 1) край: точки выдавливания последнего витка
        final int NB = 180;
        double[] rmin = new double[NB], rmax = new double[NB];
        java.util.Arrays.fill(rmin, 1e9); java.util.Arrays.fill(rmax, -1);
        List<double[]> pts = new ArrayList<>();
        double x = 0, y = 0, z = 0, minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(full), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (l.startsWith(";end_gcode")) break;
                if (!(l.startsWith("G1 ") || l.startsWith("G0 "))) continue;
                x = num(l, " X", x); y = num(l, " Y", y); z = moveZ(l, z);
                if (!extrudes(l)) continue;
                if (z > zDone + 0.01) break;
                if (z > zDone - 0.45) {                                   // только последний виток: ниже стенка у́же или шире
                    pts.add(new double[]{x, y});
                    minX = Math.min(minX, x); maxX = Math.max(maxX, x); minY = Math.min(minY, y); maxY = Math.max(maxY, y);
                }
            }
        }
        if (pts.size() < 50) throw new IOException("на высоте " + String.format(Locale.ROOT, "%.1f", zDone) + " мм не нашлось стенки — обод не построить");
        double cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
        for (double[] p : pts) {
            double dx = p[0] - cx, dy = p[1] - cy, rr = Math.hypot(dx, dy);
            int b = (int) Math.floor((Math.atan2(dy, dx) + Math.PI) / (2 * Math.PI) * NB) % NB;
            rmin[b] = Math.min(rmin[b], rr); rmax[b] = Math.max(rmax[b], rr);
        }
        for (int k = 0; k < NB; k++) if (rmax[k] < 0) {                       // пустые ячейки — от соседей
            for (int d = 1; d < NB / 2; d++) { int a = (k + d) % NB, c = (k - d + NB) % NB;
                if (rmax[a] >= 0) { rmin[k] = rmin[a]; rmax[k] = rmax[a]; break; }
                if (rmax[c] >= 0) { rmin[k] = rmin[c]; rmax[k] = rmax[c]; break; } }
        }
        double[] rin = new double[NB], rmid = new double[NB];
        for (int k = 0; k < NB; k++) {                                         // гладко: впадины — минимум по соседям, зубцы — среднее
            double mn = 1e9, sx = 0, sn = 0;
            for (int d = -4; d <= 4; d++) { int a = (k + d + NB) % NB; mn = Math.min(mn, rmin[a]); sx += rmax[a]; sn += rmin[a]; }
            rin[k] = mn - 0.3;
            rmid[k] = Math.max(rin[k] + 1.4, (sx / 9 + sn / 9) / 2 + 0.3);
        }
        // 2) начало — как у супер-старта: берём шапку и состояние из обычного продолжения
        File tmp = new File(out.getPath() + ".tmp");
        try { cut(full, tmp, zDone, 1.27); } catch (IOException e) { throw new IOException("не прочитать начало файла: " + e.getMessage()); }
        List<String> start = new ArrayList<>(), end = new ArrayList<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(tmp), StandardCharsets.UTF_8), 1 << 16)) {
            String l; int part = 0;
            while ((l = r.readLine()) != null) {
                if (part == 0) { start.add(l); if (l.startsWith(";start_gcode end")) part = 1; }
                else if (part == 1) { if (l.startsWith(";end_gcode")) { part = 2; end.add(l); } }
                else end.add(l);
            }
        }
        tmp.delete();
        // 3) обод
        final double W = 0.75, H = 0.3, eMm = W * H / (Math.PI * 0.875 * 0.875);
        StringBuilder b = new StringBuilder();
        double len = 0, sec = 0;
        b.append("M106 S255\n");
        for (int L = 0; L < rings; L++) {
            double zz = zDone + 0.4 + L * H, flow = L == 0 ? 1.35 : 1.0;   // первый слой толще: край мог недотянуть до zDone
            double f = L == 0 ? 900 : 1500;
            b.append(";LAYER:").append(L).append('\n');
            b.append(String.format(Locale.ROOT, "G1 Z%.3f F600\n", zz));
            double wMax = 0;
            for (int k = 0; k < NB; k++) wMax = Math.max(wMax, rmid[k] - rin[k]);
            int n = Math.max(2, (int) Math.ceil(wMax / (W * 0.9)) + 1);         // колец на слой: от впадин до середины зубцов, ровно поровну
            for (int j = 0; j < n; j++) {
                int s0 = (L * 37 + j * 11) % NB;                              // шов каждый раз в новом месте
                double px = 0, py = 0;
                for (int i = 0; i <= NB; i++) {
                    int k = (s0 + i) % NB;
                    double rr = rin[k] + (rmid[k] - rin[k]) * j / (n - 1);
                    double a = (k + 0.5) / NB * 2 * Math.PI - Math.PI;
                    double qx = cx + rr * Math.cos(a), qy = cy + rr * Math.sin(a);
                    if (i == 0) b.append(String.format(Locale.ROOT, "G0 X%.3f Y%.3f F6000\n", qx, qy));
                    else { double d = Math.hypot(qx - px, qy - py); len += d; sec += d / (f / 60);
                        b.append(String.format(Locale.ROOT, "G1 X%.3f Y%.3f E%.5f F%.0f\n", qx, qy, d * eMm * flow, f)); }
                    px = qx; py = qy;
                }
                sec += 0.5;
            }
            b.append(String.format(Locale.ROOT, ";TIME_ELAPSED:%.1f\n", sec + 180));
        }
        b.append(String.format(Locale.ROOT, "G1 Z%.3f F600\n", zDone + 0.4 + rings * H + 5));
        try (BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            for (String l : start) {
                if (l.startsWith("; estimated printing time (normal mode) = ")) { int t = (int) sec + 180; l = String.format(Locale.ROOT, "; estimated printing time (normal mode) = %dh %dm %ds", t / 3600, t % 3600 / 60, t % 60); }
                if (l.startsWith("; ПРОДОЛЖЕНИЕ ПЕЧАТИ")) l = String.format(Locale.ROOT, "; ОБОД: закончить печать с высоты %.2f мм (Печать C5)", zDone);
                w.write(l); w.write('\n');
            }
            w.write(b.toString());
            for (String l : end) w.write(l + "\n");
        }
        return sec + 180;
    }

    private static double num(String l, String key, double def) {
        int c = l.indexOf(';'), i = l.indexOf(key);
        if (i < 0 || (c >= 0 && i > c)) return def;
        int j = i + key.length();
        while (j < l.length() && (Character.isDigit(l.charAt(j)) || l.charAt(j) == '.' || l.charAt(j) == '-')) j++;
        try { return Double.parseDouble(l.substring(i + key.length(), j)); } catch (NumberFormatException e) { return def; }
    }

    private static void flushLayer(List<String> layer, List<String> body, boolean keep) {
        if (keep) body.addAll(layer);
    }
}
