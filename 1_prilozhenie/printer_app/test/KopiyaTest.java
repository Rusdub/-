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
import java.util.Random;

/**
 * Обрезанная копия на принтере (02.01.2027). Принтер здесь ведёт себя как прошивка 2.0.2: считает принятое, на диск пишет сколько
 * влезло и всё равно отвечает Success; вес ищет только в первых 3000 командах (у наших файлов всегда 0); ход печати — место
 * в ЕГО копии (начало строки) ÷ размер копии, числом float. java KopiyaTest файл.gcode …
 */
public class KopiyaTest {
    static final Map<String, byte[]> disk = new LinkedHashMap<>();
    static double room, reserve; static boolean tellsRoom; static String printed; static int uploads;
    static double slow;                                                        // самый долгий перебор, мс
    static int bad = 0, garble = 0;                                            // garble — столько раз отдать битый список
    static boolean eats;                                                       // «принято», а файла нет (22.12.2026)
    static boolean holds; static double held;                                  // удалённый файл ещё кем-то открыт: место освободится только на следующей записи
    static int breaks; static double breakAt;                                  // столько следующих больших файлов записать не до конца (сбой диска)

    static void answer(HttpExchange e, JSONObject o) throws IOException {
        byte[] b = o.toString().getBytes(StandardCharsets.UTF_8); e.sendResponseHeaders(200, b.length); e.getResponseBody().write(b); e.close();
    }
    static double used() { double u = 0; for (byte[] b : disk.values()) u += Math.ceil(b.length / 4096.0) * 4096; return u; }
    static int find(byte[] a, byte[] k, int from) { o: for (int i = from; i <= a.length - k.length; i++) { for (int j = 0; j < k.length; j++) if (a[i + j] != k[j]) continue o; return i; } return -1; }

    /** Как getPrintFileInfo прошивки: строка за строкой с начала, не больше 3000 строк БЕЗ «;». */
    static double weight(byte[] b) {
        int com = 0;
        for (String l : new String(b, 0, Math.min(b.length, 1 << 20), StandardCharsets.ISO_8859_1).split("\n")) {
            if (!l.startsWith(";") && ++com >= 3000) return 0;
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
            if (tellsRoom) d.put("remainingDiskSpace", (double) (float) (Math.max(0, room - used() - held) / 1073741824.0));      // резерв файловой системы сюда не входит
            r.put("detail", d);
        } else if (p.equals("/gcodeList") && garble > 0) {
            garble--; byte[] b = "{\"code\":0,\"gcodeList\":[\"Lam\u0000".getBytes(StandardCharsets.UTF_8); e.sendResponseHeaders(200, b.length); e.getResponseBody().write(b); e.close(); return;
        } else if (p.equals("/gcodeList")) {
            JSONArray n = new JSONArray(), t = new JSONArray();
            for (Map.Entry<String, byte[]> f : disk.entrySet()) { n.put(f.getKey()); t.put(new JSONObject().put("gcodeFileName", f.getKey()).put("printingTime", 3600).put("totalFilamentWeight", weight(f.getValue()))); }
            r.put("gcodeList", n).put("gcodeListDetail", t);
        } else if (p.equals("/uploadGcode")) {
            String h = new String(raw, 0, Math.min(raw.length, 600), StandardCharsets.UTF_8), name = h.substring(h.indexOf("filename=\"") + 10); name = name.substring(0, name.indexOf('"'));
            int a = find(raw, "\r\n\r\n".getBytes(), 0) + 4, z = new String(raw, Math.max(0, raw.length - 200), Math.min(200, raw.length), StandardCharsets.ISO_8859_1).lastIndexOf("\r\n------") + Math.max(0, raw.length - 200);
            byte[] f = Arrays.copyOfRange(raw, a, z);
            byte[] old = disk.remove(name); held = holds && old != null && old.length > 1000 && uploads == 0 ? old.length : 0;      // старый файл с этим именем прошивка удаляет сразу
            long can = (long) Math.max(0, Math.min(f.length, room + reserve - used()));
            if (f.length > 1000) { uploads++; if (breaks > 0) { breaks--; can = Math.min(can, (long) (f.length * breakAt)); } }
            if (!eats) disk.put(name, Arrays.copyOf(f, (int) can));             // записалось сколько влезло, ошибку записи прошивка не смотрит
            if (f.length != Long.parseLong(e.getRequestHeaders().getFirst("fileSize"))) { disk.remove(name); r.put("code", -1).put("message", "Send file error"); }
        } else if (p.equals("/printGcode")) printed = new JSONObject(new String(raw, StandardCharsets.UTF_8)).getString("fileName");
        answer(e, r);
    }

