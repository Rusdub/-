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
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Готовый простой G-code — под другие катушки: другие слоты и PLA ↔ PETG (температуры, стол, обдув, прижим нити, вес).
 * Путь сопла не меняется. То же, что 2_svetilniki/sloty.py. TPU и ABS так не переводятся: у них другие скорости. Без Android.
 */
public final class Podgonka {
    private Podgonka() { }

    static final int PLA = 0, PETG = 1, DRUGOI = 2;
    static final int[] SOPLO = {225, 240}, STOL = {60, 80};
    static final double[] PLOT = {1.24, 1.27};

    static int vid(String m) {
        String s = m == null ? "" : m.toUpperCase(Locale.ROOT).trim();
        return s.startsWith("PLA") ? PLA : s.startsWith("PETG") ? PETG : DRUGOI;
    }

    static String sem(String m) { return (m == null ? "" : m.toUpperCase(Locale.ROOT).trim()).split("[ \\-+_]")[0]; }

    /** Можно ли файл под from печатать пластиком to (сам или после подгонки). */
    public static boolean mozhno(String from, String to) {
        return !sem(from).isEmpty() && (sem(from).equals(sem(to)) || vid(from) != DRUGOI && vid(to) != DRUGOI);
    }

    /** Лучшая раскладка: пластик файла i → номер в списке слотов. Сначала тот же материал, потом цвет, потом прежний слот. null — подходящих слотов не хватает. */
    public static int[] razlozhit(List<SliceInfo.Filament> need, int[] id, boolean[] has, String[] mat, String[] col) {
        int[] best = new int[need.size()], cur = new int[need.size()];
        double[] bc = {1e9};
        perebor(need, id, has, mat, col, 0, 0, cur, new boolean[id.length], best, bc);
        return bc[0] < 1e9 ? best : null;
    }

    private static void perebor(List<SliceInfo.Filament> need, int[] id, boolean[] has, String[] mat, String[] col, int i, double c, int[] cur, boolean[] zan, int[] best, double[] bc) {
        if (c >= bc[0]) return;
        if (i == need.size()) { bc[0] = c; System.arraycopy(cur, 0, best, 0, cur.length); return; }
        SliceInfo.Filament f = need.get(i);
        for (int j = 0; j < id.length; j++) {
            if (zan[j] || !has[j] || !mozhno(f.type, mat[j])) continue;
            double d = sem(f.type).equals(sem(mat[j])) ? 0 : 1000;
            d += raznica(f.color, col[j]) + (id[j] == f.id ? 0 : 4);
            zan[j] = true; cur[i] = j;
            perebor(need, id, has, mat, col, i + 1, c + d, cur, zan, best, bc);
            zan[j] = false;
        }
    }

    /** 0…100; цвет неизвестен — 0. */
    static double raznica(String a, String b) {
        int x = rgb(a), y = rgb(b);
        if (x < 0 || y < 0) return 0;
        double r = (x >> 16 & 255) - (y >> 16 & 255), g = (x >> 8 & 255) - (y >> 8 & 255), l = (x & 255) - (y & 255);
        return Math.sqrt((r * r + g * g + l * l) / 3) / 2.55;
    }

    private static int rgb(String s) {
        try { return s == null || !s.startsWith("#") || s.length() < 7 ? -1 : Integer.parseInt(s.substring(1, 7), 16); } catch (NumberFormatException e) { return -1; }
    }

    private static final Pattern TEMP = Pattern.compile("^(M10[49])\\s+S(\\d+)(?:\\s+T(\\d))?\\s*$"), ADV = Pattern.compile("ADVANCE=([\\d.]+)"), TN = Pattern.compile("^T(\\d)\\s*$");

