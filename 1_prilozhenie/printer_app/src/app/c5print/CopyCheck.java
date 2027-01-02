package app.c5print;

import org.json.JSONObject;

import java.io.IOException;
import java.util.Locale;

/**
 * Целая ли копия файла на принтере. Прошивка Creator 5 (разобраны 2.0.0 и 2.0.2) считает принятые по сети байты, а записались ли они
 * на диск, не смотрит: диск полон или сбоит — она всё равно отвечает «Success», потом печатает кусок и на его конце пишет «завершено»
 * без ошибки (щиток 22.12.2026, «Балбал» 01.01.2027, башня лестницы 02.01.2027: около 5 МБ из 15). Видно это так:
 * 1) место: свободного после отправки стало меньше не на весь файл (PrintJob);
 * 2) точный размер копии — по ходу печати, за первые минуты (CopySize);
 * 3) если размер не вычислить: доля пройденного файла бежит быстрее, чем может по времени.
 * Вес на экране принтера ничего не значит: он ищет его только в первых 3000 командах файла, а у нас вес в самом конце —
 * «0.00g» будет и у целого файла (до 23.2 здесь было наоборот, ошибка). Без Android.
 */
public final class CopyCheck {
    private CopyCheck() { }

    /** Копия на принтере обрезана. Запускать — только если человек настоял. */
    public static final class Cut extends IOException { public Cut(String m) { super(m); } }

    /** На принтере нет места для файла. Отправлять — только если человек настоял. */
    public static final class Full extends IOException { public Full(String m) { super(m); } }

    static final double GB = 1073741824.0, MB = 1048576.0;

    /** Свободное место на принтере, байты (0 — диск полон); −1 — принтер не сообщил. */
    static double free(JSONObject detail) {
        double v = detail == null ? Double.NaN : detail.optDouble("remainingDiskSpace", Double.NaN);
        return v >= 0 && v < 100000 ? v * GB : -1;
    }

    static String mem(double bytes) { return String.format(Locale.ROOT, bytes < GB ? "%.0f МБ" : "%.1f ГБ", bytes < GB ? bytes / MB : bytes / GB); }

    /** До отправки: хватит ли места. null — да (или неизвестно). */
    static String room(double free, long size) {
        if (free < 0 || free > size + 20 * MB) return null;
        return (free < MB ? "диск принтера полон: свободно 0 МБ" : String.format(Locale.ROOT, "на принтере мало места: свободно %.0f МБ", free / MB))
                + String.format(Locale.ROOT, ", а файл %.1f МБ. Он записался бы не целиком, а принтер об этом не скажет. Файл не отправлен.\n\n", size / MB) + SPACE;
    }

    /** Лёг ли на диск весь файл: wrote — насколько уменьшилось свободное место. Рядом принтер пишет журналы, поэтому с запасом. */
    static boolean whole(long size, double wrote) { return wrote >= size * 0.97 - Math.min(MB / 8, size * 0.3); }

    static String cut(long size, double wrote, double left, int tries) {
        return String.format(Locale.ROOT, "принтер записал только %.1f МБ из %.1f%s, хотя ответил «принято». Он напечатал бы этот кусок и остановился. Печать не запущена.\n\nСвободно на принтере: %s.\n\n",
                Math.max(0, wrote) / MB, size / MB, tries > 1 ? " (попыток: " + tries + ")" : "", mem(Math.max(0, left))) + HELP;
    }

    static final String PEREZ = "Выключите принтер на 30 секунд, включите и отправьте файл снова.";
    static final String SBOIT = "принтер прислал неразборчивый список файлов: его программа сбоит. Печать не запущена.\n\n" + PEREZ;
    static final String SPACE = "Что сделать на экране принтера:\n1. Настройки → «Свободная память»: посмотрите, сколько осталось.\n2. Удалите старые файлы печати и видео таймлапсов.\n"
            + "3. Выключите принтер на 30 секунд и включите: при включении он сам проверяет свой диск и освобождает занятое зря.";
    private static String steps(int n) {
        return n++ + ". Выключите принтер на 30 секунд и включите: при включении он сам чинит свой диск.\n"
                + n++ + ". На его экране: Настройки → «Свободная память». Мало — удалите старые файлы и видео таймлапсов.\n"
                + n + ". Отправьте файл снова. Опять не целиком — печатайте с флешки: там принтер сам сверяет размер копии.";
    }
    static final String HELP = "Что сделать:\n" + steps(1), STOP = "Что сделать:\n1. Остановите печать, деталь всё равно не закончится.\n" + steps(2);

    /** Что значит код на экране принтера — только то, что известно точно. */
    static String code(String e) {
        if (e.equals("E0166")) return "принтер не смог открыть этот файл на своём диске. Выключите его на 30 секунд, включите и отправьте файл заново.";
        if (e.equals("E0063")) return "если висит «Подготовка», а стол не греется: выключите принтер на 30 секунд и включите.";
        return "";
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
                + "На его экране этого не видно.\n\n" + STOP;
    }

