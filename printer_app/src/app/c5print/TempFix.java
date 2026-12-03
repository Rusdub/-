package app.c5print;

import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Температуры файла — под пластик, который реально заправлен. Файл, нарезанный под PLA, после каждой смены сопла
 * снова греет сопло до температуры PLA; здесь все рабочие температуры каждого сопла сдвигаются к нужному пластику
 * (разница первого слоя и остальных сохраняется), дежурные (ниже 170°) и выключение не трогаются, стол — тоже.
 * Работает с .gcode и .gcode.3mf (внутри — G-code и его md5). Без Android.
 */
public final class TempFix {
    private TempFix() { }

    /** Рабочая температура сопла / стола по материалу (как в профилях нарезки приложения). */
    public static int nozzle(String mat) {
        String m = mat == null ? "" : mat.toUpperCase(Locale.ROOT);
        if (m.startsWith("PLA")) return 210;
        if (m.startsWith("PETG")) return 245;
        if (m.startsWith("ABS") || m.startsWith("ASA")) return 260;
        if (m.startsWith("TPU")) return 230;
        if (m.startsWith("PA")) return 280;
        return 0;
    }

    public static int bed(String mat) {
        String m = mat == null ? "" : mat.toUpperCase(Locale.ROOT);
        if (m.startsWith("PLA")) return 60;
        if (m.startsWith("PETG")) return 85;
        if (m.startsWith("ABS") || m.startsWith("ASA")) return 100;
        if (m.startsWith("TPU")) return 45;
        if (m.startsWith("PA")) return 90;
        return 0;
    }

    public static final class Result { public int lines; public final Map<Integer, int[]> tools = new HashMap<>(); public int bedFrom, bedTo; }

    static final Pattern S = Pattern.compile("\\bS(\\d+(?:\\.\\d+)?)"), T = Pattern.compile("\\bT(\\d)"), TARGET = Pattern.compile("TARGET=(\\d+(?:\\.\\d+)?)"),
            HEATER = Pattern.compile("HEATER=extruder(\\d?)");

    /**
     * toolTemp — сопло (с нуля) → нужная рабочая температура; bedTemp — нужный стол (0 — не менять).
     * out — исправленный файл (того же вида, что in).
     */
    public static Result fix(File in, File out, Map<Integer, Integer> toolTemp, int bedTemp) throws IOException {
        if (isZip(in)) return fixZip(in, out, toolTemp, bedTemp);
        Result r = new Result();
        Map<Integer, Map<Integer, Integer>> hist = new HashMap<>();
        Map<Integer, Integer> bedHist = new HashMap<>();
        scan(in, hist, bedHist);
        Map<Integer, Integer> base = new HashMap<>();
        for (Map.Entry<Integer, Map<Integer, Integer>> e : hist.entrySet()) base.put(e.getKey(), mode(e.getValue()));
        int bedBase = mode(bedHist);
        try (BufferedReader br = new BufferedReader(new InputStreamReader(new FileInputStream(in), StandardCharsets.UTF_8), 1 << 16);
             BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            int cur = 0;
            while ((l = br.readLine()) != null) {
                String c = l.contains(";") ? l.substring(0, l.indexOf(';')) : l;
                String ct = c.trim();
                if (ct.length() >= 2 && ct.charAt(0) == 'T' && Character.isDigit(ct.charAt(1)) && (ct.length() == 2 || !Character.isDigit(ct.charAt(2)))) cur = ct.charAt(1) - '0';
                String n = l;
                if (ct.startsWith("M104") || ct.startsWith("M109")) {
                    Matcher tm = T.matcher(c), sm = S.matcher(c);
                    int tool = tm.find() ? Integer.parseInt(tm.group(1)) : cur;
                    if (sm.find()) n = shift(l, c, sm, tool, toolTemp, base, r);
                } else if (ct.startsWith("SET_HEATER_TEMPERATURE")) {
                    Matcher hm = HEATER.matcher(c), tg = TARGET.matcher(c);
                    if (hm.find() && tg.find()) {
                        int tool = hm.group(1).isEmpty() ? 0 : Integer.parseInt(hm.group(1));
                        n = shift(l, c, tg, tool, toolTemp, base, r);
                    } else if (c.contains("HEATER=heater_bed") && tg.find() && bedTemp > 0) n = bedShift(l, c, tg, bedBase, bedTemp, r);
                } else if ((ct.startsWith("M140") || ct.startsWith("M190")) && bedTemp > 0) {
                    Matcher sm = S.matcher(c);
                    if (sm.find()) n = bedShift(l, c, sm, bedBase, bedTemp, r);
                }
                w.write(n); w.write('\n');
            }
        }
        return r;
    }