    /** slot[i] — новый слот (с нуля) бывшего слота i; to[i] — материал в нём. Незанятые i — slot[i] = -1. */
    public static void sdelat(File in, File out, SliceInfo si, int[] slot, String[] to) throws IOException {
        int n = 4;
        boolean[] zan = new boolean[n];
        int[] m = slot.clone();
        for (int i = 0; i < n; i++) if (m[i] >= 0) { if (m[i] >= n || zan[m[i]]) throw new IOException("два пластика в одном слоте"); zan[m[i]] = true; }
        for (int i = 0; i < n; i++) if (m[i] < 0) for (int j = 0; j < n; j++) if (!zan[j]) { m[i] = j; zan[j] = true; break; }
        String[] from = new String[n];
        double[] gr = new double[n];
        boolean[] est = new boolean[n];
        for (SliceInfo.Filament f : si.filaments) if (f.id >= 1 && f.id <= n) { from[f.id - 1] = f.type; gr[f.id - 1] = f.grams; est[f.id - 1] = true; }
        int[] a = new int[n], b = new int[n];
        int stol = 0;
        for (int i = 0; i < n; i++) if (est[i]) {
            if (!mozhno(from[i], to[i])) throw new IOException("из " + from[i] + " в " + to[i] + " перевести нельзя");
            a[i] = vid(from[i]); b[i] = vid(to[i]);
            if (a[i] == DRUGOI) a[i] = b[i] = PLA;                                   // тот же материал — без пересчёта
            else if (a[i] != b[i]) stol = Math.max(stol, STOL[b[i]]);
        }
        if (stol > 0) for (int i = 0; i < n; i++) if (est[i] && vid(to[i]) != DRUGOI) stol = Math.max(stol, STOL[vid(to[i])]);
        int[] base = osnova(in);
        String ids = "", types = "", cols = "";
        String[] nt = new String[n];
        double[] ng = new double[n];
        double sum = 0;
        for (int i = 0; i < n; i++) if (est[i]) { nt[m[i]] = to[i]; ng[m[i]] = gr[i] * PLOT[b[i]] / PLOT[a[i]]; sum += ng[m[i]]; }
        for (int j = 0; j < n; j++) {
            if (nt[j] != null) ids += (ids.isEmpty() ? "" : ",") + (j + 1);
            types += (j == 0 ? "" : ";") + (nt[j] == null ? firstNot(nt) : nt[j]);
            cols += (j == 0 ? "" : ",") + String.format(Locale.ROOT, "%.2f", ng[j]);
        }
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(in), StandardCharsets.UTF_8), 1 << 16);
             BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            int cur = 0;
            boolean shapka = false;
            while ((l = r.readLine()) != null) {
                char c = l.isEmpty() ? ' ' : l.charAt(0);
                if (c == 'T') {
                    Matcher t = TN.matcher(l);
                    if (t.find()) { cur = Integer.parseInt(t.group(1)); if (cur >= n) throw new IOException("в файле больше четырёх пластиков"); l = "T" + m[cur]; }
                } else if (c == 'M' && (l.startsWith("M104") || l.startsWith("M109"))) {
                    Matcher t = TEMP.matcher(l);
                    if (!t.find()) throw new IOException("непонятная строка: " + l);
                    int old = t.group(3) == null ? cur : Integer.parseInt(t.group(3)), s = Integer.parseInt(t.group(2));
                    if (old >= n) throw new IOException("в файле больше четырёх пластиков");
                    if (s >= 150 && a[old] != b[old] && base[old] > 0) s = Math.max(150, s + SOPLO[b[old]] - base[old]);
                    l = t.group(1) + " S" + s + (t.group(3) == null ? "" : " T" + m[old]);
                } else if (c == 'M' && l.startsWith("M106 S") && a[cur] != b[cur]) {
                    int s = Integer.parseInt(l.substring(6).trim());
                    l = "M106 S" + (b[cur] == PETG ? (int) Math.round(s * .6) : Math.min(255, (int) Math.round(s / .6)));
                } else if (c == 'M' && stol > 0 && (l.startsWith("M140 S") || l.startsWith("M190 S"))) {
                    if (Integer.parseInt(l.substring(6).trim()) > 0) l = l.substring(0, 6) + stol;
                } else if (c == 'S' && l.startsWith("SET_PRESSURE_ADVANCE") && a[cur] != b[cur]) {
                    Matcher t = ADV.matcher(l);
                    if (t.find()) l = l.substring(0, t.start(1)) + String.format(Locale.ROOT, "%.4f", Double.parseDouble(t.group(1)) * (b[cur] == PETG ? 1.3 : 1 / 1.3)) + l.substring(t.end(1));
                } else if (c == ';') {
                    if (l.startsWith("; filament: ") && !shapka) { l = "; filament: " + ids; shapka = true; }
                    else if (l.startsWith("; filament used [g]")) l = "; filament used [g] = " + cols;
                    else if (l.startsWith("; total filament used [g]")) l = String.format(Locale.ROOT, "; total filament used [g] = %.2f", sum);
                    else if (l.startsWith("; filament_type")) l = "; filament_type = " + types;
                    else if (l.startsWith("; filament_colour")) continue;                 // цвета были прежних катушек
                }
                w.write(l); w.write('\n');
            }
        }
    }

    private static String firstNot(String[] a) { for (String s : a) if (s != null) return s; return ""; }

    /** Рабочая температура каждой головки — самая частая из 180° и выше. */
    private static int[] osnova(File in) throws IOException {
        Map<Integer, Map<Integer, Integer>> h = new HashMap<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(in), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            int cur = 0;
            while ((l = r.readLine()) != null) {
                if (l.isEmpty() || l.charAt(0) != 'M' && l.charAt(0) != 'T') continue;
                Matcher t = TN.matcher(l);
                if (t.find()) { cur = Integer.parseInt(t.group(1)); continue; }
                if (!l.startsWith("M109")) continue;                                  // ждём нагрева перед печатью — это и есть рабочая
                t = TEMP.matcher(l);
                if (t.find() && Integer.parseInt(t.group(2)) >= 180) h.computeIfAbsent(t.group(3) == null ? cur : Integer.parseInt(t.group(3)), k -> new HashMap<>()).merge(Integer.parseInt(t.group(2)), 1, Integer::sum);
            }
        }
        int[] o = new int[10];
        for (Map.Entry<Integer, Map<Integer, Integer>> e : h.entrySet()) { int c = 0; for (Map.Entry<Integer, Integer> q : e.getValue().entrySet()) if (q.getValue() > c) { c = q.getValue(); o[e.getKey()] = q.getKey(); } }
        return o;
    }
}
