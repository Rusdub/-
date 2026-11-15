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
