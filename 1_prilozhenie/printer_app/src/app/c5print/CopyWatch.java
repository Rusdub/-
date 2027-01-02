package app.c5print;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONObject;

import java.io.File;

/** Сверяет ход печати с нашей копией файла (на принтере она бывает обрезанной). Одно на экран и фоновую службу. */
final class CopyWatch {
    private CopyWatch() { }

    private static final CopyCheck.Run RUN = new CopyCheck.Run();

    /** Вызывать с каждым ответом принтера. Возвращает предупреждение («» — всё в порядке). */
    static String step(Context c, SharedPreferences prefs, JSONObject d) {
        return RUN.step(d, f -> {
            File own = SmartPrint.printedFile(c, prefs, f);
            if (own == null || "sliced".equals(own.getParentFile().getName())) return null;      // сверять только с тем, что отправили сами: нарезка могла быть новее
            return SmartPrint.timeline(c, prefs, f);
        }, System.currentTimeMillis());
    }

    /** Умеет ли этот принтер читать вес из конца файла — помнить между запусками приложения. */
    static void remember(SharedPreferences prefs) {
        if (CopyCheck.tailWeight == prefs.getBoolean("copyTailWeight", false)) return;
        if (CopyCheck.tailWeight) prefs.edit().putBoolean("copyTailWeight", true).apply();
        else CopyCheck.tailWeight = true;
    }

    /** Обрезан ли файл, который лежит на принтере (2 — да, 1 — похоже, 0 — нет или судить не по чему). want[0] — вес целого. */
    static int lying(Context c, SharedPreferences prefs, JSONObject list, String name, double[] want) {
        remember(prefs);
        File own = SmartPrint.printedFile(c, prefs, name);
        double g = own == null ? -1 : CopyCheck.listed(list, name);
        if (g < 0 || g > 0 && CopyCheck.tailWeight) return 0;
        try { want[0] = CopyCheck.tailGrams(own); } catch (java.io.IOException e) { return 0; }
        if (g > 0 && want[0] >= 1 && Math.abs(g - want[0]) < 0.02 * want[0] + 1) { CopyCheck.tailWeight = true; remember(prefs); }
        return CopyCheck.lying(list, name, want[0]);
    }
}
