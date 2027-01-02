package app.c5print;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Обрезанная копия на принтере (02.01.2027). Принтер здесь ведёт себя как прошивка 2.0.0: считает принятое, на диск пишет сколько
 * влезло и всё равно отвечает Success; вес берёт из последних строк. java KopiyaTest файл.gcode …
 */
public class KopiyaTest {
    static final Map<String, byte[]> disk = new LinkedHashMap<>();
    static double room; static boolean tellsRoom, tellsWeight; static String printed; static int uploads;
    static int bad = 0, garble = 0;                                            // garble — столько раз отдать битый список
    static boolean eats;                                                       // «принято», а файла нет (22.12.2026)

    static void answer(HttpExchange e, JSONObject o) throws IOException {
        byte[] b = o.toString().getBytes(StandardCharsets.UTF_8); e.sendResponseHeaders(200, b.length); e.getResponseBody().write(b); e.close();
    }
    static double used() { double u = 0; for (byte[] b : disk.values()) u += b.length; return u; }
    static int find(byte[] a, byte[] k, int from) { o: for (int i = from; i <= a.length - k.length; i++) { for (int j = 0; j < k.length; j++) if (a[i + j] != k[j]) continue o; return i; } return -1; }

    /** Как getPrintFileInfo прошивки: строка за строкой с начала, не больше 3000 строк с «;». */
    static double weight(byte[] b) {
        int rem = 0;
        for (String l : new String(b, StandardCharsets.ISO_8859_1).split("\n")) {
            if (l.startsWith(";") && ++rem >= 3000) return 0;
            int k = l.indexOf("total filament used [g]");
            if (k >= 0) try { return Double.parseDouble(l.substring(l.indexOf('=', k) + 1).trim()); } catch (NumberFormatException e) { return 0; }
        }
        return 0;
    }

    static void handle(HttpExchange e) throws IOException {
        byte[] raw = e.getRequestBody().readAllBytes(); String p = e.getRequestURI().getPath();
        JSONObject r = new JSONObject().put("code", 0).put("message", "Success");
        if (p.equals("/detail")) {
            JSONObject d = new JSONObject().put("status", "ready");
            if (tellsRoom) d.put("remainingDiskSpace", (double) (float) ((room - used()) / 1073741824.0));
            r.put("detail", d);
        } else if (p.equals("/gcodeList") && garble > 0) {
            garble--; byte[] b = "{\"code\":0,\"gcodeList\":[\"Lam\u0000".getBytes(StandardCharsets.UTF_8); e.sendResponseHeaders(200, b.length); e.getResponseBody().write(b); e.close(); return;
        } else if (p.equals("/gcodeList")) {
            JSONArray n = new JSONArray(), t = new JSONArray();
            for (Map.Entry<String, byte[]> f : disk.entrySet()) { n.put(f.getKey()); t.put(new JSONObject().put("gcodeFileName", f.getKey()).put("printingTime", 3600).put("totalFilamentWeight", tellsWeight ? weight(f.getValue()) : 0)); }
            r.put("gcodeList", n).put("gcodeListDetail", t);
        } else if (p.equals("/uploadGcode")) {
            uploads++;
            String h = new String(raw, 0, Math.min(raw.length, 600), StandardCharsets.UTF_8), name = h.substring(h.indexOf("filename=\"") + 10); name = name.substring(0, name.indexOf('"'));
            int a = find(raw, "\r\n\r\n".getBytes(), 0) + 4, z = raw.length; while (raw[z - 1] != '\n' || raw[z - 3] != '-') z--;
            z = new String(raw, Math.max(0, raw.length - 200), Math.min(200, raw.length), StandardCharsets.ISO_8859_1).lastIndexOf("\r\n------") + Math.max(0, raw.length - 200);
            byte[] f = Arrays.copyOfRange(raw, a, z);
            disk.remove(name);                                                  // O_TRUNC
            long can = (long) Math.max(0, Math.min(f.length, room - used()));
            if (!eats) disk.put(name, Arrays.copyOf(f, (int) can));                        // записалось сколько влезло, ошибку записи прошивка не смотрит
            if (f.length != Long.parseLong(e.getRequestHeaders().getFirst("fileSize"))) { disk.remove(name); r.put("code", -1).put("message", "Send file error"); }
        } else if (p.equals("/printGcode")) printed = new JSONObject(new String(raw, StandardCharsets.UTF_8)).getString("fileName");
        answer(e, r);
    }

    static void sending(String what, FfClient c, File f, String name, double freeMb, boolean tr, boolean tw, boolean expectPrint) {
        room = used() + freeMb * 1048576; tellsRoom = tr; tellsWeight = tw; printed = null; uploads = 0;
        String got;
        try { PrintJob.run(c, f, name, false, false, false, new JSONArray(), null, s -> { }); got = "запущена"; }
        catch (CopyCheck.Cut e) { got = "ОБРЕЗАНА: " + e.getMessage().split("\n")[0]; }
        catch (Exception e) { got = "отказ: " + String.valueOf(e.getMessage()).split("\n")[0]; }
        boolean ok = (printed != null) == expectPrint; if (!ok) bad++;
        System.out.println((ok ? "ок   " : "ОШИБКА ") + what + " → " + got + (uploads == 0 ? " (файл не уходил)" : ""));
    }

