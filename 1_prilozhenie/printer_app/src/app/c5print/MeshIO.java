package app.c5print;

import org.xml.sax.Attributes;
import org.xml.sax.helpers.DefaultHandler;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

import javax.xml.parsers.SAXParserFactory;

/** Модели для нарезки: чтение STL (двоичный и текстовый) и 3MF, преобразования, запись двоичного STL. Без Android. */
public final class MeshIO {
    /** Цвет в точке исходного треугольника tri с весами его вершин w0, w1, w2. */
    public interface Sampler { int at(int tri, double w0, double w1, double w2); }

    public static final class Mesh {
        public String name = "";
        public int group;          // части одной детали (из 3MF) двигаются вместе
        public float[] v;          // x,y,z подряд
        public int[] t;            // по 3 индекса вершин на треугольник
        public int[] tc;           // цвет каждого треугольника (0xAARRGGBB) из 3MF или null — тогда вся часть цвета color
        public int color;          // цвет части из файла, 0 — не задан
        public java.util.Map<Integer, Integer> extOf;   // цвет → номер пластика (сопла) из файла (3MF Flash Studio/Orca/Bambu)
        public Sampler sampler;    // исходный цвет в любой точке исходного треугольника (текстура, цвет вершин) — для тонких границ
        public int[] st;           // исходные треугольники (вершины в порядке, который понимает sampler)
        public int[] orig;         // треугольник → исходный треугольник (null — тот же)

        public int tris() { return t.length / 3; }

        public float[] bounds() {
            float[] b = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
            for (int i = 0; i < v.length; i += 3)
                for (int k = 0; k < 3; k++) { b[k] = Math.min(b[k], v[i + k]); b[k + 3] = Math.max(b[k + 3], v[i + k]); }
            return b;
        }

        /** m — матрица 3×4 по строкам: x' = m0 x + m1 y + m2 z + m3 и т.д. */
        public Mesh transformed(double[] m) {
            Mesh o = new Mesh();
            o.name = name; o.t = t; o.tc = tc; o.color = color; o.group = group; o.extOf = extOf; o.v = new float[v.length];
            for (int i = 0; i < v.length; i += 3) {
                double x = v[i], y = v[i + 1], z = v[i + 2];
                o.v[i] = (float) (m[0] * x + m[1] * y + m[2] * z + m[3]);
                o.v[i + 1] = (float) (m[4] * x + m[5] * y + m[6] * z + m[7]);
                o.v[i + 2] = (float) (m[8] * x + m[9] * y + m[10] * z + m[11]);
            }
            return o;
        }
    }

    private MeshIO() { }

    /** Сколько отдельных моделей (файлов) было в архиве при последнем чтении: больше 1 — спросить, как раскладывать. */
    public static volatile int filesInZip = 0;

    static boolean isModel(String n) {
        String l = n.toLowerCase(java.util.Locale.ROOT);
        return !l.contains("__macosx/") && !new File(l).getName().startsWith(".")
                && (l.endsWith(".stl") || l.endsWith(".obj") || l.endsWith(".3mf") || l.endsWith(".glb"));
    }

