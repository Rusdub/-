package app.c5print;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/**
 * Целая ли копия файла на принтере. Прошивка Creator 5 (разобрана 2.0.0) считает принятые байты, а записались ли они на диск,
 * не смотрит: место кончилось — она всё равно отвечает «Success», потом печатает кусок и на его конце пишет «завершено» без
 * ошибки (щиток 22.12.2026; вероятно, и «Балбал» 01.01.2027: полтора часа из восьми). Видно это так:
 * 1) вес: принтер читает его из последних строк файла, у обрезанной копии он 0;
 * 2) место: свободного стало меньше не на весь файл;
 * 3) во время печати доля пройденного файла бежит быстрее, чем может по времени.
 * Без Android.
 */
public final class CopyCheck {
    private CopyCheck() { }

    /** Копия на принтере обрезана. Запускать — только если человек настоял. */
    public static final class Cut extends IOException { public Cut(String m) { super(m); } }

    static final double GB = 1073741824.0, MB = 1048576.0;
    static final int REMARKS = 3000;                     // столько строк с «;» прошивка читает в поисках веса, дальше бросает

    /** Этот принтер уже показал правильный вес файла, у которого вес стоит в конце: с этих пор «0 г» значит «конца нет». Приложение помнит. */
    static volatile boolean tailWeight;

    /** Свободное место на принтере, байты; −1 — принтер не сообщил. */
    static double free(JSONObject detail) {
        double v = detail == null ? Double.NaN : detail.optDouble("remainingDiskSpace", Double.NaN);
        return v >= 0 && v < 100000 ? v * GB : -1;
    }

    static String mem(double bytes) { return String.format(Locale.ROOT, bytes < GB ? "%.0f МБ" : "%.1f ГБ", bytes < GB ? bytes / MB : bytes / GB); }

    /** До отправки: хватит ли места. null — да (или неизвестно). exists — старый файл с этим именем освободит своё место. */
    static String room(double free, long size, boolean exists) {
        if (exists || free <= 0 || free > size + 20 * MB) return null;
        return String.format(Locale.ROOT, "на принтере мало места: свободно %.0f МБ, а файл %.0f МБ. Он записался бы не целиком. Файл не отправлен.\n\n"
                + "Удалите на экране принтера старые файлы печати и видео таймлапсов, потом отправьте снова.", free / MB, size / MB);
    }

    /** Вес из последних строк файла — такой, какой покажет принтер, если копия целая. 0 — судить не по чему. */
    static double tailGrams(File f) throws IOException {
        if (ToolTimeline.isZip(f)) return 0;
        final long size = f.length();
        byte[] buf = new byte[1 << 16], line = new byte[120];
        long pos = 0;
        int n, len = 0, rem = 0;
        try (InputStream in = new FileInputStream(f)) {
            while ((n = in.read(buf)) > 0) for (int i = 0; i < n; i++) {
                pos++;
                if (buf[i] != '\n') { if (len < line.length) line[len] = buf[i]; len++; continue; }
                if (len > 0 && line[0] == ';') {
                    if (++rem >= REMARKS) return 0;
                    String s = new String(line, 0, Math.min(len, line.length), StandardCharsets.ISO_8859_1);
                    int k = s.indexOf("total filament used [g]"), q = k < 0 ? -1 : s.indexOf('=', k);
                    if (q > 0) {
                        try { double g = Double.parseDouble(s.substring(q + 1).trim()); return pos > size * 0.9 ? g : 0; }
                        catch (NumberFormatException e) { return 0; }
                    }
                }
                len = 0;
            }
        }
        return 0;
    }

    /** Вес этого файла по списку принтера; −1 — принтер о нём ничего не сказал. */
    static double listed(JSONObject list, String name) {
        JSONArray a = list == null ? null : list.optJSONArray("gcodeListDetail");
        if (a != null) for (int i = 0; i < a.length(); i++) {
            JSONObject o = a.optJSONObject(i);
            if (o != null && name.equals(o.optString("gcodeFileName", ""))) return Math.max(0, o.optDouble("totalFilamentWeight", 0));
        }
        return -1;
    }

