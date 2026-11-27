package app.c5print;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.util.Locale;

/**
 * «🧠 Умный» режим по файлу печати: сопло греется заранее (за минуту до своей очереди — до своей температуры
 * или вашей с замком 🔒), отработавшее уходит в спячку (нескоро — выключается, скоро — дежурные 150°);
 * долгий кусок одним соплом (> 5 мин) — 130 %, за минуту до смены — средняя скорость; в начале печати —
 * медленный старт (60 %, стол 85°, сопло в очереди — 245°) на 30 минут с отсчётом.
 */
final class SmartPrint {
    private SmartPrint() { }

    static final int LEAD = 60, STANDBY = 150, FAST = 130, MID = 100, SLOW = 60, FAST_AFTER = 300, START_MIN = 30, START_BED = 85, START_NOZZLE = 245;

    private static volatile ToolTimeline tl;
    private static volatile String key = "";
    private static volatile boolean building;
    private static final long[] sentAt = new long[6], fileHotUntil = new long[4];
    private static final int[] lastSent = {-1, -1, -1, -1};
    private static long speedAt;
    static volatile String status = "";

    /** Копия печатаемого файла на телефоне: отправленная приложением или нарезанная в нём. */
    static File printedFile(Context c, SharedPreferences prefs, String fn) {
        if (fn.isEmpty()) return null;
        String local = prefs.getString("printFileLocal", "");
        File a = new File(c.getFilesDir(), "printfile.bin");
        if (a.exists() && (fn.equalsIgnoreCase(local) || SliceInfo.safeName(local).equalsIgnoreCase(fn))) return a;
        File b = new File(c.getFilesDir(), "lastprint.gcode");
        if (b.exists() && fn.equalsIgnoreCase(prefs.getString("lastPrintName", ""))) return b;
        File d = new File(new File(c.getFilesDir(), "sliced"), fn);
        return d.exists() ? d : null;
    }

    /** Смены сопел для текущей печати (строится в фоне один раз на файл); null — ещё нет. */
    static ToolTimeline timeline(Context c, SharedPreferences prefs, String fn) {
        File f = printedFile(c, prefs, fn);
        if (f == null) return null;
        String k = fn + ":" + f.getPath() + ":" + f.length();
        if (k.equals(key)) return tl;
        if (!building) {
            building = true;
            new Thread(() -> { try { tl = ToolTimeline.build(f); key = k; } catch (Throwable ignored) { } finally { building = false; } }).start();
        }
        return null;
    }

    /** Сопло файла (с нуля) → слот принтера (с единицы), по привязке, с которой печать запускали. */
    static int slotOf(SharedPreferences prefs, int tool) {
        try {
            JSONArray m = new JSONArray(prefs.getString("printMaps", "[]"));
            for (int i = 0; i < m.length(); i++) if (m.getJSONObject(i).optInt("toolId") == tool) return m.getJSONObject(i).optInt("slotId");
        } catch (Exception ignored) { }
        return tool + 1;
    }

    /** Шаг умного режима (в фоне, раз в 1,5–4 с). */
    static void step(Context c, SharedPreferences prefs, JSONObject d, boolean active, FfClient cl) {
        if (!"smart".equals(prefs.getString("speedMode", "")) || !active) { status = ""; return; }
        String fn = d.optString("printFileName", "");
        ToolTimeline t = timeline(c, prefs, fn);
        if (t == null) { status = "🧠 Умный: жду файл печати на телефоне (отправленный или нарезанный в приложении)"; return; }
        double dur = d.optDouble("printDuration", 0), p = d.optDouble("printProgress", 0);
        ToolTimeline.Now n = t.now(p, dur);
        long now = System.currentTimeMillis();
        boolean start = dur < START_MIN * 60;
        JSONArray ntt = d.optJSONArray("nozzleTargetTemps");
        int[] want = {-200, -200, -200, -200};
        StringBuilder st = new StringBuilder("🧠 ");
        for (int tool = 0; tool < 4; tool++) {
            if (t.temp[tool] <= 0 && n.toUse[tool] < 0 && n.active != tool) continue;      // сопло в этой печати не участвует
            int slot = slotOf(prefs, tool), nz = slot - 1;
            if (nz < 0 || nz > 3) continue;
            int hold = TempHold.get(prefs, nz);
            int work = hold > 0 ? hold : start ? Math.max(START_NOZZLE, t.temp[tool]) : t.temp[tool] > 0 ? t.temp[tool] : 235;
            int cur = ntt == null ? 0 : (int) Math.round(ntt.optDouble(nz, 0));
            if (cur >= 170 && cur != lastSent[nz] && lastSent[nz] >= 0 && cur != STANDBY) fileHotUntil[nz] = now + 60000;   // файл сам нагрел — значит, оно нужно
            int target;
            if (n.active == tool) target = work;                                      // печатает — рабочая
            else if (n.toUse[tool] >= 0 && n.toUse[tool] <= LEAD + (cur < STANDBY ? 20 : 0)) {
                target = work;                                                        // скоро в работу — греть заранее
                st.append("с").append(nz + 1).append(" греется → ").append(work).append("° · ");
            } else if (now < fileHotUntil[nz] || n.sinceChange < 20) {
                target = cur;                                                         // только что сменили или файл просит — не трогаем
            } else if (n.toUse[tool] >= 0) {
                target = n.toUse[tool] > 300 ? 0 : STANDBY;                           // спячка: нескоро — выкл, скоро — дежурные
                st.append("с").append(nz + 1).append(target == 0 ? " спит" : " 150°").append(" (").append(ToolTimeline.shortText(n.toUse[tool] / 60)).append(") · ");
            } else target = 0;                                                        // больше не нужно
            if (Math.abs(cur - target) >= 2 && now - sentAt[nz] > 5000) { want[nz] = target; sentAt[nz] = now; lastSent[nz] = target; }
            else if (lastSent[nz] < 0) lastSent[nz] = cur;
        }
        int bed = -200;
        if (start && TempHold.get(prefs, 4) <= 0) {
            int bt = (int) Math.round(d.optDouble("platTargetTemp", 0));
            if (bt > 0 && bt != START_BED && now - sentAt[4] > 5000) { bed = START_BED; sentAt[4] = now; }
        }
        boolean send = bed != -200;
        for (int w : want) send |= w != -200;
        if (send) try { cl.temperature(want, bed, -200); } catch (Throwable ignored) { }
        // скорость
        int speed;
        if (start) { speed = SLOW; st.append(String.format(Locale.ROOT, "медленный старт: ещё %d мин до средней", (int) Math.ceil((START_MIN * 60 - dur) / 60))); }
        else if (n.toChange > FAST_AFTER) { speed = FAST; st.append("130 % — до смены ").append(ToolTimeline.shortText(n.toChange / 60)); }
        else if (n.toChange <= 60) { speed = MID; st.append("смена сопла скоро — 100 %"); }
        else { speed = MID; st.append("до смены ").append(ToolTimeline.shortText(n.toChange / 60)); }
        int curSpeed = (int) Math.round(d.optDouble("printSpeedAdjust", 100));
        if (curSpeed != speed && now - speedAt > 5000 && d.optDouble("printDuration", 0) > 0) { speedAt = now; try { cl.speed(speed); } catch (Throwable ignored) { } }
        status = st.toString();
    }
}