    /**
     * Архив с несколькими моделями: каждая читается со своими цветами (OBJ — со своим MTL и текстурами), получает свой
     * номер группы (= отдельная деталь) и имя файла. null — модель в архиве одна (читается как обычно).
     */
    static List<Mesh> readZipMany(File f) throws IOException {
        List<String> models = new ArrayList<>();
        try (ZipFile z = new ZipFile(f)) {
            for (java.util.Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                ZipEntry ze = e.nextElement();
                if (!ze.isDirectory() && isModel(ze.getName())) models.add(ze.getName());
            }
            if (models.size() <= 1) { filesInZip = models.size(); return null; }
            java.util.Collections.sort(models);
            File dir = new File(f.getParentFile(), f.getName() + "_x");
            dir.mkdirs();
            List<Mesh> out = new ArrayList<>();
            int idx = 0;
            for (String mn : models) {
                // рядом с моделью — её MTL и картинки (имена в нижнем регистре, как их ищет чтение OBJ)
                File sub = new File(dir, String.valueOf(idx));
                sub.mkdirs();
                String folder = mn.contains("/") ? mn.substring(0, mn.lastIndexOf('/') + 1) : "";
                for (java.util.Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                    ZipEntry ze = e.nextElement();
                    String n = ze.getName(), l = n.toLowerCase(java.util.Locale.ROOT);
                    boolean side = l.endsWith(".mtl") || l.endsWith(".png") || l.endsWith(".jpg") || l.endsWith(".jpeg") || l.endsWith(".webp");
                    if (ze.isDirectory() || !(n.equals(mn) || side && n.startsWith(folder))) continue;
                    File dst = new File(sub, new File(l).getName());
                    try (InputStream in = z.getInputStream(ze)) { java.nio.file.Files.copy(in, dst.toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING); }
                }
                String base = new File(mn).getName();
                File mf = new File(sub, base.toLowerCase(java.util.Locale.ROOT));
                List<Mesh> got;
                try { got = read0(mf, base); } catch (IOException e) { warning = "«" + base + "» не прочиталась: " + e.getMessage(); continue; }
                String nm = base.replaceAll("(?i)\\.(stl|obj|3mf|glb)$", "");
                for (Mesh m : got) { m.group = idx * 1000 + m.group; m.name = got.size() > 1 && !m.name.isEmpty() ? nm + " · " + m.name : nm; out.add(m); }
                idx++;
            }
            filesInZip = idx;
            if (out.isEmpty()) throw new IOException("в архиве нет читаемых моделей");
            return out;
        }
    }

    /** Что не удалось при чтении (например, текстура в неизвестном формате) — показать человеку, а не молча «один цвет». */
    public static volatile String warning = "";

    public static List<Mesh> read(File f, String name) throws IOException {
        warning = "";
        filesInZip = 0;
        List<Mesh> l = read0(f, name);
        for (Mesh m : l) fixWinding(m);
        return l;
    }

    /** Модели генераторов бывают «вывернуты» (нормали внутрь): объём со знаком < 0 — разворачиваем все треугольники. */
    public static boolean fixWinding(Mesh m) {
        double s = 0;
        float[] v = m.v;
        int[] t = m.t;
        for (int i = 0; i < t.length; i += 3) {
            int a = t[i] * 3, b = t[i + 1] * 3, c = t[i + 2] * 3;
            s += v[a] * (v[b + 1] * v[c + 2] - v[b + 2] * v[c + 1]) - v[a + 1] * (v[b] * v[c + 2] - v[b + 2] * v[c]) + v[a + 2] * (v[b] * v[c + 1] - v[b + 1] * v[c]);
        }
        if (s >= 0) return false;
        int[] nt = t.clone();                                     // t может быть общим с копиями — меняем на новый массив
        for (int i = 0; i < nt.length; i += 3) { int x = nt[i + 1]; nt[i + 1] = nt[i + 2]; nt[i + 2] = x; }
        m.t = nt;
        return true;
    }

    static List<Mesh> read0(File f, String name) throws IOException {
        String low = name.toLowerCase(java.util.Locale.ROOT);
        byte[] mg = new byte[4];
        try (InputStream in = new FileInputStream(f)) { in.read(mg); }
        if (ColorModels.isGlb(mg)) return ColorModels.readGlb(f, name);                 // цветные модели генераторов
        if (mg[0] == 'P' && mg[1] == 'K') {                                             // zip: 3MF или архив с OBJ/GLB
            boolean is3mf;
            try (ZipFile z = new ZipFile(f)) { is3mf = z.getEntry("3D/3dmodel.model") != null; }
            if (is3mf) return read3mf(f);
            List<Mesh> many = readZipMany(f);
            return many != null ? many : ColorModels.readObj(f, name);
        }
        if (low.endsWith(".3mf")) return read3mf(f);
        if (low.endsWith(".obj")) return ColorModels.readObj(f, name);
        List<Mesh> l = new ArrayList<>();
        Mesh m = readStl(f);
        m.name = name.replaceAll("\\.(stl|STL)$", "");
        l.add(m);
        return l;
    }

