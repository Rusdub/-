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
            stage.on("отправка файла");
            try (InputStream in = new FileInputStream(f)) { c.upload(in, f.length(), name, progress); }
            stage.on("проверка файла на принтере");
            boolean found = false;
            for (int k = 0; k < 6 && !found; k++) {
                found = stored(c, name);
                if (!found) Thread.sleep(1000);
            }
            if (!found) throw new IOException("файл загружен, но принтер не показывает его в списке. Печать не запущена.");
        }
        stage.on("запуск печати");
        c.printGcode(name, lev, flow, lapse, maps);
    }

    public static boolean stored(FfClient c, String name) throws IOException {
        JSONArray list = c.gcodeList().optJSONArray("gcodeList");
        if (list != null) for (int i = 0; i < list.length(); i++) {
            Object o = list.opt(i);
            String n = o instanceof JSONObject ? ((JSONObject) o).optString("gcodeFileName", "") : String.valueOf(o);
            if (n.equals(name)) return true;
        }
        return false;
    }
}