    /**
     * Вся печать по ответам принтера каждые 20 с. cut — доля нашего файла у принтера, k — во сколько раз печать дольше расчёта,
     * from — с какой секунды файла смотрим, lost — столько секунд принтер забыл (обрыв питания), sp — скорость на экране.
     * Возвращает: когда предупредил по ходу и что сказал в конце.
     */
    static String[] print(ToolTimeline t, double cut, double k, double from, double lost, double sp, String end) {
        CopyCheck.Run run = new CopyCheck.Run();
        double N = t.size * cut, T = t.timeAt((long) N), stop = end.contains("@") ? Double.parseDouble(end.substring(end.indexOf('@') + 1)) : T;
        String at = ""; long now = 1000000; double p = 0;
        for (double x = Math.max(20, from); x < stop; x += 20 * sp / k) {
            p = Math.min(1, t.byteAt(x) / N); now += 20000;
            String r = run.step(new JSONObject().put("status", "printing").put("printFileName", "a").put("printProgress", p).put("printDuration", (x - lost) * k / sp).put("printSpeedAdjust", sp * 100), f -> t, now);
            if (at.isEmpty() && !r.isEmpty()) at = Math.round((x - from) * k / sp / 60) + " мин (" + r.replaceAll(".*примерно (\\d+ %).*", "$1") + ")";
        }
        String st = end.replaceAll("@.*", ""); now += 4000;
        String r = run.step(new JSONObject().put("status", st).put("printFileName", st.equals("completed") ? "a" : ""), f -> t, now);
        if (st.equals("cancel")) r += run.step(new JSONObject().put("status", "ready").put("printFileName", ""), f -> t, now + 4000);
        if (st.equals("completed")) {                                                                       // подтвердили на экране, потом новая печать
            String q = run.step(new JSONObject().put("status", "ready").put("printFileName", ""), f -> t, now + 8000)
                    + run.step(new JSONObject().put("status", "printing").put("printFileName", "a").put("printProgress", 0).put("printDuration", 5), f -> t, now + 60000);
            if (!q.isEmpty()) r += " ОСТАЛОСЬ НА ЭКРАНЕ: " + q;
        }
        return new String[]{at, r};
    }

    /** Нагрев и загрузка пластика без печати ничего не говорят. */
    static void idle() {
        CopyCheck.Run run = new CopyCheck.Run(); String r = "";
        String[] s = {"ready", "heating", "loading", "busy", "ready", "heating", "ready", "completed", "ready", "error", "ready", ""};
        for (int i = 0; i < s.length; i++) r += run.step(new JSONObject().put("status", s[i]).put("printFileName", i % 2 == 0 ? "" : "b"), f -> null, 1000000 + i * 5000L);
        if (!r.isEmpty()) bad++; System.out.println((r.isEmpty() ? "ок   " : "ОШИБКА ") + "без печати молчит " + r);
    }

    public static void main(String[] a) throws Exception {
        System.setProperty("sun.net.httpserver.nodelay", "true");
        HttpServer s = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0); s.createContext("/", KopiyaTest::handle); s.start();
        FfClient c = new FfClient("127.0.0.1", "SN", "CODE");
        java.lang.reflect.Field fb = FfClient.class.getDeclaredField("base"); fb.setAccessible(true); fb.set(c, "http://127.0.0.1:" + s.getAddress().getPort() + "/");
        File full = new File(a[0]);
        byte[] all = Files.readAllBytes(full.toPath());
        double mb = all.length / 1048576.0;
        File bare = File.createTempFile("bez_vesa", ".gcode"); Files.write(bare.toPath(), new String(all, StandardCharsets.ISO_8859_1).replace("total filament used [g]", "plastik").getBytes(StandardCharsets.ISO_8859_1));
        System.out.printf(Locale.ROOT, "файл %.1f МБ, вес в конце %.1f г%n", mb, CopyCheck.tailGrams(full));
        sending("первая отправка, места нет, принтер ничего про себя не сказал", c, full, "a.gcode", mb * .19, false, true, true);   // доказать нечем: поймает проверка по ходу печати
        disk.clear(); sending("места много", c, full, "a.gcode", 3000, true, true, true);
        if (!CopyCheck.tailWeight) { bad++; System.out.println("ОШИБКА не запомнил, что вес читается"); }
        disk.clear(); sending("места не хватило, принтер про место не сказал", c, full, "a.gcode", mb * .19, false, true, false);
        disk.clear(); sending("места меньше, чем файл", c, full, "a.gcode", mb * .19, true, true, false);
        disk.clear(); disk.put("a.gcode", new byte[1000]); sending("такое имя уже было, записалась пятая часть", c, full, "a.gcode", mb * .19, true, true, false);
        disk.clear(); disk.put("a.gcode", all); sending("такое имя уже было, записался целиком", c, full, "a.gcode", 500, true, true, true);
        CopyCheck.tailWeight = false;
        disk.clear(); sending("принтер не сообщает ни места, ни веса, файл целый", c, full, "a.gcode", 3000, false, false, true);
        disk.clear(); sending("веса не показывает, место сообщает, файл целый", c, full, "a.gcode", 3000, true, false, true);
        disk.clear(); disk.put("a.gcode", new byte[9]); sending("имя уже было, веса не показывал никогда, файл целый", c, full, "a.gcode", 3000, true, false, true);
        CopyCheck.tailWeight = true;
        disk.clear(); sending("в файле нет веса, целый", c, bare, "b.gcode", 3000, true, true, true);
        garble = 2; disk.clear(); sending("список пришёл битым два раза, потом целым", c, full, "a.gcode", 3000, true, true, true);
        garble = 99; disk.clear(); sending("список битый всегда", c, full, "a.gcode", 3000, true, true, false); garble = 0;
        eats = true; disk.clear(); sending("принтер сказал «принято», а файла нет", c, full, "a.gcode", 3000, true, true, false); eats = false;
        // место кончилось во время приёма (его занял таймлапс): до отправки хватало
        for (double part : new double[]{.05, .19, .5, .85}) {
            JSONObject list = new JSONObject().put("gcodeListDetail", new JSONArray().put(new JSONObject().put("gcodeFileName", "b").put("totalFilamentWeight", 0)));
            String t = CopyCheck.after(all.length, 0, CopyCheck.listed(list, "b"), 1e9, 1e9 - all.length * part, false);
            boolean small = all.length * (1 - part) < all.length * .05 + 1048576;                        // не хватает меньше мегабайта — по месту не видно
            if (t == null && !small) bad++; System.out.println((t == null && !small ? "ОШИБКА " : "ок   ") + "без веса, записалось " + Math.round(part * 100) + " %: " + (t == null ? "по месту не видно" : t.split("\n")[0]));
        }
        s.stop(0);

