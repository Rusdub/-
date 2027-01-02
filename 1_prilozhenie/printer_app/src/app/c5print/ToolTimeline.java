package app.c5print;

import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Смены сопел по файлу печати: где в файле и на какой минуте каждое сопло берётся в работу. По месту печати
 * (доля пройденного файла) — сколько раз сопло уже включалось, сколько ещё осталось и через сколько минут
 * следующее включение. Время — по меткам файла (Cura ;TIME_ELAPSED, Orca/Bambu M73 R), подогнано под реальный ход печати.
 * .gcode и .gcode.3mf. Без Android.
 */
public final class ToolTimeline {
    public long[] off = new long[0];
    public byte[] tool = new byte[0];
    public float[] time = new float[0];          // секунды по файлу
    public long size;
    public int[] temp = new int[4];              // рабочая температура каждого сопла по файлу (0 — нет)
    public double total;
    long[] sOff; float[] sTime;                  // опорные точки «байт → секунда»
    long[] eOff = new long[0]; float[][] eCum = new float[0][];   // выдавлено каждым соплом, мм нити, к байту (точки через ~32 КБ)
    public float[] eTotal = new float[4];
    private float[] eZ = new float[0]; float zMax;               // высота печати к тем же точкам, мм
    private long[] ls;                            // начала строк, бит на байт файла (для точного размера копии, CopySize); null — файл слишком большой
    private static final long LS_MAX = 160L << 20;

    public static final class Info { public int done, left; public double nextMin = -1; public boolean active, used; }

    public static ToolTimeline build(File f) throws IOException {
        if (isZip(f)) {
            try (java.util.zip.ZipFile z = new java.util.zip.ZipFile(f)) {
                for (java.util.Enumeration<? extends java.util.zip.ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                    java.util.zip.ZipEntry ze = e.nextElement();
                    if (ze.getName().toLowerCase(Locale.ROOT).endsWith(".gcode")) try (InputStream in = z.getInputStream(ze)) { return read(in, ze.getSize()); }
                }
            }
            throw new IOException("в файле нет G-code");
        }
        try (InputStream in = new FileInputStream(f)) { return read(in, f.length()); }
    }

    static boolean isZip(File f) throws IOException {
        byte[] h = new byte[2];
        try (InputStream in = new FileInputStream(f)) { if (in.read(h) < 2) return false; }
        return h[0] == 'P' && h[1] == 'K';
    }

    static ToolTimeline read(InputStream raw) throws IOException { return read(raw, -1); }

