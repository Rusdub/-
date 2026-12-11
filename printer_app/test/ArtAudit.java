import app.c5print.*;
import org.json.JSONObject;
import java.io.*;
import java.nio.file.Files;
import java.util.*;
/** Прогон всех техник × форм: NaN, выход за стол, нависание между витками, подача, время. Печатает только проблемы. */
public class ArtAudit {
    public static void main(String[] a) throws Exception {
        JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File("../assets/slicer/pack.json").toPath()), "UTF-8"));
        File out = a.length > 3 ? new File(a[4]) : File.createTempFile("audit", ".gcode");
        double H = Double.parseDouble(a[0]), D = Double.parseDouble(a[1]);
        for (int m = 0; m < Woven.MODES.length; m++) for (int sh = 0; sh < Woven.SHAPES.length; sh++) {
            if (sh == 8 || sh == 13) continue;
            if (a.length > 3 && (m != Integer.parseInt(a[2]) || sh != Integer.parseInt(a[3]))) continue;                      // по фото / по модели — нужен файл
            Woven.Params p = new Woven.Params(); p.mode = m; p.shape = sh; p.height = H; p.diameter = D;
            if (Woven.ASPECT[sh] > 0) p.height = Math.min(240, D * Woven.ASPECT[sh]);
            p.slots = m == 3 || m == 4 || m == 5 || m == 6 || m == 10 ? new int[]{0, 1, 2, 3} : new int[]{0};
            if (m == 11) { p.pic = new float[64][128]; for (int i = 0; i < 64; i++) for (int j = 0; j < 128; j++) p.pic[i][j] = ((i / 8 + j / 8) % 2); }
            List<String> bad = new ArrayList<>();
            Woven.Result r;
            try { r = Woven.make(pack, p, out); } catch (Throwable e) { System.out.println(m + "/" + sh + " ПАДАЕТ " + e); continue; }
            if (r.seconds <= 0 || Double.isNaN(r.grams) || r.grams <= 0) bad.add("время/вес " + r.seconds + "с " + r.grams + "г");
            int nan = 0, oob = 0, zdown = 0; double maxE = 0, lastZ = 0, x = 128, y = 128, z = 0, e = 0;
            // радиус по углу (72 сектора) в слоях по 0.5 мм
            TreeMap<Integer, List<List<Double>>> rad = new TreeMap<>();
            try (BufferedReader br = new BufferedReader(new FileReader(out))) {
                String ln; boolean rel = false;
                while ((ln = br.readLine()) != null) {
                    if (ln.startsWith("M83")) rel = true; if (ln.startsWith("M82")) rel = false;
                    if (!(ln.startsWith("G1 ") || ln.startsWith("G0 "))) continue;
                    if (ln.contains("NaN") || ln.contains("Infinity")) { nan++; continue; }
                    double nx = x, ny = y, nz = z, ne = Double.NaN;
                    for (String t : ln.split(" ")) {
                        if (t.isEmpty()) continue; char c = t.charAt(0);
                        try { double v = Double.parseDouble(t.substring(1));
                            if (c == 'X') nx = v; else if (c == 'Y') ny = v; else if (c == 'Z') nz = v; else if (c == 'E') ne = v; } catch (Exception ignored) { }
                    }
                    if (nx < 0 || nx > 256 || ny < 0 || ny > 256 || nz > 250) oob++;
                    double de = Double.isNaN(ne) ? 0 : rel ? ne : ne - e; if (!Double.isNaN(ne) && !rel) e = ne;
                    double L = Math.hypot(nx - x, ny - y);
                    if (de > 0 && L > 0.3) maxE = Math.max(maxE, de / L);
                    if (de > 0 && nz < lastZ - 0.3) zdown++;
                    if (de > 0) { lastZ = Math.max(lastZ, nz);
                        double rr = Math.hypot(nx - 128, ny - 128); int s = (int) ((Math.atan2(ny - 128, nx - 128) + Math.PI) / (2 * Math.PI) * 72) % 72;
                        List<List<Double>> row = rad.computeIfAbsent((int) nz, k -> { List<List<Double>> l = new ArrayList<>(); for (int q = 0; q < 72; q++) l.add(new ArrayList<>()); return l; }); row.get(s).add(rr); }
                    x = nx; y = ny; z = nz;
                }
            }
            double worst = 0; int worstZ = 0; double[] prev = null; int pk = -9;
            int top = rad.isEmpty() ? 0 : rad.lastKey();
            for (Map.Entry<Integer, List<List<Double>>> en : rad.entrySet()) {
                double[] row = new double[72];
                for (int s = 0; s < 72; s++) { List<Double> l = en.getValue().get(s); if (l.size() > 3) { Collections.sort(l); row[s] = l.get(l.size() / 2); } }
                if (en.getKey() >= top - 1) continue;
                if (prev != null && en.getKey() == pk + 1 && en.getKey() > 3)
                    for (int s = 0; s < 72; s++) if (row[s] > 0 && prev[s] > 0) { double d = row[s] - prev[s]; if (d > worst) { worst = d; worstZ = en.getKey(); } }
                prev = row; pk = en.getKey();
            }
            if (nan > 0) bad.add("NaN " + nan);
            if (oob > 0) bad.add("за столом " + oob);
            
            if (maxE > 1.5) bad.add(String.format("подача %.2f мм/мм", maxE));
            if (worst > 1.7) bad.add(String.format("наклон %.1f z=%.0f", worst, (double) worstZ));
            System.out.printf("%s %d/%d %-22s %-18s %3d мин %4.0f г %s %s%n", bad.isEmpty() ? "ok " : "!! ", m, sh, Woven.MODES[m], Woven.SHAPES[sh], r.seconds / 60, r.grams, String.join("; ", bad), r.warn == null ? "" : r.warn.length() > 60 ? r.warn.substring(0, 60) : r.warn);
        }
        if (a.length <= 3) out.delete();
    }
}
