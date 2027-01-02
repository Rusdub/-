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

    /** Настройки умного режима: ключ, значение по умолчанию (меняются в окне «⚙ Умный режим»). */
    static final String[][] DEF = {
            {"sm_heat", "1"}, {"sm_lead", "60"},                                  // подогрев заранее: включён, за сколько секунд
            {"sm_sleep", "1"}, {"sm_standby", "150"}, {"sm_off", "5"},            // спячка: дежурная температура, выключать если нужно позже чем через N мин
            {"sm_boost", "1"}, {"sm_fast", "130"}, {"sm_on", "2"}, {"sm_need", "5"}, {"sm_down", "2"}, {"sm_mid", "100"},   // ускорение
            {"sm_start", "1"}, {"sm_startMin", "30"}, {"sm_slow", "60"}, {"sm_bed", "85"}, {"sm_nozzle", "245"},   // медленный старт
            {"sm_workOn", "1"}, {"sm_work", "245"},                               // сопла при печати и после спячки — эта температура
            {"sm_bedOn", "1"}, {"sm_bedAll", "85"}};                              // стол весь процесс

    static int v(SharedPreferences p, String k) {
        for (String[] d : DEF) if (d[0].equals(k)) return p.getInt(k, Integer.parseInt(d[1]));
        return p.getInt(k, 0);
    }

    static boolean on(SharedPreferences p, String k) { return v(p, k) != 0; }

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
        String k = fn + ":" + f.getPath() + ":" + f.length() + ":" + f.lastModified();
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

    static boolean curSpeedIs(JSONObject d, int s) { return Math.round(d.optDouble("printSpeedAdjust", 100)) == s; }

    /** Шаг умного режима (в фоне, раз в 1,5–4 с). */
    static void step(Context c, SharedPreferences prefs, JSONObject d, boolean active, FfClient cl) {
        if (!"smart".equals(prefs.getString("speedMode", "")) || !active) { status = ""; return; }
        String fn = d.optString("printFileName", "");
        ToolTimeline t = timeline(c, prefs, fn);
        if (t == null) { status = "🧠 Умный: жду файл печати на телефоне (отправленный или нарезанный в приложении)"; return; }
        double dur = d.optDouble("printDuration", 0), p = d.optDouble("printProgress", 0);
        ToolTimeline.Now n = t.now(p, dur);
        long now = System.currentTimeMillis();
        int LEAD = v(prefs, "sm_lead"), STANDBY = v(prefs, "sm_standby"), START_BED = v(prefs, "sm_bed"), START_NOZZLE = v(prefs, "sm_nozzle");
        boolean heat = on(prefs, "sm_heat"), sleep = on(prefs, "sm_sleep");
        boolean start = on(prefs, "sm_start") && dur < v(prefs, "sm_startMin") * 60;
        JSONArray ntt = d.optJSONArray("nozzleTargetTemps");
        int[] want = {-200, -200, -200, -200};
        StringBuilder st = new StringBuilder("🧠 ");
        for (int tool = 0; tool < 4; tool++) {
            if (t.temp[tool] <= 0 && n.toUse[tool] < 0 && n.active != tool) continue;      // сопло в этой печати не участвует
            int slot = slotOf(prefs, tool), nz = slot - 1;
            if (nz < 0 || nz > 3) continue;
            int hold = TempHold.get(prefs, nz);
            boolean fixed = on(prefs, "sm_workOn");
            int work = hold > 0 ? hold : fixed ? v(prefs, "sm_work") : start ? Math.max(START_NOZZLE, t.temp[tool]) : t.temp[tool] > 0 ? t.temp[tool] : 235;
            int cur = ntt == null ? 0 : (int) Math.round(ntt.optDouble(nz, 0));
            if (cur >= 170 && cur != lastSent[nz] && lastSent[nz] >= 0 && cur != STANDBY) fileHotUntil[nz] = now + 60000;   // файл сам нагрел — значит, оно нужно
            int target;
            if (n.active == tool) target = hold > 0 || start || fixed ? work : cur;   // печатает — ваша рабочая (иначе — как в файле)
            else if (heat && n.toUse[tool] >= 0 && n.toUse[tool] <= LEAD + (cur < STANDBY ? 20 : 0)) {
                target = work;                                                        // скоро в работу — греть заранее
                st.append("с").append(nz + 1).append(" греется → ").append(work).append("° · ");
            } else if (now < fileHotUntil[nz] || n.sinceChange < 20) {
                target = cur;                                                         // только что сменили или файл просит — не трогаем
            } else if (!sleep) {
                target = cur;
            } else if (n.toUse[tool] >= 0) {
                target = n.toUse[tool] > v(prefs, "sm_off") * 60 ? 0 : STANDBY;                           // спячка: нескоро — выкл, скоро — дежурные
                st.append("с").append(nz + 1).append(target == 0 ? " спит" : " 150°").append(" (").append(ToolTimeline.shortText(n.toUse[tool] / 60)).append(") · ");
            } else target = sleep ? 0 : cur;                                          // больше не нужно
            if (Math.abs(cur - target) >= 2 && now - sentAt[nz] > 5000) { want[nz] = target; sentAt[nz] = now; lastSent[nz] = target; }
            else if (lastSent[nz] < 0) lastSent[nz] = cur;
        }
        int bed = -200;
        int bedWant = TempHold.get(prefs, 4) > 0 ? 0 : on(prefs, "sm_bedOn") ? v(prefs, "sm_bedAll") : start ? START_BED : 0;   // стол: весь процесс или только старт
        if (bedWant > 0) {
            int bt = (int) Math.round(d.optDouble("platTargetTemp", 0));
            if (bt > 0 && bt != bedWant && now - sentAt[4] > 5000) { bed = bedWant; sentAt[4] = now; }
        }
        boolean send = bed != -200;
        for (int w : want) send |= w != -200;
        if (send) try { cl.temperature(want, bed, -200); } catch (Throwable ignored) { }
        // скорость
        int speed = -1, FAST = v(prefs, "sm_fast"), MID = v(prefs, "sm_mid");
        if (start) { speed = v(prefs, "sm_slow"); st.append(String.format(Locale.ROOT, "медленный старт %d %%: ещё %d мин до средней", speed, (int) Math.ceil((v(prefs, "sm_startMin") * 60 - dur) / 60))); }
        else if (on(prefs, "sm_boost")) {
            boolean longRun = n.sinceChange >= v(prefs, "sm_on") * 60, enough = n.toChange > v(prefs, "sm_need") * 60, soon = n.toChange <= v(prefs, "sm_down") * 60;
            if (longRun && enough) { speed = FAST; st.append(FAST).append(" % — до смены ").append(ToolTimeline.shortText(n.toChange / 60)); }
            else if (soon) { speed = MID; st.append("смена через ").append(ToolTimeline.shortText(n.toChange / 60)).append(" — ").append(MID).append(" %"); }
            else if (curSpeedIs(d, FAST) && !soon) { speed = FAST; st.append(FAST).append(" % — до смены ").append(ToolTimeline.shortText(n.toChange / 60)); }   // уже разогнались — держим до «скоро смена»
            else { speed = MID; st.append(longRun ? "до смены " + ToolTimeline.shortText(n.toChange / 60) + " — мало для разгона" : "сопло только начало — разгон через " + ToolTimeline.shortText(Math.max(0, v(prefs, "sm_on") * 60 - n.sinceChange) / 60)); }
        } else st.append("до смены ").append(ToolTimeline.shortText(n.toChange / 60));
        int curSpeed = (int) Math.round(d.optDouble("printSpeedAdjust", 100));
        if (speed > 0 && curSpeed != speed && prefs.getInt("critEnd", -1) < 0 && now - speedAt > 5000 && d.optDouble("printDuration", 0) > 0) { speedAt = now; try { cl.speed(speed); } catch (Throwable ignored) { } }
        status = st.toString();
    }
}