    private static ToolTimeline read(InputStream raw, long expect) throws IOException {
        ToolTimeline t = new ToolTimeline();
        final long[] ls = expect > 0 && expect <= LS_MAX ? new long[(int) (expect >> 6) + 2] : null;
        MeshIO.FloatList ez = new MeshIO.FloatList();
        float z = 0, zPrint = 0;
        boolean abs = true;
        MeshIO.IntList tl = new MeshIO.IntList();
        List<Long> offs = new ArrayList<>(), sO = new ArrayList<>();
        MeshIO.FloatList sT = new MeshIO.FloatList();
        double totalCura = 0, m73Total = -1;
        int cur = -1;
        boolean rel = true;
        double lastE = 0;
        float[] cum = new float[4];
        List<Long> eo = new ArrayList<>();
        List<float[]> ec = new ArrayList<>();
        long nextSample = 0;
        long pos = 0, lineStart = 0;
        try (InputStream in = new BufferedInputStream(raw, 1 << 16)) {
            StringBuilder lb = new StringBuilder(96);
            int ch;
            while (true) {
                ch = in.read();
                if (ch != '\n' && ch >= 0) { if (lb.length() < 200) lb.append((char) ch); pos++; continue; }
                if (ch >= 0) pos++;
                String l = lb.toString().trim();
                lb.setLength(0);
                long here = lineStart;
                lineStart = pos;
                if (ls != null && here >> 6 < ls.length) ls[(int) (here >> 6)] |= 1L << (here & 63);
                if (here >= nextSample) { eo.add(here); ec.add(cum.clone()); ez.add(zPrint); nextSample = here + 32768; }
                if (abs && (l.startsWith("G1 ") || l.startsWith("G0 "))) {                  // высота: только там, где сопло ведёт нить
                    if (l.indexOf('Z') > 0) { double zv = num(l, 'Z'); if (zv >= 0) z = (float) zv; }
                    if (z != zPrint && l.indexOf('E') > 0 && l.indexOf('X') > 0 && num(l, 'E') > 0) { zPrint = z; t.zMax = Math.max(t.zMax, z); }
                } else if (l.startsWith("G90")) abs = true;
                else if (l.startsWith("G91")) abs = false;
                if ((l.startsWith("G1 ") || l.startsWith("G0 ") || l.startsWith("G2 ") || l.startsWith("G3 ")) && l.indexOf('E') > 0) {   // пластик этого сопла
                    double ev = num(l, 'E');
                    if (ev != -1 || l.contains("E-1")) {
                        double de = rel ? ev : ev - lastE;
                        if (!rel) lastE = ev;
                        if (cur >= 0 && cur < 4) cum[cur] = Math.max(0, cum[cur] + (float) de);   // откаты и возвраты — в сумме
                    }
                } else if (l.startsWith("M83")) rel = true;
                else if (l.startsWith("M82")) rel = false;
                else if (l.startsWith("G92") && l.contains("E")) { double ev = num(l, 'E'); lastE = ev < 0 ? 0 : ev; }
                if (l.length() >= 2 && l.charAt(0) == 'T' && Character.isDigit(l.charAt(1)) && (l.length() == 2 || !Character.isDigit(l.charAt(2)))) {
                    int k = l.charAt(1) - '0';
                    if (k != cur) { tl.add(k); offs.add(here); cur = k; }
                } else if (l.startsWith("M104") || l.startsWith("M109")) {                  // рабочая температура сопла (последняя)
                    double sv = num(l, 'S'), tv = num(l, 'T');
                    int k = tv >= 0 ? (int) tv : cur;
                    if (sv >= 170 && k >= 0 && k < 4) t.temp[k] = (int) Math.round(sv);
                } else if (l.startsWith(";TIME:")) {
                    try { totalCura = Double.parseDouble(l.substring(6).trim()); } catch (NumberFormatException ignored) { }
                } else if (l.startsWith("; estimated printing time") && totalCura <= 0) {   // наши художественные файлы: «= 1h 13m 42s»
                    java.util.regex.Matcher mt = java.util.regex.Pattern.compile("(\\d+)\\s*([dhms])").matcher(l.substring(l.indexOf('=') + 1));
                    double sec = 0;
                    while (mt.find()) { double v = Double.parseDouble(mt.group(1)); char u = mt.group(2).charAt(0); sec += u == 'd' ? v * 86400 : u == 'h' ? v * 3600 : u == 'm' ? v * 60 : v; }
                    if (sec > 0) totalCura = sec;
                } else if (l.startsWith(";TIME_ELAPSED:")) {
                    try { sO.add(here); sT.add(Float.parseFloat(l.substring(14).trim())); } catch (NumberFormatException ignored) { }
                } else if (l.startsWith("M73 ") && l.contains(" R")) {                       // Orca/Bambu: осталось минут
                    try {
                        double r = num(l, 'R');
                        if (r >= 0) { if (m73Total < 0) m73Total = r * 60; sO.add(here); sT.add((float) (m73Total - r * 60)); }
                    } catch (Exception ignored) { }
                }
                if (ch < 0) break;
            }
        }
        t.size = pos;
        if (ls == null || expect == pos) t.ls = ls;
        eo.add(pos); ec.add(cum.clone()); ez.add(zPrint);
        t.eZ = ez.toArray();
        t.eOff = new long[eo.size()];
        t.eCum = new float[eo.size()][];
        for (int i = 0; i < t.eOff.length; i++) { t.eOff[i] = eo.get(i); t.eCum[i] = ec.get(i); }
        t.eTotal = cum.clone();
        t.total = totalCura > 0 ? totalCura : Math.max(m73Total, 0);
        if (sO.isEmpty() && t.total > 0) { sO.add(0L); sT.add(0); sO.add(pos); sT.add((float) t.total); }
        t.sOff = new long[sO.size()];
        for (int i = 0; i < t.sOff.length; i++) t.sOff[i] = sO.get(i);
        t.sTime = sT.toArray();
        t.off = new long[offs.size()];
        for (int i = 0; i < t.off.length; i++) t.off[i] = offs.get(i);
        int[] tt = tl.toArray();
        t.tool = new byte[tt.length];
        t.time = new float[tt.length];
        for (int i = 0; i < tt.length; i++) { t.tool[i] = (byte) tt[i]; t.time[i] = (float) t.timeAt(t.off[i]); }
        return t;
    }

