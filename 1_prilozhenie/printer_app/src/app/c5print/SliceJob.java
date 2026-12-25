package app.c5print;

import org.json.JSONObject;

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
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.TreeSet;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Нарезка на телефоне движком CuraEngine. Настройки складываются из пакета профилей (база по высоте слоя + поправки
 * переключателей + материалы по головкам), пишутся в JSON, движок режет модели, а итог дописывается в шапку файла
 * так же, как это делает OrcaSlicer (время, граммы, пластики) — чтобы приложение и принтер их видели. Без Android.
 */
public final class SliceJob {
    public static final double BED = 256;
    public static final String[] MATS = {"PETG", "PLA", "ABS", "ASA", "TPU"};

    public static class Options {
        public String layer = "0.2", pattern = "grid", support = "none", adhesion = "skirt";
        public int infill = 15, walls = 2;
        public boolean spiral;
        public boolean noTower;
        public double towerSize = 30, towerVol = 0;   // башня очистки: сторона, мм; мин. объём на слой (0 — по пластику). Мелким фигуркам — меньше
        public boolean supportParts;
        public boolean supOther;
        public int supBridge = 0;                            // опора-мостики: 0 — обычная, 1 редко, 2 средне, 3 часто
        public int supExt = -1;                              // головка опор (-1 — как у модели)                             // опоры другим пластиком (не прилипают — вплотную, без зазора)
        public int light = 0;                         // облегчить: 0 выкл, 1 рёбра 30 мм, 2 рёбра 20 мм — пусто внутри, потолки мостами, низ открыт
        public boolean clear = false;                 // «Прозрачный PETG»: слой 0.1, нить 0.7, 100 % ровным зигзагом, 20 мм/с, 265 °C
        public int tpuCase = 0;                       // чехол TPU: 0 выкл, 1 плотный (не тянется), 2 + жёсткое ядро PETG внутри стенок
        public double fabric;                         // печать на ткани: толщина ткани, мм (0 — обычная печать)                  // есть выбранные вручную опоры
        public String shell = "std";    // структура оболочки: std | outer | strong | thin | solid
        public int topBottom = 0;       // слоёв крышки и дна (0 — по профилю)
        public String seam = "back";    // шов: back | sharpest_corner | random | shortest
        public String tex = "none";     // поверхность снаружи на ощупь: none | random | ribs | triangles | wave | rings | dots | knurl
        public int texSize = 1;         // 0 мелко, 1 средне, 2 крупно
        /** Узор по цвету: для головки 0…3 свой узор (null — как общий). Белое тело — бисер, шарф — вязка и т. п. */
        public String[] texSlot = new String[4];
        /** Смена головки по высоте: {с высоты z, мм; головка 0…3 или −1 — как было}; до следующей метки. */
        public List<double[]> bands = new ArrayList<>();
        public boolean lock;            // замок двух пластиков: на стыке балочки одного материала заходят в другой, крест-накрест
        public boolean slowSmall;
        public boolean fast;            // быстро (топперы, тираж): слой по крутизне 0,12–0,28, остывание слоя — за счёт смены сопла, внутри быстрее
        public List<Insert.Pause> pauses = new ArrayList<>();   // остановки для закладных (магниты, грузы)       // супер-медленно для мелких деталей: скорости, ускорения, обдув и температура под пластик
        public boolean fine = true;     // мелкие детали: точнее контур (как в Orca/Bambu), не выкидывать маленькие элементы        // продолжение печати без башни очистки (её не было внизу — нельзя начинать в воздухе)
        public String[] mats = {"PETG", "PETG", "PETG", "PETG"};
        public String[] colors = {"#3E7CB1", "#3E7CB1", "#3E7CB1", "#3E7CB1"};
    }

    public static class Part {
        public MeshIO.Mesh mesh;       // уже в координатах стола (мм), низ на z = 0
        public int extruder;           // 0…3
        public boolean cutting;        // режущая оболочка: вырезает свой объём из других деталей и печатается своей головкой
        public boolean band;           // слой по высоте другой головкой (метка смены цвета): режущий брусок на весь стол
        public boolean support;        // опора под выбранное нависание: движок опускает её до стола/модели (support_mesh)
        public boolean hole;           // объём для вычитания: вырезает и ничего не печатает (полость горшка, дренаж)
        public double[] at;            // куда поставить сетку на столе (null — уже на месте): копии делят одну сетку, памяти — как на одну
        public Part(MeshIO.Mesh m, int e) { mesh = m; extruder = e; }
        public Part(MeshIO.Mesh m, int e, double[] at) { mesh = m; extruder = e; this.at = at; }
    }

    public static class Result {
        public File gcode;
        public int seconds;
        public double[] grams = new double[4], meters = new double[4];
        public double totalGrams;
        public double supportGrams, towerGrams; public double[] towerBy = new double[4];           // сколько из них — опоры и башня очистки
        public String log = "";
        public String note;                               // что пришлось изменить, чтобы движок не упал
        public List<int[]> pauseLayers = new ArrayList<>();   // {номер слоя перед которым остановка (с 1), секунд}
        public List<String> pauseWhat = new ArrayList<>();
    }

    public interface Progress { void on(int stage, int of, String name); }

    private static final String[][] STAGES = {{"slice", "Режу модель на слои"}, {"layerparts", "Разбираю слои"}, {"inset+skin", "Стенки и заливка"},
            {"support", "Поддержки"}, {"export", "Пишу файл для принтера"}};

    /** Пустая режущая деталь: без стенок, заполнения и крышек — вырезает объём. */
    static final String[] HOLE = {"cutting_mesh=true", "infill_mesh_order=3", "wall_line_count=0", "infill_sparse_density=0", "infill_line_distance=0",
            "top_layers=0", "bottom_layers=0", "initial_bottom_layers=0", "top_thickness=0", "bottom_thickness=0", "roofing_layer_count=0",
            "flooring_layer_count=0", "skin_outline_count=0", "infill_wall_line_count=0", "support_enable=false"};

    private SliceJob() { }

    /** Метки смены головки → режущие бруски на весь стол от метки до следующей: всё, что внутри, печатает выбранная головка
     *  (смена — обычная, с подогревом и прочисткой на башне). Высота метки — граница слоёв. */
    static List<Part> withBands(List<Part> parts, Options o) {
        if (o.bands == null || o.bands.isEmpty()) return parts;
        List<double[]> b = new ArrayList<>(o.bands);
        b.sort((x, y) -> Double.compare(x[0], y[0]));
        double lh = Double.parseDouble(o.layer);
        if (b.size() == 1 && b.get(0)[0] <= 0 && b.get(0)[1] >= 0) {     // всё одной головкой (продолжение другим цветом): просто перекрасить детали
            List<Part> out = new ArrayList<>();
            for (Part p : parts) {
                Part q = new Part(p.mesh, p.hole ? p.extruder : (int) b.get(0)[1], p.at);
                q.cutting = p.cutting; q.hole = p.hole; q.band = p.band;
                out.add(q);
            }
            return out;
        }
        List<Part> out = new ArrayList<>(parts);
        double[][] sq = {{-20, -20}, {BED + 20, -20}, {BED + 20, BED + 20}, {-20, BED + 20}};
        for (int i = 0; i < b.size(); i++) {
            int tool = (int) b.get(i)[1];
            if (tool < 0 || tool > 3) continue;
            double z0 = snap(b.get(i)[0], lh), z1 = i + 1 < b.size() ? snap(b.get(i + 1)[0], lh) : 1000;
            if (z1 <= z0) continue;
            Part p = new Part(Insert.prism(sq, z0, z1), tool);
            p.cutting = true; p.band = true;
            out.add(p);
        }
        return out;
    }

    public static String bandsText(List<double[]> b) {
        StringBuilder s = new StringBuilder();
        if (b != null) for (double[] x : b) s.append(s.length() > 0 ? ";" : "").append(String.format(Locale.ROOT, "%.2f:%d", x[0], (int) x[1]));
        return s.toString();
    }

    public static List<double[]> parseBands(String t) {
        List<double[]> out = new ArrayList<>();
        if (t == null) return out;
        for (String q : t.split(";")) {
            String[] w = q.split(":");
            if (w.length == 2) try { out.add(new double[]{Double.parseDouble(w[0]), Integer.parseInt(w[1])}); } catch (NumberFormatException ignored) { }
        }
        return out;
    }

    /** На границу слоёв (первый слой 0,25 мм, дальше по высоте слоя): метка не режет слой пополам. */
    static double snap(double z, double lh) {
        if (z <= 0.25) return 0.0;
        return 0.25 + Math.round((z - 0.25) / lh) * lh;
    }

    /** Головка жёсткого ядра для чехла TPU: первая с PETG (к TPU хорошо приваривается), иначе PLA. */
    static int caseCore(Options o, int[] used) {
        if (!tpuOn(o) || o.tpuCase < 2 || o.mats == null) return -1;
        boolean tpu = false;
        for (int e : used) if (o.mats[e] != null && o.mats[e].startsWith("TPU")) tpu = true;
        if (!tpu) return -1;
        for (String want : new String[]{"PETG", "PLA"}) for (int e = 0; e < 4; e++) if (want.equals(o.mats[e])) return e;
        return -1;
    }