    static void sending(String what, FfClient c, File f, String name, double freeMb, boolean tells, boolean force, boolean expectPrint, int expectUploads) {
        room = used() + freeMb * 1048576; tellsRoom = tells; printed = null; uploads = 0;
        String got;
        try { PrintJob.run(c, f, name, false, false, false, new JSONArray(), null, s -> { }, force); got = "запущена"; }
        catch (CopyCheck.Cut e) { got = "НЕ ЦЕЛЫЙ: " + e.getMessage().replace("\n", " "); }
        catch (CopyCheck.Full e) { got = "НЕТ МЕСТА: " + e.getMessage().replace("\n", " "); }
        catch (Exception e) { got = "отказ: " + String.valueOf(e.getMessage()).split("\n")[0]; }
        boolean ok = (printed != null) == expectPrint && uploads == expectUploads; if (!ok) bad++;
        System.out.println((ok ? "ок   " : "ОШИБКА ") + what + " → " + got.replaceAll("(.{150}).*", "$1…") + " | отправок " + uploads + " | " + PrintJob.last);
        disk.clear(); breaks = 0; reserve = 0;
    }

    /** Доля, как её отдаёт принтер: место — ближайшее начало строки не дальше байта o, размер — его копии. */
    static double tell(ToolTimeline t, long o, long size) {
        long a = Math.min(o, size); while (a > 0 && !t.lineAt(a)) a--;
        return (double) (float) ((double) a / size);
    }

    /**
     * Вся печать по ответам принтера каждые every секунд. N — размер копии у принтера, k — во сколько раз печать дольше расчёта,
     * from — с какой секунды файла смотрим, lost — столько секунд принтер забыл (обрыв питания), sp — скорость на экране.
     * Возвращает: когда предупредил по ходу, что сказал, что сказал в конце, что решил про копию.
     */
    static String[] print(ToolTimeline t, ToolTimeline printers, long N, double k, double from, double lost, double sp, double every, String end) {
        CopyCheck.Run run = new CopyCheck.Run();
        double T = printers.timeAt(N), stop = end.contains("@") ? Double.parseDouble(end.substring(end.indexOf('@') + 1)) : T;
        String at = "", said = ""; long now = 1000000; int copy = 0;
        if (from == 0) for (double q : new double[]{1, 0.42, 3e-41, 0}) {                                 // пока принимает файл и греет, в ответе мусор и хвост прошлой печати
            now += 2000; run.step(new JSONObject().put("status", "printing").put("printFileName", "a").put("printProgress", q).put("printDuration", 1).put("printSpeedAdjust", 100), f -> t, now); if (run.due()) run.think(f -> t); }
        for (double x = Math.max(every, from); x < stop; x += every * sp / k) {
            now += (long) (every * 1000);
            String r = run.step(new JSONObject().put("status", "printing").put("printFileName", "a").put("printProgress", tell(printers, printers.byteAt(x), N)).put("printDuration", (x - lost) * k / sp).put("printSpeedAdjust", sp * 100), f -> t, now);
            if (run.due()) { long q0 = System.nanoTime(); run.think(f -> t); slow = Math.max(slow, (System.nanoTime() - q0) / 1e6); }
            if (run.copy() != 0) copy = run.copy();
            if (!r.isEmpty() && !r.equals(said)) { at += (at.isEmpty() ? "" : ", потом ") + Math.round((x - from) * k / sp / 6) / 10.0 + " мин"; said = r; }
        }
        String st = end.replaceAll("@.*", ""); now += 4000;
        String r = run.step(new JSONObject().put("status", st).put("printFileName", st.equals("completed") ? "a" : ""), f -> t, now);
        if (st.equals("cancel")) r += run.step(new JSONObject().put("status", "ready").put("printFileName", ""), f -> t, now + 4000);
        if (st.equals("completed")) {                                                                       // подтвердили на экране, потом новая печать
            String q = run.step(new JSONObject().put("status", "ready").put("printFileName", ""), f -> t, now + 8000)
                    + run.step(new JSONObject().put("status", "printing").put("printFileName", "a").put("printProgress", 0).put("printDuration", 5), f -> t, now + 60000);
            if (!q.isEmpty()) r += " ОСТАЛОСЬ НА ЭКРАНЕ: " + q;
        }
        return new String[]{at, said, r, String.valueOf(copy)};
    }

    /** Нагрев и загрузка пластика без печати ничего не говорят. */
    static void idle() {
        CopyCheck.Run run = new CopyCheck.Run(); String r = "";
        String[] s = {"ready", "heating", "loading", "busy", "ready", "heating", "ready", "completed", "ready", "error", "ready", ""};
        for (int i = 0; i < s.length; i++) r += run.step(new JSONObject().put("status", s[i]).put("printFileName", i % 2 == 0 ? "" : "b"), f -> null, 1000000 + i * 5000L);
        if (!r.isEmpty()) bad++; System.out.println((r.isEmpty() ? "ок   " : "ОШИБКА ") + "без печати молчит " + r);
    }