    static double num(String l, char k) {
        String c = l.contains(";") ? l.substring(0, l.indexOf(';')) : l;
        for (String q : c.split(" ")) if (q.length() > 1 && q.charAt(0) == k) try { return Double.parseDouble(q.substring(1)); } catch (NumberFormatException ignored) { }
        return -1;
    }

    /** Секунда по файлу для байта (между опорными точками — по доле байтов). */
    public double timeAt(long o) {
        if (sOff == null || sOff.length == 0) return total > 0 && size > 0 ? total * o / size : 0;
        int i = java.util.Arrays.binarySearch(sOff, o);
        if (i >= 0) return sTime[i];
        i = -i - 1;
        if (i == 0) return sTime[0] * (sOff[0] > 0 ? (double) o / sOff[0] : 0);
        if (i >= sOff.length) return sTime[sOff.length - 1];
        double f = (double) (o - sOff[i - 1]) / Math.max(1, sOff[i] - sOff[i - 1]);
        return sTime[i - 1] + (sTime[i] - sTime[i - 1]) * f;
    }

    /** Можно ли по этому файлу узнать точный размер копии на принтере. */
    boolean lines() { return ls != null; }

    /** Начинается ли на этом байте строка (или кончается файл). */
    boolean lineAt(long o) { return o == size || o >= 0 && o < size && (ls[(int) (o >> 6)] >>> (o & 63) & 1) != 0; }

    /** Начало следующей строки после байта o; size — строк больше нет. */
    long nextLine(long o) {
        int i = (int) (++o >> 6);
        if (i >= ls.length) return size;
        long w = ls[i] & -1L << (o & 63);
        while (w == 0) { if (++i >= ls.length) return size; w = ls[i]; }
        return Math.min(size, ((long) i << 6) + Long.numberOfTrailingZeros(w));
    }

    /** Высота печати к байту o, мм (с точностью до ~32 КБ файла). */
    float zAt(long o) {
        int i = java.util.Arrays.binarySearch(eOff, o);
        if (i < 0) i = -i - 2;
        return i < 0 || i >= eZ.length ? 0 : eZ[i];
    }

    /** В файле есть метки времени по ходу печати (а не только общее время). */
    boolean marks() { return sOff != null && sOff.length > 10 && size > 0; }

    /** До какого байта файла доходит печать к этой секунде (обратное к timeAt). */
    long byteAt(double sec) {
        long a = 0, b = size;
        while (b - a > 1) { long m = (a + b) >>> 1; if (timeAt(m) <= sec) a = m; else b = m; }
        return a;
    }

