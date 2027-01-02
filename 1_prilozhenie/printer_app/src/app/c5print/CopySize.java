package app.c5print;

import java.util.Arrays;

/**
 * Точный размер копии файла на принтере — по ходу печати. Принтер сообщает долю «место в файле ÷ размер ЕГО копии» со всеми знаками
 * (float), а место у него всегда стоит в начале строки (virtual_sdcard.py и firmwareExe прошивки 2.0.2). Копия начинается так же, как
 * наш файл. Поэтому подходит только тот размер S, при котором доля × S каждый раз попадает точно в начало строки нашего файла.
 * Хватает десятка ответов принтера, то есть первых минут печати, с какого бы места ни начали смотреть. Если у принтера другой файл
 * под тем же именем, не подойдёт никакой размер, и мы молчим. Без Android.
 */
final class CopySize {
    /** Столько разных мест нужно, чтобы искать размер; столько раз подряд он должен получиться; после стольких неудач не ищем. */
    private static final int SEE = 8, SURE = 4, TRIES = 80, KEEP = 24;

    private final float[] w = new float[KEEP];     // разные доли, от старых к новым
    private int n, good, tries, print;
    private boolean fresh;
    private long known = -1;

    synchronized void reset() { n = good = tries = 0; known = -1; fresh = false; print++; }

    /** Размер копии, байт (равен размеру нашего файла — копия целая); −1 — ещё не знаем. */
    synchronized long known() { return known; }

    /** Очередной ответ принтера. */
    synchronized void add(double progress) {
        float p = (float) progress;
        if (known >= 0 || !(p > 1e-8f) || p >= 1) return;
        for (int i = 0; i < n; i++) if (w[i] == p) return;
        if (n == KEEP) { for (int i = 0; i < KEEP / 2; i++) w[i] = w[2 * i + 1]; n = KEEP / 2; }      // чем дальше места друг от друга, тем точнее ответ
        w[n++] = p;
        fresh = true;
    }

    /** Есть над чем подумать: новые места есть, а размер ещё не ясен. */
    synchronized boolean due() { return known < 0 && fresh && n >= SEE && tries < TRIES; }

    /** Искали и не нашли: у принтера другой файл или судить не по чему. */
    synchronized boolean lost() { return known < 0 && tries >= TRIES; }

    /** Перебор размеров: на телефоне до полусекунды, звать не на главном потоке. t — наш файл. */
    void think(ToolTimeline t) {
        final float[] s; final int me;
        synchronized (this) { if (t == null || !t.lines() || !due()) return; s = Arrays.copyOf(w, n); me = print; fresh = false; }
        boolean all = fits(t, s, t.size);
        long[] r = all ? null : search(t, s);
        synchronized (this) {
            if (me != print || known >= 0) return;
            if (all) { known = t.size; return; }
            tries++;
            if (r == null) {                                                     // не подходит ничего: самое старое место могло остаться от прошлой печати
                good = 0;
                if (n > 0 && w[0] == s[0]) { System.arraycopy(w, 1, w, 0, n - 1); n--; }
            } else if (r[1] - r[0] > Math.max(64, r[1] / 200)) good = 0;         // ответов несколько, и они далеко друг от друга — смотреть дальше
            else if (++good >= SURE) known = r[0];
        }
    }

    private static boolean fits(ToolTimeline t, float[] s, long size) {
        for (float p : s) if (!hit(t, p, size)) return false;
        return true;
    }

    /** Может ли доля p у файла размером size стоять на начале строки: p — ближайшее к настоящей доле число float, то есть ± полшага. */
    private static boolean hit(ToolTimeline t, float p, long size) {
        double x = (double) p * size, e = (double) Math.ulp(p) * 0.501 * size + 1e-7;
        for (long k = (long) Math.ceil(x - e), b = (long) Math.floor(x + e); k <= b; k++) if (k <= size && t.lineAt(k)) return true;
        return false;
    }

    /** Размеры меньше нашего, которые объясняют все доли: {наименьший, наибольший}; null — таких нет. */
    private static long[] search(ToolTimeline t, float[] s) {
        float p = s[0];
        for (float q : s) p = Math.min(p, q);                                    // у самой ранней доли меньше всего строк для перебора
        final double u = (double) Math.ulp(p) * 0.501;
        long[] r = null;
        for (long at = t.nextLine(0), end = (long) ((double) p * t.size) + 1; at <= end && at < t.size; at = t.nextLine(at)) {
            long a = Math.max(at, (long) Math.ceil(at / (p + u))), b = Math.min(t.size - 1, (long) Math.floor(at / (p - u)));
            for (; a <= b; a++) if (fits(t, s, a)) { if (r == null) r = new long[]{a, a}; r[1] = a; }
        }
        return r;
    }
}