    /**
     * После отправки. null — копия целая (или судить не по чему), иначе — что случилось. want — вес из конца нашего файла,
     * got — вес по списку принтера, before/after — свободное место до и после, exists — файл с этим именем там уже лежал
     * (тогда место не показатель: новый записан поверх старого).
     */
    static String after(long size, double want, double got, double before, double after, boolean exists) {
        if (want >= 1 && got >= want * 0.5) { tailWeight = true; return null; }       // вес прочитан из последних строк — конец файла на месте
        double wrote = exists || before <= 0 || after < 0 ? 0 : before - after;       // не изменилось или прибавилось — места не мерили или там убирали
        if (wrote > 0 && wrote >= size * 0.97 - MB) return null;
        if (wrote > 0 && wrote < size * 0.95 - MB)
            return String.format(Locale.ROOT, "принтер записал только %.1f МБ из %.1f. Он напечатал бы этот кусок и остановился. Печать не запущена.\n\n", wrote / MB, size / MB) + HELP;
        if (want >= 1 && got == 0 && tailWeight)
            return "на принтере нет конца этого файла: копия обрезана. Он напечатал бы кусок и остановился. Печать не запущена.\n\n" + HELP;
        return null;
    }

    static final String PEREZ = "Выключите принтер на 30 секунд, включите и отправьте файл снова.";
    static final String SBOIT = "принтер прислал неразборчивый список файлов: его программа сбоит. В такие минуты он пишет и файлы не целиком, печать может оборваться. Печать не запущена.\n\n" + PEREZ;
    static final String HELP = "Что сделать:\n1. Удалите этот файл на экране принтера.\n2. Посмотрите там же в настройках «Свободная память». Мало — удалите старые файлы и видео таймлапсов.\n"
            + "3. Выключите принтер на 30 секунд, включите и отправьте файл снова.";

    /** Файл, который уже лежит на принтере, а у нас есть его копия с весом want: 0 — целый или судить не по чему, 1 — похоже, обрезан, 2 — обрезан. */
    static int lying(JSONObject list, String name, double want) {
        if (want < 1 || listed(list, name) != 0) return 0;
        if (tailWeight) return 2;
        JSONArray a = list.optJSONArray("gcodeListDetail");                           // вес у него 0, а у других файлов есть
        for (int i = 0; i < a.length(); i++) { JSONObject o = a.optJSONObject(i); if (o != null && o.optDouble("totalFilamentWeight", 0) >= 1) return 1; }
        return 0;
    }

    static String lyingText(double want) {
        return "на принтере обрезанная копия: он показывает вес 0 г, а в целом файле " + Math.round(want) + " г. Он напечатал бы кусок и остановился. Печать не запущена.\n\n" + HELP;
    }

    /**
     * Во время печати: какая часть нашего файла лежит на принтере (1 — вся или судить рано). p — доля ЕГО копии, dur — сколько
     * секунд он печатает, fast — наибольшая скорость за эту печать (1 = 100 %), p0 и dur0 — то же, когда мы стали смотреть.
     * С запасом: печать в полтора раза быстрее расчёта — ещё не повод для тревоги. После обрыва питания принтер считает время
     * заново, а место в файле — нет, поэтому бежать быстро должно и то, что мы видели сами.
     */
    static double part(ToolTimeline t, double p0, double dur0, double p, double dur, double fast) {
        return dur >= 240 && ahead(t, p0, dur0, p, dur, fast, 180) ? Math.max(0.01, Math.min(0.99, t.byteAt(dur * Math.max(1, fast)) / (p * t.size))) : 1;
    }

    /** Печать «завершена», а по файлу ей было идти намного дольше. */
    static boolean early(ToolTimeline t, double p0, double dur0, double p, double dur, double fast) {
        return dur >= 60 && ahead(t, p0, dur0, p, dur, fast, 40);
    }