    static String shift(String l, String c, Matcher m, int tool, Map<Integer, Integer> want, Map<Integer, Integer> base, Result r) {
        Integer to = want.get(tool);
        double v = Double.parseDouble(m.group(1));
        if (to == null || v < 170) return l;                                         // дежурная / выключено — как есть
        int b = base.getOrDefault(tool, (int) Math.round(v));
        int nv = (int) Math.round(Math.max(to - 15, Math.min(to + 15, to + (v - b))));
        if (nv == (int) Math.round(v)) return l;
        r.lines++;
        r.tools.putIfAbsent(tool, new int[]{b, to});
        return c.substring(0, m.start(1)) + nv + c.substring(m.end(1)) + l.substring(c.length());
    }

    static String bedShift(String l, String c, Matcher m, int base, int to, Result r) {
        double v = Double.parseDouble(m.group(1));
        if (v < 1) return l;
        int nv = (int) Math.round(Math.max(to - 10, Math.min(to + 10, to + (v - base))));
        if (nv == (int) Math.round(v)) return l;
        r.lines++; r.bedFrom = base; r.bedTo = to;
        return c.substring(0, m.start(1)) + nv + c.substring(m.end(1)) + l.substring(c.length());
    }

    static void scan(File in, Map<Integer, Map<Integer, Integer>> hist, Map<Integer, Integer> bedHist) throws IOException {
        try (BufferedReader br = new BufferedReader(new InputStreamReader(new FileInputStream(in), StandardCharsets.UTF_8), 1 << 16)) {
            String l;
            int cur = 0;
            while ((l = br.readLine()) != null) {
                String c = l.contains(";") ? l.substring(0, l.indexOf(';')) : l, ct = c.trim();
                if (ct.length() >= 2 && ct.charAt(0) == 'T' && Character.isDigit(ct.charAt(1)) && (ct.length() == 2 || !Character.isDigit(ct.charAt(2)))) cur = ct.charAt(1) - '0';
                if (ct.startsWith("M104") || ct.startsWith("M109")) {
                    Matcher tm = T.matcher(c), sm = S.matcher(c);
                    int tool = tm.find() ? Integer.parseInt(tm.group(1)) : cur;
                    if (sm.find()) { int v = (int) Math.round(Double.parseDouble(sm.group(1))); if (v >= 170) hist.computeIfAbsent(tool, k -> new HashMap<>()).put(-1, v); }
                } else if (ct.startsWith("SET_HEATER_TEMPERATURE")) {
                    Matcher hm = HEATER.matcher(c), tg = TARGET.matcher(c);
                    if (hm.find() && tg.find()) { int v = (int) Math.round(Double.parseDouble(tg.group(1))); int tool = hm.group(1).isEmpty() ? 0 : Integer.parseInt(hm.group(1)); if (v >= 170) hist.computeIfAbsent(tool, k -> new HashMap<>()).put(-1, v); }
                    else if (c.contains("HEATER=heater_bed") && tg.find()) { int v = (int) Math.round(Double.parseDouble(tg.group(1))); if (v > 0) bedHist.put(-1, v); }
                } else if (ct.startsWith("M140") || ct.startsWith("M190")) {
                    Matcher sm = S.matcher(c);
                    if (sm.find()) { int v = (int) Math.round(Double.parseDouble(sm.group(1))); if (v > 0) bedHist.put(-1, v); }
                }
            }
        }
    }

    /** Основная температура — последняя рабочая в файле (первый слой обычно отличается, а дальше — эта). */
    static int mode(Map<Integer, Integer> h) {
        if (h.containsKey(-1)) return h.get(-1);
        int best = 0, bn = -1;
        for (Map.Entry<Integer, Integer> e : h.entrySet()) if (e.getValue() > bn || e.getValue() == bn && e.getKey() > best) { bn = e.getValue(); best = e.getKey(); }
        return best;
    }

