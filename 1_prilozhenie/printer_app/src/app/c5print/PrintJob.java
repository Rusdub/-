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

    /** f == null — файл уже лежит на принтере под именем name. */
    public static void run(FfClient c, File f, String name, boolean lev, boolean flow, boolean lapse, JSONArray maps,
                           FfClient.Progress progress, Stage stage) throws Exception {
        stage.on("проверка принтера");
        JSONObject d = c.detail();
        String st = d.optString("status", "").toLowerCase(java.util.Locale.ROOT);
        if (!st.equals("ready")) throw new FfClient.ApiException(2, "busy");
        if (f != null) {
            checkWhole(f);
            fixEnd(f);
            double free = CopyCheck.free(d), want = CopyCheck.tailGrams(f);
            boolean was = true;                                      // такой файл там уже лежал (не узнали — считаем, что да)
            if (free > 0 && (free < f.length() + 64e6 || want < 1 || !CopyCheck.tailWeight))      // список принтер собирает, перечитывая все файлы: без нужды не просим
                try { was = has(c.gcodeList(), name); } catch (IOException ignored) { }
            String no = CopyCheck.room(free, f.length(), was);
            if (no != null) throw new IOException(no);
            stage.on("отправка файла");
            try (InputStream in = new FileInputStream(f)) { c.upload(in, f.length(), name, progress); }
            stage.on("проверка файла на принтере");
            boolean found = false, garbled = false;
            JSONObject list = null;
            for (int k = 0; k < 6 && !found; k++) {
                try { list = null; list = c.gcodeList(); found = has(list, name); garbled = false; }
                catch (FfClient.ApiException e) { if (e.code != -1000) throw e; garbled = true; }   // список пришёл битым — переспросить
                if (!found) Thread.sleep(1000);
            }
            // 22.12.2026 и 01.01.2027: битый список или «принято», а файла нет — программа принтера сбоит, и файлы она пишет не целиком.
            if (!found && garbled) throw new CopyCheck.Cut(CopyCheck.SBOIT);
            if (!found) throw new IOException("принтер ответил «файл принят», но файла у него нет: его программа сбоит. Печать не запущена.\n\n" + CopyCheck.PEREZ);
            double left = -1;
            try { left = CopyCheck.free(c.detail()); } catch (IOException ignored) { }
            String cut = CopyCheck.after(f.length(), want, CopyCheck.listed(list, name), free, left, was);
            if (cut != null) throw new CopyCheck.Cut(cut);
        }
        stage.on("запуск печати");
        c.printGcode(name, lev, flow, lapse, maps);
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