    // ------------------------------------------------------------------ STL
    public static Mesh readStl(File f) throws IOException {
        long len = f.length();
        byte[] head = new byte[84];
        try (InputStream in = new FileInputStream(f)) { int n = in.read(head); if (n < 84) return readAsciiStl(f); }
        long count = ByteBuffer.wrap(head, 80, 4).order(ByteOrder.LITTLE_ENDIAN).getInt() & 0xFFFFFFFFL;
        if (84 + count * 50 == len) return readBinaryStl(f, (int) count);
        return readAsciiStl(f);
    }

    private static Mesh readBinaryStl(File f, int count) throws IOException {
        Mesh m = new Mesh();
        m.v = new float[count * 9];
        m.t = new int[count * 3];
        try (InputStream in = new BufferedInputStream(new FileInputStream(f), 1 << 16)) {
            byte[] rec = new byte[50];
            readFully(in, new byte[84]);
            ByteBuffer bb = ByteBuffer.wrap(rec).order(ByteOrder.LITTLE_ENDIAN);
            for (int i = 0; i < count; i++) {
                readFully(in, rec);
                for (int k = 0; k < 9; k++) m.v[i * 9 + k] = bb.getFloat(12 + k * 4);
                m.t[i * 3] = i * 3; m.t[i * 3 + 1] = i * 3 + 1; m.t[i * 3 + 2] = i * 3 + 2;
            }
        }
        return m;
    }

    private static void readFully(InputStream in, byte[] b) throws IOException {
        int o = 0;
        while (o < b.length) { int n = in.read(b, o, b.length - o); if (n < 0) throw new IOException("файл оборван"); o += n; }
    }