    static byte[] latin(String s) { return s.getBytes(StandardCharsets.ISO_8859_1); }

    public static void main(String[] a) throws Exception {
        System.setProperty("sun.net.httpserver.nodelay", "true");
        HttpServer s = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0); s.createContext("/", KopiyaTest::handle); s.start();
        FfClient c = new FfClient("127.0.0.1", "SN", "CODE");
        java.lang.reflect.Field fb = FfClient.class.getDeclaredField("base"); fb.setAccessible(true); fb.set(c, "http://127.0.0.1:" + s.getAddress().getPort() + "/");
        File full = File.createTempFile("kopiya", ".gcode"); full.deleteOnExit();                            // отправка чинит концовку старых файлов: настоящий не трогать
        Files.copy(new File(a[0]).toPath(), full.toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        byte[] all = Files.readAllBytes(full.toPath());
        double mb = all.length / 1048576.0;
        System.out.printf(Locale.ROOT, "файл %.1f МБ; вес на экране принтера у ЦЕЛОГО файла: %.2f г%n", mb, weight(all));
        // ---- отправка: что → место, МБ | принтер говорит о месте | «отправить всё равно» | печать пошла? | сколько раз слали файл
        sending("места много", c, full, "a.gcode", 3000, true, false, true, 1);
        sending("принтер о месте не говорит", c, full, "a.gcode", 3000, false, false, true, 1);
        reserve = 1e9; sending("диск полон (ровно 0), запас файловой системы есть", c, full, "a.gcode", 0, true, false, false, 0);
        reserve = 1e9; sending("диск полон, но «отправить всё равно»", c, full, "a.gcode", 0, true, true, true, 1);
        sending("места меньше, чем файл", c, full, "a.gcode", mb * .19, true, false, false, 0);
        sending("места меньше, чем файл, но «отправить всё равно»", c, full, "a.gcode", mb * .19, true, true, false, 3);
        breaks = 1; breakAt = .33; sending("один раз записалась треть (как башня 02.01), второй раз целиком", c, full, "a.gcode", 3000, true, false, true, 2);
        breaks = 3; breakAt = .33; sending("три раза подряд записалась треть", c, full, "a.gcode", 3000, true, false, false, 3);
        breaks = 3; breakAt = 0; sending("диск только для чтения: не пишется ничего", c, full, "a.gcode", 3000, true, false, false, 3);
        disk.put("a.gcode", Arrays.copyOf(all, all.length / 3)); breaks = 1; breakAt = .33; sending("такое имя уже было обрезанным, записалась снова треть, потом целиком", c, full, "a.gcode", 3000, true, false, true, 2);
        disk.put("a.gcode", all); sending("такое имя уже было целым, записался целиком", c, full, "a.gcode", 500, true, false, true, 1);
        boolean vidno = !CopyCheck.whole(all.length, all.length * .9);                                       // у файла меньше 2 МБ десятую часть по месту не увидеть
        disk.put("a.gcode", all); breaks = 9; breakAt = .9; sending("такое имя уже было целым, каждый раз пишется 90 %", c, full, "a.gcode", 500, true, false, !vidno, vidno ? 3 : 1);
        disk.put("a.gcode", all); holds = true; sending("такое имя уже было, и его место освободилось с опозданием", c, full, "a.gcode", 500, true, false, true, 2); holds = false;
        garble = 2; sending("список до отправки битый, потом целый", c, full, "a.gcode", 3000, true, false, true, 1);
        garble = 99; sending("список битый всегда", c, full, "a.gcode", 3000, true, false, false, 1); garble = 0;
        eats = true; sending("принтер сказал «принято», а файла нет", c, full, "a.gcode", 3000, true, false, false, 1); eats = false;
        s.stop(0);

        // ---- во время печати: обрезанная копия ловится в первые минуты и до байта, целая — никогда
        for (String n : a) try {
            ToolTimeline t = ToolTimeline.build(new File(n));
            StringBuilder o = new StringBuilder(); String fa = "";
            Random rnd = new Random(7);
            for (double cut : new double[]{.05, .19, .33, .5, .9, .99}) {
                long N = (long) (t.size * cut) - rnd.nextInt(1000);
                for (double every : new double[]{2, 15}) for (double from : new double[]{0, t.timeAt(N) * .5}) {          // окно приложения и служба в фоне; с начала и с середины
                    long t0 = System.nanoTime();
                    String[] r = print(t, t, N, 1, from, 0, 1, every, "completed");
                    java.util.regex.Matcher m = java.util.regex.Pattern.compile("только ([0-9.]+) МБ этого файла").matcher(r[1]);
                    boolean ok = r[3].equals("-1") && m.find() && Math.abs(Double.parseDouble(m.group(1)) - N / 1048576.0) < 0.06 + 0.005 * N / 1048576.0 && !r[0].contains("потом") && r[2].startsWith("печать шла");
                    if (!ok && t.timeAt(N) - from > every * 20) fa += String.format(Locale.ROOT, " НЕ ПОЙМАЛ %.0f%% каждые %.0f с с %.0f с: %s", cut * 100, every, from, Arrays.toString(r).replace("\n", " "));
                    if (every == 2 && from == 0 || every == 15 && from > 0) o.append(String.format(Locale.ROOT, " %.0f%%%s %s;", cut * 100, from > 0 ? " с середины" : "", r[0].isEmpty() ? "—" : "через " + r[0]));
                    if (System.nanoTime() - t0 > 20e9) fa += " ДОЛГО";
                }
            }
            for (double k : new double[]{.72, 1, 2}) for (double sp : new double[]{1, 1.5}) {                          // настоящая печать быстрее или медленнее расчёта
                String[] r = print(t, t, t.size, k, 0, 0, sp, 20, "completed");
                if (!r[0].isEmpty() || !r[2].isEmpty() || !r[3].equals("1")) fa += String.format(Locale.ROOT, " ЛОЖНАЯ ×%.2f, скорость %.0f%%: %s", k, sp * 100, Arrays.toString(r).split("\n")[0]);
            }
            for (double was : new double[]{.1, .4, .8}) {                                                                 // обрыв питания: время заново, место в файле прежнее
                String[] r = print(t, t, t.size, 1, t.total * was, t.total * was, 1, 20, "completed");
                if (!r[0].isEmpty() || !r[2].isEmpty()) fa += String.format(Locale.ROOT, " ЛОЖНАЯ после обрыва питания на %.0f%%: %s", was * 100, Arrays.toString(r).split("\n")[0]);
            }
            if (t.total > 3600) {
                String[] r = print(t, t, t.size, 1, 0, 0, 1, 20, "ready@" + t.total * .2);                               // программа принтера перезапустилась
                if (!r[2].startsWith("печать остановилась на")) fa += " НЕ ЗАМЕТИЛ, что печать пропала: " + r[2];
                r = print(t, t, t.size, 1, 0, 0, 1, 20, "cancel@" + t.total * .2);
                if (!r[2].isEmpty()) fa += " ЛОЖНАЯ после отмены: " + r[2];
                // у принтера под тем же именем другой, целый файл: молчать, а не выдумывать размер
                byte[] src = Files.readAllBytes(new File(n).toPath()); int half = src.length / 2; while (half < src.length && src[half] != '\n') half++;
                File other = File.createTempFile("drugoi", ".gcode"); other.deleteOnExit();
                byte[] ins = latin("\n; vstavka v seredine failа, strok stalo bolshe".replace("а", "a"));
                try (java.io.OutputStream os = Files.newOutputStream(other.toPath())) { os.write(latin("; drugoi fail\n")); os.write(src, 0, half); os.write(ins); os.write(src, half, src.length - half); }
                ToolTimeline q = ToolTimeline.build(other);
                r = print(t, q, q.size, 1, 0, 0, 1, 20, "completed");
                if (r[3].equals("-1") || !r[0].isEmpty()) fa += " ВЫДУМАЛ размер чужого файла: " + Arrays.toString(r).split("\n")[0];
            }
            if (!fa.isEmpty()) bad++;
            System.out.println((fa.isEmpty() ? "ок   " : "ОШИБКА ") + new File(n).getName().replaceAll("(.{34}).*", "$1…") + " " + SliceInfo.hms((int) t.total) + (t.marks() ? "" : " (меток нет)") + String.format(Locale.ROOT, " | %.0f МБ, перебор до %.0f мс", t.size / 1048576.0, slow) + " | узнал размер:" + o + fa); slow = 0;
        } catch (Exception e) { bad++; System.out.println("ОШИБКА " + new File(n).getName() + ": " + e); e.printStackTrace(System.out); }
        ToolTimeline t = ToolTimeline.build(full);
        System.out.println("--- слова про обрезанную:\n" + print(t, t, (long) (t.size * .33), 1, 0, 0, 1, 4, "completed")[1]);
        idle();
        System.out.println(bad == 0 ? "ВСЁ ОК" : "ОШИБОК: " + bad); System.exit(bad);
    }
}
