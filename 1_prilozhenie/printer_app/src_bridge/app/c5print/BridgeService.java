package app.c5print;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.List;
import java.util.Locale;

/**
 * Мост: устройство дома в Wi-Fi рядом с принтером держит связь с вашим Telegram-ботом.
 * Из любого места: статус, фото с камеры, пауза, стоп, свет, нагрев, файлы, планы печати.
 * Сам присылает: начало, паузу, ошибку и конец печати. Принимает команды только из вашего чата (привязка по коду).
 */
public class BridgeService extends Service {
    static final String ACT_STOP = "app.c5print.BRIDGE_STOP";
    private static final String CH = "bridge";
    static volatile boolean running;
    static volatile String lastError = "";
    private volatile boolean alive;
    private SharedPreferences prefs;
    private PowerManager.WakeLock wl;
    private WifiManager.WifiLock wifi;
    private final List<String> files = new ArrayList<>();

    static void start(Context c) {
        Intent i = new Intent(c, BridgeService.class);
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
    }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        prefs = getSharedPreferences("printer", MODE_PRIVATE);
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(new NotificationChannel(CH, "Мост в Telegram", NotificationManager.IMPORTANCE_MIN));
        Intent open = new Intent(this, MainActivity.class);
        Notification n = (Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this))
                .setSmallIcon(android.R.drawable.stat_sys_upload_done).setContentTitle("Мост к принтеру включён")
                .setContentText("Управление через Telegram. Держите устройство на зарядке и в Wi-Fi.")
                .setContentIntent(PendingIntent.getActivity(this, 50, open, PendingIntent.FLAG_IMMUTABLE)).setOngoing(true).build();
        startForeground(60, n);
        if (intent != null && ACT_STOP.equals(intent.getAction())) { shutdown(); return START_NOT_STICKY; }
        if (!alive) {
            alive = running = true;
            wl = ((PowerManager) getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "c5print:bridge");
            wl.acquire();
            wifi = ((WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE)).createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "c5print:bridge");
            wifi.acquire();
            new Thread(this::pollTelegram, "tg").start();
            new Thread(this::monitor, "monitor").start();
        }
        return START_STICKY;
    }

    private void shutdown() {
        alive = running = false;
        try { if (wl != null && wl.isHeld()) wl.release(); } catch (Throwable ignored) { }
        try { if (wifi != null && wifi.isHeld()) wifi.release(); } catch (Throwable ignored) { }
        stopForeground(true);
        stopSelf();
    }

    @Override public void onDestroy() { alive = running = false; super.onDestroy(); }

    private FfClient client() {
        return new FfClient(prefs.getString("ip", Defaults.IP), prefs.getString("sn", Defaults.SERIAL), prefs.getString("code", ""));
    }

    private Telegram tg() { return new Telegram(prefs.getString("tgToken", "")); }

    // ------------------------------------------------------------------ команды из Telegram
    private void pollTelegram() {
        long offset = prefs.getLong("tgOffset", 0);
        while (alive) {
            try {
                JSONArray u = tg().updates(offset, 25);
                lastError = "";
                for (int i = 0; u != null && i < u.length(); i++) {
                    JSONObject up = u.getJSONObject(i);
                    offset = up.getLong("update_id") + 1;
                    prefs.edit().putLong("tgOffset", offset).apply();
                    try { handle(up); } catch (Throwable e) { reply(FfClient.explain(e)); }
                }
            } catch (Throwable e) {
                lastError = String.valueOf(e.getMessage());
                sleep(15000);
            }
        }
    }

    private void handle(JSONObject up) throws Exception {
        long chat = prefs.getLong("tgChat", 0);
        JSONObject msg = up.optJSONObject("message");
        JSONObject cb = up.optJSONObject("callback_query");
        long from = msg != null ? msg.getJSONObject("chat").getLong("id") : cb.getJSONObject("message").getJSONObject("chat").getLong("id");
        if (chat == 0) {                                                       // привязка: первый, кто пришлёт код из приложения
            String text = msg == null ? "" : msg.optString("text", "");
            if (!prefs.getString("tgCode", "").isEmpty() && text.contains(prefs.getString("tgCode", "x"))) {
                prefs.edit().putLong("tgChat", from).apply();
                tg().send(from, "✅ Готово: этот чат управляет принтером Creator 5 Pro.", null);
                menu(from);
            } else tg().send(from, "Пришлите код привязки из приложения «Печать C5» (Ещё → Мост).", null);
            return;
        }
        if (from != chat) return;                                              // чужие чаты молча игнорируем
        if (msg != null) {
            String t = msg.optString("text", "").trim().toLowerCase(Locale.ROOT);
            if (t.startsWith("/status") || t.equals("статус")) status(chat);
            else if (t.startsWith("/photo") || t.equals("фото")) photo(chat);
            else menu(chat);
            return;
        }
        String data = cb.optString("data");
        String id = cb.optString("id");
        String ans = "";
        FfClient c = client();
        if (data.equals("menu")) menu(chat);
        else if (data.equals("status")) status(chat);
        else if (data.equals("photo")) photo(chat);
        else if (data.equals("pause")) { prefs.edit().putLong("pauseAsked", System.currentTimeMillis()).apply(); c.job("pause"); ans = "Пауза отправлена"; }
        else if (data.equals("resume")) { c.job("continue"); ans = "Продолжаю"; }
        else if (data.equals("stop")) tg().send(chat, "Остановить печать? Продолжить её будет нельзя.",
                Telegram.keyboard(new String[][][]{{{"Да, остановить", "stop_yes"}, {"Нет", "menu"}}}));
        else if (data.equals("agent_fix") || data.equals("agent_keep") || data.equals("audio")) {
            String a = data.equals("agent_fix") ? WatchService.ACT_AGENT_FIX : data.equals("agent_keep") ? WatchService.ACT_AGENT_KEEP : WatchService.ACT_AUDIO;
            Intent i = new Intent(this, WatchService.class).setAction(a);
            if (android.os.Build.VERSION.SDK_INT >= 26) startForegroundService(i); else startService(i);
            ans = data.equals("agent_fix") ? "Исправляю" : data.equals("agent_keep") ? "Продолжаю как есть" : "Пишу звук 30 с";
        }
        else if (data.equals("stop_yes")) { c.job("cancel"); ans = "Печать остановлена"; reply("⏹ Печать остановлена."); }
        else if (data.equals("light")) { JSONObject d = c.detail(); c.light(!"open".equals(d.optString("lightStatus"))); ans = "Свет переключён"; }
        else if (data.equals("heat")) {
            String[][] row1 = new String[3][], row2 = new String[3][];
            for (int k = 0; k < 6; k++) (k < 3 ? row1 : row2)[k % 3] = new String[]{Materials.NAMES[k] + " " + Materials.NOZZLE[k] + "°/" + Materials.BED[k] + "°", "heat:" + k};
            tg().send(chat, "🔥 Нагреть под материал (сопло/стол):", Telegram.keyboard(new String[][][]{row1, row2, {{"❄️ Остудить всё", "cool"}}}));
        } else if (data.startsWith("heat:")) {
            int k = Integer.parseInt(data.substring(5));
            int noz = nozzleFor(c.detail(), Materials.NAMES[k]);
            int[] n = {-200, -200, -200, -200};
            n[noz] = Materials.NOZZLE[k];
            c.temperature(n, Materials.BED[k], -200);
            ans = "Греется";
            reply(String.format(Locale.ROOT, "🔥 Грею под %s: сопло %d → %d°, стол → %d°.", Materials.NAMES[k], noz + 1, Materials.NOZZLE[k], Materials.BED[k]));
        } else if (data.equals("cool")) { c.temperature(new int[]{0, 0, 0, 0}, 0, 0); ans = "Остужаю"; reply("❄️ Нагрев выключен."); }
        else if (data.equals("files")) files(chat, c);
        else if (data.startsWith("file:")) {
            int k = Integer.parseInt(data.substring(5));
            if (k < files.size()) tg().send(chat, "📄 " + Telegram.esc(files.get(k)) + "\nКогда печатать?",
                    Telegram.keyboard(new String[][][]{{{"Сейчас (через 5 мин)", "plan:" + k + ":0"}, {"Через 30 мин", "plan:" + k + ":30"}},
                            {{"Через 1 ч", "plan:" + k + ":60"}, {"Через 2 ч", "plan:" + k + ":120"}}, {{"Завтра в 8:00", "plan:" + k + ":t8"}}}));
        } else if (data.startsWith("plan:")) {
            String[] a = data.split(":");
            int k = Integer.parseInt(a[1]);
            long at;
            if (a[2].equals("t8")) {
                Calendar cal = Calendar.getInstance();
                cal.add(Calendar.DAY_OF_YEAR, 1);
                cal.set(Calendar.HOUR_OF_DAY, 8); cal.set(Calendar.MINUTE, 0); cal.set(Calendar.SECOND, 0);
                at = cal.getTimeInMillis();
            } else at = System.currentTimeMillis() + Long.parseLong(a[2]) * 60000L;
            if (k < files.size()) {
                Plans.add(this, at, files.get(k), "", files.get(k), prefs.getBoolean("lev", true), false);
                reply("⏰ Запланировано на " + String.format(Locale.ROOT, "%tH:%<tM", at) + ": " + Telegram.esc(files.get(k))
                        + "\nЗа 5 минут пришлю напоминание с кнопкой «Отменить».");
            }
        } else if (data.equals("plans")) plans(chat);
        else if (data.startsWith("plan_cancel:")) {
            String pid = data.substring(12);
            if (Plans.get(this, pid) != null) { Plans.remove(this, pid); reply("Отменено."); }
            PlanService.cancel(this, pid);
            ans = "Отменено";
        } else if (data.startsWith("plan_now:")) { PlanService.now(this, data.substring(9)); ans = "Начинаю"; }
        tg().answer(id, ans);
    }

    private static int nozzleFor(JSONObject d, String material) {
        JSONObject ms = d.optJSONObject("matlStationInfo");
        JSONArray a = ms == null ? null : ms.optJSONArray("slotInfos");
        if (a != null) for (int i = 0; i < a.length(); i++) {
            JSONObject s = a.optJSONObject(i);
            if (s != null && s.optBoolean("hasFilament") && s.optString("materialName").toUpperCase(Locale.ROOT).startsWith(material)) {
                Integer id = FfClient.asInt(s.opt("slotId"));
                return Math.max(0, Math.min(3, (id == null ? i + 1 : id) - 1));
            }
        }
        return 0;
    }

    private void reply(String html) {
        long chat = prefs.getLong("tgChat", 0);
        if (chat != 0) try { tg().send(chat, html, null); } catch (Throwable ignored) { }
    }

    private void menu(long chat) throws Exception {
        tg().send(chat, "🖨 <b>Creator 5 Pro</b> — что сделать?", Telegram.keyboard(new String[][][]{
                {{"📊 Статус", "status"}, {"📷 Фото", "photo"}},
                {{"⏸ Пауза", "pause"}, {"▶️ Продолжить", "resume"}, {"⏹ Стоп", "stop"}},
                {{"🔥 Нагрев", "heat"}, {"💡 Свет", "light"}},
                {{"🗂 Файлы и печать", "files"}, {"⏰ Планы", "plans"}}}));
    }

    static String statusText(JSONObject d) {
        StringBuilder s = new StringBuilder("<b>").append(Telegram.esc(MainActivity.stateRu(d))).append("</b>");
        String f = d.optString("printFileName", "");
        if (!f.isEmpty()) s.append("\n📄 ").append(Telegram.esc(f));
        double p = d.optDouble("printProgress", 0);
        int dur = (int) d.optDouble("printDuration", 0);
        if (WatchService.active(d.optString("status", "").toLowerCase(Locale.ROOT)) && dur > 0 && p >= 0 && p <= 1) {
            s.append(String.format(Locale.ROOT, "\n▶️ %.0f%% · слой %d из %d · идёт %s", p * 100, d.optInt("printLayer"), d.optInt("targetPrintLayer"), SliceInfo.hms(dur)));
            if (p >= 0.02) s.append(" · осталось ≈ ").append(SliceInfo.hms((int) (dur * (1 - p) / p)));
            s.append(" · скорость ").append(Math.round(d.optDouble("printSpeedAdjust", 100))).append('%');
        }
        JSONArray nt = d.optJSONArray("nozzleTemps"), ntt = d.optJSONArray("nozzleTargetTemps");
        s.append("\n🌡 ");
        if (nt != null) for (int i = 0; i < nt.length(); i++) {
            int t = (int) Math.round(nt.optDouble(i)), tt = ntt == null ? 0 : (int) Math.round(ntt.optDouble(i));
            s.append("с").append(i + 1).append(' ').append(t).append(tt > 0 ? "→" + tt : "").append("°  ");
        }
        s.append("стол ").append(Math.round(d.optDouble("platTemp"))).append(d.optDouble("platTargetTemp") > 0 ? "→" + Math.round(d.optDouble("platTargetTemp")) : "").append('°');
        if (!d.optString("errorCode", "").isEmpty()) s.append("\n⚠️ Ошибка принтера: ").append(Telegram.esc(d.optString("errorCode")));
        return s.toString();
    }

    private void status(long chat) throws Exception {
        tg().send(chat, statusText(client().detail()), Telegram.keyboard(new String[][][]{{{"📷 Фото", "photo"}, {"🔄 Обновить", "status"}, {"☰ Меню", "menu"}}}));
    }

    private void photo(long chat) throws Exception {
        JSONObject d = client().detail();
        String u = d.optString("cameraStreamUrl", "");
        if (u.isEmpty()) u = "http://" + prefs.getString("ip", Defaults.IP).trim() + ":8080/?action=stream";
        byte[] j = CameraHub.grab(u, 8000);
        if (j == null) { tg().send(chat, "Камера не дала кадр (её может смотреть другое приложение).", null); return; }
        tg().photo(chat, j, statusText(d), Telegram.keyboard(new String[][][]{{{"📷 Ещё", "photo"}, {"⏸ Пауза", "pause"}, {"⏹ Стоп", "stop"}}}));
    }

    private void files(long chat, FfClient c) throws Exception {
        JSONArray names = c.gcodeList().optJSONArray("gcodeList");
        files.clear();
        if (names != null) for (int i = 0; i < names.length() && files.size() < 20; i++) {
            Object o = names.opt(i);
            files.add(o instanceof JSONObject ? ((JSONObject) o).optString("gcodeFileName") : String.valueOf(o));
        }
        if (files.isEmpty()) { tg().send(chat, "На принтере нет файлов. Отправьте файл из приложения дома — потом его можно запускать отсюда.", null); return; }
        String[][][] rows = new String[files.size()][][];
        for (int i = 0; i < files.size(); i++) {
            String n = files.get(i);
            rows[i] = new String[][]{{n.length() > 40 ? n.substring(0, 39) + "…" : n, "file:" + i}};
        }
        tg().send(chat, "🗂 Файлы на принтере (последние 20). Выберите, что печатать:", Telegram.keyboard(rows));
    }

    private void plans(long chat) throws Exception {
        List<JSONObject> l = Plans.list(this);
        if (l.isEmpty()) { tg().send(chat, "Планов нет. Добавить: 🗂 Файлы и печать.", null); return; }
        String[][][] rows = new String[l.size()][][];
        StringBuilder s = new StringBuilder("⏰ <b>Планы печати</b>");
        for (int i = 0; i < l.size(); i++) {
            JSONObject p = l.get(i);
            s.append(String.format(Locale.ROOT, "\n%td.%<tm %<tH:%<tM — ", p.optLong("at"))).append(Telegram.esc(p.optString("name")));
            rows[i] = new String[][]{{"Отменить: " + String.format(Locale.ROOT, "%tH:%<tM", p.optLong("at")), "plan_cancel:" + p.optString("id")}};
        }
        tg().send(chat, s.toString(), Telegram.keyboard(rows));
    }

    // ------------------------------------------------------------------ события принтера → Telegram
    private void monitor() {
        String prev = "";
        String prevErr = "";
        while (alive) {
            try {
                if (prefs.getLong("tgChat", 0) != 0) {
                    JSONObject d = client().detail();
                    String st = d.optString("status", "").toLowerCase(Locale.ROOT);
                    String err = d.optString("errorCode", "");
                    String file = d.optString("printFileName", "");
                    if (!prev.isEmpty() && !st.equals(prev)) {
                        if (st.equals("printing") && !prev.equals("pause") && !prev.equals("pausing"))
                            Bridge.say(this, "▶️ <b>Печать началась</b>\n" + Telegram.esc(file), null);
                        else if (st.equals("pause") && System.currentTimeMillis() - prefs.getLong("pauseAsked", 0) > 180000)
                            Bridge.say(this, "⏸ <b>Принтер сам поставил паузу</b>\n" + Telegram.esc(file) + "\nВозможно, кончился пластик или открыта дверца.",
                                    Telegram.keyboard(new String[][][]{{{"▶️ Продолжить", "resume"}, {"⏹ Стоп", "stop"}, {"📷 Фото", "photo"}}}));
                        else if (st.equals("completed")) {
                            String u = d.optString("cameraStreamUrl", "");
                            byte[] j = u.isEmpty() ? null : CameraHub.grab(u, 6000);
                            if (j != null) Bridge.photo(this, j, "✅ <b>Печать завершена</b>\n" + Telegram.esc(file));
                            else Bridge.say(this, "✅ <b>Печать завершена</b>\n" + Telegram.esc(file), null);
                        } else if (st.startsWith("cancel")) Bridge.say(this, "⏹ Печать отменена\n" + Telegram.esc(file), null);
                    }
                    if (!err.isEmpty() && !err.equals(prevErr))
                        Bridge.say(this, "⚠️ <b>Ошибка принтера " + Telegram.esc(err) + "</b>\n" + Telegram.esc(file),
                                Telegram.keyboard(new String[][][]{{{"📷 Фото", "photo"}, {"⏹ Стоп", "stop"}}}));
                    prev = st;
                    prevErr = err;
                }
            } catch (Throwable ignored) { }
            sleep(10000);
        }
    }

    private static void sleep(long ms) { try { Thread.sleep(ms); } catch (InterruptedException ignored) { } }
}
