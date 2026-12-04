package app.c5print;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.StringReader;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/**
 * Цветные модели из генераторов (Tripo, Meshy и др.): GLB (glTF 2.0, цвет в текстуре, в цвете вершин или в материале)
 * и OBJ (+MTL и текстура; можно zip). Цвет берётся для каждого треугольника → MeshIO.Mesh.tc.
 * Оси: в glTF «вверх» — Y, у стола — Z. Без Android: картинки текстур раскрывает {@link #decoder}.
 */
public final class ColorModels {
    private ColorModels() { }

    /** Раскрыть PNG/JPEG: пиксели ARGB, размер — в wh[0], wh[1]. На Android — BitmapFactory, в тестах — ImageIO. */
    public interface ImageDecoder { int[] decode(byte[] data, int[] wh) throws IOException; }

    public static volatile ImageDecoder decoder = (data, wh) -> {          // по умолчанию — обычная Java (ноутбук, тесты)
        try {
            Class<?> io = Class.forName("javax.imageio.ImageIO");
            Object img = io.getMethod("read", InputStream.class).invoke(null, new java.io.ByteArrayInputStream(data));
            if (img == null) throw new IOException("картинка не читается");
            int w = (int) img.getClass().getMethod("getWidth").invoke(img), h = (int) img.getClass().getMethod("getHeight").invoke(img);
            wh[0] = w; wh[1] = h;
            return (int[]) img.getClass().getMethod("getRGB", int.class, int.class, int.class, int.class, int[].class, int.class, int.class)
                    .invoke(img, 0, 0, w, h, null, 0, w);
        } catch (IOException e) { throw e; } catch (Throwable e) { throw new IOException("нет декодера картинок: " + e); }
    };

    static final class Tex { int[] px; int w, h; }

    static int sample(Tex t, double u, double v) {
        u -= Math.floor(u); v -= Math.floor(v);                                   // повтор текстуры
        int x = Math.min(t.w - 1, (int) (u * t.w)), y = Math.min(t.h - 1, (int) (v * t.h));
        return t.px[y * t.w + x] | 0xFF000000;
    }

    static int mulColor(int c, double[] f) {
        if (f == null) return c;
        int r = (int) Math.round(((c >> 16) & 255) * f[0]), g = (int) Math.round(((c >> 8) & 255) * f[1]), b = (int) Math.round((c & 255) * f[2]);
        return 0xFF000000 | Math.min(255, r) << 16 | Math.min(255, g) << 8 | Math.min(255, b);
    }

    // ------------------------------------------------------------------ GLB
    public static boolean isGlb(byte[] head) { return head.length >= 4 && head[0] == 'g' && head[1] == 'l' && head[2] == 'T' && head[3] == 'F'; }

    public static List<MeshIO.Mesh> readGlb(File f, String name) throws IOException {
        try { return readGlb0(f, name); } catch (IOException e) { throw e; } catch (Exception e) { throw new IOException("GLB не читается: " + e.getMessage()); }
    }

    static List<MeshIO.Mesh> readGlb0(File f, String name) throws Exception {
        byte[] all = Files.readAllBytes(f.toPath());
        ByteBuffer bb = ByteBuffer.wrap(all).order(ByteOrder.LITTLE_ENDIAN);
        if (bb.getInt(0) != 0x46546C67) throw new IOException("это не GLB");
        int off = 12;
        JSONObject gltf = null;
        ByteBuffer bin = null;
        while (off + 8 <= all.length) {
            int len = bb.getInt(off), type = bb.getInt(off + 4);
            if (type == 0x4E4F534A) gltf = new JSONObject(new String(all, off + 8, len, StandardCharsets.UTF_8));
            else if (type == 0x004E4942) bin = ByteBuffer.wrap(all, off + 8, len).slice().order(ByteOrder.LITTLE_ENDIAN);
            off += 8 + len;
        }
        if (gltf == null) throw new IOException("в GLB нет описания модели");
        JSONArray ext = gltf.optJSONArray("extensionsRequired");
        if (ext != null) for (int i = 0; i < ext.length(); i++) {
            String e = ext.getString(i);
            if (e.contains("draco")) throw new IOException("модель сжата Draco — выгрузите GLB без Draco (Meshopt — можно)");
        }
        Glb g = new Glb(gltf, bin);
        List<MeshIO.Mesh> out = new ArrayList<>();
        JSONArray scenes = gltf.optJSONArray("scenes");
        JSONArray roots = scenes != null && scenes.length() > 0 ? scenes.getJSONObject(gltf.optInt("scene", 0)).optJSONArray("nodes") : null;
        double[] yup = {1, 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0};                     // Y вверх → Z вверх
        if (roots != null) for (int i = 0; i < roots.length(); i++) g.node(roots.getInt(i), yup, out, 0);
        else if (gltf.optJSONArray("meshes") != null) for (int i = 0; i < gltf.getJSONArray("meshes").length(); i++) g.mesh(i, yup, out, "деталь " + (i + 1));
        if (out.isEmpty()) throw new IOException("в GLB нет треугольников");
        List<MeshIO.Mesh> solid = solidParts(out);
        if (solid != null) return solid;
        MeshIO.Mesh one = merge(out, name.replaceAll("(?i)\\.(glb|gltf)$", ""));
        if (one.sampler != null) one.st = one.t;
        List<MeshIO.Mesh> r = new ArrayList<>();
        r.add(normalizeUnits(one));
        return r;
    }

