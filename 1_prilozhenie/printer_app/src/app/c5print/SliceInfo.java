package app.c5print;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Enumeration;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** Что внутри нарезанного файла (.gcode.3mf из Flash Studio / OrcaSlicer): пластики, время, вес, число столов. */
public class SliceInfo {
    public static class Filament {
        public int id;            // номер пластика в слайсере, с единицы; toolId = id - 1
        public String type = "";  // PETG, PLA…
        public String color = ""; // #RRGGBB
        public double grams;
    }

    public final List<Filament> filaments = new ArrayList<>();
    public int plates;            // сколько нарезанных столов в файле
    public int seconds;           // время печати первого стола
    public double grams;          // вес первого стола
    public boolean sliced;        // есть ли внутри G-code
    public boolean is3mf;
    public String printerModel = "";

    private static String attr(String tag, String name) {
        Matcher m = Pattern.compile("\\b" + name + "=\"([^\"]*)\"").matcher(tag);
        return m.find() ? m.group(1) : "";
    }

    private static double num(String s) { try { return Double.parseDouble(s.trim()); } catch (Exception e) { return 0; } }

    public static SliceInfo read(File f, String name) {
        SliceInfo s = new SliceInfo();
        String low = name.toLowerCase();
        if (low.endsWith(".gcode") || low.endsWith(".g") || low.endsWith(".gx")) { s.sliced = true; s.plates = 1; readGcode(f, s); return s; }
        if (!low.endsWith(".3mf")) return s;
        s.is3mf = true;
        try (ZipFile z = new ZipFile(f)) {
            int gcodes = 0;
            for (Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                String n = e.nextElement().getName().toLowerCase();
                if (n.startsWith("metadata/") && n.endsWith(".gcode")) gcodes++;
            }
            s.sliced = gcodes > 0;
            s.plates = gcodes;
            ZipEntry si = z.getEntry("Metadata/slice_info.config");
            if (si != null) {
                String x = text(z.getInputStream(si));
                // берём только первый стол: по сети принтер печатает именно его
                int a = x.indexOf("<plate>"), b = x.indexOf("</plate>");
                String p = a >= 0 && b > a ? x.substring(a, b) : x;
                Matcher m = Pattern.compile("<metadata\\s+[^>]*>").matcher(p);
                while (m.find()) {
                    String k = attr(m.group(), "key"), v = attr(m.group(), "value");
                    if (k.equals("prediction")) s.seconds = (int) num(v);
                    if (k.equals("weight")) s.grams = num(v);
                    if (k.equals("printer_model_id") && s.printerModel.isEmpty()) s.printerModel = v;
                }
                m = Pattern.compile("<filament\\s+[^>]*>").matcher(p);
                while (m.find()) {
                    Filament fl = new Filament();
                    fl.id = (int) num(attr(m.group(), "id"));
                    fl.type = attr(m.group(), "type");
                    fl.color = attr(m.group(), "color");
                    if (fl.color.length() == 9) fl.color = fl.color.substring(0, 7);   // #RRGGBBAA
                    fl.grams = num(attr(m.group(), "used_g"));
                    if (fl.id > 0) s.filaments.add(fl);
                }
            }
        } catch (Exception e) {
            s.sliced = false;
        }
        return s;
    }

    private static String find(String text, String re) {
        Matcher m = Pattern.compile(re, Pattern.MULTILINE).matcher(text);
        return m.find() ? m.group(1).trim() : "";
    }

    /** Простой .gcode: время, вес и пластики — из комментариев слайсера в начале и в конце файла. */
    private static void readGcode(File f, SliceInfo s) {
        try (java.io.RandomAccessFile r = new java.io.RandomAccessFile(f, "r")) {
            byte[] head = new byte[(int) Math.min(8192, r.length())];
            r.readFully(head);
            int tl = (int) Math.min(400_000, r.length());
            byte[] tail = new byte[tl];
            r.seek(r.length() - tl);
            r.readFully(tail);
            String h = new String(head, StandardCharsets.UTF_8), t = new String(tail, StandardCharsets.UTF_8), all = h + "\n" + t;
            Matcher m = Pattern.compile("estimated printing time \\(normal mode\\) = (?:(\\d+)d )?(?:(\\d+)h )?(?:(\\d+)m )?(\\d+)s").matcher(all);
            if (m.find()) s.seconds = (int) (num(m.group(1) == null ? "0" : m.group(1)) * 86400 + num(m.group(2) == null ? "0" : m.group(2)) * 3600
                    + num(m.group(3) == null ? "0" : m.group(3)) * 60 + num(m.group(4)));
            s.grams = num(find(all, "^; total filament used \\[g\\] = ([\\d.]+)"));
            s.printerModel = find(t, "^; printer_model = (.*)$");
            String[] types = find(t, "^; filament_type = (.*)$").split(";");
            String[] cols = find(t, "^; filament_colour = (.*)$").split(";");
            String[] used = find(t, "^; filament used \\[g\\] = (.*)$").split(",");
            String ids = find(h, "^; filament: ([\\d, ]+)$");
            if (!ids.isEmpty()) for (String id : ids.split(",")) {
                Filament fl = new Filament();
                fl.id = (int) num(id);
                if (fl.id <= 0) continue;
                if (fl.id <= types.length) fl.type = types[fl.id - 1].trim();
                if (fl.id <= cols.length) fl.color = cols[fl.id - 1].trim();
                if (fl.id <= used.length) fl.grams = num(used[fl.id - 1]);
                s.filaments.add(fl);
            }
        } catch (Exception ignored) { }
    }

    private static String text(InputStream in) throws java.io.IOException {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] b = new byte[8192];
        int n;
        while ((n = in.read(b)) > 0 && bo.size() < 4_000_000) bo.write(b, 0, n);
        in.close();
        return new String(bo.toByteArray(), StandardCharsets.UTF_8);
    }

    /** Имя файла для принтера: только латиница, цифры и безопасные знаки. */
    public static String safeName(String name) {
        String[][] tr = {{"а","a"},{"б","b"},{"в","v"},{"г","g"},{"д","d"},{"е","e"},{"ё","e"},{"ж","zh"},{"з","z"},{"и","i"},{"й","y"},
                {"к","k"},{"л","l"},{"м","m"},{"н","n"},{"о","o"},{"п","p"},{"р","r"},{"с","s"},{"т","t"},{"у","u"},{"ф","f"},{"х","h"},
                {"ц","c"},{"ч","ch"},{"ш","sh"},{"щ","sch"},{"ъ",""},{"ы","y"},{"ь",""},{"э","e"},{"ю","yu"},{"я","ya"}};
        String s = name;
        for (String[] t : tr) {
            s = s.replace(t[0], t[1]);
            String up = t[0].toUpperCase();
            s = s.replace(up, t[1].isEmpty() ? "" : t[1].substring(0, 1).toUpperCase() + t[1].substring(1));
        }
        s = s.replaceAll("[^A-Za-z0-9._-]+", "_").replaceAll("_+", "_");
        if (s.startsWith(".") || s.isEmpty()) s = "print" + s;
        if (s.length() > 80) s = s.substring(0, 60) + s.substring(s.length() - 20);
        return s;
    }

    public static String hms(int sec) {
        if (sec <= 0) return "—";
        int h = sec / 3600, m = (sec % 3600) / 60;
        return h > 0 ? h + " ч " + m + " мин" : m + " мин";
    }
}
