package app.c5print;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONObject;

import java.io.File;

/** Слежение за обрезанной копией файла на принтере — одно на приложение и на службу в фоне (само правило — CopyCheck и CopySize). */
final class CopyWatch {
    private CopyWatch() { }

    private static final CopyCheck.Run RUN = new CopyCheck.Run();
    private static volatile boolean thinking;
    private static int told;                                  // что уже записали в журнал про эту печать

    /** Вызывать с каждым ответом принтера. Возвращает предупреждение («» — всё в порядке). */
    static String step(Context c, SharedPreferences prefs, JSONObject d) {
        CopyCheck.Times times = f -> {
            File own = SmartPrint.printedFile(c, prefs, f);
            if (own == null || "sliced".equals(own.getParentFile().getName())) return null;      // сверять только с тем, что отправили сами: нарезка могла быть новее
            return SmartPrint.timeline(c, prefs, f);
        };
        String r = RUN.step(d, times, System.currentTimeMillis());
        if (RUN.due() && !thinking) {                         // перебор размеров копии — в стороне от экрана
            thinking = true;
            new Thread(() -> { try { RUN.think(times); } catch (Throwable ignored) { } finally { thinking = false; } }, "copy-size").start();
        }
        int k = RUN.copy();
        if (k != told) {
            told = k;
            if (k != 0) log(prefs, "печать «" + d.optString("printFileName", "") + "»: " + (k > 0 ? "копия на принтере целая, проверено по ходу печати" : r.split("\n")[0]));
        }
        return r;
    }

    /** Копия, которая сейчас печатается: 1 — целая, −1 — обрезана, 0 — ещё не знаем. */
    static int copy() { return RUN.copy(); }

    /** Предупреждение одной строкой для главного экрана; «» — всё в порядке. */
    static String brief() { return RUN.brief(); }

    /** Во сколько оборвётся обрезанная копия, «» — не оборвётся или не знаем. */
    static String at() { return RUN.at(); }

    /** Журнал отправок: последние двадцать строк. По ним видно, полон диск принтера или сбоит. */
    static synchronized void log(SharedPreferences prefs, String line) {
        if (line == null || line.isEmpty()) return;
        String[] old = prefs.getString("sendLog", "").split("\n");
        StringBuilder b = new StringBuilder(new java.text.SimpleDateFormat("dd.MM HH:mm", java.util.Locale.ROOT).format(new java.util.Date())).append(" — ").append(line.replace('\n', ' '));
        for (int i = 0; i < Math.min(19, old.length); i++) if (!old[i].isEmpty()) b.append('\n').append(old[i]);
        prefs.edit().putString("sendLog", b.toString()).apply();
    }

    /** Своя копия отправленного файла: по ней считаются смены сопел, время и точный размер копии на принтере. */
    static void keep(Context c, SharedPreferences prefs, File f, String name, String maps) {
        try {
            java.nio.file.Files.copy(f.toPath(), new File(c.getFilesDir(), "printfile.bin").toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
            prefs.edit().putString("printFileLocal", name).putString("printMaps", maps).apply();
        } catch (Exception ignored) { }
    }
}
