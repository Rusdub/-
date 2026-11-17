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

    /** Высоты слоёв файла (Cura «;LAYER:n» или Orca «;Z:»), по порядку. */
    public static List<Double> layerZ(File f) throws IOException {
        List<Double> zs = new ArrayList<>();
        Pattern pz = Pattern.compile("^G[01] .*Z([\\d.]+)");
        boolean want = false;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (l.startsWith(";Z:")) { try { zs.add(Double.parseDouble(l.substring(3).trim())); } catch (NumberFormatException ignored) { } want = false; continue; }
                if (l.startsWith(";LAYER:")) { want = true; continue; }
                if (want) {
                    Matcher m = pz.matcher(l);
                    if (m.find()) { zs.add(Double.parseDouble(m.group(1))); want = false; }
                }
            }
        }
        return zs;
    }

    /** Была ли в напечатанной части (ниже z) башня очистки. */
    public static boolean towerBelow(File f, double z) throws IOException {
        boolean want = false;
        Pattern pz = Pattern.compile("^G[01] .*Z([\\d.]+)");
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (l.startsWith(";LAYER:")) { want = true; continue; }
                if (want) { Matcher m = pz.matcher(l); if (m.find()) { if (Double.parseDouble(m.group(1)) > z + 0.01) return false; want = false; } }
                if (l.startsWith(";TYPE:PRIME-TOWER") || l.startsWith("; FEATURE: Prime tower") || l.startsWith(";TYPE:Prime tower")) return true;
            }
        }
        return false;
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
        double lastElapsed = 0;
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
                if (!keep && !layer.isEmpty() && layer.get(0).startsWith(";LAYER:")) {
                    Matcher m = Pattern.compile("^G[01] .*Z([\\d.]+)").matcher(l);
                    if (m.find() && Double.parseDouble(m.group(1)) > zDone - 0.01) { keep = true; elapsedAtCut = lastElapsed; }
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
}