    private static Mesh readAsciiStl(File f) throws IOException {
        FloatList pts = new FloatList();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.US_ASCII), 1 << 16)) {
            String l;
            while ((l = r.readLine()) != null) {
                l = l.trim();
                if (!l.startsWith("vertex")) continue;
                String[] p = l.split("\\s+");
                pts.add(Float.parseFloat(p[1])); pts.add(Float.parseFloat(p[2])); pts.add(Float.parseFloat(p[3]));
            }
        }
        Mesh m = new Mesh();
        m.v = pts.toArray();
        int n = m.v.length / 3 / 3 * 3;
        m.t = new int[n];
        for (int i = 0; i < n; i++) m.t[i] = i;
        if (n == 0) throw new IOException("в файле нет треугольников");
        return m;
    }

    public static void writeStl(Mesh m, File out) throws IOException { writeStl(m, null, out); }

    /** Записать сетку, сразу переставив её матрицей mt (без копии вершин — для больших моделей и многих копий). */
    public static void writeStl(Mesh m, double[] mt, File out) throws IOException {
        try (OutputStream os = new BufferedOutputStream(new FileOutputStream(out), 1 << 16)) {
            byte[] h = new byte[84];
            ByteBuffer.wrap(h).order(ByteOrder.LITTLE_ENDIAN).putInt(80, m.tris());
            os.write(h);
            ByteBuffer bb = ByteBuffer.allocate(50).order(ByteOrder.LITTLE_ENDIAN);
            for (int i = 0; i < m.tris(); i++) {
                bb.clear();
                bb.putFloat(0).putFloat(0).putFloat(0);
                for (int k = 0; k < 3; k++) {
                    int vi = m.t[i * 3 + k] * 3;
                    float x = m.v[vi], y = m.v[vi + 1], z = m.v[vi + 2];
                    if (mt != null) bb.putFloat((float) (mt[0] * x + mt[1] * y + mt[2] * z + mt[3])).putFloat((float) (mt[4] * x + mt[5] * y + mt[6] * z + mt[7]))
                            .putFloat((float) (mt[8] * x + mt[9] * y + mt[10] * z + mt[11]));
                    else bb.putFloat(x).putFloat(y).putFloat(z);
                }
                bb.putShort((short) 0);
                os.write(bb.array(), 0, 50);
            }
        }
    }

    // ------------------------------------------------------------------ 3MF
    private static final class Obj {
        FloatList v = new FloatList();
        IntList t = new IntList();
        List<Object[]> comps = new ArrayList<>();      // {путь файла, id, матрица}
        String name = "", id = "";
        IntList tc = new IntList();                    // цвет треугольника, 0 — цвет объекта
        int def;                                       // цвет объекта
    }

    static final int[] FALLBACK = {0xFFE8E8E8, 0xFFC0392B, 0xFF2E86C1, 0xFFF1C40F, 0xFF27AE60, 0xFF8E44AD, 0xFFE67E22, 0xFF1ABC9C,
            0xFF34495E, 0xFFFF69B4, 0xFF795548, 0xFF000000, 0xFF9E9E9E, 0xFF00BCD4, 0xFFCDDC39, 0xFF3F51B5};

    static int parseColor(String c) {
        if (c == null) return 0;
        c = c.trim();
        if (c.startsWith("#")) c = c.substring(1);
        try {
            if (c.length() >= 6) return 0xFF000000 | Integer.parseInt(c.substring(0, 6), 16);
        } catch (NumberFormatException ignored) { }
        return 0;
    }

    /** Раскраска кистью Bambu/Orca/Prusa (paint_color, mmu_segmentation): дерево деления в шестнадцатеричном виде.
     *  Берём самое частое состояние листьев (0 — цвет объекта, 1… — номер пластика). */
    static int paintState(String s) {
        if (s == null || s.isEmpty()) return 0;
        int[] cnt = new int[32];
        int i = s.length() - 1;                         // читается с конца
        while (i >= 0) {
            int n = Character.digit(s.charAt(i--), 16);
            if (n < 0) continue;
            int split = n & 3;
            if (split != 0) continue;                   // узел деления — дети идут дальше
            int st = n >> 2;
            if (st == 3 && i >= 0) { int x = Character.digit(s.charAt(i--), 16); st = 3 + Math.max(0, x); }
            if (st < cnt.length) cnt[st]++;
        }
        int best = 0;
        for (int k = 1; k < cnt.length; k++) if (cnt[k] > cnt[best]) best = k;
        return best;
    }

    /** 3MF: все детали сцены (build items) с их матрицами; компоненты из других файлов архива разворачиваются. */
    public static List<Mesh> read3mf(File f) throws IOException {
        try (ZipFile z = new ZipFile(f)) {
            Map<String, Map<String, Obj>> files = new HashMap<>();
            List<Object[]> items = new ArrayList<>();
            // цвета пластиков проекта и головки деталей (Bambu / Orca / Flash Studio)
            List<Integer> fil = new ArrayList<>();
            Map<String, Integer> extOf = new HashMap<>();
            ZipEntry ps = z.getEntry("Metadata/project_settings.config");
            if (ps != null) {
                String js = new String(readAll(z.getInputStream(ps)), java.nio.charset.StandardCharsets.UTF_8);
                java.util.regex.Matcher m = java.util.regex.Pattern.compile("\"filament_colou?r\"\\s*:\\s*\\[([^\\]]*)\\]").matcher(js);
                if (m.find()) for (String c : m.group(1).split(",")) { int col = parseColor(c.replace("\"", "")); if (col != 0) fil.add(col); }
            }
            ZipEntry pe = z.getEntry("Metadata/Slic3r_PE.config");
            if (pe != null && fil.isEmpty()) {
                String js = new String(readAll(z.getInputStream(pe)), java.nio.charset.StandardCharsets.UTF_8);
                java.util.regex.Matcher m = java.util.regex.Pattern.compile("^; (?:extruder_colour|filament_colour) = (.*)$", java.util.regex.Pattern.MULTILINE).matcher(js);
                while (m.find() && fil.isEmpty()) for (String c : m.group(1).split(";")) { int col = parseColor(c); if (col != 0) fil.add(col); }
            }
            ZipEntry ms = z.getEntry("Metadata/model_settings.config");
            if (ms == null) ms = z.getEntry("Metadata/Slic3r_PE_model.config");
            if (ms != null) {
                String x = new String(readAll(z.getInputStream(ms)), java.nio.charset.StandardCharsets.UTF_8);
                java.util.regex.Matcher m = java.util.regex.Pattern.compile("<(object|part|volume)\\b[^>]*?\\bid=\"([^\"]+)\"[^>]*>|<metadata[^>]*key=\"extruder\"[^>]*value=\"(\\d+)\"").matcher(x);
                String curId = null;
                while (m.find()) {
                    if (m.group(2) != null) curId = m.group(2);
                    else if (curId != null && !extOf.containsKey(curId)) extOf.put(curId, Integer.parseInt(m.group(3)));
                }
            }
            final int[] filCol = new int[Math.max(fil.size(), FALLBACK.length)];
            for (int i = 0; i < filCol.length; i++) filCol[i] = i < fil.size() ? fil.get(i) : FALLBACK[i % FALLBACK.length];
            for (java.util.Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                ZipEntry ze = e.nextElement();
                String n = ze.getName();
                if (!n.toLowerCase(java.util.Locale.ROOT).endsWith(".model")) continue;
                Map<String, Obj> objs = new HashMap<>();
                boolean root = n.equalsIgnoreCase("3D/3dmodel.model");
                final ZipFile zf = z;
                parseModel(z.getInputStream(ze), objs, root ? items : null, filCol, path -> {
                    try {
                        String pth = path.startsWith("/") ? path.substring(1) : path;
                        ZipEntry e2 = zf.getEntry(pth);
                        if (e2 == null) for (java.util.Enumeration<? extends ZipEntry> en = zf.entries(); en.hasMoreElements(); ) {
                            ZipEntry x = en.nextElement();
                            if (x.getName().equalsIgnoreCase(pth)) { e2 = x; break; }
                        }
                        return e2 == null ? null : readAll(zf.getInputStream(e2));
                    } catch (IOException ex) { return null; }
                });
                files.put("/" + n, objs);
            }
            Map<String, Obj> main = files.get("/3D/3dmodel.model");
            if (main == null) throw new IOException("в 3MF нет 3D/3dmodel.model");
            boolean anyColor = false;
            for (Map<String, Obj> fo : files.values()) for (Obj o : fo.values()) { if (o.def != 0) anyColor = true; for (int i = 0; i < o.tc.n && !anyColor; i++) anyColor = o.tc.a[i] != 0; }
            if (!extOf.isEmpty())                                  // головка детали из настроек проекта → цвет пластика
                for (Map<String, Obj> fo : files.values()) for (Obj o : fo.values())
                    if (o.def == 0 && extOf.containsKey(o.id)) o.def = filCol[Math.max(0, extOf.get(o.id) - 1) % filCol.length];
            if (!anyColor && extOf.isEmpty()) for (Map<String, Obj> fo : files.values()) for (Obj o : fo.values()) o.tc = new IntList();
            List<Mesh> out = new ArrayList<>();
            if (items.isEmpty()) for (String id : main.keySet()) items.add(new Object[]{id, ident()});
            int g = 0;
            for (Object[] it : items) {
                Obj o = main.get((String) it[0]);
                if (o == null) continue;
                String base = o.name.isEmpty() ? "деталь " + (g + 1) : o.name;
                double[] mt = (double[]) it[1];
                List<Mesh> parts = new ArrayList<>();
                if (o.t.n > 0) {                                    // своя сетка объекта
                    Obj only = new Obj(); only.v = o.v; only.t = o.t; only.tc = o.tc; only.def = o.def;
                    parts.add(flatten(files, "/3D/3dmodel.model", only, mt, 0, 0));
                }
                for (Object[] c : o.comps) {                        // каждая часть — отдельно, чтобы назначить свою головку
                    String p = c[0] == null ? "/3D/3dmodel.model" : (String) c[0];
                    Map<String, Obj> objs = files.get(p);
                    Obj co = objs == null ? null : objs.get((String) c[1]);
                    if (co != null) {
                        Mesh pm = flatten(files, p, co, mul(mt, (double[]) c[2]), 1, o.def);
                        pm.name = co.name;
                        parts.add(pm);
                    }
                }
                int k = 0;
                for (Mesh m : parts) {
                    if (m.t.length == 0) continue;
                    m.group = g;
                    m.name = parts.size() > 1 ? base + (m.name == null || m.name.isEmpty() ? " · часть " + (++k) : " · " + m.name) : base;
                    out.add(m);
                }
                g++;
            }
            if (out.isEmpty()) throw new IOException("в 3MF нет деталей");
            if (!fil.isEmpty() || !extOf.isEmpty()) {                 // проект Flash Studio/Orca/Bambu: цвет пластика ↔ его номер (сопло)
                java.util.Map<Integer, Integer> map = new java.util.HashMap<>();
                int n = Math.max(fil.size(), 4);
                for (int i = n - 1; i >= 0; i--) map.put(filCol[i], i + 1);   // при одинаковых цветах — меньший номер
                for (Mesh m : out) m.extOf = map;
            }
            return out;
        }
    }

    private static Mesh flatten(Map<String, Map<String, Obj>> files, String path, Obj o, double[] mtx, int depth, int inherit) throws IOException {
        FloatList v = new FloatList();
        IntList t = new IntList(), tc = new IntList();
        addObj(files, path, o, mtx, v, t, tc, depth, inherit);
        Mesh m = new Mesh();
        m.v = v.toArray(); m.t = t.toArray();
        int[] c = tc.toArray();
        boolean same = true;
        for (int i = 1; i < c.length && same; i++) same = c[i] == c[0];
        if (same) m.color = c.length > 0 ? c[0] : 0; else m.tc = c;
        return m;
    }

    private static void addObj(Map<String, Map<String, Obj>> files, String path, Obj o, double[] mtx, FloatList v, IntList t, IntList tc, int depth, int inherit) throws IOException {
        if (depth > 8) return;
        int col = o.def != 0 ? o.def : inherit;
        int base = v.size() / 3;
        float[] src = o.v.toArray();
        for (int i = 0; i < src.length; i += 3) {
            double x = src[i], y = src[i + 1], zz = src[i + 2];
            v.add((float) (mtx[0] * x + mtx[1] * y + mtx[2] * zz + mtx[3]));
            v.add((float) (mtx[4] * x + mtx[5] * y + mtx[6] * zz + mtx[7]));
            v.add((float) (mtx[8] * x + mtx[9] * y + mtx[10] * zz + mtx[11]));
        }
        int[] tt = o.t.toArray();
        for (int i : tt) t.add(base + i);
        for (int i = 0; i < tt.length / 3; i++) { int c = i < o.tc.n ? o.tc.a[i] : 0; tc.add(c != 0 ? c : col); }
        for (Object[] c : o.comps) {
            String p = c[0] == null ? path : (String) c[0];
            Map<String, Obj> objs = files.get(p);
            if (objs == null) continue;
            Obj co = objs.get((String) c[1]);
            if (co != null) addObj(files, p, co, mul(mtx, (double[]) c[2]), v, t, tc, depth + 1, col);
        }
    }

    static double[] ident() { return new double[]{1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0}; }

    /** 3MF пишет матрицу «m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32» (по строкам, точка — строка-вектор). */
    static double[] parseTransform(String s) {
        if (s == null || s.trim().isEmpty()) return ident();
        String[] p = s.trim().split("\\s+");
        double[] a = new double[12];
        for (int i = 0; i < 12 && i < p.length; i++) a[i] = Double.parseDouble(p[i]);
        return new double[]{a[0], a[3], a[6], a[9], a[1], a[4], a[7], a[10], a[2], a[5], a[8], a[11]};
    }

    static double[] mul(double[] a, double[] b) {             // a∘b: сначала b, потом a
        double[] r = new double[12];
        for (int i = 0; i < 3; i++) {
            for (int j = 0; j < 3; j++) r[i * 4 + j] = a[i * 4] * b[j] + a[i * 4 + 1] * b[4 + j] + a[i * 4 + 2] * b[8 + j];
            r[i * 4 + 3] = a[i * 4] * b[3] + a[i * 4 + 1] * b[7] + a[i * 4 + 2] * b[11] + a[i * 4 + 3];
        }
        return r;
    }

    private static void parseModel(InputStream in, Map<String, Obj> objs, List<Object[]> items, int[] filCol,
                                   java.util.function.Function<String, byte[]> files) throws IOException {
        try {
            SAXParserFactory f = SAXParserFactory.newInstance();
            f.setNamespaceAware(false);
            f.newSAXParser().parse(new BufferedInputStream(in, 1 << 16), new DefaultHandler() {
                Obj cur;
                final Map<String, IntList> res = new HashMap<>();   // basematerials / colorgroup: id → цвета
                IntList curRes;
                String objPid, objPindex;
                final Map<String, String> texPath = new HashMap<>();             // texture2d: id → файл картинки
                final Map<String, Object[]> texData = new HashMap<>();           // id → {пиксели, w, h} (раскрываются при первом обращении)
                final Map<String, Object[]> texGroups = new HashMap<>();         // texture2dgroup: id → {texid, FloatList uv}
                FloatList curUv;

                int[] tex(String id) {
                    Object[] d = texData.get(id);
                    if (d == null) {
                        d = new Object[]{null, 0, 0};
                        texData.put(id, d);
                        byte[] img = texPath.containsKey(id) ? files.apply(texPath.get(id)) : null;
                        if (img == null) warning = "текстура модели не найдена в файле";
                        else try {
                            int[] wh = new int[2];
                            d[0] = ColorModels.decoder.decode(img, wh); d[1] = wh[0]; d[2] = wh[1];
                        } catch (IOException e) { warning = "текстура модели не читается (" + texPath.get(id) + ")"; }
                    }
                    return (int[]) d[0];
                }

                int texColor(String gid, String p1, String p2, String p3) {
                    Object[] g = texGroups.get(gid);
                    if (g == null) return 0;
                    FloatList uv = (FloatList) g[1];
                    int[] px = tex((String) g[0]);
                    if (px == null) return 0;
                    Object[] d = texData.get((String) g[0]);
                    double u = 0, v = 0; int n = 0;
                    for (String p : new String[]{p1, p2, p3}) {
                        if (p == null) continue;
                        int i = Integer.parseInt(p.trim());
                        if (i * 2 + 1 >= uv.n) continue;
                        u += uv.a[i * 2]; v += uv.a[i * 2 + 1]; n++;
                    }
                    if (n == 0) return 0;
                    u /= n; v /= n;
                    u -= Math.floor(u); v -= Math.floor(v);
                    int w = (int) d[1], h = (int) d[2];
                    int x = Math.min(w - 1, (int) (u * w)), y = Math.min(h - 1, (int) ((1 - v) * h));   // у 3MF v растёт вверх
                    return px[y * w + x] | 0xFF000000;
                }

                int resolve(String pid, String idx) {
                    if (pid == null || idx == null) return 0;
                    IntList l = res.get(pid);
                    try { int i = Integer.parseInt(idx.trim()); return l != null && i >= 0 && i < l.n ? l.a[i] : 0; } catch (NumberFormatException e) { return 0; }
                }

                @Override public void startElement(String uri, String local, String q, Attributes a) {
                    String tag = q.contains(":") ? q.substring(q.indexOf(':') + 1) : q;
                    switch (tag) {
                        case "basematerials":
                        case "colorgroup":
                            curRes = new IntList();
                            res.put(a.getValue("id"), curRes);
                            break;
                        case "base":
                            if (curRes != null) curRes.add(parseColor(a.getValue("displaycolor")));
                            break;
                        case "texture2d":
                            texPath.put(a.getValue("id"), a.getValue("path"));
                            break;
                        case "texture2dgroup":
                            curUv = new FloatList();
                            texGroups.put(a.getValue("id"), new Object[]{a.getValue("texid"), curUv});
                            break;
                        case "tex2coord":
                            if (curUv != null) { curUv.add(Float.parseFloat(a.getValue("u"))); curUv.add(Float.parseFloat(a.getValue("v"))); }
                            break;
                        case "color":
                            if (curRes != null) curRes.add(parseColor(a.getValue("color")));
                            break;
                        case "object":
                            cur = new Obj();
                            cur.name = a.getValue("name") == null ? "" : a.getValue("name");
                            cur.id = a.getValue("id");
                            objPid = a.getValue("pid");
                            objPindex = a.getValue("pindex");
                            cur.def = resolve(objPid, a.getValue("pindex"));
                            objs.put(cur.id, cur);
                            break;
                        case "vertex":
                            if (cur != null) { cur.v.add(Float.parseFloat(a.getValue("x"))); cur.v.add(Float.parseFloat(a.getValue("y"))); cur.v.add(Float.parseFloat(a.getValue("z"))); }
                            break;
                        case "triangle":
                            if (cur != null) {
                                cur.t.add(Integer.parseInt(a.getValue("v1"))); cur.t.add(Integer.parseInt(a.getValue("v2"))); cur.t.add(Integer.parseInt(a.getValue("v3")));
                                int c = 0;
                                String p1 = a.getValue("p1");
                                String tpid = a.getValue("pid") != null ? a.getValue("pid") : objPid;
                                if (tpid != null && texGroups.containsKey(tpid)) {                       // текстура
                                    c = texColor(tpid, p1 != null ? p1 : objPindex, a.getValue("p2"), a.getValue("p3"));
                                } else if (p1 != null) {
                                    c = resolve(tpid, p1);
                                    String p2 = a.getValue("p2"), p3 = a.getValue("p3");
                                    if (p2 != null && p3 != null && c != 0) {                             // цвет по вершинам — среднее
                                        int c2 = resolve(tpid, p2), c3 = resolve(tpid, p3);
                                        if (c2 != 0 && c3 != 0) c = 0xFF000000 | ((((c >> 16) & 255) + ((c2 >> 16) & 255) + ((c3 >> 16) & 255)) / 3) << 16
                                                | ((((c >> 8) & 255) + ((c2 >> 8) & 255) + ((c3 >> 8) & 255)) / 3) << 8 | (((c & 255) + (c2 & 255) + (c3 & 255)) / 3);
                                    }
                                }
                                String paint = a.getValue("paint_color");
                                if (paint == null) paint = a.getValue("slic3rpe:mmu_segmentation");
                                if (paint != null) { int st = paintState(paint); if (st > 0) c = filCol[(st - 1) % filCol.length]; }
                                cur.tc.add(c);
                            }
                            break;
                        case "component":
                            if (cur != null) {
                                String p = null;
                                for (int i = 0; i < a.getLength(); i++) if (a.getQName(i).endsWith("path")) p = a.getValue(i);
                                cur.comps.add(new Object[]{p, a.getValue("objectid"), parseTransform(a.getValue("transform"))});
                            }
                            break;
                        case "item":
                            if (items != null) items.add(new Object[]{a.getValue("objectid"), parseTransform(a.getValue("transform"))});
                            break;
                        default:
                    }
                }

                @Override public void endElement(String uri, String local, String q) {
                    String tag = q.contains(":") ? q.substring(q.indexOf(':') + 1) : q;
                    if (tag.equals("basematerials") || tag.equals("colorgroup")) curRes = null;
                    if (tag.equals("texture2dgroup")) curUv = null;
                }
            });
        } catch (Exception e) { throw new IOException("3MF не читается: " + e.getMessage()); }
    }

    // ------------------------------------------------------------------ растущие массивы без упаковки
    static final class FloatList {
        float[] a = new float[1024]; int n;
        void add(float x) { if (n == a.length) a = java.util.Arrays.copyOf(a, n * 2); a[n++] = x; }
        int size() { return n; }
        float[] toArray() { return java.util.Arrays.copyOf(a, n); }
    }

    static final class IntList {
        int[] a = new int[1024]; int n;
        void add(int x) { if (n == a.length) a = java.util.Arrays.copyOf(a, n * 2); a[n++] = x; }
        int[] toArray() { return java.util.Arrays.copyOf(a, n); }
    }

    private static byte[] readAll(InputStream in) throws IOException {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] b = new byte[65536];
        int n;
        while ((n = in.read(b)) > 0) bo.write(b, 0, n);
        return bo.toByteArray();
    }
}
