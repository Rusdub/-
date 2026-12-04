package app.c5print;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;

/** Сохранённый стол последней нарезки (детали, их место, цвета, сопла, полость, настройки) — для «супер-старта». */
public final class Scene {
    private Scene() { }

    public static void save(File dir, List<Item> items, SliceJob.Options o, String output) throws Exception {
        File tmp = new File(dir.getPath() + ".tmp");
        deleteAll(tmp);
        tmp.mkdirs();
        JSONObject root = new JSONObject().put("output", output).put("saved", System.currentTimeMillis());
        root.put("opt", new JSONObject().put("layer", o.layer).put("pattern", o.pattern).put("support", o.support).put("adhesion", o.adhesion)
                .put("infill", o.infill).put("walls", o.walls).put("spiral", o.spiral).put("mats", new JSONArray(o.mats)).put("colors", new JSONArray(o.colors)).put("bands", SliceJob.bandsText(o.bands)));
        JSONArray ja = new JSONArray();
        Map<MeshIO.Mesh, String> written = new IdentityHashMap<>();
        int n = 0;
        for (Item it : items) {
            JSONObject j = new JSONObject().put("name", it.name).put("x", it.x).put("y", it.y).put("rot", it.rot).put("scale", it.scale);
            JSONArray pre = new JSONArray();
            for (double v : it.pre) pre.put(v);
            j.put("pre", pre);
            JSONArray ext = new JSONArray();
            for (ColorPlan.Group g : it.plan.groups) ext.put(g.ext);
            j.put("ext", ext);
            if (it.cav != null) j.put("cav", new JSONObject().put("mode", it.cav.mode).put("wall", it.cav.wall).put("bottom", it.cav.bottom)
                    .put("drain", it.cav.drain).put("diam", it.cav.diam).put("depth", it.cav.depth));
            JSONArray parts = new JSONArray();
            for (MeshIO.Mesh m : it.parts) {
                String f = written.get(m);
                if (f == null) { f = "p" + (n++) + ".bin"; writeMesh(m, new File(tmp, f)); written.put(m, f); }
                parts.put(new JSONObject().put("file", f).put("name", m.name).put("group", m.group));
            }
            j.put("parts", parts);
            ja.put(j);
        }
        root.put("items", ja);
        Files.write(new File(tmp, "scene.json").toPath(), root.toString().getBytes(StandardCharsets.UTF_8));
        for (String keep : new String[]{"expected.jpg", "photo.jpg", "colors.txt"}) {        // образцы для агента — переносим
            File old = new File(dir, keep);
            if (old.exists()) Files.copy(old.toPath(), new File(tmp, keep).toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        }
        deleteAll(dir);
        if (!tmp.renameTo(dir)) throw new IOException("не сохранился стол");
    }

    public static void putFile(File dir, String name, byte[] data) {
        if (data == null) return;
        try { dir.mkdirs(); Files.write(new File(dir, name).toPath(), data); } catch (IOException ignored) { }
    }

    public static byte[] file(File dir, String name) {
        try { File f = new File(dir, name); return f.exists() ? Files.readAllBytes(f.toPath()) : null; } catch (IOException e) { return null; }
    }

    public static String output(File dir) {
        try { return new JSONObject(new String(Files.readAllBytes(new File(dir, "scene.json").toPath()), StandardCharsets.UTF_8)).optString("output", ""); }
        catch (Exception e) { return ""; }
    }

    public static List<Item> load(File dir, SliceJob.Options o) throws Exception {
        JSONObject root = new JSONObject(new String(Files.readAllBytes(new File(dir, "scene.json").toPath()), StandardCharsets.UTF_8));
        JSONObject jo = root.getJSONObject("opt");
        o.layer = jo.getString("layer"); o.pattern = jo.getString("pattern"); o.support = jo.getString("support"); o.adhesion = jo.getString("adhesion");
        o.infill = jo.getInt("infill"); o.walls = jo.getInt("walls"); o.spiral = jo.getBoolean("spiral");
        for (int i = 0; i < 4; i++) { o.mats[i] = jo.getJSONArray("mats").getString(i); o.colors[i] = jo.getJSONArray("colors").getString(i); }
        o.bands = SliceJob.parseBands(jo.optString("bands", ""));
        Map<String, MeshIO.Mesh> read = new java.util.HashMap<>();
        List<Item> out = new ArrayList<>();
        JSONArray ja = root.getJSONArray("items");
        for (int k = 0; k < ja.length(); k++) {
            JSONObject j = ja.getJSONObject(k);
            Item it = new Item();
            it.name = j.getString("name");
            JSONArray parts = j.getJSONArray("parts");
            for (int i = 0; i < parts.length(); i++) {
                JSONObject pj = parts.getJSONObject(i);
                MeshIO.Mesh m = read.get(pj.getString("file"));
                if (m == null) { m = readMesh(new File(dir, pj.getString("file"))); m.name = pj.optString("name", ""); m.group = pj.optInt("group"); read.put(pj.getString("file"), m); }
                it.parts.add(m);
            }
            JSONArray pre = j.getJSONArray("pre");
            for (int i = 0; i < 12; i++) it.pre[i] = pre.getDouble(i);
            it.plan = ColorPlan.build(it.parts);
            JSONArray ext = j.getJSONArray("ext");
            if (ext.length() == it.plan.groups.size()) for (int i = 0; i < ext.length(); i++) it.plan.groups.get(i).ext = ext.getInt(i);
            if (j.has("cav")) {
                JSONObject c = j.getJSONObject("cav");
                it.cav = new Cavity();
                it.cav.mode = c.getInt("mode"); it.cav.wall = c.getDouble("wall"); it.cav.bottom = c.getDouble("bottom");
                it.cav.drain = c.getDouble("drain"); it.cav.diam = c.getDouble("diam"); it.cav.depth = c.getDouble("depth");
            }
            it.measure();
            it.x = j.getDouble("x"); it.y = j.getDouble("y"); it.rot = j.getDouble("rot"); it.scale = j.getDouble("scale");
            out.add(it);
        }
        return out;
    }

    static void writeMesh(MeshIO.Mesh m, File f) throws IOException {
        try (DataOutputStream o = new DataOutputStream(new BufferedOutputStream(new FileOutputStream(f), 1 << 16))) {
            o.writeInt(m.v.length); for (float x : m.v) o.writeFloat(x);
            o.writeInt(m.t.length); for (int x : m.t) o.writeInt(x);
            o.writeInt(m.tc == null ? 0 : m.tc.length); if (m.tc != null) for (int x : m.tc) o.writeInt(x);
            o.writeInt(m.color);
        }
    }

    static MeshIO.Mesh readMesh(File f) throws IOException {
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(new FileInputStream(f), 1 << 16))) {
            MeshIO.Mesh m = new MeshIO.Mesh();
            m.v = new float[in.readInt()]; for (int i = 0; i < m.v.length; i++) m.v[i] = in.readFloat();
            m.t = new int[in.readInt()]; for (int i = 0; i < m.t.length; i++) m.t[i] = in.readInt();
            int n = in.readInt();
            if (n > 0) { m.tc = new int[n]; for (int i = 0; i < n; i++) m.tc[i] = in.readInt(); }
            m.color = in.readInt();
            return m;
        }
    }

    static void deleteAll(File d) {
        File[] fs = d.listFiles();
        if (fs != null) for (File f : fs) deleteAll(f);
        d.delete();
    }
}