    /**
     * Для каждого сопла (0–3): progress — доля пройденного файла (как сообщает принтер), elapsed — сколько печать
     * уже идёт, секунд (для подгонки времени под реальную скорость).
     */
    public Info[] at(double progress, double elapsed) {
        long cur = (long) (Math.max(0, Math.min(1, progress)) * size);
        double tc = timeAt(cur);
        double k = tc > 120 && elapsed > 60 ? Math.max(0.3, Math.min(4, elapsed / tc)) : 1;
        Info[] r = new Info[4];
        for (int i = 0; i < 4; i++) r[i] = new Info();
        int last = -1;
        for (int e = 0; e < off.length; e++) {
            int tl = tool[e] & 0xFF;
            if (tl > 3) continue;
            Info in = r[tl];
            in.used = true;
            if (off[e] <= cur) { in.done++; last = tl; }
            else {
                in.left++;
                if (in.nextMin < 0) in.nextMin = Math.max(0, (time[e] - tc) * k / 60);
            }
        }
        if (last >= 0) r[last].active = true;
        return r;
    }

    /** Где печать: активное сопло, сколько секунд (по-настоящему) до следующей смены и до следующего включения каждого. */
    public static final class Now { public int active = -1; public double sinceChange = 0; public double toChange = -1; public double[] toUse = {-1, -1, -1, -1}; public double k = 1; }

    public Now now(double progress, double elapsed) {
        long cur = (long) (Math.max(0, Math.min(1, progress)) * size);
        double tc = timeAt(cur);
        Now n = new Now();
        n.k = tc > 120 && elapsed > 60 ? Math.max(0.3, Math.min(4, elapsed / tc)) : 1;
        for (int e = 0; e < off.length; e++) {
            int tl = tool[e] & 0xFF;
            if (off[e] <= cur) { n.active = tl; n.sinceChange = Math.max(0, (tc - time[e]) * n.k); continue; }
            double dt = Math.max(0, (time[e] - tc) * n.k);
            if (n.toChange < 0) n.toChange = dt;
            if (tl < 4 && n.toUse[tl] < 0) n.toUse[tl] = dt;
        }
        if (n.toChange < 0) n.toChange = Math.max(0, (total - tc) * n.k);              // до конца печати смен нет
        return n;
    }

    /** Сколько нити (мм) каждое сопло выдавило к доле progress пройденного файла. */
    public float[] extruded(double progress) {
        long cur = (long) (Math.max(0, Math.min(1, progress)) * size);
        if (eOff.length == 0) return new float[4];
        int i = java.util.Arrays.binarySearch(eOff, cur);
        if (i >= 0) return eCum[i].clone();
        i = -i - 1;
        if (i == 0) return new float[4];
        if (i >= eOff.length) return eCum[eOff.length - 1].clone();
        double f = (double) (cur - eOff[i - 1]) / Math.max(1, eOff[i] - eOff[i - 1]);
        float[] r = new float[4];
        for (int k = 0; k < 4; k++) r[k] = (float) (eCum[i - 1][k] + (eCum[i][k] - eCum[i - 1][k]) * f);
        return r;
    }

    /** Граммы для мм нити 1,75 мм по материалу. */
    public static double grams(double mm, String mat) {
        String m = mat == null ? "" : mat.toUpperCase(Locale.ROOT);
        double rho = m.startsWith("PLA") ? 1.24 : m.startsWith("ABS") ? 1.04 : m.startsWith("ASA") ? 1.07 : m.startsWith("TPU") ? 1.21 : m.startsWith("PA") ? 1.14 : 1.27;
        return mm * Math.PI * 0.875 * 0.875 / 1000 * rho;
    }

    /** Коротко для плашки: «12 мин», «1 ч 05». */
    public static String shortText(double min) {
        int m = (int) Math.round(min);
        return m < 60 ? Math.max(1, m) + " мин" : String.format(Locale.ROOT, "%d ч %02d", m / 60, m % 60);
    }

    /** «через 12 мин», «через 1 ч 05 мин». */
    public static String inText(double min) {
        if (min < 1) return "меньше минуты";
        int m = (int) Math.round(min);
        return m < 60 ? m + " мин" : String.format(Locale.ROOT, "%d ч %02d мин", m / 60, m % 60);
    }
}
