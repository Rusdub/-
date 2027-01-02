package app.c5print;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/** Концовка печати: последнее втягивание — 1,2 мм, а не вся нить (02.01.2027). Запуск: KonecTest pack.json нарезанное_приложением.gcode файл_генератора.gcode */
public class KonecTest {
    static int bad = 0;
    static void check(String what, boolean ok) { System.out.println((ok ? "  ok    " : "  ПЛОХО ") + what); if (!ok) bad++; }

    /** Самое длинное втягивание в файле, мм. */
    static double back(Path p) throws IOException {
        boolean rel = false; double e = 0, min = 0;
        try (BufferedReader r = new BufferedReader(new FileReader(p.toFile()), 1 << 16)) {
            for (String l; (l = r.readLine()) != null; ) {
                if (l.startsWith("M83")) rel = true; else if (l.startsWith("M82")) rel = false;
                if (!l.startsWith("G1 ") && !l.startsWith("G0 ") && !l.startsWith("G92")) continue;
                int c = l.indexOf(';'); if (c >= 0) l = l.substring(0, c);
                int k = l.indexOf(" E"); if (k < 0) continue;
                double v = Double.parseDouble(l.substring(k + 2).trim().split(" ")[0]);
                if (l.startsWith("G92")) { e = v; continue; }
                double d = rel ? v : v - e; e = rel ? e + v : v; min = Math.min(min, d);
            }
        }
        return min;
    }

    public static void main(String[] a) throws Exception {
        String end = new org.json.JSONObject(new String(Files.readAllBytes(Paths.get(a[0])), StandardCharsets.UTF_8)).getString("end");
        check("новая нарезка: счёт нити относительный до первого втягивания", end.contains("M83\n") && end.indexOf("M83\n") < end.indexOf(" E-"));
        Path t = Files.createTempFile("konec", ".gcode");
        String s = new String(Files.readAllBytes(Paths.get(a[1])), StandardCharsets.ISO_8859_1).replace(";end_gcode\nM83\n", ";end_gcode\n");
        Files.write(t, s.getBytes(StandardCharsets.ISO_8859_1));
        double was = back(t); long n = Files.size(t);
        PrintJob.fixEnd(t.toFile());
        check(String.format(Locale.ROOT, "старая нарезка: втягивание было %.0f мм, стало %.1f мм", was, back(t)), was < -100 && Math.abs(back(t) + 3) < 2.5);
        check("кроме одной строки файл тот же", Files.size(t) == n + 4 && new String(Files.readAllBytes(t), StandardCharsets.ISO_8859_1).equals(s.replace(";end_gcode\n", ";end_gcode\nM83\n")));
        PrintJob.fixEnd(t.toFile());
        check("второй раз не меняется", Files.size(t) == n + 4);
        Files.copy(Paths.get(a[2]), t, StandardCopyOption.REPLACE_EXISTING); byte[] b = Files.readAllBytes(t);
        PrintJob.fixEnd(t.toFile());
        check("готовый файл из каталога не тронут", Arrays.equals(b, Files.readAllBytes(t)));
        Files.write(t, "G1 X1 E1\n".getBytes()); PrintJob.fixEnd(t.toFile());
        check("файл без концовки не тронут", Files.size(t) == 9);
        Files.delete(t);
        System.out.println(bad == 0 ? "КОНЦОВКА: ВСЁ ОК" : "КОНЦОВКА: ОШИБОК " + bad); if (bad > 0) System.exit(1);
    }
}