    /**
     * Чехол из TPU, чтобы не растягивался (вид снаружи не меняется):
     * 1 — сплошной: 4 стенки, заполнение 100 % кольцами вдоль контура (кольца держат растяжение по периметру, как обод),
     *     верх/низ кольцами, без пустот между нитями;
     * 2 — ещё и жёсткое ядро: наружная стенка, верх и низ — TPU, а внутренние стенки и заполнение — PETG (как гибридные чехлы
     *     «твёрдый каркас + мягкий бампер»). Ядро внутри стенки, снаружи его не видно; в тонкой губе, где помещается только
     *     наружная стенка, остаётся мягкий TPU — телефон вставляется.
     */
    /** Прозрачный PETG (как в видео): тонкий слой, толстая нить, сплошное заполнение одним направлением, медленно и горячо —
     *  нити сплавляются без воздуха между ними, деталь получается прозрачной. */
    static void clearPetg(JSONObject g) throws org.json.JSONException {
        g.put("layer_height", 0.1); g.put("layer_height_0", 0.08);
        g.put("line_width", 0.7); g.put("wall_line_width", 0.7); g.put("wall_line_width_0", 0.7); g.put("wall_line_width_x", 0.7);
        g.put("initial_layer_line_width_factor", 100); g.put("skin_line_width", 0.62); g.put("infill_line_width", 0.7);
        g.put("wall_line_count", 1); g.put("infill_sparse_density", 100); g.put("infill_line_distance", 0.7); g.put("infill_sparse_thickness", 0.1);   // нарезчик смотрит на расстояние, а не на проценты
        g.put("infill_pattern", "zigzag"); g.put("infill_angles", "[0]");
        g.put("top_bottom_pattern", "zigzag"); g.put("top_bottom_pattern_0", "zigzag"); g.put("skin_angles", "[0]");
        g.put("infill_overlap_mm", 0.105); g.put("bottom_layers", 3);
        for (String k : new String[]{"speed_print", "speed_infill", "speed_wall", "speed_wall_0", "speed_wall_x", "speed_topbottom", "speed_roofing", "speed_layer_0", "speed_print_layer_0"}) g.put(k, 20);
        g.put("material_bed_temperature", 70); g.put("material_bed_temperature_layer_0", 70);
    }

    /** Режимы, которые спорят между собой: сильнее «ваза», потом прозрачный, чехол TPU, монолит, потом «облегчить» и скорость. */
    static boolean solidOn(Options o) { return !o.spiral && ("solid".equals(o.shell) || o.infill >= 100); }
    static boolean clearOn(Options o) { return o.clear && !o.spiral; }
    static boolean tpuOn(Options o) { return o.tpuCase > 0 && !o.spiral && !o.clear; }
    static boolean lightOn(Options o) { return o.light > 0 && !o.spiral && !o.clear && o.tpuCase == 0 && !solidOn(o); }
    static boolean lockOn(Options o, int[] used) { return o.lock && !o.spiral && used.length > 1; }
    static boolean slowOn(Options o) { return o.slowSmall && !clearOn(o); }
    static boolean fastOn(Options o) { return o.fast && !o.slowSmall && !clearOn(o); }

    /** Что из включённого не применится и почему (null — всё применится). */
    public static String conflicts(Options o) {
        List<String> off = new ArrayList<>();
        String why = o.spiral ? "ваза" : o.clear ? "прозрачный" : o.tpuCase > 0 ? "чехол TPU" : "монолит";
        if (o.clear && !clearOn(o)) off.add("прозрачный");
        if (o.tpuCase > 0 && !tpuOn(o)) off.add("чехол TPU");
        if (o.light > 0 && !lightOn(o)) off.add("облегчить");
        if (o.spiral && !"std".equals(o.shell)) off.add("оболочка");
        if (o.clear && !o.spiral && (o.slowSmall || o.fast)) off.add(o.slowSmall ? "медленно" : "быстро");
        return off.isEmpty() ? null : "не применено: " + String.join(", ", off) + " — не сочетается с режимом «" + why + "»";
    }

    static void tpuCase(JSONObject g, Options o, int[] used) throws org.json.JSONException {
        g.put("wall_line_count", 4); g.put("infill_sparse_density", 100); g.put("infill_line_distance", 0.45); g.put("infill_pattern", "concentric");
        g.put("top_bottom_pattern", "concentric"); g.put("top_bottom_pattern_0", "concentric");
        g.put("infill_overlap_mm", 0.07);
        int core = caseCore(o, used);
        if (core >= 0) {
            int soft = -1;
            for (int e : used) if (o.mats[e] != null && o.mats[e].startsWith("TPU")) soft = e;
            g.put("wall_line_count", 2);
            g.put("wall_0_extruder_nr", soft); g.put("top_bottom_extruder_nr", soft); g.put("roofing_extruder_nr", soft); g.put("flooring_extruder_nr", soft);
            g.put("wall_x_extruder_nr", core); g.put("infill_extruder_nr", core);
            g.put("wall_line_width_0", 0.5);                 // наружная нить TPU толще — ядро не просвечивает и не проступает точками
            g.put("infill_overlap_mm", 0.02);   // без лишнего пластика — ровная стенка
            g.put("inset_direction", "inside_out"); g.put("z_seam_type", "sharpest_corner");   // после смены головки начинать изнутри, шов в угол
            g.put("retraction_combing", "infill");
        }
    }

    /** «Облегчить»: внутри только рёбра сеткой (через 30 или 20 мм), снизу без сплошного дна, верх — мостами между рёбрами. */
    static void light(JSONObject g, Options o) throws org.json.JSONException {
        double d = o.light == 1 ? 30 : 20;
        g.put("infill_pattern", "grid"); g.put("infill_line_distance", d); g.put("infill_sparse_density", Math.round(2 * 0.45 / d * 1000) / 10.0);
        g.put("infill_line_width", 0.6);                                     // ребро — широкая нить
        g.put("bottom_layers", 0); g.put("initial_bottom_layers", 0); g.put("bottom_thickness", 0);
        g.put("top_layers", 5); g.put("top_thickness", 1.0);
        g.put("bridge_settings_enabled", true); g.put("bridge_skin_support_threshold", 60); g.put("bridge_enable_more_layers", true);
        g.put("bridge_skin_speed", 15); g.put("bridge_fan_speed", 100); g.put("bridge_skin_material_flow", 80);
        g.put("skin_overlap_mm", 0.07);
    }

