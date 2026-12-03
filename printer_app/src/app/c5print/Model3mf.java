package app.c5print;

import java.io.BufferedWriter;
import java.io.IOException;
import java.io.OutputStream;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

/**
 * Сохранить детали стола в 3MF с цветом каждого треугольника (basematerials): открывается снова здесь, в Flash Studio,
 * Orca, Bambu, Prusa. Детали — на своих местах, как на столе. Без Android.
 */
public final class Model3mf {
    private Model3mf() { }

    /** slotRgb — цвет пластика в соплах (для деталей без своего цвета). */
    public static void write(OutputStream os, List<Item> items, int[] slotRgb) throws IOException {
        ZipOutputStream z = new ZipOutputStream(os);
        z.putNextEntry(new ZipEntry("[Content_Types].xml"));
        z.write(("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<Types xmlns=\"http://schemas.openxmlformats.org/package/2006/content-types\">"
                + "<Default Extension=\"rels\" ContentType=\"application/vnd.openxmlformats-package.relationships+xml\"/>"
                + "<Default Extension=\"model\" ContentType=\"application/vnd.ms-package.3dmanufacturing-3dmodel+xml\"/></Types>").getBytes(StandardCharsets.UTF_8));
        z.closeEntry();
        z.putNextEntry(new ZipEntry("_rels/.rels"));
        z.write(("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
                + "<Relationship Target=\"/3D/3dmodel.model\" Id=\"rel0\" Type=\"http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel\"/></Relationships>").getBytes(StandardCharsets.UTF_8));
        z.closeEntry();
        z.putNextEntry(new ZipEntry("3D/3dmodel.model"));
        BufferedWriter w = new BufferedWriter(new OutputStreamWriter(z, StandardCharsets.UTF_8), 1 << 16);
        // все цвета — одним списком материалов
        Map<Integer, Integer> idx = new LinkedHashMap<>();
        for (Item it : items) for (int pi = 0; pi < it.parts.size(); pi++) {
            MeshIO.Mesh m = it.parts.get(pi);
            int base = partColor(it, pi, slotRgb);
            if (m.tc == null) idx.putIfAbsent(base, idx.size());
            else for (int c : m.tc) idx.putIfAbsent(c == 0 ? base : c | 0xFF000000, idx.size());
        }
        w.write("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<model unit=\"millimeter\" xml:lang=\"en-US\" xmlns=\"http://schemas.microsoft.com/3dmanufacturing/core/2015/02\">\n");
        w.write("<metadata name=\"Application\">Pechat C5</metadata>\n<resources>\n<basematerials id=\"1\">\n");
        for (int c : idx.keySet()) w.write(String.format(Locale.ROOT, "<base name=\"#%06X\" displaycolor=\"#%06XFF\"/>\n", c & 0xFFFFFF, c & 0xFFFFFF));
        w.write("</basematerials>\n");
        List<Integer> ids = new ArrayList<>();
        int id = 2;
        for (Item it : items) {
            double[] mt = it.matrix();
            String nm = it.name == null ? "model" : it.name.replace("&", "&amp;").replace("<", "&lt;").replace("\"", "&quot;");
            w.write("<object id=\"" + id + "\" type=\"model\" name=\"" + nm + "\" pid=\"1\" pindex=\"0\">\n<mesh>\n<vertices>\n");
            StringBuilder sb = new StringBuilder(128);
            for (MeshIO.Mesh m : it.parts) {
                float[] v = m.v;
                for (int i = 0; i < v.length; i += 3) {
                    double x = v[i], y = v[i + 1], zz = v[i + 2];
                    sb.setLength(0);
                    sb.append("<vertex x=\"").append((float) (mt[0] * x + mt[1] * y + mt[2] * zz + mt[3]))
                            .append("\" y=\"").append((float) (mt[4] * x + mt[5] * y + mt[6] * zz + mt[7]))
                            .append("\" z=\"").append((float) (mt[8] * x + mt[9] * y + mt[10] * zz + mt[11])).append("\"/>\n");
                    w.write(sb.toString());
                }
            }
            w.write("</vertices>\n<triangles>\n");
            int off = 0;
            for (int pi = 0; pi < it.parts.size(); pi++) {
                MeshIO.Mesh m = it.parts.get(pi);
                int base = partColor(it, pi, slotRgb);
                for (int t = 0; t < m.tris(); t++) {
                    int c = m.tc == null || m.tc[t] == 0 ? base : m.tc[t] | 0xFF000000;
                    sb.setLength(0);
                    sb.append("<triangle v1=\"").append(m.t[t * 3] + off).append("\" v2=\"").append(m.t[t * 3 + 1] + off)
                            .append("\" v3=\"").append(m.t[t * 3 + 2] + off).append("\" pid=\"1\" p1=\"").append(idx.get(c)).append("\"/>\n");
                    w.write(sb.toString());
                }
                off += m.v.length / 3;
            }
            w.write("</triangles>\n</mesh>\n</object>\n");
            ids.add(id++);
        }
        w.write("</resources>\n<build>\n");
        for (int i : ids) w.write("<item objectid=\"" + i + "\"/>\n");
        w.write("</build>\n</model>\n");
        w.flush();
        z.closeEntry();
        z.finish();
        z.flush();
    }

    static int partColor(Item it, int pi, int[] slotRgb) {
        ColorPlan.Group g = it.plan.groups.get(it.plan.partGroup[pi]);
        if (g.rgb != 0) return g.rgb | 0xFF000000;
        int s = slotRgb != null && g.ext < slotRgb.length ? slotRgb[g.ext] : 0;
        return (s != 0 ? s : 0xFFB0B0B0) | 0xFF000000;
    }
}