    static final class Glb {
        final JSONObject j;
        final ByteBuffer bin;
        final Map<Integer, Tex> tex = new HashMap<>();
        final Map<Integer, Object[]> views = new HashMap<>();             // bufferView → {ByteBuffer, stride}
        byte[] rawBin;

        /** Данные bufferView: как есть из BIN или распакованные из EXT_meshopt_compression. */
        Object[] view(int bvi) throws Exception {
            Object[] v = views.get(bvi);
            if (v != null) return v;
            JSONObject bv = j.getJSONArray("bufferViews").getJSONObject(bvi);
            JSONObject mo = bv.optJSONObject("extensions") == null ? null : bv.getJSONObject("extensions").optJSONObject("EXT_meshopt_compression");
            if (mo != null) {
                if (rawBin == null) { rawBin = new byte[bin.capacity()]; bin.duplicate().get(rawBin); }
                byte[] raw = rawBin;
                int stride = mo.getInt("byteStride");
                byte[] out = Meshopt.decode(raw, mo.optInt("byteOffset", 0), mo.getInt("byteLength"), mo.getInt("count"), stride,
                        mo.optString("mode", "ATTRIBUTES"), mo.optString("filter", "NONE"));
                v = new Object[]{ByteBuffer.wrap(out).order(ByteOrder.LITTLE_ENDIAN), stride};
            } else {
                ByteBuffer b = bin.duplicate();
                b.position(bv.optInt("byteOffset", 0));
                b.limit(bv.optInt("byteOffset", 0) + bv.getInt("byteLength"));
                v = new Object[]{b.slice().order(ByteOrder.LITTLE_ENDIAN), bv.optInt("byteStride", 0)};
            }
            views.put(bvi, v);
            return v;
        }

        Glb(JSONObject j, ByteBuffer bin) { this.j = j; this.bin = bin; }

        void node(int n, double[] parent, List<MeshIO.Mesh> out, int depth) throws Exception {
            if (depth > 32) return;
            JSONObject nd = j.getJSONArray("nodes").getJSONObject(n);
            double[] m = MeshIO.mul(parent, local(nd));
            if (nd.has("mesh")) mesh(nd.getInt("mesh"), m, out, nd.optString("name", ""));
            JSONArray ch = nd.optJSONArray("children");
            if (ch != null) for (int i = 0; i < ch.length(); i++) node(ch.getInt(i), m, out, depth + 1);
        }

