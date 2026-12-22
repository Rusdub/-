package app.c5print;

/**
 * Какое сопло печатает и где оно. Принтер не сообщает ни номер рабочего сопла, ни его координаты, поэтому:
 * место — по слою от принтера и файлу печати, а номер сверяется с температурами: холодное сопло печатать не может,
 * а в ожидании файлы держат сопло заметно прохладнее рабочего. Без Android.
 */
final class HeadNow {
    int slot = -1;                                            // рабочий слот 0…3; −1 — неизвестно
    int seg = -1;                                             // номер нити в прочитанном файле; −1 — место неизвестно
    boolean byHeat;                                           // файл говорил другое — поправлено по температуре

    static boolean cold(double cur, double tg) { return cur < 165 || (tg > 0 && cur < tg - 25); }

    /** seg0 — нить по времени; tool/lay — сопло и слой каждой нити (null — файла нет); slotNo — сопло файла → слот (с единицы). */
    static HeadNow of(double[] cur, double[] tg, int seg0, byte[] tool, int[] lay, int[] slotNo) {
        HeadNow h = new HeadNow(); int top = -1; double a = 0, b = 0;
        for (int i = 0; i < 4; i++) if (!cold(cur[i], tg[i]) && tg[i] >= 165) { if (tg[i] > a) { b = a; a = tg[i]; top = i; } else b = Math.max(b, tg[i]); }
        int heat = top >= 0 && a - b >= 12 ? top : -1, file = -1;
        if (tool != null && tool.length > 0 && seg0 >= 0) { h.seg = Math.min(seg0, tool.length - 1); file = slot(slotNo, tool[h.seg]); }
        if (file >= 0 && !cold(cur[file], tg[file]) && (heat < 0 || heat == file)) { h.slot = file; return h; }
        if (heat >= 0) h.slot = heat;
        else if (h.seg >= 0) {                                 // рабочее по файлу холодное, явного горячего нет — ближайшее горячее из этого слоя
            int q = near(h.seg, tool, lay, i -> !cold(cur[i], tg[i]), slotNo); h.slot = q >= 0 ? slot(slotNo, tool[q]) : top;
        } else h.slot = top;
        if (h.slot >= 0 && file >= 0 && h.slot != file) {
            h.byHeat = true; final int want = h.slot; int q = near(h.seg, tool, lay, i -> i == want, slotNo); if (q >= 0) h.seg = q;
        }
        return h;
    }

    interface Ok { boolean on(int slot); }
    static int slot(int[] slotNo, int tool) { int t = Math.max(0, Math.min(3, tool)), s = slotNo == null ? t : slotNo[t] - 1; return s >= 0 && s < 4 ? s : t; }

    /** Ближайшая нить нужного сопла не дальше одного слоя. */
    private static int near(int at, byte[] tool, int[] lay, Ok ok, int[] slotNo) {
        for (int d = 0; d < tool.length; d++) {
            int lo = at - d, hi = at + d; boolean l = lo >= 0 && lay[lo] >= lay[at] - 1, r = hi < tool.length && lay[hi] <= lay[at] + 1;
            if (!l && !r) return -1;
            if (l && ok.on(slot(slotNo, tool[lo]))) return lo;
            if (r && ok.on(slot(slotNo, tool[hi]))) return hi;
        }
        return -1;
    }
}
