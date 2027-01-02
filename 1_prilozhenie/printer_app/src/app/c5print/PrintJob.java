package app.c5print;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;

/** Запуск печати: загрузка без запуска → проверка, что файл на принтере → запуск с привязкой катушек. Без Android. */
public final class PrintJob {
    public interface Stage { void on(String stage); }

    private PrintJob() { }

    /** Итог последней отправки цифрами — для журнала отправок: по нему видно, полон диск принтера или сбоит. */
    public static volatile String last = "";

    /** Вместо старой копии с тем же именем: напечатать её нельзя, а место старой она освобождает. */
    private static final byte[] STUB = "; Pechat C5: this file is being replaced\nM400\n".getBytes(java.nio.charset.StandardCharsets.US_ASCII);

    public static void run(FfClient c, File f, String name, boolean lev, boolean flow, boolean lapse, JSONArray maps,
                           FfClient.Progress progress, Stage stage) throws Exception { run(c, f, name, lev, flow, lapse, maps, progress, stage, false); }

    /** f == null — файл уже лежит на принтере под именем name; anyRoom — отправить, даже если места не хватает (человек настоял). */
    public static void run(FfClient c, File f, String name, boolean lev, boolean flow, boolean lapse, JSONArray maps,
                           FfClient.Progress progress, Stage stage, boolean anyRoom) throws Exception {
        stage.on("проверка принтера");
        last = "";
        JSONObject d = c.detail();
        String st = d.optString("status", "").toLowerCase(java.util.Locale.ROOT);
        if (!st.equals("ready")) throw new FfClient.ApiException(2, "busy");
        if (f != null) {
            checkWhole(f);
            fixEnd(f);
            final long size = f.length();
            double free = CopyCheck.free(d);
            boolean lies = false;                                    // на принтере уже лежит файл с этим именем
            if (free >= 0) { lies = true; try { lies = has(c.gcodeList(), name); } catch (IOException ignored) { } }      // не узнали — считаем, что да
            String log = "";
            for (int k = 1; ; k++) {
                if (free >= 0 && lies) {                             // сколько занимает прежняя копия, принтер не говорит: сначала убрать её, потом мерить
                    stage.on("замена старой копии");
                    try (InputStream in = new java.io.ByteArrayInputStream(STUB)) { c.upload(in, STUB.length, name, null); }
                    free = CopyCheck.free(c.detail());
                }
                String no = CopyCheck.room(free, size);
                if (no != null && !anyRoom) {
                    last = String.format(java.util.Locale.ROOT, "файл %.1f МБ, свободно %.0f: не отправлен", size / CopyCheck.MB, free / CopyCheck.MB);
                    throw new CopyCheck.Full(no + (lies ? "\n\nСтарая копия с этим именем уже убрана с принтера." : ""));
                }
                stage.on(k == 1 ? "отправка файла" : "отправка файла ещё раз (попытка " + k + " из 3): прошлый раз он записался не целиком");
                try (InputStream in = new FileInputStream(f)) { c.upload(in, size, name, progress); }
                stage.on("проверка файла на принтере");
                check(c, name);
                lies = true;
                double left = -1;
                try { left = CopyCheck.free(c.detail()); } catch (IOException ignored) { }
                if (free <= 0 || left < 0) {                         // сверить не с чем: размер копии покажет ход печати
                    last = String.format(java.util.Locale.ROOT, "файл %.1f МБ, сколько записалось — не видно (свободно %s)", size / CopyCheck.MB, left < 0 ? "?" : CopyCheck.mem(left));
                    break;
                }
                log += String.format(java.util.Locale.ROOT, "%sзаписалось %.1f (свободно %.0f → %.0f)", k > 1 ? "; попытка " + k + ": " : "", (free - left) / CopyCheck.MB, free / CopyCheck.MB, left / CopyCheck.MB);
                last = String.format(java.util.Locale.ROOT, "файл %.1f МБ, ", size / CopyCheck.MB) + log;
                if (CopyCheck.whole(size, free - left)) break;
                if (k == 3) throw new CopyCheck.Cut(CopyCheck.cut(size, free - left, left, k));
            }
        }
        stage.on("запуск печати");
        c.printGcode(name, lev, flow, lapse, maps);
    }

    /** Есть ли файл в списке принтера. 22.12.2026 и 01.01.2027: битый список или «принято», а файла нет — программа принтера сбоит. */
    private static void check(FfClient c, String name) throws Exception {
        boolean garbled = false;
        for (int k = 0; k < 6; k++) {
            try { if (has(c.gcodeList(), name)) return; garbled = false; }
            catch (FfClient.ApiException e) { if (e.code != -1000) throw e; garbled = true; }       // список пришёл битым — переспросить
            Thread.sleep(1000);
        }
        if (garbled) throw new CopyCheck.Cut(CopyCheck.SBOIT);
        throw new IOException("принтер ответил «файл принят», но файла у него нет: его программа сбоит. Печать не запущена.\n\n" + CopyCheck.PEREZ);
    }

    /** Наш G-code без концовки — обрезан при скачивании: принтер напечатает кусок и скажет «готово». */
    static void checkWhole(File f) throws IOException {
        try (java.io.RandomAccessFile r = new java.io.RandomAccessFile(f, "r")) {
            byte[] h = new byte[(int) Math.min(600, r.length())]; r.readFully(h);
            if (!new String(h, java.nio.charset.StandardCharsets.UTF_8).contains("Pechat C5")) return;
            byte[] t = new byte[(int) Math.min(4096, r.length())]; r.seek(r.length() - t.length); r.readFully(t);
            String s = new String(t, java.nio.charset.StandardCharsets.UTF_8);
            if (s.contains("printer_model") || s.contains(";end_gcode") || s.contains("M104 S0")) return;
        }
        throw new IOException("файл обрезан: в нём нет конца печати. Скачайте его заново. Печать не запущена.");
    }

    /** Нарезанное приложением до 23.1: перед концовкой движок сам включает абсолютный счёт нити (M82), и «втянуть 1,2 мм» значило «втянуть всю нить» — принтер на этом отменял печать. */
    static void fixEnd(File f) {
        String mark = ";end_gcode\n";
        try (java.io.RandomAccessFile r = new java.io.RandomAccessFile(f, "rw")) {
            byte[] t = new byte[(int) Math.min(65536, r.length())]; long at = r.length() - t.length; r.seek(at); r.readFully(t);
            String s = new String(t, java.nio.charset.StandardCharsets.ISO_8859_1);
            int i = s.lastIndexOf(mark + "G1 X150 Y150 E-1.2");
            if (i < 0) return;
            i += mark.length();
            r.seek(at + i); r.write(("M83\n" + s.substring(i)).getBytes(java.nio.charset.StandardCharsets.ISO_8859_1));
        } catch (IOException ignored) { }
    }

    static boolean has(JSONObject answer, String name) {
        JSONArray list = answer.optJSONArray("gcodeList");
        if (list != null) for (int i = 0; i < list.length(); i++) {
            Object o = list.opt(i);
            String n = o instanceof JSONObject ? ((JSONObject) o).optString("gcodeFileName", "") : String.valueOf(o);
            if (n.equals(name)) return true;
        }
        return false;
    }
}
