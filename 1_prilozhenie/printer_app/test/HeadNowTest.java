package app.c5print;
import java.io.*; import java.nio.file.*; import java.util.*;
/** Файл с несколькими соплами: в каждой точке задаём температуры как у принтера и нарочно сбиваем место по файлу — сопло должно определиться верно. */
public class HeadNowTest {
    public static void main(String[] a) throws Exception {
        List<Integer> T = new ArrayList<>(), L = new ArrayList<>(); int t = 0, l = -1; List<double[]> tg = new ArrayList<>(); double[] cur = new double[4];
        for (String s : Files.readAllLines(Paths.get(a[0]))) {
            if (s.matches("T\\d")) t = s.charAt(1) - '0'; else if (s.startsWith(";LAYER:")) l++;
            else if (s.startsWith("M104") || s.startsWith("M109")) { int k = t; double v = 0; for (String q : s.split(" ")) { if (q.startsWith("S")) v = Double.parseDouble(q.substring(1)); if (q.startsWith("T")) k = q.charAt(1) - '0'; } cur = cur.clone(); cur[k] = v; }
            else if (l >= 0 && s.startsWith("G1 X") && s.contains(" E")) { T.add(t); L.add(l); tg.add(cur); }
        }
        int n = T.size(), oldBad = 0, bad = 0, seg = 0, tot = 0; byte[] tool = new byte[n]; int[] lay = new int[n]; for (int i = 0; i < n; i++) { tool[i] = (byte) (int) T.get(i); lay[i] = L.get(i); }
        Random r = new Random(1); int[] map = {1, 2, 3, 4};
        for (int k = 0; k < 20000; k++) {
            int i = r.nextInt(n), e = Math.max(0, Math.min(n - 1, i + r.nextInt(3001) - 1500)); if (lay[e] != lay[i]) continue; double[] g = tg.get(i); if (g[tool[i]] < 165) continue; tot++;
            HeadNow h = HeadNow.of(g, g, e, tool, lay, map); if (tool[e] != tool[i]) oldBad++; if (h.slot != tool[i]) bad++; else if (tool[h.seg] != tool[i]) seg++;
        }
        System.out.println(a[0].replaceAll(".*/", "") + ": проб " + tot + ", прежний способ ошибался " + oldBad + ", новый " + bad + ", место на чужой нити " + seg);
    }
}