    /** Во сколько кончится копия такого размера: «10:55», или «», если не понять. */
    static String when(ToolTimeline t, long size, double p, double dur, long now) {
        double at = t.timeAt((long) (p * size)), k = at > 600 && dur > 600 ? Math.max(0.5, Math.min(2.5, dur / at)) : 1, left = (t.timeAt(size) - at) * k;
        return left > 0 && left < 30 * 86400.0 ? new java.text.SimpleDateFormat("HH:mm", Locale.ROOT).format(new java.util.Date(now + (long) (left * 1000))) : "";
    }

    /** Размер копии известен точно: сказать, сколько её, когда и на какой высоте печать оборвётся. */
    static String during(ToolTimeline t, long size, String when) {
        return String.format(Locale.ROOT, "на принтере лежит только %.1f МБ этого файла из %.1f. Это не догадка: размер посчитан по месту в файле, которое сообщает сам принтер.\n\n", size / MB, t.size / MB)
                + (when.isEmpty() ? "Он" : "Примерно в " + when + " он") + " остановится и напишет «завершено». На его экране этого не видно.\n\n" + STOP;
    }

    static String brief(ToolTimeline t, long size) {
        float z = t.zAt(size);
        return (z > 0 && t.zMax > z ? String.format(Locale.ROOT, "Печать оборвётся на %.0f мм из %.0f", z, t.zMax) : "Печать оборвётся раньше конца")
                + String.format(Locale.ROOT, ": на принтере %.1f МБ из %.1f", size / MB, t.size / MB);
    }

    static String ended(double dur, double total) {
        return "печать шла " + SliceInfo.hms((int) dur) + " вместо " + SliceInfo.hms((int) total) + ": на принтере была обрезанная копия файла. Деталь не закончена, продолжить её нельзя. "
                + "«Повторить» на экране не нажимайте: это тот же кусок.\n\n" + HELP;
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
        private final CopySize size = new CopySize();

        /** Размер копии: 1 — целая, −1 — обрезана, 0 — ещё не знаем. */
        synchronized int copy() { return over || size.known() < 0 ? 0 : whole ? 1 : -1; }
        /** Пора искать размер копии: думать недолго, но не на главном потоке. */
        synchronized boolean due() { return !over && size.due(); }
        void think(Times times) { String f; synchronized (this) { f = file; } size.think(times.of(f)); }

        /** То же предупреждение одной короткой строкой — для главного экрана. */
        synchronized String brief() { return line.isEmpty() ? "" : brief; }
        /** Во сколько оборвётся обрезанная копия, «» — не знаем. */
        synchronized String at() { return copy() < 0 ? at : ""; }
        private String at = "";
        private boolean whole, exact;
        private String brief = "";

        /** Каждый ответ принтера. Возвращает предупреждение («» — всё в порядке). */
        synchronized String step(JSONObject d, Times times, long now) {
            String s = d.optString("status", "").toLowerCase(Locale.ROOT), f = d.optString("printFileName", "");
            if (s.equals("printing") || s.equals("pause") || s.equals("paused") || s.equals("pausing")) {
                double du = d.optDouble("printDuration", 0), q = d.optDouble("printProgress", 0);
                if (f.isEmpty()) return over ? "" : line;
                if (over || !f.equals(file) || du < dur - 120) { file = f; line = end = ""; p0 = 2; dur0 = p = dur = 0; fast = 1; hits = 0; over = whole = exact = false; size.reset(); }      // другая печать
                if (!(du > 0) || du > 30 * 86400.0 || !(q >= 0) || q > 1 || q > 0 && q < 1e-9) return line;      // пока принимает файл, принтер отдаёт мусор
                if (q < p0) { p0 = q; dur0 = du; }
                p = q; dur = Math.max(dur, du); seen = now;
                double sp = d.optDouble("printSpeedAdjust", 100) / 100;
                if (sp > fast && sp < 5) fast = sp;
                if (!whole && !exact && s.equals("printing")) {
                    ToolTimeline t = times.of(f);
                    size.add(q);
                    long b = size.known();
                    if (b >= 0 && t != null) {
                        exact = true;
                        whole = b >= t.size - 64;                    // весь файл на месте: догадки по времени больше не нужны
                        at = when(t, b, q, dur, now);
                        line = whole ? "" : during(t, b, at);
                        brief = CopyCheck.brief(t, b);
                    } else if (line.isEmpty() && t != null && (!t.lines() || size.lost())) {      // точно не узнать — остаётся время
                        double part = part(t, p0, dur0, q, dur, fast);
                        hits = part < 1 ? hits + 1 : 0;
                        if (hits >= 3) { line = during(part); brief = "На принтере обрезанный файл: печать кончится раньше"; }      // три ответа подряд — не случайность
                    }
                }
                else if (exact && !whole) { ToolTimeline t = times.of(f); if (t != null) at = when(t, size.known(), q, dur, now); }      // сменили скорость — сдвинулось и время обрыва
                return line;
            }
            if (s.equals("completed")) {
                over = true;
                if (file.isEmpty() || !f.isEmpty() && !f.equals(file)) return "";
                ToolTimeline t = times.of(file);
                return t != null && !whole && (!line.isEmpty() || early(t, p0, dur0, p, dur, fast)) ? ended(dur, t.total) : "";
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
