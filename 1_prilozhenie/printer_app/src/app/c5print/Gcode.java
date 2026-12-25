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
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Работа с простым .gcode: габарит печати на столе и сдвиг печати в свободное место.
 * Сдвигаются только ходы самой модели — после конца стартового кода (;start_gcode end или первого ;LAYER_CHANGE),
 * стартовая линия прочистки сопла остаётся на своём месте.
 */
public final class Gcode {
    public static final double BED = 256.0;
    private static final Pattern AX = Pattern.compile("([XY])(-?\\d*\\.?\\d+)");

    private Gcode() { }

    /** Нарезка для просмотра: по слоям — отрезки с выдавливанием (x1,y1,x2,y2), прореженные до ~0,4 мм. */
    public static class Model {
        public final java.util.List<float[]> layers = new java.util.ArrayList<>();
        public final java.util.List<Float> z = new java.util.ArrayList<>();
        public double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, zmax;
        public long segments;
        final boolean[] cells = new boolean[256 * 256];          // клетки стола 1 мм, где есть пластик

        public double cx() { return (x0 + x1) / 2; }
        public double cy() { return (y0 + y1) / 2; }
    }

    private static boolean isBodyStart(String l) { return l.startsWith(";start_gcode end") || l.startsWith(";LAYER_CHANGE"); }

    private static boolean isBodyEnd(String l) { return l.startsWith(";end_gcode") || l.startsWith("; EXECUTABLE_BLOCK_END") || l.startsWith(";TYPE:Custom") && false; }

    /** Соединённые отрезки короче шага сливаются в один. Возвращает новую длину (на месте). */
    private static int thin(float[] s, int n, double step) {
        int k = 0;
        for (int i = 0; i < n; ) {
            float ax = s[i], ay = s[i + 1];
            int j = i;
            while (j + 4 < n && s[j + 4] == s[j + 2] && s[j + 5] == s[j + 3] && Math.hypot(s[j + 2] - ax, s[j + 3] - ay) < step) j += 4;
            float bx = s[j + 2], by = s[j + 3];
            s[k++] = ax; s[k++] = ay; s[k++] = bx; s[k++] = by;
            i = j + 4;
        }
        return k;
    }

    /** Есть ли нити внутри прямоугольника стола (после переноса, поворота и масштаба). */
    public static boolean hits(Model m, double dx, double dy, double rotDeg, double scale, double x0, double y0, double x1, double y1) {
        double a = Math.toRadians(rotDeg), ca = Math.cos(a) * scale, sa = Math.sin(a) * scale, cx = m.cx(), cy = m.cy();
        for (int c = 0; c < m.cells.length; c++) {
            if (!m.cells[c]) continue;
            double ux = c % 256 + 0.5 - cx, uy = c / 256 + 0.5 - cy, qx = cx + dx + ux * ca - uy * sa, qy = cy + dy + ux * sa + uy * ca;
            if (qx > x0 && qx < x1 && qy > y0 && qy < y1) return true;
        }
        return false;
    }