    /** Гибрид (tpuCase 3): спинка чехла целиком из PETG, борта — TPU с ядром PETG. Верх спинки — высота самой большой
     *  горизонтальной площадки, смотрящей вверх (дно чехла изнутри). Ниже неё режущий брусок по габариту детали — головкой ядра. */
    public static double hybridZ = -1;
    static List<Part> hybridBack(List<Part> parts, Options o) {
        hybridZ = -1;
        if (o.tpuCase != 3 || o.mats == null) return parts;
        int[] u = used(parts); int core = caseCore(o, u);
        if (core < 0) return parts;
        List<Part> out = new ArrayList<>(parts);
        for (Part p : parts) {
            if (p.cutting || p.hole || p.support || o.mats[p.extruder] == null || !o.mats[p.extruder].startsWith("TPU")) continue;
            float[] v = p.mesh.v; int[] t = p.mesh.t;
            double[] m = p.at;
            java.util.TreeMap<Long, Double> area = new java.util.TreeMap<>();
            double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, zt = -1e9;
            double[][] P = new double[v.length / 3][];
            for (int i = 0; i < P.length; i++) {
                double x = v[3 * i], y = v[3 * i + 1], z = v[3 * i + 2];
                if (m != null) { double X = m[0] * x + m[1] * y + m[2] * z + m[3], Y = m[4] * x + m[5] * y + m[6] * z + m[7], Z = m[8] * x + m[9] * y + m[10] * z + m[11]; x = X; y = Y; z = Z; }
                P[i] = new double[]{x, y, z};
                x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); zt = Math.max(zt, z);
            }
            for (int k = 0; k + 2 < t.length; k += 3) {
                double[] a = P[t[k]], b = P[t[k + 1]], c = P[t[k + 2]];
                double ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], wx = c[0] - a[0], wy = c[1] - a[1], wz = c[2] - a[2];
                double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, ar = Math.sqrt(nx * nx + ny * ny + nz * nz) / 2;
                if (ar < 1e-9 || nz / (2 * ar) < 0.95) continue;                 // только площадки, смотрящие вверх
                double z = (a[2] + b[2] + c[2]) / 3;
                if (z < 0.4 || z > zt - 0.4) continue;                            // не низ и не верхний край борта
                area.merge(Math.round(z * 10), ar, Double::sum);
            }
            if (area.isEmpty()) continue;
            long best = area.firstKey(); for (java.util.Map.Entry<Long, Double> e : area.entrySet()) if (e.getValue() > area.get(best)) best = e.getKey();
            double zb = snap(best / 10.0, Double.parseDouble(o.layer));
            if (zb <= 0) continue;
            double[][] sq = {{x0 - 1, y0 - 1}, {x1 + 1, y0 - 1}, {x1 + 1, y1 + 1}, {x0 - 1, y1 + 1}};
            Part q = new Part(Insert.prism(sq, -1, zb), core); q.cutting = true; q.band = true;
            out.add(q); hybridZ = zb;
        }
        return out;
    }

    static int[] used(List<Part> parts) {
        TreeSet<Integer> s = new TreeSet<>();
        for (Part p : parts) s.add(p.extruder);
        int[] r = new int[s.size()];
        int i = 0;
        for (int e : s) r[i++] = e;
        return r;
    }

    private static void put(JSONObject dst, JSONObject src) throws org.json.JSONException {
        for (Iterator<String> it = src.keys(); it.hasNext(); ) { String k = it.next(); dst.put(k, src.get(k)); }
    }

    /** Глобальные настройки = база(слой) + материал первой головки + поправки переключателей (порядок как в pack.py). */
    public static JSONObject compose(JSONObject pack, Options o, int[] used) throws org.json.JSONException {
        String L = o.layer;
        JSONObject g = new JSONObject();
        put(g, pack.getJSONObject("base").getJSONObject(L));
        String first = o.mats[used[0]];
        for (int e : used) if (o.mats[e] != null && o.mats[e].startsWith("TPU")) first = o.mats[e];   // есть TPU (чехол с ядром, опора другим пластиком) — стол под TPU, а не под PETG/PLA из другой головки
        put(g, pack.getJSONObject("matg").getJSONObject(L).getJSONObject(first));
        JSONObject d = pack.getJSONObject("delta").getJSONObject(L);
        List<String> keys = new ArrayList<>();
        keys.add("solid".equals(o.shell) ? "infill:lines:100" : "infill:" + o.pattern + ":" + o.infill);
        keys.add("walls:" + o.walls);
        keys.add("support:" + o.support);
        keys.add("adhesion:" + o.adhesion);
        if (used.length > 1) keys.add("multi:" + Math.min(used.length, 4) + ":" + o.adhesion);
        if (o.spiral) keys.add("spiral");
        for (String k : keys) if (d.has(k)) put(g, d.getJSONObject(k));
        String pa = String.valueOf(pack.getJSONObject("pa").get(first));
        boolean clean = clean(o, used);
        if (clean) cleanGlobal(g, o, used);
        JSONObject ex = extruder(pack, o, used[0], clean);     // температура первого слоя — уже с поправками чистой печати
        if (o.noTower) g.put("prime_tower_enable", false);
        {   // опоры (деревом/обычные) — той же головкой, что модель, если головка одна; иначе движок кладёт их нулевой (T0) — лишние смены сопла
            int se = o.supExt >= 0 ? o.supExt : used.length == 1 ? used[0] : -1;
            if (se >= 0 && !o.supOther) for (String k : new String[]{"support_extruder_nr", "support_infill_extruder_nr", "support_extruder_nr_layer_0",
                    "support_interface_extruder_nr", "support_roof_extruder_nr", "support_bottom_extruder_nr"}) g.put(k, se);
        }
        if (o.fabric > 0) {                                    // на ткани: без юбки и башни, первый слой толще, медленно, без обдува — вплавить в волокна
            g.put("adhesion_type", "none"); g.put("prime_tower_enable", false);
            g.put("layer_height_0", 0.3); g.put("speed_layer_0", 10); g.put("speed_print_layer_0", 10); g.put("speed_travel_layer_0", 60);
            g.put("cool_fan_speed_0", 0); g.put("cool_fan_full_layer", 3); for (String k : new String[]{"material_flow_layer_0", "wall_0_material_flow_layer_0", "wall_x_material_flow_layer_0", "skin_material_flow_layer_0", "infill_material_flow_layer_0"}) g.put(k, 115);
            g.put("retraction_hop_enabled", true); g.put("retraction_hop", 0.6);
        }
        if (o.supportParts) {                                  // опоры только там, где выбрал человек
            g.put("support_meshes_present", true); g.put("support_enable", false);
            g.put("support_pattern", "zigzag"); g.put("support_infill_rate", 12); g.put("support_line_distance", 3.3);
            g.put("support_top_distance", 0.2); g.put("support_bottom_distance", 0.2); g.put("support_xy_distance", 0.8);
            g.put("support_interface_enable", false); g.put("support_wall_count", 0);
            if (o.supExt >= 0) for (String k : new String[]{"support_extruder_nr", "support_infill_extruder_nr", "support_extruder_nr_layer_0",
                    "support_interface_extruder_nr", "support_roof_extruder_nr", "support_bottom_extruder_nr"}) g.put(k, o.supExt);   // опоры этой головкой
            if (o.supBridge > 0) {                            // опора-мостики: редкие тонкие стенки-рёбра, между ними потолок натягивается мостом — мин. пластика, снимается легко
                double gap = (tpuUsed(o, used) ? new double[]{0, 7, 5, 3.5} : new double[]{0, 12, 8, 5.5})[o.supBridge];   // TPU — рёбра чаще: мост из мягкой нити короче
                g.put("support_pattern", "zigzag"); g.put("support_line_distance", gap); g.put("support_infill_rate", Math.round(40.0 / gap));
                g.put("support_connect_zigzags", true); g.put("support_wall_count", 0); g.put("support_line_width", 0.35);
                g.put("support_infill_angles", "[0]"); g.put("support_interface_enable", false);
                g.put("support_top_distance", 0.25); g.put("support_bottom_distance", 0.25); g.put("support_xy_distance", 0.9);
                g.put("support_z_distance", 0.25); g.put("support_offset", 0);
            }
            if (o.supOther) {                                  // опора другим пластиком (PLA↔PETG не свариваются): вплотную, гладкий низ, снимается рукой
                g.put("support_top_distance", 0); g.put("support_bottom_distance", 0); g.put("support_xy_distance", 0.4);
                g.put("support_z_distance", 0);
                g.put("support_interface_enable", true); g.put("support_roof_enable", true); g.put("support_bottom_enable", false);
                g.put("support_roof_density", 100); g.put("support_roof_pattern", "lines"); g.put("support_roof_height", 0.8);
                g.put("support_interface_height", 0.8); g.put("support_infill_rate", 15);
            }
        }
        if ("lightning".equals(o.pattern) && !solidOn(o) && o.infill > 0) {   // в пакете профилей «молнии» нет — раньше молча печаталась сетка 15 %
            g.put("infill_pattern", "lightning"); g.put("infill_sparse_density", o.infill); g.put("infill_line_distance", 45.0 / o.infill);
        } else if ("lightning".equals(o.pattern) && !"solid".equals(o.shell) && d.has("infill:lines:" + o.infill)) put(g, d.getJSONObject("infill:lines:" + o.infill));
        if (lockOn(o, used)) {                                 // детали держатся механически: пары вроде PLA и PETG между собой не свариваются
            g.put("interlocking_enable", true); g.put("interlocking_beam_width", 0.8); g.put("interlocking_beam_layer_count", 2);
            g.put("interlocking_depth", 2); g.put("interlocking_boundary_avoidance", 2); g.put("interlocking_orientation", 22.5);
        }
        if (clearOn(o)) clearPetg(g);
        if (tpuOn(o)) tpuCase(g, o, used);
        if (lightOn(o)) light(g, o);
        if (!o.spiral) airBridges(g, o, used);              // «печать по воздуху»: потолки без опоры — натянутыми нитями
        if (!o.spiral) shell(g, o, Double.parseDouble(L)); else if (o.seam != null && !o.seam.isEmpty()) g.put("z_seam_type", o.seam);
        if (lightOn(o)) g.put("bridge_sparse_infill_max_density", 20);   // верх над редкими рёбрами — тоже мост (иначе ложился на полной скорости и провисал)
        if (slowOn(o)) slowGlobal(g);
        if (fastOn(o)) fastGlobal(g, used.length > 1, petgUsed(o, used));
        texture(g, o);
        // мелкие сечения (ось спиннера, шейка пробки, ножки, тонкие колонны) — сплошные: при 2 стенках и 15 % заполнения
        // ось Ø4,6 мм выходила трубкой с пустотой внутри и отламывалась вместе с верхушкой
        g.put("min_infill_area", 50);
        if (o.fine) {                                    // по умолчанию в Cura контур «огрубляется» до 0,25 мм и выкидываются детали < 1 мм
            g.put("meshfix_maximum_resolution", 0.05);
            g.put("meshfix_maximum_deviation", 0.01);
            g.put("minimum_polygon_circumference", 0.2);
        }
        String start = pack.getString("start")
                .replace("{pa}", pa)
                .replace("{material_bed_temperature_layer_0}", num(g.get("material_bed_temperature_layer_0")))
                .replace("{material_print_temperature_layer_0, initial_extruder_nr}", num(ex.get("material_print_temperature_layer_0")))
                .replace("{initial_extruder_nr}", String.valueOf(used[0]));
        g.put("machine_start_gcode", ";C5MODE:" + (slowOn(o) ? "slow" : fastOn(o) ? "fast" : "normal") + "\n" + start);   // режим нарезки — для спидометра в приложении
        g.put("machine_end_gcode", pack.getString("end"));
        return g;
    }

    /** Структура оболочки: порядок и число стенок, тонкие места, крышка и дно, шов. */
    static void shell(JSONObject g, Options o, double layer) throws org.json.JSONException {
        switch (o.shell) {
            case "outer":                                   // наружная стенка первой: точный размер и ровная поверхность
                g.put("inset_direction", "outside_in");               // ключ этого движка; прежний outer_inset_first он не знал
                g.put("travel_retract_before_outer_wall", true);
                g.put("wall_0_wipe_dist", 0.2);
                break;
            case "strong":                                  // прочная: +2 стенки, толще крышка и дно, стенка вокруг заполнения
                g.put("wall_line_count", o.walls + 2);
                g.put("wall_thickness", 0.42 + 0.45 * (o.walls + 1));
                g.put("top_layers", Math.max(6, g.optInt("top_layers", 5)));
                g.put("bottom_layers", Math.max(5, g.optInt("bottom_layers", 4)));
                g.put("infill_wall_line_count", 1);
                break;
            case "thin":                                    // тонкие детали: стенки до 0,2 мм, мелкие зубцы и надписи не теряются
                g.put("min_wall_line_width", 0.2);
                g.put("min_even_wall_line_width", 0.2);
                g.put("min_odd_wall_line_width", 0.2);
                g.put("min_bead_width", 0.2);
                g.put("min_feature_size", 0.1);
                g.put("fill_outline_gaps", true);
                g.put("wall_line_width_0", 0.38);
                g.put("wall_transition_length", 0.2);
                break;
            case "solid":                                   // монолит: всё сплошное (заполнение 100 % линиями)
                g.put("infill_sparse_density", 100); g.put("infill_line_distance", 0.45); g.put("infill_sparse_thickness", g.getDouble("layer_height"));
                break;
            default:
        }
        if (o.topBottom > 0) {
            g.put("top_layers", o.topBottom); g.put("bottom_layers", o.topBottom);
            g.put("top_thickness", o.topBottom * layer); g.put("bottom_thickness", o.topBottom * layer); g.put("top_bottom_thickness", o.topBottom * layer);
        }
        if (o.seam != null && !o.seam.isEmpty()) g.put("z_seam_type", o.seam);
    }

    /** Глубина (± от контура) и шаг узора, мм, для мелко/средне/крупно. */
    static final double[] TEX_DEPTH = {0.2, 0.3, 0.4}, TEX_STEP = {1.2, 2.0, 3.0}, RND_DIST = {0.4, 0.6, 0.8};
    /** Бисер, вязка, чешуя — крупнее: бусина 2,5–5 мм, выступ до 1,4 мм (узор только наружу: 0…2 × глубина). */
    static final double[] BIG_DEPTH = {0.35, 0.5, 0.7}, BIG_STEP = {2.6, 3.6, 5.0};
    static boolean big(String t) { return "beads".equals(t) || "knit".equals(t) || "scales".equals(t); }

    /** Настройки узора для одной детали (головки): ключи движка. */
    static List<String> texKeys(String t, int size) {
        List<String> l = new ArrayList<>();
        int k = Math.max(0, Math.min(2, size));
        if (t == null || "none".equals(t)) { l.add("magic_fuzzy_skin_enabled=false"); return l; }
        boolean rnd = "random".equals(t), b = big(t);
        double depth = b ? BIG_DEPTH[k] : rnd ? TEX_DEPTH[k] * 0.8 : TEX_DEPTH[k], step = b ? BIG_STEP[k] : rnd ? RND_DIST[k] : TEX_STEP[k];
        l.add("magic_fuzzy_skin_enabled=true"); l.add("magic_fuzzy_skin_outside_only=true"); l.add("magic_fuzzy_skin_pattern=" + t);
        l.add("magic_fuzzy_skin_thickness=" + depth); l.add("magic_fuzzy_skin_point_dist=" + step); l.add("magic_fuzzy_skin_point_density=" + (1.0 / step));
        return l;
    }

    /** Узор только на внешней стенке снаружи модели (в отверстиях и внутри — гладко). */
    static void texture(JSONObject g, Options o) throws org.json.JSONException {
        g.put("magic_fuzzy_skin_pattern", o.tex == null || "none".equals(o.tex) ? "random" : o.tex);   // ключ нужен движку всегда
        if (o.tex == null || "none".equals(o.tex) || o.spiral) { g.put("magic_fuzzy_skin_enabled", false); return; }
        int k = Math.max(0, Math.min(2, o.texSize));
        boolean rnd = "random".equals(o.tex), b = big(o.tex);
        g.put("magic_fuzzy_skin_enabled", true);
        g.put("magic_fuzzy_skin_outside_only", true);
        double st = b ? BIG_STEP[k] : rnd ? RND_DIST[k] : TEX_STEP[k];
        g.put("magic_fuzzy_skin_thickness", b ? BIG_DEPTH[k] : rnd ? TEX_DEPTH[k] * 0.8 : TEX_DEPTH[k]);
        g.put("magic_fuzzy_skin_point_dist", st);
        g.put("magic_fuzzy_skin_point_density", 1.0 / st);
        g.put("speed_wall_0", Math.min(g.optDouble("speed_wall_0", 40), 30));   // много мелких поворотов — медленнее, ровнее рисунок
    }

    /**
     * Быстро для мелких многоцветных моделей. Время топпера уходит не на пластик, а на ожидание остывания слоя (каждый слой
     * растягивался до 10 с) и на башню очистки. Здесь: заполнение 10 % и внутренние стенки на полной скорости, башня меньше. Наружная стенка — с той же скоростью, что и обычно.
     */
    /** Печать по воздуху (мосты): нить через пустоту одним прямым ходом — медленно, обдув 100 %, пластика чуть меньше,
     *  чтобы натягивалась струной и сразу застывала; второй и третий слой поверх — тоже осторожно. Работает и когда опоры
     *  забыли или модель нарисована без них: всё, что перекрывается мостом, ляжет по воздуху. PETG тянется хуже PLA — медленнее. */
    static void airBridges(JSONObject g, Options o, int[] used) throws org.json.JSONException {
        boolean petg = petgUsed(o, used), tpu = tpuUsed(o, used);
        g.put("bridge_settings_enabled", true);
        g.put("bridge_wall_min_length", 2);                  // стенка над пустотой длиннее 2 мм — уже мост
        g.put("bridge_skin_support_threshold", 50);          // верх, под которым опоры меньше половины — мост
        g.put("bridge_wall_speed", petg ? 8 : 12); g.put("bridge_skin_speed", petg ? 12 : 18);   // стенка по краю моста — одна нить, ей медленнее (тест 40 мм: край провис)
        g.put("bridge_wall_material_flow", 75); g.put("bridge_skin_material_flow", petg ? 85 : 80);
        g.put("bridge_skin_density", 100); g.put("bridge_fan_speed", 100);
        g.put("bridge_wall_coast", 100);
        g.put("bridge_sparse_infill_max_density", 0);
        g.put("bridge_enable_more_layers", true);
        g.put("bridge_skin_speed_2", petg ? 18 : 25); g.put("bridge_skin_material_flow_2", 95); g.put("bridge_skin_density_2", 100); g.put("bridge_fan_speed_2", 100);
        g.put("bridge_skin_speed_3", petg ? 25 : 35); g.put("bridge_skin_material_flow_3", 100); g.put("bridge_skin_density_3", 100); g.put("bridge_fan_speed_3", 80);
        if (tpu) {                                            // TPU мягкий и тянется: мост медленно и тоньше, чтобы нить сразу застыла
            g.put("bridge_wall_speed", 6); g.put("bridge_skin_speed", 8); g.put("bridge_skin_speed_2", 12); g.put("bridge_skin_speed_3", 18);
            g.put("bridge_wall_material_flow", 70); g.put("bridge_skin_material_flow", 75); g.put("bridge_fan_speed_3", 100);
        }
    }

    static boolean tpuUsed(Options o, int[] used) { for (int e : used) if (o.mats[e] != null && o.mats[e].startsWith("TPU")) return true; return false; }

    static boolean petgUsed(Options o, int[] used) { for (int e : used) if ("PETG".equals(o.mats[e])) return true; return false; }

    /** PETG: башню очистки НЕ уменьшаем — с 12 мм³ подтёк после стоянки летел на деталь паутиной и каплями. */
    static void fastGlobal(JSONObject g, boolean multi, boolean petg) throws org.json.JSONException {
        double den = g.optDouble("infill_sparse_density", 15), dist = g.optDouble("infill_line_distance", 0);
        if (den > 10 && den <= 20 && dist > 0) { g.put("infill_sparse_density", 10); g.put("infill_line_distance", dist * den / 10); }   // движок смотрит на расстояние; выбрано больше 20 % — не трогаем
        g.put("speed_infill", 250); g.put("speed_wall_x", 200);
        if (multi && !petg) g.put("prime_tower_min_volume", 12);
        g.put("retraction_combing", "noskin");                    // в обход верха — без подъёмов не царапает
        g.put("travel_avoid_supports", true);
    }

    /** Слой не быстрее 5 с (при смене сопла пластик и так стоит десятки секунд); ждущее сопло — 170° (PETG ещё не течёт, греется быстрее, чем со 150°).
     *  Было «рабочая −35°» = 200°: PETG вытекал на стоянке — паутина и чёрные капли по всей детали. */
    static void fastExtruder(JSONObject x) throws org.json.JSONException {
        // подъём сопла: только когда путь идёт над уже напечатанным (а не на каждом откате) и 25 мм/с вместо 10 —
        // на большой модели это ~190 тыс. подъёмов, часы работы; внутри детали сопло идёт в обход верхних слоёв (combing noskin)
        x.put("retraction_hop_only_when_collides", true);
        x.put("speed_z_hop", 25); x.put("wipe_hop_speed", 25);
        x.put("cool_min_layer_time", 5); x.put("cool_min_layer_time_fan_speed_max", 6);
        x.put("speed_infill", 250); x.put("speed_wall_x", 200);
        if (x.has("material_print_temperature"))
            x.put("material_standby_temperature", Math.min(170, Math.max(x.optDouble("material_standby_temperature", 150), x.getDouble("material_print_temperature") - 65)));
        if (x.optDouble("material_print_temperature", 0) >= 230) x.put("material_standby_temperature", 135);   // PETG: стоянка −100° как у Flashforge — в доке не течёт
    }

    /** Супер-медленно: скорости 15–40 мм/с, мягкие ускорения — тонкие стенки не качаются, слой успевает остыть. */
    static void slowGlobal(JSONObject g) throws org.json.JSONException {
        Object[][] v = {{"speed_print", 30}, {"speed_infill", 40}, {"speed_wall", 20}, {"speed_wall_0", 15}, {"speed_wall_x", 25},
                {"speed_wall_0_roofing", 15}, {"speed_wall_x_roofing", 25}, {"speed_roofing", 20}, {"speed_topbottom", 20},
                {"speed_layer_0", 15}, {"speed_print_layer_0", 15}, {"speed_support", 30}, {"speed_support_infill", 30},
                {"speed_support_interface", 20}, {"speed_support_roof", 20}, {"speed_support_bottom", 20}, {"speed_prime_tower", 40},
                {"skirt_brim_speed", 20}, {"speed_travel", 200}, {"speed_slowdown_layers", 3},
                {"acceleration_print", 1500}, {"acceleration_infill", 2000}, {"acceleration_wall", 1000}, {"acceleration_wall_0", 800},
                {"acceleration_wall_x", 1200}, {"acceleration_wall_0_roofing", 800}, {"acceleration_wall_x_roofing", 1200},
                {"acceleration_roofing", 1000}, {"acceleration_topbottom", 1000}, {"acceleration_travel", 3000}, {"acceleration_prime_tower", 2000},
                {"acceleration_support", 2000}, {"acceleration_support_infill", 2000}, {"jerk_wall_0", 8}, {"jerk_wall", 10}, {"jerk_topbottom", 10},
                {"small_feature_speed_factor", 60}, {"small_feature_speed_factor_0", 60}};
        for (Object[] kv : v) g.put((String) kv[0], kv[1]);
    }

    /**
     * Обдув и температура мелких деталей по пластику: слой должен застыть до следующего (минимум 15 с на слой; не успевает —
     * печать замедляется до 5 мм/с, а если и так мало — голова отъезжает вверх и ждёт). PLA — обдув 100 %, сопло −5°;
     * PETG — 50–70 % (сильнее — слои хуже спекаются), −5°; ABS/ASA — 20–35 % (иначе трескается), температура та же; TPU — 60–80 %, −5°.
     */
    static void slowExtruder(JSONObject x, String mat) throws org.json.JSONException {
        int fan, fanMax, dt; double minTime;
        switch (mat) {
            case "PLA": fan = 100; fanMax = 100; dt = -5; minTime = 15; break;
            case "PETG": fan = 50; fanMax = 70; dt = -5; minTime = 15; break;
            case "ABS": case "ASA": fan = 20; fanMax = 35; dt = 0; minTime = 12; break;
            case "TPU": fan = 60; fanMax = 80; dt = -5; minTime = 15; break;
            default: fan = 60; fanMax = 80; dt = 0; minTime = 15;
        }
        x.put("cool_fan_enabled", true);
        x.put("cool_fan_speed", fan); x.put("cool_fan_speed_min", fan); x.put("cool_fan_speed_max", fanMax);
        x.put("cool_fan_speed_0", 0); x.put("cool_fan_full_layer", 3);
        x.put("cool_min_layer_time", minTime); x.put("cool_min_layer_time_fan_speed_max", minTime);
        x.put("cool_min_speed", 5); x.put("cool_lift_head", true);
        if (dt != 0 && x.has("material_print_temperature")) {
            double t = x.getDouble("material_print_temperature") + dt;
            x.put("material_print_temperature", t);
            x.put("material_final_print_temperature", t - 5);
            x.put("material_initial_print_temperature", t - 5);
        }
    }

    /** Чистая печать (без «усов» и капель): всегда при нескольких цветах и в супер-медленном режиме. */
    static boolean clean(Options o, int[] used) { return used.length > 1 || o.slowSmall; }

    /**
     * Многоцвет без «усов»: башня очистки берёт больше пластика (после стоянки сопло подтекает — всё уходит в башню),
     * у башни кайма (маленькая башня не отрывается и не падает), проезды над пустотой длиннее 10 мм — с откатом,
     * в конце наружной стенки сопло протирается о деталь. Стол для PETG 80° (85° — мелкие детали остаются мягкими и сопло их мнёт).
     */
    static void cleanGlobal(JSONObject g, Options o, int[] used) throws org.json.JSONException {
        boolean petg = false;
        for (int e : used) petg |= "PETG".equals(o.mats[e]);
        if (o.seam == null || o.seam.isEmpty()) {                      // шов — во внутренний угол, где его не видно (а не засечкой на кромке)
            g.put("z_seam_type", "sharpest_corner"); g.put("z_seam_corner", "z_seam_corner_inner");
        }
        if (used.length > 1 && !o.noTower) {
            g.put("prime_tower_enable", true);
            g.put("prime_tower_wipe_enabled", true);
            g.put("prime_tower_min_volume", o.towerVol > 0 ? o.towerVol : petg ? 45 : 25);   // как у Flashforge; мелким — экономно
            g.put("prime_tower_size", o.towerSize);
            g.put("speed_travel", 500); g.put("acceleration_travel", 10000);   // официальный профиль C5: быстрые переезды — короче нити
            g.put("prime_tower_brim_enable", true);
            g.put("prime_tower_position_x", TOWER_X + o.towerSize / 2);     // башня — в известном месте: туда сопло едет сразу после смены
            g.put("prime_tower_position_y", TOWER_Y - o.towerSize / 2);
        }
        g.put("retraction_combing_max_distance", 10);
        g.put("travel_avoid_other_parts", true);
        g.put("wall_0_wipe_dist", 0.4);
        if ("PETG".equals(o.mats[used[0]]) && !tpuUsed(o, used)) { g.put("material_bed_temperature", 80); g.put("material_bed_temperature_layer_0", 80); }
        else if (o.tpuCase == 3 && tpuUsed(o, used)) { g.put("material_bed_temperature", 70); g.put("material_bed_temperature_layer_0", 70); }   // гибрид: спинка PETG лежит на столе
    }

    /**
     * Головка для чистой печати. PETG при 245° течёт как вода и на стоянке/при смене цвета вытекает «усами»:
     * сопло 230° (супер-медленно) / 235°, первый слой 240°; перед стоянкой остывает до −10° (меньше течёт), берётся снова — с полной;
     * откат 1,4 мм 35 мм/с (больше — PETG забивает термобарьер), подъём 0,4 мм при каждом откате и после смены головки,
     * откат при смене головки 4 мм; «накат» в конце линии (последние 0,06 мм³ — без подачи, давление в сопле спадает);
     * обдув 30 %, мосты и нависания 60 %, слой не быстрее 10 с. Остальные пластики — только откат, подъём и накат.
     */
    static final double TOWER_SIZE = 30, TOWER_X = 236, TOWER_Y = 236;   // центр башни очистки, мм стола

    /**
     * Смена сопла без капель на детали: взятое сопло сразу поднимается на 2 мм и едет к башне — греется и подтекает
     * над башней, а не над деталью (раньше оно вставало над деталью в 0,4 мм и ждало нагрева там, потом тянулось
     * низко через весь стол). От башни к детали — тоже на 2 мм выше слоя.
     */
    static void parkAtTower(JSONObject x) throws org.json.JSONException {
        x.put("machine_extruder_start_code", "G91\nG1 Z2 F1200\nG90\nG0 X" + num(TOWER_X) + " Y" + num(TOWER_Y) + " F30000\n" + x.optString("machine_extruder_start_code", ""));
        x.put("machine_extruder_start_pos_abs", true);
        x.put("machine_extruder_start_pos_x", TOWER_X); x.put("machine_extruder_start_pos_y", TOWER_Y);
        x.put("retraction_hop_after_extruder_switch", true); x.put("retraction_hop_after_extruder_switch_height", 2.0);
        // подогрев заранее (у Flashforge — за 20 с до смены): сопло к смене уже горячее и не ждёт над башней
        x.put("machine_nozzle_heat_up_speed", 4.0); x.put("machine_nozzle_cool_down_speed", 2.0); x.put("machine_min_cool_heat_time_window", 20);
    }

    static void cleanExtruder(JSONObject x, String mat, boolean slow) throws org.json.JSONException {
        double ret = 1.0, sw = 3.0;
        if ("PETG".equals(mat)) {
            double t = slow ? 230 : 235;
            x.put("material_print_temperature", t);
            x.put("material_print_temperature_layer_0", 240);
            x.put("material_initial_print_temperature", t);
            x.put("material_final_print_temperature", t - 10);
            x.put("cool_min_temperature", t);
            x.put("material_standby_temperature", 135);              // официальный профиль Flashforge: ожидание −100°, подогрев заранее
            x.put("cool_fan_enabled", true);
            x.put("cool_fan_speed", 30); x.put("cool_fan_speed_min", 30); x.put("cool_fan_speed_max", 60);
            x.put("bridge_fan_speed", 60);
            x.put("cool_min_layer_time", Math.max(10, x.optDouble("cool_min_layer_time", 0)));
            x.put("cool_min_layer_time_fan_speed_max", Math.max(10, x.optDouble("cool_min_layer_time_fan_speed_max", 0)));
            x.put("coasting_enable", true); x.put("coasting_volume", 0.02); x.put("coasting_min_volume", 0.8);   // 0,06 оставляло засечку 0,75 мм на шве каждого слоя
            ret = 0.8; sw = 3.0;                                       // как в профиле Flashforge C5 (было 1,4/4 — длинный откат тянет «волосы»)
        } else if ("TPU".equals(mat)) { ret = 0.8; sw = 2.0; }
        x.put("retraction_enable", true);
        x.put("retraction_amount", ret);
        x.put("retraction_speed", 35); x.put("retraction_retract_speed", 35); x.put("retraction_prime_speed", 30);
        x.put("retraction_extrusion_window", ret);
        x.put("retraction_min_travel", 1.0);
        x.put("retraction_hop_enabled", true); x.put("retraction_hop", 0.4);
        x.put("retraction_hop_after_extruder_switch", true); x.put("retraction_hop_after_extruder_switch_height", 0.4);
        x.put("switch_extruder_retraction_amount", sw);
        x.put("switch_extruder_retraction_speeds", 25); x.put("switch_extruder_retraction_speed", 25); x.put("switch_extruder_prime_speed", 20);
    }

    static String num(Object v) {
        double d = ((Number) v).doubleValue();
        return d == Math.rint(d) ? String.valueOf((long) d) : String.valueOf(d);
    }

    public static JSONObject extruder(JSONObject pack, Options o, int e) throws org.json.JSONException { return extruder(pack, o, e, false); }

    public static JSONObject extruder(JSONObject pack, Options o, int e, boolean clean) throws org.json.JSONException {
        JSONObject x = new JSONObject();
        put(x, pack.getJSONObject("ext").getJSONObject(o.layer).getJSONObject(o.mats[e]));
        x.put("machine_extruder_start_code", "SET_PRESSURE_ADVANCE ADVANCE=" + pack.getJSONObject("pa").get(o.mats[e]));
        x.put("machine_extruder_end_code", "");
        x.put("extruder_nr", e);
        if (slowOn(o)) slowExtruder(x, o.mats[e]);
        if (clean) cleanExtruder(x, o.mats[e], slowOn(o));
        if (fastOn(o)) fastExtruder(x);
        if (o.fabric > 0) {                                      // горячее первый слой — пластик входит в ткань (здесь, чтобы попало и в стартовый нагрев)
            double t0 = x.optDouble("material_print_temperature_layer_0", x.optDouble("material_print_temperature", 240));
            x.put("material_print_temperature_layer_0", Math.max(t0, Math.min("PETG".equals(o.mats[e]) ? 255 : 260, t0 + 10)));
        }
        if (clearOn(o) && "PETG".equals(o.mats[e])) {                // прозрачный: обдув выключен совсем, иначе нити мутнеют
            for (String k : new String[]{"material_print_temperature", "material_print_temperature_layer_0", "material_initial_print_temperature", "material_final_print_temperature", "cool_min_temperature"}) x.put(k, 265);
            for (String k : new String[]{"material_flow", "material_flow_layer_0", "infill_material_flow", "infill_material_flow_layer_0", "skin_material_flow", "skin_material_flow_layer_0", "roofing_material_flow", "flooring_material_flow",
                    "wall_material_flow", "wall_0_material_flow", "wall_x_material_flow", "wall_0_material_flow_layer_0", "wall_x_material_flow_layer_0"}) x.put(k, 110);   // поток 1,1 — как в видео
            x.put("cool_fan_enabled", false); x.put("cool_fan_speed", 0); x.put("cool_fan_speed_0", 0); x.put("cool_fan_speed_min", 0); x.put("cool_fan_speed_max", 0);
            x.put("bridge_fan_speed", 0); x.put("bridge_fan_speed_2", 0); x.put("bridge_fan_speed_3", 0);
        }
        return x;
    }

    /** Кнопка меняет общую настройку, а в профиле головки лежит та же настройка со старым значением — движок берёт головку,
     *  и кнопка не действует. Поэтому всё, что кнопки изменили, переносим и в головку (кроме того, что головка меняет сама). */
    public static void toHead(JSONObject pack, Options o, int[] used, JSONObject gl, JSONObject x, int e) throws org.json.JSONException {
        String first = o.mats[used[0]];
        for (int u : used) if (o.mats[u] != null && o.mats[u].startsWith("TPU")) first = o.mats[u];
        JSONObject b = new JSONObject(); put(b, pack.getJSONObject("base").getJSONObject(o.layer)); put(b, pack.getJSONObject("matg").getJSONObject(o.layer).getJSONObject(first));
        JSONObject r = pack.getJSONObject("ext").getJSONObject(o.layer).getJSONObject(o.mats[e]);
        for (Iterator<String> it = gl.keys(); it.hasNext(); ) {
            String k = it.next();
            if (k.startsWith("machine_") || k.startsWith("material_") || k.endsWith("extruder_nr") || !x.has(k) || !r.has(k)) continue;
            if (!same(gl.get(k), b.opt(k)) && same(x.get(k), r.get(k))) x.put(k, gl.get(k));
        }
    }

    private static boolean same(Object a, Object b) {
        if (a instanceof Number && b instanceof Number) return Math.abs(((Number) a).doubleValue() - ((Number) b).doubleValue()) < 1e-9;
        return String.valueOf(a).equals(String.valueOf(b));
    }

    private static void writeSettings(JSONObject s, File f) throws IOException, org.json.JSONException {
        JSONObject out = new JSONObject();
        for (Iterator<String> it = s.keys(); it.hasNext(); ) { String k = it.next(); out.put(k, new JSONObject().put("default_value", s.get(k))); }
        try (BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(f), StandardCharsets.UTF_8))) {
            w.write(new JSONObject().put("settings", out).toString());
        }
    }

    public static Result run(File engine, JSONObject pack, Options o, List<Part> parts, File work, String outName, Progress progress) throws Exception {
        return run(engine, pack, o, parts, work, outName, progress, null);
    }

    /** holder — сюда кладётся запущенный процесс, чтобы его можно было остановить кнопкой «Отмена». */
    public static Result run(File engine, JSONObject pack, Options o, List<Part> parts, File work, String outName, Progress progress,
                             java.util.concurrent.atomic.AtomicReference<Process> holder) throws Exception {
        String note = null;
        for (int t = 0; ; t++) {
            try {
                Result r = run1(engine, pack, o, parts, work, outName, progress, holder);
                String cf = conflicts(o);
                r.note = note == null ? cf : cf == null ? note : note + "; " + cf;
                return r;
            } catch (IOException e) {
                String m = String.valueOf(e.getMessage());
                boolean crash = m.contains("ошибкой 139") || m.contains("ошибкой 134") || m.contains("ошибкой 136");
                if (!crash) throw e;
                if (t >= 3 || note != null && note.startsWith("движок упал —")) throw new IOException("пробовали: обычная оболочка, гладко, сетка, слой 0.2 — всё равно падает.\n" + m);
                if (!"std".equals(o.shell) || o.tex != null && !"none".equals(o.tex)) { o.shell = "std"; o.tex = "none"; note = "движок упал на тонкой оболочке/шершавости — нарезано с обычной оболочкой, гладко"; }
                else if (!"grid".equals(o.pattern)) { o.pattern = "grid"; note = "движок упал на заполнении — перенарезано с сеткой"; }
                else if (!"0.2".equals(o.layer)) { o.layer = "0.2"; note = "движок упал — перенарезано со слоем 0.2 мм"; }
                else throw new IOException("пробовали: обычная оболочка, гладко, сетка, слой 0.2 — всё равно падает.\n" + m);
            }
        }
    }

    private static Result run1(File engine, JSONObject pack, Options o, List<Part> parts, File work, String outName, Progress progress,
                             java.util.concurrent.atomic.AtomicReference<Process> holder) throws Exception {
        work = work.getAbsoluteFile();                       // движок запускается из папки work — пути только полные
        work.mkdirs();
        parts = withBands(parts, o);
        parts = hybridBack(parts, o);
        autoTower(parts, o);
        int[] used = used(parts);
        int core = caseCore(o, used);
        if (core >= 0 && java.util.Arrays.binarySearch(used, core) < 0) { used = java.util.Arrays.copyOf(used, used.length + 1); used[used.length - 1] = core; java.util.Arrays.sort(used); }
        if (used.length == 0) throw new IOException("на столе нет моделей");
        JSONObject gl = compose(pack, o, used);
        writeSettings(gl, new File(work, "global.json"));
        List<String> cmd = new ArrayList<>();
        cmd.add(engine.getPath()); cmd.add("slice");
        cmd.add("-j"); cmd.add(new File(work, "global.json").getPath());
        for (int e = 0; e < 4; e++) {
            File ef = new File(work, "e" + e + ".json");
            JSONObject xe = extruder(pack, o, e, clean(o, used));
            toHead(pack, o, used, gl, xe, e);
            if (o.supportParts || o.supBridge > 0) for (java.util.Iterator<String> it = gl.keys(); it.hasNext(); ) {   // настройки опор — и в головки: движок берёт их оттуда
                String k = it.next();
                if (k.startsWith("support_") && !k.endsWith("extruder_nr") && !k.equals("support_meshes_present") && !k.equals("support_enable")) xe.put(k, gl.get(k));
            }
            if (used.length > 1 && !o.noTower) parkAtTower(xe);
            writeSettings(xe, ef);
            cmd.add("-e" + e); cmd.add("-j"); cmd.add(ef.getPath());
        }
        int i = 0;
        for (Part p : parts) {                                   // движок сам сдвигает модели в центр стола: передаём координаты от центра
            File stl = new File(work, "part" + (i++) + ".stl");
            double[] toCenter = {1, 0, 0, -BED / 2, 0, 1, 0, -BED / 2, 0, 0, 1, 0};
            MeshIO.writeStl(p.mesh, p.at == null ? toCenter : MeshIO.mul(toCenter, p.at), stl);
            cmd.add("-e" + p.extruder); cmd.add("-l"); cmd.add(stl.getPath());
            if (p.cutting) { cmd.add("-s"); cmd.add("cutting_mesh=true"); cmd.add("-s"); cmd.add("infill_mesh_order=" + (p.band ? 2 : 1)); }
            if (p.band) for (String k : new String[]{"wall_0_extruder_nr", "wall_x_extruder_nr", "top_bottom_extruder_nr", "roofing_extruder_nr",
                    "flooring_extruder_nr", "infill_extruder_nr"}) { cmd.add("-s"); cmd.add(k + "=" + p.extruder); }   // брусок — целиком своей головкой
            if (p.band && o.tpuCase == 3) { cmd.add("-s"); cmd.add("bridge_settings_enabled=false"); }   // спинка лежит на столе — не мост
            if (p.support) { cmd.add("-s"); cmd.add("support_mesh=true"); cmd.add("-s"); cmd.add("support_mesh_drop_down=true"); }
            if (p.hole) for (String kv : HOLE) { cmd.add("-s"); cmd.add(kv); }
            String ts = o.texSlot == null || p.hole || p.support || o.spiral ? null : o.texSlot[Math.max(0, Math.min(3, p.extruder))];
            if (ts != null) for (String kv : texKeys(ts, o.texSize)) { cmd.add("-s"); cmd.add(kv); }
        }
        File raw = new File(work, "raw.gcode");
        cmd.add("-o"); cmd.add(raw.getPath());
        Process pr = new ProcessBuilder(cmd).redirectErrorStream(true).directory(work).start();
        if (holder != null) holder.set(pr);
        StringBuilder log = new StringBuilder();
        int seconds = 0;
        double[] meters = new double[4];
        Pattern pt = Pattern.compile("Print time \\(s\\): (\\d+)"), pf = Pattern.compile(";Filament used: (.*)");
        try (BufferedReader r = new BufferedReader(new InputStreamReader(pr.getInputStream(), StandardCharsets.UTF_8))) {
            String l;
            while ((l = r.readLine()) != null) {
                if (log.length() < 20000) log.append(l).append('\n');
                Matcher m = pt.matcher(l);
                if (m.find()) seconds = Integer.parseInt(m.group(1));
                m = pf.matcher(l);
                if (m.find()) {
                    String[] a = m.group(1).split(",");
                    for (int k = 0; k < a.length && k < 4; k++) meters[k] = Double.parseDouble(a[k].trim().replace("m", ""));
                }
                if (l.contains("Progress:") && progress != null)
                    for (int k = 0; k < STAGES.length; k++) if (l.contains("Progress: " + STAGES[k][0] + " ")) progress.on(k + 1, STAGES.length, STAGES[Math.min(k + 1, STAGES.length - 1)][1]);
            }
        }
        int code = pr.waitFor();
        if (code != 0 || !raw.exists() || raw.length() < 1000) {
            String tail = log.length() > 600 ? log.substring(log.length() - 600) : log.toString();
            throw new IOException("движок нарезки завершился с ошибкой " + code + ":\n" + tail);
        }
        Result res = new Result();
        res.seconds = seconds;
        res.log = log.toString();
        res.meters = meters;
        JSONObject ext = pack.getJSONObject("ext").getJSONObject(o.layer);
        for (int e = 0; e < 4; e++) {
            double dens = ext.getJSONObject(o.mats[e]).optDouble("material_density", 1.25);
            res.grams[e] = meters[e] * 1000 * Math.PI * 0.875 * 0.875 / 1000 * dens;
            res.totalGrams += res.grams[e];
        }
        res.gcode = new File(work, outName);
        finish(raw, res.gcode, res, o, used);
        raw.delete();
        try { byType(res.gcode, res, res.totalGrams / Math.max(1e-6, meters[0] + meters[1] + meters[2] + meters[3]) / 1000); } catch (Throwable ignored) { }
        return res;
    }

    /** Шапка и хвост файла в стиле OrcaSlicer: их читают приложение (время, граммы, пластики) и экран принтера. */
    /** Башня по размеру печати: мелкой фигурке — маленькая и экономная (одинаково каждый раз), большой — полная. */
    static void autoTower(List<Part> parts, Options o) {
        double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = 0;
        o.supportParts = false;
        for (Part p : parts) {
            if (p.support) { o.supportParts = true; continue; }
            if (p.cutting || p.hole || p.band) continue;
            float[] v = p.mesh.v;
            for (int i = 0; i < v.length; i += 3) {
                double x = v[i], y = v[i + 1], z = v[i + 2];
                if (p.at != null) { double[] a = p.at; double xx = a[0] * x + a[1] * y + a[2] * z + a[3], yy = a[4] * x + a[5] * y + a[6] * z + a[7]; z = a[8] * x + a[9] * y + a[10] * z + a[11]; x = xx; y = yy; }
                x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); z1 = Math.max(z1, z);
            }
        }
        double area = Math.max(0, x1 - x0) * Math.max(0, y1 - y0);
        boolean petg = false;
        for (String m : o.mats) petg |= "PETG".equals(m);
        if (area <= 3600 && z1 <= 60) { o.towerSize = 15; o.towerVol = petg ? 30 : 15; }          // фигурка до 6×6 см
        else if (area <= 10000) { o.towerSize = 22; o.towerVol = petg ? 38 : 20; }              // до 10×10 см
        else { o.towerSize = 30; o.towerVol = 0; }
    }

    static final int FABRIC_WAIT = 180;

    /**
     * Перед первым слоем: голова назад, стол вниз, 3 мин — положить ткань гладко и прижать зажимами; дальше вся печать
     * выше на толщину ткани (G92: принтер считает, что он на прежней высоте). Полоса прочистки уже напечатана на голом столе.
     */
    static String fabricGcode(double t) {
        return String.format(Locale.ROOT, ";FABRIC_START\n; ТКАНЬ: положите ткань гладко, прижмите зажимами по краям стола (не сзади справа), печать начнётся через %d с\n"
                + "M400\nG1 E-1.5 F1800\nG90\nG1 Z10 F900\nG1 X128 Y250 F9000\nM400\nG4 S%d\n"
                + "G1 Z%.3f F600\nG92 Z10\nG1 E1.5 F1800\n;FABRIC_END\n", FABRIC_WAIT, FABRIC_WAIT, 10 + t);
    }

    /** Граммы опор и башни очистки — по меткам ;TYPE: в готовом G-коде. gPerMm — граммы на мм нити. */
    static void byType(File gc, Result r, double gPerMm) throws IOException {
        double sup = 0, tow = 0, last = 0;
        double[] by = new double[4];
        boolean rel = true;
        int ty = 0, tool = 0;
        try (java.io.BufferedReader br = new java.io.BufferedReader(new java.io.FileReader(gc), 1 << 16)) {
            for (String l; (l = br.readLine()) != null; ) {
                if (l.startsWith(";TYPE:")) { ty = l.startsWith(";TYPE:SUPPORT") ? 1 : l.startsWith(";TYPE:PRIME-TOWER") ? 2 : 0; continue; }
                if (l.startsWith("M83")) rel = true; else if (l.startsWith("M82")) rel = false;
                else if (l.startsWith("G92")) { int k = l.indexOf(" E"); if (k > 0) last = num(l, k + 2); }
                else if (l.startsWith("T")) { ty = 0; if (l.length() >= 2 && l.charAt(1) >= '0' && l.charAt(1) <= '3') tool = l.charAt(1) - '0'; }
                else if (l.startsWith("G1 ") || l.startsWith("G0 ")) {
                    int k = l.indexOf(" E"); if (k < 0) continue;
                    double e = num(l, k + 2), d = rel ? e : e - last;
                    if (!rel) last = e;
                    if (d > 0) { if (ty == 1) sup += d; else if (ty == 2) { tow += d; by[tool] += d; } }
                }
            }
        }
        r.supportGrams = sup * gPerMm; r.towerGrams = tow * gPerMm; for (int i = 0; i < 4; i++) r.towerBy[i] = by[i] * gPerMm;
    }

    private static double num(String l, int from) {
        int e = from; while (e < l.length() && " ;".indexOf(l.charAt(e)) < 0) e++;
        try { return Double.parseDouble(l.substring(from, e)); } catch (Exception x) { return 0; }
    }

    static void finish(File raw, File out, Result r, Options o, int[] used) throws IOException {
        List<Double> zs = Resume.layerZ(raw);                 // метки слоёв как у Orca — по ним принтер считает «слой N из M»
        // остановки для закладных: перед первым слоем, середина которого выше верха гнезда (этот слой закрывает закладную)
        int[] pauseAt = new int[o.pauses.size()];
        for (int k = 0; k < pauseAt.length; k++) {
            pauseAt[k] = -1;
            double zt = o.pauses.get(k).zTop;
            for (int i = 1; i < zs.size(); i++) if ((zs.get(i) + zs.get(i - 1)) / 2 >= zt - 1e-6) { pauseAt[k] = i; break; }
            if (pauseAt[k] > 0) {
                r.seconds += o.pauses.get(k).seconds + 15;
                r.pauseLayers.add(new int[]{pauseAt[k] + 1, o.pauses.get(k).seconds});
                r.pauseWhat.add(o.pauses.get(k).what);
            }
        }
        if (o.fabric > 0) r.seconds += FABRIC_WAIT + 15;
        int h = r.seconds / 3600, m = r.seconds % 3600 / 60, s = r.seconds % 60;
        StringBuilder ids = new StringBuilder(), types = new StringBuilder(), cols = new StringBuilder(), gr = new StringBuilder();
        for (int e = 0; e < 4; e++) {
            if (e > 0) { types.append(';'); cols.append(';'); gr.append(','); }
            types.append(o.mats[e]); cols.append(o.colors[e]); gr.append(String.format(Locale.ROOT, "%.2f", r.grams[e]));
        }
        for (int k = 0; k < used.length; k++) { if (k > 0) ids.append(','); ids.append(used[k] + 1); }
        try (BufferedReader rd = new BufferedReader(new InputStreamReader(new FileInputStream(raw), StandardCharsets.UTF_8), 1 << 16);
             BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            w.write("; HEADER_BLOCK_START\n; generated by CuraEngine 5.9 in Pechat C5\n");
            w.write(String.format(Locale.ROOT, "; estimated printing time (normal mode) = %dh %dm %ds\n", h, m, s));
            w.write("; filament: " + ids + "\n; total layer number: " + zs.size() + "\n; HEADER_BLOCK_END\n");
            int li = 0;
            String l;
            double px = 128, py = 128, pz = 0;
            boolean body = false;
            while ((l = rd.readLine()) != null) {
                if (l.startsWith(";LAYER:0")) body = true;
                if (body && (l.startsWith("G1 ") || l.startsWith("G0 "))) {                // где голова — чтобы вернуться после остановки
                    int c = l.indexOf(';');
                    for (String tk : (c >= 0 ? l.substring(0, c) : l).split(" ")) {
                        if (tk.length() < 2) continue;
                        try {
                            char a = tk.charAt(0);
                            if (a == 'X') px = Double.parseDouble(tk.substring(1)); else if (a == 'Y') py = Double.parseDouble(tk.substring(1)); else if (a == 'Z') pz = Double.parseDouble(tk.substring(1));
                        } catch (NumberFormatException ignored) { }
                    }
                }
                if (o.fabric > 0 && l.startsWith(";LAYER:0")) w.write(fabricGcode(o.fabric));
                if (l.startsWith(";LAYER:") && !l.startsWith(";LAYER:-"))
                    for (int k = 0; k < pauseAt.length; k++) if (pauseAt[k] == li && li > 0)
                        w.write(Insert.pauseGcode(o.pauses.get(k).what, o.pauses.get(k).seconds, px, py, pz));
                if (l.startsWith(";TIME:")) l = ";TIME:" + r.seconds;
                else if (l.startsWith(";Filament used:")) {
                    StringBuilder f = new StringBuilder(";Filament used: ");
                    for (int e = 0; e < 4; e++) { if (e > 0) f.append(", "); f.append(String.format(Locale.ROOT, "%.4fm", r.meters[e])); }
                    l = f.toString();
                } else if (l.startsWith(";MINX:") || l.startsWith(";MINY:") || l.startsWith(";MINZ:") || l.startsWith(";MAXX:") || l.startsWith(";MAXY:") || l.startsWith(";MAXZ:")) continue;
                w.write(l);
                w.write('\n');
                if (l.startsWith(";LAYER:") && !l.startsWith(";LAYER:-") && li < zs.size()) {
                    double z = zs.get(li), hgt = li == 0 ? z : z - zs.get(li - 1);
                    w.write(String.format(Locale.ROOT, ";LAYER_CHANGE\n;Z:%.3f\n;HEIGHT:%.3f\n", z, hgt));
                    li++;
                }
            }
            w.write("; filament used [g] = " + gr + "\n");
            w.write(String.format(Locale.ROOT, "; total filament used [g] = %.2f\n", r.totalGrams));
            w.write("; filament_type = " + types + "\n; filament_colour = " + cols + "\n; printer_model = Flashforge Creator 5 Pro\n");
        }
    }

    /** Сложить детали по сетке в центре стола (без поворота): простая раскладка «полками». Возвращает false, если не влезли. */
    public static boolean arrange(List<MeshIO.Mesh> meshes, double gap) {
        List<float[]> bs = new ArrayList<>();
        for (MeshIO.Mesh m : meshes) bs.add(m.bounds());
        double x = 8, y = 8, rowH = 0;
        double[][] pos = new double[meshes.size()][];
        for (int i = 0; i < meshes.size(); i++) {
            float[] b = bs.get(i);
            double w = b[3] - b[0], d = b[4] - b[1];
            if (x + w > BED - 8) { x = 8; y += rowH + gap; rowH = 0; }
            if (y + d > BED - 8 || w > BED - 16) return false;
            pos[i] = new double[]{x - b[0], y - b[1], -b[2]};
            x += w + gap;
            rowH = Math.max(rowH, d);
        }
        double maxX = 0, maxY = 0;
        for (int i = 0; i < meshes.size(); i++) { float[] b = bs.get(i); maxX = Math.max(maxX, pos[i][0] + b[3]); maxY = Math.max(maxY, pos[i][1] + b[4]); }
        double sx = (BED - 8 - maxX) / 2, sy = (BED - 8 - maxY) / 2;
        for (int i = 0; i < meshes.size(); i++) {
            MeshIO.Mesh m = meshes.get(i).transformed(new double[]{1, 0, 0, pos[i][0] + sx, 0, 1, 0, pos[i][1] + sy, 0, 0, 1, pos[i][2]});
            meshes.get(i).v = m.v;
        }
        return true;
    }
}