    private static boolean ahead(ToolTimeline t, double p0, double dur0, double p, double dur, double fast, double enough) {
        if (t == null || !t.marks() || !(p >= 0.003) || p > 1 || dur > 30 * 86400.0) return false;
        double k = Math.max(1, fast), says = t.timeAt((long) (p * t.size)), seen = (dur - dur0) * k;
        return says >= dur * k * 1.5 + 600 && seen >= enough && says - t.timeAt((long) (p0 * t.size)) >= seen * 1.5 + 120;
    }

    static String during(double part) {
        return "на принтере обрезанная копия файла, примерно " + Math.max(1, Math.round(part * 100)) + " % от целого. Он допечатает этот кусок и напишет «завершено». "
                + "Остановите печать, удалите файл с принтера и отправьте снова.";
    }

    static String ended(double dur, double total) {
        return "печать шла " + SliceInfo.hms((int) dur) + " вместо " + SliceInfo.hms((int) total) + ": на принтере была обрезанная копия файла. Деталь не закончена, продолжить её нельзя.\n\n" + HELP;
    }

    static String vanished(double p) {
        return "печать остановилась на " + Math.round(p * 100) + " %, а принтер снова «готов» и не написал ни «завершено», ни ошибку. Если её никто не отменял на экране, "
                + "перезапустилась сама программа принтера. Продолжить деталь нельзя: снимите её, выключите принтер на 30 секунд и начните заново.";
    }

    /** Расписание нашей копии файла по имени; null — её нет или она ещё читается. */
    interface Times { ToolTimeline of(String file); }

    /** Одна печать по ответам принтера: заметить обрезанную копию по ходу и ненастоящий конец. */
    static final class Run {
        private String file = "", line = "", end = "";
        private double p0, dur0, p, dur, fast = 1;
        private long seen, endAt;
        private int hits;
        private boolean over = true;                                 // конец этой печати уже видели

        /** Каждый ответ принтера. Возвращает предупреждение («» — всё в порядке). */
        synchronized String step(JSONObject d, Times times, long now) {
            String s = d.optString("status", "").toLowerCase(Locale.ROOT), f = d.optString("printFileName", "");
            if (s.equals("printing") || s.equals("pause") || s.equals("paused") || s.equals("pausing")) {
                double du = d.optDouble("printDuration", 0), q = d.optDouble("printProgress", 0);
                if (f.isEmpty()) return over ? "" : line;
                if (over || !f.equals(file) || du < dur - 120) { file = f; line = end = ""; p0 = 2; dur0 = p = dur = 0; fast = 1; hits = 0; over = false; }      // другая печать
                if (!(du > 0) || du > 30 * 86400.0 || !(q >= 0) || q > 1 || q > 0 && q < 1e-9) return line;      // пока принимает файл, принтер отдаёт мусор
                if (q < p0) { p0 = q; dur0 = du; }
                p = q; dur = Math.max(dur, du); seen = now;
                double sp = d.optDouble("printSpeedAdjust", 100) / 100;
                if (sp > fast && sp < 5) fast = sp;
                if (line.isEmpty() && s.equals("printing")) {
                    double part = part(times.of(f), p0, dur0, q, dur, fast);
                    hits = part < 1 ? hits + 1 : 0;
                    if (hits >= 3) line = during(part);              // три ответа подряд — не случайность
                }
                return line;
            }
            if (s.equals("completed")) {
                over = true;
                if (file.isEmpty() || !f.isEmpty() && !f.equals(file)) return "";
                ToolTimeline t = times.of(file);
                return t != null && (!line.isEmpty() || early(t, p0, dur0, p, dur, fast)) ? ended(dur, t.total) : "";
            }
            if (s.equals("ready")) {
                if (!over && now - seen < 180000 && p < 0.9 && dur > 120 && dur * (1 - p) > 600 * p) { end = vanished(p); endAt = now; }
                over = true;
                return now - endAt < 600000 ? end : "";
            }
            if (s.startsWith("cancel") || s.equals("error")) { over = true; end = ""; return ""; }
            return over ? "" : line;
        }
    }
}