    /** Разбор файла для просмотра. maxSeg — предел отрезков: стало больше — шаг растёт и уже прочитанные слои прореживаются так же, верх не теряется. */
    public static Model parse(File f, long maxSeg) throws IOException {
        Model m = new Model();
        double x = 0, y = 0, zc = 0, lx = 0, ly = 0;
        boolean body = false;
        double minStep = 0.4;                                    // шаг прореживания
        float[] buf = new float[4096];
        int n = 0;
        double layerZ = 0;
        boolean pendingZ = false;                       // Cura: «;LAYER:n», а высота слоя — в следующем ходе с Z
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (!body) { if (isBodyStart(l)) body = true; else continue; }
                if (isBodyEnd(l)) break;
                if (l.startsWith(";LAYER:")) {
                    if (n > 0) { m.layers.add(java.util.Arrays.copyOf(buf, n)); m.z.add((float) zc); n = 0; }
                    pendingZ = true;
                    continue;
                }
                if (l.startsWith(";LAYER_CHANGE") || l.startsWith(";Z:")) {
                    if (l.startsWith(";Z:")) {
                        try { layerZ = Double.parseDouble(l.substring(3).trim()); } catch (NumberFormatException ignored) { }
                        if (n > 0) { m.layers.add(java.util.Arrays.copyOf(buf, n)); m.z.add((float) zc); n = 0; }
                        zc = layerZ;
                    }
                    continue;
                }
                if (!(l.startsWith("G1 ") || l.startsWith("G0 ") || l.startsWith("G2 ") || l.startsWith("G3 "))) continue;
                int c = l.indexOf(';');
                String cmd = c >= 0 ? l.substring(0, c) : l;
                double nx = x, ny = y;
                boolean e = false, xy = false;
                for (String t : cmd.split(" ")) {
                    if (t.isEmpty()) continue;
                    char k = t.charAt(0);
                    try {
                        if (k == 'X') { nx = Double.parseDouble(t.substring(1)); xy = true; }
                        else if (k == 'Y') { ny = Double.parseDouble(t.substring(1)); xy = true; }
                        else if (k == 'E') e = Double.parseDouble(t.substring(1)) > 0;
                        else if (k == 'Z' && pendingZ) { zc = Double.parseDouble(t.substring(1)); pendingZ = false; }
                    } catch (NumberFormatException ignored) { }
                }
                if (xy && e) {
                    m.x0 = Math.min(m.x0, Math.min(x, nx)); m.x1 = Math.max(m.x1, Math.max(x, nx));
                    m.y0 = Math.min(m.y0, Math.min(y, ny)); m.y1 = Math.max(m.y1, Math.max(y, ny));
                    m.zmax = Math.max(m.zmax, zc);
                    int q = Math.max(1, (int) Math.ceil(Math.hypot(nx - x, ny - y)));
                    for (int i = 0; i <= q; i++) {
                        int gx = (int) (x + (nx - x) * i / q), gy = (int) (y + (ny - y) * i / q);
                        if (gx >= 0 && gy >= 0 && gx < 256 && gy < 256) m.cells[gy * 256 + gx] = true;
                    }
                    if (Math.hypot(nx - lx, ny - ly) >= minStep || n == 0) {
                        if (n + 4 > buf.length) buf = java.util.Arrays.copyOf(buf, buf.length * 2);
                        buf[n++] = (float) lx; buf[n++] = (float) ly; buf[n++] = (float) nx; buf[n++] = (float) ny;
                        m.segments++;
                        lx = nx; ly = ny;
                    }
                } else if (xy) { lx = nx; ly = ny; }
                x = nx; y = ny;
                if (m.segments > maxSeg && minStep < 20) {
                    minStep *= 1.5; m.segments = 0;
                    for (int i = 0; i < m.layers.size(); i++) {
                        float[] s = m.layers.get(i); int k = thin(s, s.length, minStep);
                        if (k < s.length) m.layers.set(i, java.util.Arrays.copyOf(s, k));
                        m.segments += k / 4;
                    }
                    n = thin(buf, n, minStep); m.segments += n / 4;
                }
            }
        }
        if (n > 0) { m.layers.add(java.util.Arrays.copyOf(buf, n)); m.z.add((float) zc); }
        return m;
    }

    /**
     * Перенос, поворот и масштаб готовой нарезки (относительно центра модели cx, cy):
     * X/Y (и дуги I/J) поворачиваются и масштабируются, Z слоёв умножается на scale, выдавливание на ходах — на scale²
     * (высота слоя растёт вместе с размером, ширина линии остаётся). Стартовая линия прочистки и конец файла не трогаются.
     * Разумные пределы масштаба — 0,7…1,3: толщина стенок и число периметров при этом не меняются.
     */
    public static void transform(File in, File out, double cx, double cy, double dx, double dy, double rotDeg, double scale) throws IOException {
        double a = Math.toRadians(rotDeg), ca = Math.cos(a) * scale, sa = Math.sin(a) * scale;
        double eK = scale * scale;
        boolean body = false, ended = false;
        double x = 0, y = 0;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(in), StandardCharsets.UTF_8), 1 << 16);
             BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (!body && isBodyStart(l)) body = true;
                if (body && !ended && isBodyEnd(l)) ended = true;
                boolean move = l.startsWith("G1 ") || l.startsWith("G0 ") || l.startsWith("G2 ") || l.startsWith("G3 ");
                if (!body || ended || !move) {
                    if (body && !ended && scale != 1 && l.startsWith(";Z:")) {
                        try { l = ";Z:" + fmt(Double.parseDouble(l.substring(3).trim()) * scale); } catch (NumberFormatException ignored) { }
                    }
                    w.write(l); w.write('\n');
                    continue;
                }
                int c = l.indexOf(';');
                String cmd = c >= 0 ? l.substring(0, c).trim() : l.trim(), tail = c >= 0 ? " " + l.substring(c) : "";
                String[] t = cmd.split("\\s+");
                Double nx = null, ny = null, ii = null, jj = null;
                for (String q : t) {
                    if (q.length() < 2) continue;
                    try {
                        switch (q.charAt(0)) {
                            case 'X': nx = Double.parseDouble(q.substring(1)); break;
                            case 'Y': ny = Double.parseDouble(q.substring(1)); break;
                            case 'I': ii = Double.parseDouble(q.substring(1)); break;
                            case 'J': jj = Double.parseDouble(q.substring(1)); break;
                            default:
                        }
                    } catch (NumberFormatException ignored) { }
                }
                boolean xy = nx != null || ny != null;
                double px = nx != null ? nx : x, py = ny != null ? ny : y;
                double ux = px - cx, uy = py - cy;
                double qx = cx + dx + ux * ca - uy * sa, qy = cy + dy + ux * sa + uy * ca;
                StringBuilder sb = new StringBuilder(t[0]);
                for (int k = 1; k < t.length; k++) {
                    String q = t[k];
                    if (q.isEmpty()) continue;
                    char ch = q.charAt(0);
                    sb.append(' ');
                    try {
                        if (ch == 'X' || ch == 'Y') continue;                    // допишем ниже парой
                        else if (ch == 'I' || ch == 'J') continue;
                        else if (ch == 'Z' && scale != 1) sb.append('Z').append(fmt(Double.parseDouble(q.substring(1)) * scale));
                        else if (ch == 'E' && xy && eK != 1) sb.append('E').append(fmt5(Double.parseDouble(q.substring(1)) * eK));
                        else sb.append(q);
                    } catch (NumberFormatException ex) { sb.append(q); }
                }
                String s2 = sb.toString().replaceAll("\\s+", " ").trim();
                StringBuilder o = new StringBuilder(t[0]);
                if (xy) o.append(" X").append(fmt(qx)).append(" Y").append(fmt(qy));
                if (ii != null || jj != null) {
                    double vi = ii == null ? 0 : ii, vj = jj == null ? 0 : jj;
                    o.append(" I").append(fmt(vi * ca - vj * sa)).append(" J").append(fmt(vi * sa + vj * ca));
                }
                String rest = s2.length() > t[0].length() ? s2.substring(t[0].length()) : "";
                w.write(o + rest + tail);
                w.write('\n');
                x = px; y = py;
            }
        }
    }

    private static String fmt(double v) { return String.format(Locale.ROOT, "%.3f", v); }

    private static String fmt5(double v) { return String.format(Locale.ROOT, "%.5f", v); }

    /** Габарит модели после переноса/поворота/масштаба — по прямоугольнику исходного габарита. */
    public static double[] transformedBox(Model m, double dx, double dy, double rotDeg, double scale) {
        double a = Math.toRadians(rotDeg), ca = Math.cos(a) * scale, sa = Math.sin(a) * scale;
        double cx = m.cx(), cy = m.cy(), x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
        for (double[] p : new double[][]{{m.x0, m.y0}, {m.x1, m.y0}, {m.x0, m.y1}, {m.x1, m.y1}}) {
            double ux = p[0] - cx, uy = p[1] - cy, qx = cx + dx + ux * ca - uy * sa, qy = cy + dy + ux * sa + uy * ca;
            x0 = Math.min(x0, qx); x1 = Math.max(x1, qx); y0 = Math.min(y0, qy); y1 = Math.max(y1, qy);
        }
        return new double[]{x0, y0, x1, y1};
    }

    /** [xmin, ymin, xmax, ymax] по ходам с выдавливанием после стартового кода; null — не удалось. */
    public static double[] footprint(File f) throws IOException {
        double x = 0, y = 0, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
        boolean body = false;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (!body) {
                    if (l.startsWith(";start_gcode end") || l.startsWith(";LAYER_CHANGE")) body = true;
                    continue;
                }
                if (!(l.startsWith("G1 ") || l.startsWith("G0 ") || l.startsWith("G2 ") || l.startsWith("G3 "))) continue;
                int c = l.indexOf(';');
                String cmd = c >= 0 ? l.substring(0, c) : l;
                Matcher m = AX.matcher(cmd);
                double nx = x, ny = y;
                while (m.find()) {
                    double v = Double.parseDouble(m.group(2));
                    if (m.group(1).equals("X")) nx = v; else ny = v;
                }
                boolean extrude = cmd.matches(".*\\sE\\d*\\.?\\d+.*") && !cmd.contains("E-");
                if (extrude) {
                    x0 = Math.min(x0, Math.min(x, nx)); x1 = Math.max(x1, Math.max(x, nx));
                    y0 = Math.min(y0, Math.min(y, ny)); y1 = Math.max(y1, Math.max(y, ny));
                }
                x = nx; y = ny;
            }
        }
        return x1 < x0 ? null : new double[]{x0, y0, x1, y1};
    }

    /** Копия файла, где модель сдвинута на (dx, dy) мм. */
    public static void shift(File in, File out, double dx, double dy) throws IOException {
        boolean body = false;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(in), StandardCharsets.UTF_8), 1 << 16);
             BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                if (!body && (l.startsWith(";start_gcode end") || l.startsWith(";LAYER_CHANGE"))) body = true;
                if (body && (l.startsWith("G1 ") || l.startsWith("G0 ") || l.startsWith("G2 ") || l.startsWith("G3 "))) {
                    int c = l.indexOf(';');
                    String cmd = c >= 0 ? l.substring(0, c) : l, tail = c >= 0 ? l.substring(c) : "";
                    Matcher m = AX.matcher(cmd);
                    StringBuffer sb = new StringBuffer();
                    while (m.find()) {
                        double v = Double.parseDouble(m.group(2)) + (m.group(1).equals("X") ? dx : dy);
                        m.appendReplacement(sb, m.group(1) + String.format(Locale.ROOT, "%.3f", v));
                    }
                    m.appendTail(sb);
                    l = sb + tail;
                }
                w.write(l);
                w.write('\n');
            }
        }
    }

    /**
     * Где на столе поставить печать, чтобы не задеть занятые места. occupied — прямоугольники [x0,y0,x1,y1] в мм.
     * Возвращает сдвиг {dx, dy} или null, если места нет. Отступ от занятого — margin, от края стола — 8 мм,
     * правый передний угол (линия прочистки сопла) всегда считается занятым.
     */
    public static double[] findSpot(double[] fp, double[][] occupied, double margin) {
        double w = fp[2] - fp[0], d = fp[3] - fp[1];
        double best = 1e18;
        double[] res = null;
        java.util.List<double[]> occ = new java.util.ArrayList<>(java.util.Arrays.asList(occupied));
        occ.add(new double[]{206, 0, 256, 14});                              // линия прочистки
        for (double x = 8; x + w <= BED - 8; x += 4) {
            for (double y = 8; y + d <= BED - 8; y += 4) {
                boolean ok = true;
                for (double[] o : occ)
                    if (x < o[2] + margin && x + w > o[0] - margin && y < o[3] + margin && y + d > o[1] - margin) { ok = false; break; }
                if (!ok) continue;
                double dx = x - fp[0], dy = y - fp[1];
                double cost = dx * dx + dy * dy;                             // ближе к исходному месту
                if (cost < best) { best = cost; res = new double[]{dx, dy}; }
            }
        }
        return res;
    }
}