    static boolean isZip(File f) throws IOException {
        byte[] h = new byte[2];
        try (InputStream in = new FileInputStream(f)) { if (in.read(h) < 2) return false; }
        return h[0] == 'P' && h[1] == 'K';
    }

    /** .gcode.3mf: G-code внутри исправить, его md5 пересчитать, остальное — как было. */
    static Result fixZip(File in, File out, Map<Integer, Integer> toolTemp, int bedTemp) throws IOException {
        Result total = new Result();
        File tmpDir = new File(out.getParentFile(), out.getName() + "_tmp");
        tmpDir.mkdirs();
        Map<String, String> md5 = new HashMap<>();
        try (java.util.zip.ZipFile z = new java.util.zip.ZipFile(in);
             java.util.zip.ZipOutputStream zo = new java.util.zip.ZipOutputStream(new FileOutputStream(out))) {
            // сначала G-code (нужны их новые md5)
            Map<String, File> fixed = new HashMap<>();
            for (java.util.Enumeration<? extends java.util.zip.ZipEntry> en = z.entries(); en.hasMoreElements(); ) {
                java.util.zip.ZipEntry e = en.nextElement();
                if (!e.getName().toLowerCase(Locale.ROOT).endsWith(".gcode")) continue;
                File src = new File(tmpDir, "in" + fixed.size()), dst = new File(tmpDir, "out" + fixed.size());
                try (InputStream is = z.getInputStream(e)) { java.nio.file.Files.copy(is, src.toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING); }
                Result r = fix(src, dst, toolTemp, bedTemp);
                total.lines += r.lines; total.tools.putAll(r.tools);
                if (r.bedTo > 0) { total.bedFrom = r.bedFrom; total.bedTo = r.bedTo; }
                src.delete();
                fixed.put(e.getName(), dst);
                md5.put(e.getName() + ".md5", md5(dst));
            }
            for (java.util.Enumeration<? extends java.util.zip.ZipEntry> en = z.entries(); en.hasMoreElements(); ) {
                java.util.zip.ZipEntry e = en.nextElement();
                java.util.zip.ZipEntry ne = new java.util.zip.ZipEntry(e.getName());
                zo.putNextEntry(ne);
                if (fixed.containsKey(e.getName())) java.nio.file.Files.copy(fixed.get(e.getName()).toPath(), zo);
                else if (md5.containsKey(e.getName())) {
                    String old;
                    try (InputStream is = z.getInputStream(e)) { old = new String(readAll(is), StandardCharsets.UTF_8).trim(); }
                    String nw = md5.get(e.getName());
                    zo.write((old.equals(old.toLowerCase(Locale.ROOT)) ? nw.toLowerCase(Locale.ROOT) : nw.toUpperCase(Locale.ROOT)).getBytes(StandardCharsets.UTF_8));
                } else try (InputStream is = z.getInputStream(e)) { byte[] b = new byte[1 << 16]; int n; while ((n = is.read(b)) > 0) zo.write(b, 0, n); }
                zo.closeEntry();
            }
            for (File f : fixed.values()) f.delete();
        } finally { tmpDir.delete(); }
        return total;
    }

    static byte[] readAll(InputStream in) throws IOException {
        java.io.ByteArrayOutputStream b = new java.io.ByteArrayOutputStream();
        byte[] buf = new byte[8192]; int n;
        while ((n = in.read(buf)) > 0) b.write(buf, 0, n);
        return b.toByteArray();
    }

    static String md5(File f) throws IOException {
        try (InputStream in = new FileInputStream(f)) {
            java.security.MessageDigest md = java.security.MessageDigest.getInstance("MD5");
            byte[] b = new byte[1 << 16]; int n;
            while ((n = in.read(b)) > 0) md.update(b, 0, n);
            StringBuilder s = new StringBuilder();
            for (byte x : md.digest()) s.append(String.format("%02X", x));
            return s.toString();
        } catch (java.security.NoSuchAlgorithmException e) { throw new IOException(e); }
    }
}
