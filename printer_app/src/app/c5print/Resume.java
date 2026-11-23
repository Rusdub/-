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
        int t = 0;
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

    private static void flushLayer(List<String> layer, List<String> body, boolean keep) {
        if (keep) body.addAll(layer);
    }

    /** Точка обрыва: где именно в файле, слой, высота, место сопла, головка, температуры и вентиляторы из файла. */
    public static final class Point {
        public long offset;            // байт в файле, с которого продолжаем (начало хода)
        public int layer;              // номер слоя (с 1, как показывает принтер)
        public double x, y, z, f = 3000;
        public int tool;
        public boolean relE = true;
        public double bed = 60;
        public final Map<Integer, Double> temps = new LinkedHashMap<>();
        public final Map<String, String> state = new LinkedHashMap<>();   // давление, ускорения, вентиляторы
        public double elapsed, total;  // время по файлу: прошло к точке, всего
        public String note = "";
    }

    static double num(String l, char k, double def) {
        int c = l.indexOf(';');
        String cmd = c >= 0 ? l.substring(0, c) : l;
        for (String q : cmd.split(" ")) if (q.length() > 1 && q.charAt(0) == k) try { return Double.parseDouble(q.substring(1)); } catch (NumberFormatException ignored) { }
        return def;
    }

    /**
     * Найти точку продолжения: target — байт файла, до которого принтер дошёл (доля пройденного × размер файла).
     * Если по номеру слоя видно, что доля неточная (другой слой), — начало слоя wantLayer (он печатается заново).
     */
    public static Point locate(File full, long target, int wantLayer) throws IOException {
        Point p = new Point();
        long pos = 0;
        int layer = 0;
        boolean body = false;
        long layerStart = -1;
        Point atLayerStart = null;
        int curTool = 0;
        try (java.io.InputStream in = new java.io.BufferedInputStream(new FileInputStream(full), 1 << 16)) {
            java.io.ByteArrayOutputStream lb = new java.io.ByteArrayOutputStream(256);
            int ch;
            long lineStart = 0;
            while (true) {
                ch = in.read();
                if (ch != '\n' && ch >= 0) { lb.write(ch); pos++; continue; }
                if (ch >= 0) pos++;
                String l = lb.toString("UTF-8").trim();
                lb.reset();
                long thisLine = lineStart;
                lineStart = pos;
                if (l.startsWith(";TIME:")) try { p.total = Double.parseDouble(l.substring(6).trim()); } catch (NumberFormatException ignored) { }
                if (l.startsWith(";start_gcode end")) body = true;
                String c = l.contains(";") ? l.substring(0, l.indexOf(';')).trim() : l;
                if (c.matches("T\\d")) { curTool = c.charAt(1) - '0'; p.tool = curTool; }
                else if (c.startsWith("M104") || c.startsWith("M109")) { int t = (int) num(c, 'T', curTool); double sv = num(c, 'S', -1); if (sv >= 0) p.temps.put(t, sv); }
                else if (c.startsWith("M140") || c.startsWith("M190")) { double sv = num(c, 'S', -1); if (sv >= 0) p.bed = sv; }
                else if (c.equals("M83")) p.relE = true;
                else if (c.equals("M82")) p.relE = false;
                else if (c.startsWith("M106") || c.startsWith("M107")) p.state.put("fan" + (int) num(c, 'P', 0), c);
                else if (c.startsWith("SET_PRESSURE_ADVANCE") || c.startsWith("M204") || c.startsWith("M205") || c.startsWith("SET_VELOCITY_LIMIT")) p.state.put(c.split(" ")[0], c);
                if (l.startsWith(";TIME_ELAPSED:")) try { p.elapsed = Double.parseDouble(l.substring(14).trim()); } catch (NumberFormatException ignored) { }
                boolean move = c.startsWith("G1 ") || c.startsWith("G0 ");
                if (body && l.startsWith(";LAYER:") && !l.startsWith(";LAYER:-")) {
                    layer++;
                    if (layer == wantLayer) { layerStart = thisLine; atLayerStart = snapshot(p, layer, thisLine); }
                }
                // нужная точка: первый ход после target внутри тела файла
                if (body && move && thisLine >= target && layer >= 1) {
                    if (Math.abs(layer - wantLayer) <= 1 || wantLayer <= 0) { Point r = snapshot(p, layer, thisLine); r.note = "точно по месту в файле"; return r; }
                    target = Long.MAX_VALUE;                                  // доля не сходится со слоем — возьмём начало слоя
                }
                if (move) { p.x = num(c, 'X', p.x); p.y = num(c, 'Y', p.y); p.z = num(c, 'Z', p.z); p.f = num(c, 'F', p.f); }
                if (ch < 0) break;
                if (layer > wantLayer + 1 && atLayerStart != null && (target == Long.MAX_VALUE || thisLine > target)) break;
            }
        }
        if (atLayerStart != null) { atLayerStart.note = "с начала слоя " + wantLayer + " (место в слое неточно)"; return atLayerStart; }
        throw new IOException("место обрыва в файле не найдено");
    }

    static Point snapshot(Point p, int layer, long offset) {
        Point r = new Point();
        r.offset = offset; r.layer = layer; r.x = p.x; r.y = p.y; r.z = p.z; r.f = p.f; r.tool = p.tool; r.relE = p.relE; r.bed = p.bed;
        r.temps.putAll(p.temps); r.state.putAll(p.state); r.elapsed = p.elapsed; r.total = p.total;
        return r;
    }

    /** Продолжение с точки p: шапка файла, нагрев, прочистка над углом, подвод сверху к месту обрыва, дальше — файл как был. */
    public static void writeFrom(File full, Point p, File out) throws IOException {
        double safe = p.z + 2;                                                        // выше всего напечатанного
        try (java.io.InputStream in = new java.io.BufferedInputStream(new FileInputStream(full), 1 << 16);
             BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            BufferedReader r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8), 1 << 16);
            String l;
            while ((l = r.readLine()) != null) {                                      // шапка (до старта) — как есть, для принтера и сводки
                if (l.startsWith(";start_gcode")) break;
                if (l.startsWith(";TIME:")) l = ";TIME:" + (int) Math.max(60, p.total - p.elapsed + 180);
                w.write(l); w.write('\n');
            }
            w.write(";start_gcode\n");
            w.write(String.format(Locale.ROOT, "; ПРОДОЛЖЕНИЕ ПОСЛЕ ОБРЫВА: слой %d, X%.3f Y%.3f Z%.3f, головка T%d (Печать C5)\n", p.layer, p.x, p.y, p.z, p.tool));
            w.write(String.format(Locale.ROOT, "M140 S%.0f\n", p.bed));
            for (Map.Entry<Integer, Double> t : p.temps.entrySet()) w.write(String.format(Locale.ROOT, "M104 S%.0f T%d\n", t.getValue(), t.getKey()));
            w.write("M106 S0\nG90\n");
            w.write(p.relE ? "M83\n" : "M82\n");
            w.write(String.format(Locale.ROOT, "G1 Z%.3f F600\n", safe));
            w.write("T" + p.tool + "\n");
            w.write(String.format(Locale.ROOT, "M190 S%.0f\n", p.bed));
            double tt = p.temps.getOrDefault(p.tool, 220.0);
            w.write(String.format(Locale.ROOT, "M109 S%.0f T%d\n", tt, p.tool));
            w.write("G1 X256 Y0 F6000\n");                                         // прочистка в воздухе над углом
            w.write(p.relE ? "G1 E8 F250\n" : "G92 E0\nG1 E8 F250\nG92 E0\n");
            w.write("G4 P2000\nG1 X236 F3000\n");
            for (String st : p.state.values()) { w.write(st); w.write('\n'); }
            w.write(String.format(Locale.ROOT, "G1 X%.3f Y%.3f F6000\n", p.x, p.y));     // сверху к месту обрыва
            w.write(String.format(Locale.ROOT, "G1 Z%.3f F600\n", p.z));
            w.write(String.format(Locale.ROOT, "G1 F%.0f\n", p.f));
            w.write(";start_gcode end\n");
            w.flush();
        }
        // дальше — байты файла с места обрыва, без изменений
        try (java.io.RandomAccessFile ra = new java.io.RandomAccessFile(full, "r"); java.io.FileOutputStream os = new java.io.FileOutputStream(out, true)) {
            ra.seek(p.offset);
            byte[] b = new byte[1 << 16];
            int n;
            while ((n = ra.read(b)) > 0) os.write(b, 0, n);
        }
    }
}