        // во время печати: обрезанная копия ловится, целая — никогда
        for (String n : a) try {
            ToolTimeline t = ToolTimeline.build(new File(n));
            StringBuilder o = new StringBuilder();
            for (double cut : new double[]{.05, .1, .19, .35, .5}) {
                double N = t.size * cut, T = t.timeAt((long) N);
                if (T < 900) { o.append(String.format(Locale.ROOT, " %.0f%%: короткая", cut * 100)); continue; }
                String[] r = print(t, cut, 1, 0, 0, 1, "completed");
                o.append(String.format(Locale.ROOT, " %.0f%%: %s", cut * 100, r[0].isEmpty() ? "только в конце" : r[0]));
                if (!r[1].startsWith("печать шла") && t.total > 3600) { o.append(T < t.total * .6 ? " НЕ ПОЙМАЛ" : " (прошло бы " + Math.round(T / t.total * 100) + "% времени)"); if (T < t.total * .6) bad++; }
                r = print(t, cut, 1, T * .5, 0, 1, "completed");                                             // приложение открыли посреди печати
                if (r[0].isEmpty() && T > 3600 && cut < .4) { o.append(" (с середины нет)"); }
            }
            String fa = "";
            for (double k : new double[]{.72, .85, 1, 1.3, 2}) for (double sp : new double[]{1, 1.5}) {      // настоящая печать быстрее или медленнее расчёта
                String[] r = print(t, 1, k, 0, 0, sp, "completed");
                if (!r[0].isEmpty() || !r[1].isEmpty()) fa += String.format(Locale.ROOT, " ЛОЖНАЯ ×%.2f, скорость %.0f%%: %s", k, sp * 100, (r[0] + r[1]).split("\n")[0]);
            }
            for (double was : new double[]{.1, .4, .8}) {                                                      // обрыв питания: время заново, место в файле прежнее
                String[] r = print(t, 1, 1, t.total * was, t.total * was, 1, "completed");
                if (!r[0].isEmpty() || !r[1].isEmpty()) fa += String.format(Locale.ROOT, " ЛОЖНАЯ после обрыва питания на %.0f%%: %s", was * 100, (r[0] + r[1]).split("\n")[0]);
            }
            if (t.total > 3600) {
                String[] r = print(t, 1, 1, 0, 0, 1, "ready@" + t.total * .2);                                 // программа принтера перезапустилась
                if (!r[1].startsWith("печать остановилась на")) fa += " НЕ ЗАМЕТИЛ, что печать пропала: " + r[1];
                r = print(t, 1, 1, 0, 0, 1, "cancel@" + t.total * .2);
                if (!r[1].isEmpty()) fa += " ЛОЖНАЯ после отмены: " + r[1];
            }
            if (!fa.isEmpty()) bad++;
            System.out.println((fa.isEmpty() ? "ок   " : "ОШИБКА ") + new File(n).getName().replaceAll("(.{34}).*", "$1…") + " " + SliceInfo.hms((int) t.total) + (t.marks() ? "" : " (меток нет)") + " | обрезан до" + o + fa);
        } catch (Exception e) { System.out.println("—    " + new File(n).getName() + ": " + e); }
        idle();
        System.out.println(bad == 0 ? "ВСЁ ОК" : "ОШИБОК: " + bad); System.exit(bad);
    }
}