        /** Матрица узла 3×4 по строкам (из matrix — по столбцам, или из T·R·S). */
        static double[] local(JSONObject nd) throws Exception {
            JSONArray mt = nd.optJSONArray("matrix");
            if (mt != null) {
                double[] c = new double[16];
                for (int i = 0; i < 16; i++) c[i] = mt.getDouble(i);
                return new double[]{c[0], c[4], c[8], c[12], c[1], c[5], c[9], c[13], c[2], c[6], c[10], c[14]};
            }
            double[] t = arr(nd.optJSONArray("translation"), new double[]{0, 0, 0}), q = arr(nd.optJSONArray("rotation"), new double[]{0, 0, 0, 1}),
                    s = arr(nd.optJSONArray("scale"), new double[]{1, 1, 1});
            double x = q[0], y = q[1], z = q[2], w = q[3];
            double[][] r = {{1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)},
                    {2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)},
                    {2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)}};
            return new double[]{r[0][0] * s[0], r[0][1] * s[1], r[0][2] * s[2], t[0], r[1][0] * s[0], r[1][1] * s[1], r[1][2] * s[2], t[1],
                    r[2][0] * s[0], r[2][1] * s[1], r[2][2] * s[2], t[2]};
        }

        static double[] arr(JSONArray a, double[] def) throws Exception {
            if (a == null) return def;
            double[] r = new double[a.length()];
            for (int i = 0; i < r.length; i++) r[i] = a.getDouble(i);
            return r;
        }

        void mesh(int mi, double[] m, List<MeshIO.Mesh> out, String nm) throws Exception {
            JSONArray prims = j.getJSONArray("meshes").getJSONObject(mi).getJSONArray("primitives");
            for (int p = 0; p < prims.length(); p++) {
                JSONObject pr = prims.getJSONObject(p);
                if (pr.optInt("mode", 4) != 4) continue;
                JSONObject at = pr.getJSONObject("attributes");
                float[] pos = floats(at.getInt("POSITION"));
                int nv = pos.length / 3;
                int[] idx;
                if (pr.has("indices")) idx = ints(pr.getInt("indices"));
                else { idx = new int[nv]; for (int i = 0; i < nv; i++) idx[i] = i; }
                float[] uv = at.has("TEXCOORD_0") ? floats(at.getInt("TEXCOORD_0")) : null;
                float[] col = at.has("COLOR_0") ? floats(at.getInt("COLOR_0")) : null;
                int colN = col == null ? 0 : comps(at.getInt("COLOR_0"));
                double[] factor = null;
                Tex t = null;
                if (pr.has("material")) {
                    JSONObject mat = j.getJSONArray("materials").getJSONObject(pr.getInt("material"));
                    JSONObject pbr = mat.optJSONObject("pbrMetallicRoughness");
                    if (pbr != null) {
                        JSONArray bf = pbr.optJSONArray("baseColorFactor");
                        if (bf != null) factor = new double[]{bf.getDouble(0), bf.getDouble(1), bf.getDouble(2)};
                        JSONObject bt = pbr.optJSONObject("baseColorTexture");
                        if (bt != null && uv != null) {
                            t = texture(bt.getInt("index"));
                            JSONObject tt = bt.optJSONObject("extensions") == null ? null : bt.getJSONObject("extensions").optJSONObject("KHR_texture_transform");
                            if (tt != null) {                                       // сдвиг и масштаб координат текстуры
                                double[] so = arr(tt.optJSONArray("scale"), new double[]{1, 1}), of = arr(tt.optJSONArray("offset"), new double[]{0, 0});
                                for (int q = 0; q < uv.length; q += 2) { uv[q] = (float) (uv[q] * so[0] + of[0]); uv[q + 1] = (float) (uv[q + 1] * so[1] + of[1]); }
                            }
                        }
                    }
                }
                MeshIO.Mesh me = new MeshIO.Mesh();
                me.name = nm;
                me.v = new float[nv * 3];
                for (int i = 0; i < nv; i++) {
                    double x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
                    me.v[i * 3] = (float) (m[0] * x + m[1] * y + m[2] * z + m[3]);
                    me.v[i * 3 + 1] = (float) (m[4] * x + m[5] * y + m[6] * z + m[7]);
                    me.v[i * 3 + 2] = (float) (m[8] * x + m[9] * y + m[10] * z + m[11]);
                }
                me.t = idx;
                int nt = idx.length / 3;
                me.tc = new int[nt];
                for (int k = 0; k < nt; k++) {
                    int a = idx[k * 3], b = idx[k * 3 + 1], c = idx[k * 3 + 2];
                    int rgb;
                    if (t != null) {
                        double u = (uv[a * 2] + uv[b * 2] + uv[c * 2]) / 3, v = (uv[a * 2 + 1] + uv[b * 2 + 1] + uv[c * 2 + 1]) / 3;
                        rgb = sample(t, u, v);
                    } else if (col != null) {
                        double r = (col[a * colN] + col[b * colN] + col[c * colN]) / 3, gg = (col[a * colN + 1] + col[b * colN + 1] + col[c * colN + 1]) / 3,
                                bl = (col[a * colN + 2] + col[b * colN + 2] + col[c * colN + 2]) / 3;
                        rgb = 0xFF000000 | (int) Math.round(Math.min(1, r) * 255) << 16 | (int) Math.round(Math.min(1, gg) * 255) << 8 | (int) Math.round(Math.min(1, bl) * 255);
                    } else rgb = 0xFFFFFFFF;
                    me.tc[k] = mulColor(rgb, factor);
                }
                if (t != null || col != null) {                                    // цвет в любой точке — для тонких границ
                    final Tex ft = t;
                    final double[] ff = factor;
                    final float[] fuv = uv, fcol = col;
                    final int fn = colN;
                    final int[] fi = idx;
                    me.sampler = (k, w0, w1, w2) -> {
                        int a = fi[k * 3], b = fi[k * 3 + 1], c = fi[k * 3 + 2];
                        int rgb;
                        if (ft != null) rgb = sample(ft, w0 * fuv[a * 2] + w1 * fuv[b * 2] + w2 * fuv[c * 2], w0 * fuv[a * 2 + 1] + w1 * fuv[b * 2 + 1] + w2 * fuv[c * 2 + 1]);
                        else {
                            double r = w0 * fcol[a * fn] + w1 * fcol[b * fn] + w2 * fcol[c * fn], gg = w0 * fcol[a * fn + 1] + w1 * fcol[b * fn + 1] + w2 * fcol[c * fn + 1],
                                    bl = w0 * fcol[a * fn + 2] + w1 * fcol[b * fn + 2] + w2 * fcol[c * fn + 2];
                            rgb = 0xFF000000 | (int) Math.round(Math.max(0, Math.min(1, r)) * 255) << 16 | (int) Math.round(Math.max(0, Math.min(1, gg)) * 255) << 8 | (int) Math.round(Math.max(0, Math.min(1, bl)) * 255);
                        }
                        return mulColor(rgb, ff);
                    };
                }
                out.add(me);
            }
        }

        Tex texture(int ti) throws Exception {
            JSONObject tx = j.getJSONArray("textures").getJSONObject(ti);
            int src = tx.optInt("source", -1);
            JSONObject te = tx.optJSONObject("extensions");
            if (te != null) for (String k : new String[]{"EXT_texture_webp", "KHR_texture_basisu", "MSFT_texture_dds"})
                if (te.optJSONObject(k) != null && te.getJSONObject(k).has("source")) { src = te.getJSONObject(k).getInt("source"); if (k.equals("EXT_texture_webp")) break; }
            if (src < 0) return null;
            Tex t = tex.get(src);
            if (t != null) return t;
            JSONObject im = j.getJSONArray("images").getJSONObject(src);
            if (!im.has("bufferView")) { MeshIO.warning = "текстура GLB лежит отдельным файлом — выгрузите GLB «со встроенными текстурами»"; return null; }
            ByteBuffer b = ((ByteBuffer) view(im.getInt("bufferView"))[0]).duplicate();
            b.position(0);
            byte[] data = new byte[b.remaining()];
            b.get(data);
            try {
                int[] wh = new int[2];
                t = new Tex();
                t.px = decoder.decode(data, wh);
                t.w = wh[0]; t.h = wh[1];
                tex.put(src, t);
                return t;
            } catch (IOException e) { MeshIO.warning = "текстура GLB не читается (" + im.optString("mimeType", "?") + ")"; return null; }
        }

        int comps(int ai) throws Exception {
            String type = j.getJSONArray("accessors").getJSONObject(ai).getString("type");
            switch (type) { case "SCALAR": return 1; case "VEC2": return 2; case "VEC3": return 3; case "VEC4": return 4; default: return 1; }
        }

        float[] floats(int ai) throws Exception {
            JSONObject a = j.getJSONArray("accessors").getJSONObject(ai);
            int n = a.getInt("count"), c = comps(ai), ct = a.getInt("componentType");
            boolean norm = a.optBoolean("normalized", false);                  // KHR_mesh_quantization: целые без «normalized» — как есть
            float[] r = new float[n * c];
            if (!a.has("bufferView")) return r;
            Object[] vw = view(a.getInt("bufferView"));
            ByteBuffer b = (ByteBuffer) vw[0];
            int base = a.optInt("byteOffset", 0), size = ct == 5126 || ct == 5125 ? 4 : ct == 5123 || ct == 5122 ? 2 : 1;
            int stride = (int) vw[1] == 0 ? c * size : (int) vw[1];
            for (int i = 0; i < n; i++) for (int k = 0; k < c; k++) {
                int p = base + i * stride + k * size;
                float v;
                switch (ct) {
                    case 5126: v = b.getFloat(p); break;
                    case 5121: v = (b.get(p) & 0xFF) / (norm ? 255f : 1f); break;
                    case 5123: v = (b.getShort(p) & 0xFFFF) / (norm ? 65535f : 1f); break;
                    case 5120: v = norm ? Math.max(-1f, b.get(p) / 127f) : b.get(p); break;
                    case 5122: v = norm ? Math.max(-1f, b.getShort(p) / 32767f) : b.getShort(p); break;
                    default: v = b.getInt(p);
                }
                r[i * c + k] = v;
            }
            return r;
        }

        int[] ints(int ai) throws Exception {
            JSONObject a = j.getJSONArray("accessors").getJSONObject(ai);
            int n = a.getInt("count"), ct = a.getInt("componentType");
            ByteBuffer b = (ByteBuffer) view(a.getInt("bufferView"))[0];
            int base = a.optInt("byteOffset", 0), size = ct == 5125 ? 4 : ct == 5123 ? 2 : 1;
            int[] r = new int[n];
            for (int i = 0; i < n; i++) {
                int p = base + i * size;
                r[i] = ct == 5125 ? b.getInt(p) : ct == 5123 ? b.getShort(p) & 0xFFFF : b.get(p) & 0xFF;
            }
            return r;
        }
    }

    // ------------------------------------------------------------------ OBJ (+ MTL, текстура; в том числе в zip)
    public static List<MeshIO.Mesh> readObj(File f, String name) throws IOException {
        Map<String, byte[]> files = new HashMap<>();                          // только MTL и нужные текстуры — по требованию
        ZipFile zip = isZip(f) ? new ZipFile(f) : null;
        try {
            BufferedReader objReader;
            Map<String, ZipEntry> entries = new HashMap<>();
            if (zip != null) {
                ZipEntry obj = null;
                for (java.util.Enumeration<? extends ZipEntry> e = zip.entries(); e.hasMoreElements(); ) {
                    ZipEntry ze = e.nextElement();
                    if (ze.isDirectory()) continue;
                    String n = new File(ze.getName()).getName().toLowerCase(Locale.ROOT);
                    entries.put(n, ze);
                    if (n.endsWith(".obj")) obj = ze;
                    if (n.endsWith(".glb") && obj == null) {
                        File t = File.createTempFile("in", ".glb");
                        try (InputStream in = zip.getInputStream(ze)) { Files.copy(in, t.toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING); }
                        try { return readGlb(t, n); } finally { t.delete(); }
                    }
                }
                if (obj == null) throw new IOException("в архиве нет модели OBJ/GLB");
                for (Map.Entry<String, ZipEntry> e : entries.entrySet())
                    if (e.getKey().endsWith(".mtl") || e.getKey().endsWith(".png") || e.getKey().endsWith(".jpg") || e.getKey().endsWith(".jpeg") || e.getKey().endsWith(".webp"))
                        files.put(e.getKey(), null);                              // имя есть, данные — когда понадобятся
                objReader = new BufferedReader(new InputStreamReader(zip.getInputStream(obj), StandardCharsets.UTF_8), 1 << 16);
            } else objReader = new BufferedReader(new InputStreamReader(new java.io.FileInputStream(f), StandardCharsets.UTF_8), 1 << 16);
            final ZipFile zf = zip;
            java.util.function.Function<String, byte[]> load = n -> {
                try {
                    if (zf != null && entries.containsKey(n)) return readAll(zf.getInputStream(entries.get(n)));
                    File side = new File(f.getParentFile(), n);
                    return side.exists() ? Files.readAllBytes(side.toPath()) : null;
                } catch (IOException e) { return null; }
            };
            return parseObj(objReader, name, load);
        } finally { if (zip != null) zip.close(); }
    }

    static List<MeshIO.Mesh> parseObj(BufferedReader r, String name, java.util.function.Function<String, byte[]> load) throws IOException {
        MeshIO.FloatList v = new MeshIO.FloatList(), vt = new MeshIO.FloatList(), vc = new MeshIO.FloatList();
        MeshIO.IntList tri = new MeshIO.IntList(), tcol = new MeshIO.IntList(), tuv = new MeshIO.IntList();
        List<Object[]> tmat = new ArrayList<>();
        Map<String, Object[]> mats = new HashMap<>();                       // имя → {Kd double[3], Tex}
        Object[] cur = null;
        boolean hasVc = false;
        try (BufferedReader objIn = r) {
            String l;
            while ((l = objIn.readLine()) != null) {
                l = l.trim();
                if (l.startsWith("v ")) {
                    String[] p = l.split("\\s+");
                    for (int k = 1; k <= 3; k++) v.add(Float.parseFloat(p[k]));
                    if (p.length >= 7) { hasVc = true; for (int k = 4; k <= 6; k++) vc.add(Float.parseFloat(p[k])); } else { vc.add(1); vc.add(1); vc.add(1); }
                } else if (l.startsWith("vt ")) {
                    String[] p = l.split("\\s+");
                    vt.add(Float.parseFloat(p[1])); vt.add(p.length > 2 ? Float.parseFloat(p[2]) : 0);
                } else if (l.startsWith("mtllib ")) {
                    byte[] mt = load.apply(new File(l.substring(7).trim()).getName().toLowerCase(Locale.ROOT));
                    if (mt != null) parseMtl(new String(mt, StandardCharsets.UTF_8), load, mats);
                } else if (l.startsWith("usemtl ")) cur = mats.get(l.substring(7).trim());
                else if (l.startsWith("f ")) {
                    String[] p = l.split("\\s+");
                    int n = p.length - 1;
                    int[] vi = new int[n], ti = new int[n];
                    for (int k = 0; k < n; k++) {
                        String[] q = p[k + 1].split("/");
                        int a = Integer.parseInt(q[0]);
                        vi[k] = a < 0 ? v.size() / 3 + a : a - 1;
                        ti[k] = q.length > 1 && !q[1].isEmpty() ? (Integer.parseInt(q[1]) < 0 ? vt.size() / 2 + Integer.parseInt(q[1]) : Integer.parseInt(q[1]) - 1) : -1;
                    }
                    for (int k = 1; k + 1 < n; k++) {                                // веер треугольников
                        tri.add(vi[0]); tri.add(vi[k]); tri.add(vi[k + 1]);
                        tuv.add(ti[0]); tuv.add(ti[k]); tuv.add(ti[k + 1]);
                        tmat.add(cur);
                        int rgb = 0xFFFFFFFF;
                        if (cur != null && cur[1] != null && ti[0] >= 0 && ti[k] >= 0 && ti[k + 1] >= 0) {
                            double u = (vt.a[ti[0] * 2] + vt.a[ti[k] * 2] + vt.a[ti[k + 1] * 2]) / 3, w = (vt.a[ti[0] * 2 + 1] + vt.a[ti[k] * 2 + 1] + vt.a[ti[k + 1] * 2 + 1]) / 3;
                            rgb = sample((Tex) cur[1], u, 1 - w);                    // у OBJ v растёт вверх
                        } else if (hasVc) {
                            double rr = (vc.a[vi[0] * 3] + vc.a[vi[k] * 3] + vc.a[vi[k + 1] * 3]) / 3, gg = (vc.a[vi[0] * 3 + 1] + vc.a[vi[k] * 3 + 1] + vc.a[vi[k + 1] * 3 + 1]) / 3,
                                    bl = (vc.a[vi[0] * 3 + 2] + vc.a[vi[k] * 3 + 2] + vc.a[vi[k + 1] * 3 + 2]) / 3;
                            double sc = Math.max(rr, Math.max(gg, bl)) > 1.001 ? 255 : 1;
                            rgb = 0xFF000000 | (int) Math.round(Math.min(1, rr / sc) * 255) << 16 | (int) Math.round(Math.min(1, gg / sc) * 255) << 8 | (int) Math.round(Math.min(1, bl / sc) * 255);
                        } else if (cur != null && cur[0] != null) rgb = mulColor(0xFFFFFFFF, (double[]) cur[0]);
                        if (cur != null && cur[1] != null && cur[0] != null) rgb = mulColor(rgb, (double[]) cur[0]);
                        tcol.add(rgb);
                    }
                }
            }
        }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.name = name.replaceAll("(?i)\\.(obj|zip)$", "");
        float[] vv = v.toArray();
        m.v = new float[vv.length];
        for (int i = 0; i < vv.length / 3; i++) { m.v[i * 3] = vv[i * 3]; m.v[i * 3 + 1] = -vv[i * 3 + 2]; m.v[i * 3 + 2] = vv[i * 3 + 1]; }   // Y вверх → Z вверх
        m.t = tri.toArray();
        m.tc = tcol.toArray();
        if (m.t.length == 0) throw new IOException("в OBJ нет граней");
        boolean anyTex = false;
        for (Object[] c : tmat) if (c != null && c[1] != null) { anyTex = true; break; }
        if (anyTex || hasVc) {                                                    // цвет в любой точке — для тонких границ
            final int[] fuv = tuv.toArray(), ft = m.t, ftc = m.tc;
            final float[] fvt = vt.toArray(), fvc = vc.toArray();
            final Object[][] fm = tmat.toArray(new Object[0][]);
            final boolean vcol = hasVc;
            m.sampler = (k, w0, w1, w2) -> {
                Object[] c = fm[k];
                int a = fuv[k * 3], b = fuv[k * 3 + 1], cc = fuv[k * 3 + 2];
                int rgb;
                if (c != null && c[1] != null && a >= 0 && b >= 0 && cc >= 0) {
                    rgb = sample((Tex) c[1], w0 * fvt[a * 2] + w1 * fvt[b * 2] + w2 * fvt[cc * 2], 1 - (w0 * fvt[a * 2 + 1] + w1 * fvt[b * 2 + 1] + w2 * fvt[cc * 2 + 1]));
                    if (c[0] != null) rgb = mulColor(rgb, (double[]) c[0]);
                } else if (vcol) {
                    int x = ft[k * 3], y = ft[k * 3 + 1], z = ft[k * 3 + 2];
                    double rr = w0 * fvc[x * 3] + w1 * fvc[y * 3] + w2 * fvc[z * 3], gg = w0 * fvc[x * 3 + 1] + w1 * fvc[y * 3 + 1] + w2 * fvc[z * 3 + 1], bl = w0 * fvc[x * 3 + 2] + w1 * fvc[y * 3 + 2] + w2 * fvc[z * 3 + 2];
                    double sc = Math.max(rr, Math.max(gg, bl)) > 1.001 ? 255 : 1;
                    rgb = 0xFF000000 | (int) Math.round(Math.max(0, Math.min(1, rr / sc)) * 255) << 16 | (int) Math.round(Math.max(0, Math.min(1, gg / sc)) * 255) << 8 | (int) Math.round(Math.max(0, Math.min(1, bl / sc)) * 255);
                } else rgb = ftc[k];
                return rgb;
            };
            m.st = m.t;
        }
        List<MeshIO.Mesh> out = new ArrayList<>();
        out.add(normalizeUnits(m));
        return out;
    }

    static void parseMtl(String text, java.util.function.Function<String, byte[]> load, Map<String, Object[]> mats) {
        Object[] cur = null;
        for (String l : text.split("\\r?\\n")) {
            l = l.trim();
            if (l.startsWith("newmtl ")) { cur = new Object[2]; mats.put(l.substring(7).trim(), cur); }
            else if (cur != null && l.startsWith("Kd ")) { String[] p = l.split("\\s+"); cur[0] = new double[]{Double.parseDouble(p[1]), Double.parseDouble(p[2]), Double.parseDouble(p[3])}; }
            else if (cur != null && l.startsWith("map_Kd ")) {
                String[] p = l.split("\\s+");
                byte[] img = load.apply(new File(p[p.length - 1]).getName().toLowerCase(Locale.ROOT));
                if (img != null) try { int[] wh = new int[2]; Tex t = new Tex(); t.px = decoder.decode(img, wh); t.w = wh[0]; t.h = wh[1]; cur[1] = t; } catch (IOException e) { MeshIO.warning = "текстура OBJ не читается"; }
            }
        }
    }

    static boolean isZip(File f) throws IOException {
        byte[] h = new byte[2];
        try (InputStream in = new java.io.FileInputStream(f)) { if (in.read(h) < 2) return false; }
        return h[0] == 'P' && h[1] == 'K';
    }

    static byte[] readAll(InputStream in) throws IOException {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] b = new byte[65536]; int n;
        while ((n = in.read(b)) > 0) bo.write(b, 0, n);
        in.close();
        return bo.toByteArray();
    }

    static MeshIO.Mesh merge(List<MeshIO.Mesh> parts, String name) {
        if (parts.size() == 1) { parts.get(0).name = name; return parts.get(0); }
        int nv = 0, nt = 0;
        for (MeshIO.Mesh p : parts) { nv += p.v.length; nt += p.t.length; }
        MeshIO.Mesh m = new MeshIO.Mesh();
        m.name = name; m.v = new float[nv]; m.t = new int[nt]; m.tc = new int[nt / 3];
        int ov = 0, ot = 0;
        for (MeshIO.Mesh p : parts) {
            System.arraycopy(p.v, 0, m.v, ov, p.v.length);
            for (int i = 0; i < p.t.length; i++) m.t[ot + i] = p.t[i] + ov / 3;
            System.arraycopy(p.tc, 0, m.tc, ot / 3, p.tc.length);
            ov += p.v.length; ot += p.t.length;
        }
        boolean any = false;
        for (MeshIO.Mesh p : parts) any |= p.sampler != null;
        if (any) {                                                                 // цвет в точке — у той части, чей треугольник
            final int[] start = new int[parts.size()];
            final MeshIO.Mesh[] ps = parts.toArray(new MeshIO.Mesh[0]);
            for (int i = 1; i < ps.length; i++) start[i] = start[i - 1] + ps[i - 1].tris();
            m.sampler = (k, w0, w1, w2) -> {
                int i = java.util.Arrays.binarySearch(start, k);
                if (i < 0) i = -i - 2;
                while (i + 1 < start.length && start[i + 1] == k) i++;
                MeshIO.Mesh p = ps[i];
                return p.sampler != null ? p.sampler.at(k - start[i], w0, w1, w2) : p.tc[k - start[i]];
            };
        }
        return m;
    }

    /** Генераторы отдают модель «в метрах» размером около 1: такую делаем высотой 100 мм (размер потом можно менять). */
    /**
     * Модель из одноцветных частей (у каждой части свой цвет: спиннер — ротор по цветам + подставка): каждая часть печатается
     * целиком своей головкой. Иначе всё сливается в одно тело основного цвета с цветной коркой 0,4 мм, и в стыках корки
     * сквозь бока и ножку проступает основной цвет полосами. null — модель не такая (текстура, разные цвета в части).
     */
    static List<MeshIO.Mesh> solidParts(List<MeshIO.Mesh> out) {
        if (out.size() < 2) return null;
        java.util.Set<Integer> cols = new java.util.HashSet<>();
        for (MeshIO.Mesh p : out) {
            if (p.tc == null || p.tc.length == 0) return null;        // цвет вершин даёт и «пробник» — достаточно, что все треугольники одного цвета
            int c = p.tc[0];
            if (c == 0) return null;
            for (int x : p.tc) if (x != c) return null;
            cols.add(c);
        }
        if (cols.size() < 2 || cols.size() > 4) return null;
        float[] lo = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE}, hi = {-Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
        for (MeshIO.Mesh p : out) for (int i = 0; i < p.v.length; i++) { lo[i % 3] = Math.min(lo[i % 3], p.v[i]); hi[i % 3] = Math.max(hi[i % 3], p.v[i]); }
        double size = Math.max(hi[0] - lo[0], Math.max(hi[1] - lo[1], hi[2] - lo[2]));
        double k = 1;
        if (size > 0 && size < 10) k = 100.0 / Math.max(1e-6, hi[2] - lo[2] > size * 0.3 ? hi[2] - lo[2] : size);   // как normalizeUnits
        int i = 0;
        for (MeshIO.Mesh p : out) {
            p.color = p.tc[0]; p.tc = null; p.sampler = null; p.st = null;
            if (k != 1) for (int q = 0; q < p.v.length; q++) p.v[q] *= k;
            if (p.name == null || p.name.isEmpty()) p.name = "часть " + (++i);
        }
        return out;
    }

    static MeshIO.Mesh normalizeUnits(MeshIO.Mesh m) {
        float[] b = m.bounds();
        double size = Math.max(b[3] - b[0], Math.max(b[4] - b[1], b[5] - b[2]));
        if (size > 0 && size < 10) {
            double k = 100.0 / Math.max(1e-6, b[5] - b[2] > size * 0.3 ? b[5] - b[2] : size);
            for (int i = 0; i < m.v.length; i++) m.v[i] *= k;
        }
        return m;
    }
}
