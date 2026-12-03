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
        public boolean fine = true;     // мелкие детали: точнее контур (как в Orca/Bambu), не выкидывать маленькие элементы        // продолжение печати без башни очистки (её не было внизу — нельзя начинать в воздухе)
        public String[] mats = {"PETG", "PETG", "PETG", "PETG"};
        public String[] colors = {"#3E7CB1", "#3E7CB1", "#3E7CB1", "#3E7CB1"};
    }

    public static class Part {
        public MeshIO.Mesh mesh;       // уже в координатах стола (мм), низ на z = 0
        public int extruder;           // 0…3
        public boolean cutting;        // режущая оболочка: вырезает свой объём из других деталей и печатается своей головкой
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
        public String log = "";
    }

    public interface Progress { void on(int stage, int of, String name); }

    private static final String[][] STAGES = {{"slice", "Режу модель на слои"}, {"layerparts", "Разбираю слои"}, {"inset+skin", "Стенки и заливка"},
            {"support", "Поддержки"}, {"export", "Пишу файл для принтера"}};

    /** Пустая режущая деталь: без стенок, заполнения и крышек — вырезает объём. */
    static final String[] HOLE = {"cutting_mesh=true", "infill_mesh_order=2", "wall_line_count=0", "infill_sparse_density=0", "infill_line_distance=0",
            "top_layers=0", "bottom_layers=0", "initial_bottom_layers=0", "top_thickness=0", "bottom_thickness=0", "roofing_layer_count=0",
            "flooring_layer_count=0", "skin_outline_count=0", "infill_wall_line_count=0", "support_enable=false"};

    private SliceJob() { }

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
        put(g, pack.getJSONObject("matg").getJSONObject(L).getJSONObject(first));
        JSONObject d = pack.getJSONObject("delta").getJSONObject(L);
        List<String> keys = new ArrayList<>();
        keys.add("infill:" + o.pattern + ":" + o.infill);
        keys.add("walls:" + o.walls);
        keys.add("support:" + o.support);
        keys.add("adhesion:" + o.adhesion);
        if (used.length > 1) keys.add("multi:" + Math.min(used.length, 4) + ":" + o.adhesion);
        if (o.spiral) keys.add("spiral");
        for (String k : keys) if (d.has(k)) put(g, d.getJSONObject(k));
        String pa = String.valueOf(pack.getJSONObject("pa").get(first));
        JSONObject ex = pack.getJSONObject("ext").getJSONObject(L).getJSONObject(first);
        String start = pack.getString("start")
                .replace("{pa}", pa)
                .replace("{material_bed_temperature_layer_0}", num(g.get("material_bed_temperature_layer_0")))
                .replace("{material_print_temperature_layer_0, initial_extruder_nr}", num(ex.get("material_print_temperature_layer_0")))
                .replace("{initial_extruder_nr}", String.valueOf(used[0]));
        if (o.noTower) g.put("prime_tower_enable", false);
        if (o.fine) {                                    // по умолчанию в Cura контур «огрубляется» до 0,25 мм и выкидываются детали < 1 мм
            g.put("meshfix_maximum_resolution", 0.05);
            g.put("meshfix_maximum_deviation", 0.01);
            g.put("minimum_polygon_circumference", 0.2);
        }
        g.put("machine_start_gcode", start);
        g.put("machine_end_gcode", pack.getString("end"));
        return g;
    }

    static String num(Object v) {
        double d = ((Number) v).doubleValue();
        return d == Math.rint(d) ? String.valueOf((long) d) : String.valueOf(d);
    }

    public static JSONObject extruder(JSONObject pack, Options o, int e) throws org.json.JSONException {
        JSONObject x = new JSONObject();
        put(x, pack.getJSONObject("ext").getJSONObject(o.layer).getJSONObject(o.mats[e]));
        x.put("machine_extruder_start_code", "SET_PRESSURE_ADVANCE ADVANCE=" + pack.getJSONObject("pa").get(o.mats[e]));
        x.put("machine_extruder_end_code", "");
        x.put("extruder_nr", e);
        return x;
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
        work = work.getAbsoluteFile();                       // движок запускается из папки work — пути только полные
        work.mkdirs();
        int[] used = used(parts);
        if (used.length == 0) throw new IOException("на столе нет моделей");
        writeSettings(compose(pack, o, used), new File(work, "global.json"));
        List<String> cmd = new ArrayList<>();
        cmd.add(engine.getPath()); cmd.add("slice");
        cmd.add("-j"); cmd.add(new File(work, "global.json").getPath());
        for (int e = 0; e < 4; e++) {
            File ef = new File(work, "e" + e + ".json");
            writeSettings(extruder(pack, o, e), ef);
            cmd.add("-e" + e); cmd.add("-j"); cmd.add(ef.getPath());
        }
        int i = 0;
        for (Part p : parts) {                                   // движок сам сдвигает модели в центр стола: передаём координаты от центра
            File stl = new File(work, "part" + (i++) + ".stl");
            double[] toCenter = {1, 0, 0, -BED / 2, 0, 1, 0, -BED / 2, 0, 0, 1, 0};
            MeshIO.writeStl(p.mesh, p.at == null ? toCenter : MeshIO.mul(toCenter, p.at), stl);
            cmd.add("-e" + p.extruder); cmd.add("-l"); cmd.add(stl.getPath());
            if (p.cutting) { cmd.add("-s"); cmd.add("cutting_mesh=true"); cmd.add("-s"); cmd.add("infill_mesh_order=1"); }
            if (p.hole) for (String kv : HOLE) { cmd.add("-s"); cmd.add(kv); }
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
        return res;
    }

    /** Шапка и хвост файла в стиле OrcaSlicer: их читают приложение (время, граммы, пластики) и экран принтера. */
    static void finish(File raw, File out, Result r, Options o, int[] used) throws IOException {
        int h = r.seconds / 3600, m = r.seconds % 3600 / 60, s = r.seconds % 60;
        StringBuilder ids = new StringBuilder(), types = new StringBuilder(), cols = new StringBuilder(), gr = new StringBuilder();
        for (int e = 0; e < 4; e++) {
            if (e > 0) { types.append(';'); cols.append(';'); gr.append(','); }
            types.append(o.mats[e]); cols.append(o.colors[e]); gr.append(String.format(Locale.ROOT, "%.2f", r.grams[e]));
        }
        for (int k = 0; k < used.length; k++) { if (k > 0) ids.append(','); ids.append(used[k] + 1); }
        List<Double> zs = Resume.layerZ(raw);                 // метки слоёв как у Orca — по ним принтер считает «слой N из M»
        try (BufferedReader rd = new BufferedReader(new InputStreamReader(new FileInputStream(raw), StandardCharsets.UTF_8), 1 << 16);
             BufferedWriter w = new BufferedWriter(new OutputStreamWriter(new FileOutputStream(out), StandardCharsets.UTF_8), 1 << 16)) {
            w.write("; HEADER_BLOCK_START\n; generated by CuraEngine 5.9 in Pechat C5\n");
            w.write(String.format(Locale.ROOT, "; estimated printing time (normal mode) = %dh %dm %ds\n", h, m, s));
            w.write("; filament: " + ids + "\n; total layer number: " + zs.size() + "\n; HEADER_BLOCK_END\n");
            int li = 0;
            String l;
            while ((l = rd.readLine()) != null) {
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
