package app.c5print;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.PrintStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.List;
import java.util.Locale;
import java.util.Random;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/**
 * «Печать C5 Мост» для ноутбука (Windows): Telegram, слежение за печатью, ИИ-агент с самостоятельным исправлением,
 * звук с доп. камеры. Настраивается с телефона по Wi-Fi: телефон находит ноутбук и присылает все настройки,
 * а после каждой нарезки — стол (модели, цвета, образцы) и файл печати. Запуск: java -jar most.jar <папка данных>.
 */
public final class DeskBridge {
    static final int PORT = 18089;
    static final String VERSION = "4.7";
    static File data, app;
    static JSONObject cfg = new JSONObject();
    static String pairCode;
    static volatile String statusLine = "запуск…";
    static volatile long lastPrinterOk;
    static volatile boolean fixing;

    public static void main(String[] a) throws Exception {
        data = new File(a.length > 0 ? a[0] : "data");
        app = new File(a.length > 1 ? a[1] : ".");
        data.mkdirs();
        System.setOut(new PrintStream(new FileOutputStream(new File(data, "most.log"), true), true, "UTF-8"));
        load();
        pairCode = String.format(Locale.ROOT, "%04d", new Random().nextInt(10000));
        Files.write(new File(data, "pair.txt").toPath(), pairCode.getBytes(StandardCharsets.UTF_8));
        log("Мост " + VERSION + " запущен. Код для телефона: " + pairCode);
        server();
        new Thread(DeskBridge::telegramLoop, "tg").start();
        new Thread(DeskBridge::watchLoop, "watch").start();
        while (true) {                                                       // строка состояния для окна моста
            Files.write(new File(data, "status.txt").toPath(), (statusLine + "\n" + (paired() ? "настроен с телефона" : "ждёт настройки с телефона, код " + pairCode)
                    + "\nTelegram: " + (cfg.optLong("tgChat", 0) != 0 ? "подключён" : cfg.optString("tgToken").isEmpty() ? "не настроен" : "напишите боту код " + tgCode())).getBytes(StandardCharsets.UTF_8));
            Thread.sleep(3000);
        }
    }

    // ------------------------------------------------------------------ настройки
    static synchronized void load() {
        try { cfg = new JSONObject(new String(Files.readAllBytes(new File(data, "config.json").toPath()), StandardCharsets.UTF_8)); } catch (Exception e) { cfg = new JSONObject(); }
    }

    static synchronized void save() {
        try {
            File t = new File(data, "config.json.tmp");
            Files.write(t.toPath(), cfg.toString(1).getBytes(StandardCharsets.UTF_8));
            Files.move(t.toPath(), new File(data, "config.json").toPath(), StandardCopyOption.REPLACE_EXISTING);
        } catch (Exception e) { log("настройки не сохранились: " + e); }
    }

    static synchronized void put(String k, Object v) { try { cfg.put(k, v); } catch (Exception ignored) { } save(); }

    static boolean paired() { return !cfg.optString("token").isEmpty() && !cfg.optString("ip").isEmpty(); }

    static String tgCode() {
        if (cfg.optString("tgCode").isEmpty()) put("tgCode", String.format(Locale.ROOT, "%06d", new Random().nextInt(1000000)));
        return cfg.optString("tgCode");
    }

    static void log(String s) { System.out.println(String.format(Locale.ROOT, "%tF %<tT  ", System.currentTimeMillis()) + s); }

    static FfClient client() { return new FfClient(cfg.optString("ip"), cfg.optString("sn"), cfg.optString("code")); }

    // ------------------------------------------------------------------ связь с телефоном (Wi-Fi)
    static void server() throws Exception {
        HttpServer s = HttpServer.create(new InetSocketAddress(PORT), 0);
        s.createContext("/hello", x -> reply(x, 200, new JSONObject().put("app", "c5most").put("name", host()).put("version", VERSION)
                .put("paired", paired()).put("status", statusLine).toString()));
        s.createContext("/pair", x -> {                                    // настройки с телефона по коду с экрана ноутбука
            try {
                JSONObject in = new JSONObject(new String(body(x), StandardCharsets.UTF_8));
                boolean ok = pairCode.equals(in.optString("pairCode")) || (!cfg.optString("token").isEmpty() && cfg.optString("token").equals(x.getRequestHeaders().getFirst("X-Token")));
                if (!ok) { reply(x, 403, "{\"error\":\"неверный код\"}"); return; }
                JSONObject st = in.getJSONObject("settings");
                for (String k : st.keySet()) cfg.put(k, st.get(k));
                if (cfg.optString("token").isEmpty()) cfg.put("token", Long.toHexString(new Random().nextLong()) + Long.toHexString(System.nanoTime()));
                save();
                log("Настройки получены с телефона.");
                reply(x, 200, new JSONObject().put("token", cfg.getString("token")).put("name", host()).put("tgCode", tgCode()).toString());
            } catch (Exception e) { reply(x, 400, "{\"error\":\"" + e.getMessage() + "\"}"); }
        });
        s.createContext("/scene", x -> {                                    // стол последней нарезки (zip)
            if (!authed(x)) return;
            try {
                File tmp = new File(data, "scene.new");
                Scene.deleteAll(tmp);
                tmp.mkdirs();
                try (ZipInputStream z = new ZipInputStream(x.getRequestBody())) {
                    ZipEntry e;
                    while ((e = z.getNextEntry()) != null) {
                        String n = new File(e.getName()).getName();
                        if (n.isEmpty() || e.isDirectory()) continue;
                        Files.copy(z, new File(tmp, n).toPath(), StandardCopyOption.REPLACE_EXISTING);
                    }
                }
                File dst = new File(data, "scene");
                Scene.deleteAll(dst);
                if (!tmp.renameTo(dst)) throw new java.io.IOException("не переименовалось");
                log("Получен стол: " + Scene.output(dst));
                reply(x, 200, "{}");
            } catch (Exception e) { reply(x, 500, "{\"error\":\"" + e.getMessage() + "\"}"); }
        });
        s.createContext("/lastprint", x -> {                               // файл, который сейчас печатается
            if (!authed(x)) return;
            try {
                String name = java.net.URLDecoder.decode(x.getRequestURI().getRawQuery().replaceFirst("^name=", ""), "UTF-8");
                File t = new File(data, "lastprint.tmp");
                try (InputStream in = x.getRequestBody()) { Files.copy(in, t.toPath(), StandardCopyOption.REPLACE_EXISTING); }
                Files.move(t.toPath(), new File(data, "lastprint.gcode").toPath(), StandardCopyOption.REPLACE_EXISTING);
                put("lastPrintName", name);
                log("Получен файл печати: " + name);
                reply(x, 200, "{}");
            } catch (Exception e) { reply(x, 500, "{\"error\":\"" + e.getMessage() + "\"}"); }
        });
        s.setExecutor(java.util.concurrent.Executors.newFixedThreadPool(3));
        s.start();
    }

    static boolean authed(HttpExchange x) {
        String t = x.getRequestHeaders().getFirst("X-Token");
        if (cfg.optString("token").isEmpty() || !cfg.optString("token").equals(t)) { reply(x, 403, "{\"error\":\"нет доступа\"}"); return false; }
        return true;
    }

    static byte[] body(HttpExchange x) throws java.io.IOException {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        try (InputStream in = x.getRequestBody()) { byte[] b = new byte[65536]; int n; while ((n = in.read(b)) > 0 && bo.size() < 1 << 20) bo.write(b, 0, n); }
        return bo.toByteArray();
    }

    static void reply(HttpExchange x, int code, String json) {
        try {
            byte[] b = json.getBytes(StandardCharsets.UTF_8);
            x.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
            x.sendResponseHeaders(code, b.length);
            try (OutputStream o = x.getResponseBody()) { o.write(b); }
        } catch (Exception ignored) { }
    }

    static String host() { try { return java.net.InetAddress.getLocalHost().getHostName(); } catch (Exception e) { return "ноутбук"; } }

    // ------------------------------------------------------------------ Telegram
    static Telegram tg() { return new Telegram(cfg.optString("tgToken")); }

    static void say(String html, JSONObject kb) {
        long chat = cfg.optLong("tgChat", 0);
        if (chat == 0 || cfg.optString("tgToken").isEmpty()) return;
        try { tg().send(chat, html, kb); } catch (Throwable e) { log("Telegram: " + e.getMessage()); }
    }

    static void sayPhoto(byte[] jpg, String caption, JSONObject kb) {
        long chat = cfg.optLong("tgChat", 0);
        if (chat == 0 || jpg == null) { say(caption, kb); return; }
        try { tg().photo(chat, jpg, caption, kb); } catch (Throwable e) { say(caption, kb); }
    }

    static void telegramLoop() {
        long offset = cfg.optLong("tgOffset", 0);
        while (true) {
            if (cfg.optString("tgToken").isEmpty()) { sleep(5000); continue; }
            try {
                JSONArray u = tg().updates(offset, 25);
                for (int i = 0; u != null && i < u.length(); i++) {
                    JSONObject up = u.getJSONObject(i);
                    offset = up.getLong("update_id") + 1;
                    put("tgOffset", offset);
                    try { handle(up); } catch (Throwable e) { say("⚠️ " + Telegram.esc(FfClient.explain(e)), null); }
                }
            } catch (Throwable e) { log("Telegram недоступен: " + e.getMessage()); sleep(15000); }
        }
    }

    static void handle(JSONObject up) throws Exception {
        long chat = cfg.optLong("tgChat", 0);
        JSONObject msg = up.optJSONObject("message"), cb = up.optJSONObject("callback_query");
        if (msg == null && cb == null) return;
        long from = msg != null ? msg.getJSONObject("chat").getLong("id") : cb.getJSONObject("message").getJSONObject("chat").getLong("id");
        if (chat == 0) {
            String text = msg == null ? "" : msg.optString("text", "");
            if (text.contains(tgCode())) { put("tgChat", from); tg().send(from, "✅ Готово: ноутбук-мост «" + Telegram.esc(host()) + "» управляет принтером.", null); menu(from); }
            else tg().send(from, "Пришлите код с экрана ноутбука-моста (или из приложения: Ещё → Ноутбук-мост).", null);
            return;
        }
        if (from != chat) return;
        if (msg != null) {
            String t = msg.optString("text", "").trim().toLowerCase(Locale.ROOT);
            if (t.startsWith("/status") || t.equals("статус")) status(chat); else if (t.startsWith("/photo") || t.equals("фото")) photo(chat); else menu(chat);
            return;
        }
        String d = cb.optString("data"), ans = "";
        FfClient c = client();
        switch (d) {
            case "menu": menu(chat); break;
            case "status": status(chat); break;
            case "photo": photo(chat); break;
            case "pause": put("pauseAsked", System.currentTimeMillis()); c.job("pause"); ans = "Пауза отправлена"; break;
            case "resume": c.job("continue"); ans = "Продолжаю"; break;
            case "stop": tg().send(chat, "Остановить печать? Продолжить её будет нельзя.", Telegram.keyboard(new String[][][]{{{"Да, остановить", "stop_yes"}, {"Нет", "menu"}}})); break;
            case "stop_yes": c.job("cancel"); put("agentWaitUntil", 0); ans = "Печать остановлена"; say("⏹ Печать остановлена.", null); break;
            case "light": c.light(!"open".equals(c.detail().optString("lightStatus"))); ans = "Свет переключён"; break;
            case "agent_keep":
                boolean crit = "failure".equals(cfg.optString("agentIssue"));
                put("agentWaitUntil", 0); put("agentMutedFile", c.detail().optString("printFileName", "")); if (crit) c.job("continue");
                ans = "Продолжаю как есть"; say("▶️ Продолжаю как есть. Цвет на этой печати больше не проверяю.", null); break;
            case "agent_fix": put("agentWaitUntil", 0); agentFix(false); ans = "Исправляю"; break;
            case "audio": recordAudio(); ans = "Пишу звук 30 с"; break;
            default: break;
        }
        tg().answer(cb.optString("id"), ans);
    }

    static void menu(long chat) throws Exception {
        tg().send(chat, "🖨 <b>Creator 5 Pro</b> · мост на ноутбуке — что сделать?", Telegram.keyboard(new String[][][]{
                {{"📊 Статус", "status"}, {"📷 Фото", "photo"}},
                {{"⏸ Пауза", "pause"}, {"▶️ Продолжить", "resume"}, {"⏹ Стоп", "stop"}},
                {{"💡 Свет", "light"}, {"🎙 Звук 30 с", "audio"}}}));
    }

    static String stateRu(JSONObject d) {
        String s = d.optString("status", "").toLowerCase(Locale.ROOT);
        switch (s) {
            case "printing": return "Печатает";
            case "pause": case "paused": return "Пауза";
            case "pausing": return "Ставит на паузу";
            case "ready": return "Готов";
            case "completed": return "Печать завершена";
            case "cancel": case "cancelled": return "Печать отменена";
            case "error": return "Ошибка";
            case "heating": return "Нагрев";
            case "busy": return "Занят";
            default: return s.isEmpty() ? "—" : s;
        }
    }

    static String statusText(JSONObject d) {
        StringBuilder s = new StringBuilder("<b>").append(Telegram.esc(stateRu(d))).append("</b>");
        String f = d.optString("printFileName", "");
        if (!f.isEmpty()) s.append("\n📄 ").append(Telegram.esc(f));
        double p = d.optDouble("printProgress", 0);
        int dur = (int) d.optDouble("printDuration", 0);
        if (dur > 0 && p >= 0 && p <= 1) {
            s.append(String.format(Locale.ROOT, "\n▶️ %.0f%% · слой %d из %d · идёт %s", p * 100, d.optInt("printLayer"), d.optInt("targetPrintLayer"), SliceInfo.hms(dur)));
            if (p >= 0.02) s.append(" · осталось ≈ ").append(SliceInfo.hms((int) (dur * (1 - p) / p)));
        }
        JSONArray nt = d.optJSONArray("nozzleTemps"), ntt = d.optJSONArray("nozzleTargetTemps");
        s.append("\n🌡 ");
        if (nt != null) for (int i = 0; i < nt.length(); i++) {
            int t = (int) Math.round(nt.optDouble(i)), tt = ntt == null ? 0 : (int) Math.round(ntt.optDouble(i));
            s.append("с").append(i + 1).append(' ').append(t).append(tt > 0 ? "→" + tt : "").append("°  ");
        }
        s.append("стол ").append(Math.round(d.optDouble("platTemp"))).append(d.optDouble("platTargetTemp") > 0 ? "→" + Math.round(d.optDouble("platTargetTemp")) : "").append('°');
        if (!cfg.optString("agentLast").isEmpty()) s.append("\n🧠 ").append(Telegram.esc(cfg.optString("agentLast")));
        return s.toString();
    }

    static String camUrl(JSONObject d) {
        String u = d == null ? "" : d.optString("cameraStreamUrl", "");
        return u.isEmpty() ? "http://" + cfg.optString("ip") + ":8080/?action=stream" : u;
    }

    static void status(long chat) throws Exception {
        tg().send(chat, statusText(client().detail()), Telegram.keyboard(new String[][][]{{{"📷 Фото", "photo"}, {"🔄 Обновить", "status"}, {"☰ Меню", "menu"}}}));
    }

    static void photo(long chat) throws Exception {
        JSONObject d = client().detail();
        byte[] j = CameraHub.grab(camUrl(d), 8000);
        if (j == null) { tg().send(chat, "Камера не дала кадр (её может смотреть другое приложение).", null); return; }
        tg().photo(chat, j, statusText(d), Telegram.keyboard(new String[][][]{{{"📷 Ещё", "photo"}, {"⏸ Пауза", "pause"}, {"⏹ Стоп", "stop"}}}));
    }

    // ------------------------------------------------------------------ слежение и ИИ-агент
    static boolean active(String s) {
        return !(s.isEmpty() || s.equals("ready") || s.equals("completed") || s.equals("cancel") || s.equals("cancelled") || s.equals("error"));
    }

    static void watchLoop() {
        String prev = "", prevErr = "", file = "";
        long agAt = 0, agRecheckAt = 0;
        while (true) {
            if (!paired()) { statusLine = "ждёт настройки с телефона"; sleep(3000); continue; }
            try {
                JSONObject d = client().detail();
                lastPrinterOk = System.currentTimeMillis();
                long now = lastPrinterOk;
                String st = d.optString("status", "").toLowerCase(Locale.ROOT), err = d.optString("errorCode", "");
                String f = d.optString("printFileName", "");
                if (!f.isEmpty()) file = f;
                double p = d.optDouble("printProgress", 0);
                statusLine = stateRu(d) + (active(st) && p > 0 && p <= 1 ? String.format(Locale.ROOT, " · %.0f%% · %s", p * 100, file) : "");
                if (!prev.isEmpty() && !st.equals(prev) && !fixing) {
                    if (st.equals("printing") && !prev.startsWith("paus")) say("▶️ <b>Печать началась</b>\n" + Telegram.esc(file), null);
                    else if (st.equals("pause") && now - cfg.optLong("pauseAsked", 0) > 180000 && cfg.optLong("agentWaitUntil", 0) == 0)
                        say("⏸ <b>Принтер сам поставил паузу</b>\n" + Telegram.esc(file) + "\nВозможно, кончился пластик или открыта дверца.",
                                Telegram.keyboard(new String[][][]{{{"▶️ Продолжить", "resume"}, {"⏹ Стоп", "stop"}, {"📷 Фото", "photo"}}}));
                    else if (st.equals("completed")) {
                        sayPhoto(CameraHub.grab(camUrl(d), 6000), "✅ <b>Печать завершена</b>\n" + Telegram.esc(file), null);
                        if (file.contains("_prodolzhenie") && !cfg.optBoolean("superVerified")) {
                            put("superVerified", true);
                            say("🔓 Продолжение допечаталось — супер-старт проверен. Теперь в приложении можно разрешить агенту исправлять самому.", null);
                        }
                    } else if (st.startsWith("cancel")) say("⏹ Печать отменена\n" + Telegram.esc(file), null);
                }
                if (!err.isEmpty() && !err.equals(prevErr)) say("⚠️ <b>Ошибка принтера " + Telegram.esc(err) + "</b>\n" + Telegram.esc(file), Telegram.keyboard(new String[][][]{{{"📷 Фото", "photo"}, {"⏹ Стоп", "stop"}}}));
                prev = st; prevErr = err;

                long waitUntil = cfg.optLong("agentWaitUntil", 0);
                if (waitUntil > 0 && now >= waitUntil && !fixing) {
                    put("agentWaitUntil", 0);
                    boolean mism = "mismatch".equals(cfg.optString("agentIssue"));
                    if (mism) colorTimeout(file);
                    else say("⏳ Печать ждёт вас: похоже на брак — сам не продолжаю.", null);
                }

                boolean extruding = st.equals("printing") && d.optDouble("printDuration", 0) > 0;
                String key = cfg.optString("aiKey");
                int layer = d.optInt("printLayer", 0);
                if (layer < 1 && p > 0) layer = (int) Math.round(p * Math.max(1, d.optInt("targetPrintLayer", 100)));
                if (extruding && !fixing && cfg.optBoolean("agentOn") && !key.isEmpty() && cfg.optLong("agentWaitUntil", 0) == 0
                        && !file.equals(cfg.optString("agentMutedFile")) && (layer > 3 || p > 0.02)) {
                    File sceneDir = new File(data, "scene");
                    boolean ours = SliceInfo.safeName(Scene.output(sceneDir)).equals(file);
                    if (cfg.optBoolean("agentGuard", true) && ours) guardTemps(d, file);
                    long every = Math.max(60, cfg.optInt("agentSec", 120)) * 1000L;
                    boolean recheck = agRecheckAt > 0 && now >= agRecheckAt;
                    if (recheck || (agRecheckAt == 0 && now - agAt >= every)) {
                        agAt = now;
                        byte[] c1 = CameraHub.grab(camUrl(d), 6000);
                        if (c1 != null) try {
                            byte[] col = Scene.file(sceneDir, "colors.txt");
                            String info = String.format(Locale.ROOT, "файл %s, %.0f%%, слой %d. %s", file, p * 100, layer,
                                    ours ? "Задумано: " + (col == null ? "" : new String(col, StandardCharsets.UTF_8)) : "Нарезано не в приложении — ищи только брак.");
                            Agent.Verdict v = Agent.check(key, AiWatch.model(cfg.optString("aiModel", ""), key), c1, null,
                                    ours ? Scene.file(sceneDir, "expected.jpg") : null, ours ? Scene.file(sceneDir, "photo.jpg") : null, info);
                            put("agentLast", (v.failure ? "брак: " : v.mismatch ? "цвет: " : "норма: ") + v.reason);
                            boolean bad = (v.failure || (v.mismatch && ours)) && v.confidence >= 0.65;
                            if (bad && !recheck) agRecheckAt = now + 25000;
                            else if (bad) { agRecheckAt = 0; agentAlarm(v, c1); }
                            else agRecheckAt = 0;
                        } catch (Throwable e) { agRecheckAt = 0; log("агент: " + e.getMessage()); }
                    }
                }
            } catch (Throwable e) {
                statusLine = "нет связи с принтером (" + cfg.optString("ip") + ")";
            }
            sleep(5000);
        }
    }

    /** Брак — пауза; цвет не тот — только сообщение, через 5 мин без ответа: пластик есть — исправить, нет — печатать дальше. */
    static void agentAlarm(Agent.Verdict v, byte[] jpg) {
        boolean crit = v.failure;
        put("agentIssue", crit ? "failure" : "mismatch");
        put("agentWaitUntil", System.currentTimeMillis() + (crit ? cfg.optInt("agentWait", 10) : 5) * 60000L);
        if (crit) { put("pauseAsked", System.currentTimeMillis()); try { client().job("pause"); } catch (Throwable ignored) { } }
        String title = crit ? "ИИ-агент: брак — печать на паузе" : "ИИ-агент: цвет не тот (печать идёт)";
        String text = v.reason + (crit ? " Печать на паузе." : " Печать НЕ останавливаю. Если не ответите за 5 мин: нужный пластик есть в соплах — "
                + "сам поставлю на паузу, переложу цвета и продолжу; нет — просто печатаю дальше.");
        log(title + ": " + v.reason);
        String[][] row1 = crit ? new String[][]{{"▶️ Продолжить", "agent_keep"}, {"⏹ Стоп", "stop"}}
                : new String[][]{{"🛠 Исправить сейчас", "agent_fix"}, {"▶️ Оставить так", "agent_keep"}, {"⏹ Стоп", "stop"}};
        sayPhoto(jpg, "⚠️ <b>" + Telegram.esc(title) + "</b>\n" + Telegram.esc(text), Telegram.keyboard(new String[][][]{row1, {{"📷 Фото", "photo"}, {"🎙 Звук 30 с", "audio"}}}));
    }

    static void colorTimeout(String file) {
        try {
            File sceneDir = new File(data, "scene");
            if (!SliceInfo.safeName(Scene.output(sceneDir)).equals(file)) throw new java.io.IOException("файл нарезан не в приложении");
            Agent.ColorCheck cc = Agent.colorCheck(sceneDir, Agent.slots(client().detail(), null));
            if (cc.missing.isEmpty() && cc.changes) { agentFix(true); return; }
            put("agentMutedFile", file);
            say("ℹ️ " + Telegram.esc(!cc.missing.isEmpty() ? "Нужного пластика нет в соплах (" + String.join(", ", cc.missing) + "). Печать не трогаю."
                    : "Цвета уже разложены по самым похожим соплам — исправлять нечем. Печать не трогаю."), null);
        } catch (Throwable e) { put("agentMutedFile", file); say("ℹ️ Цвет не исправить: " + Telegram.esc(String.valueOf(e.getMessage())) + ". Печать не трогаю.", null); }
    }

    static String guardFile = "";
    static int[] guardExp;
    static int guardBad;

    static void guardTemps(JSONObject d, String file) {
        try {
            if (!file.equals(guardFile)) {
                File g = new File(data, "lastprint.gcode");
                guardExp = g.exists() && file.equals(cfg.optString("lastPrintName")) ? Agent.expectedTemps(g) : null;
                guardFile = file; guardBad = 0;
            }
            if (guardExp == null) return;
            double bed = d.optDouble("platTargetTemp", -1);
            JSONArray nt = d.optJSONArray("nozzleTargetTemps");
            boolean nozOff = nt != null;
            int used = 0;
            for (int k = 0; k < 4 && nt != null; k++) if (guardExp[k + 1] > 0) { used++; if (nt.optDouble(k, 0) > 0) nozOff = false; }
            boolean bedBad = guardExp[0] > 0 && bed >= 0 && Math.abs(bed - guardExp[0]) > 8;
            if (!(bedBad || (nozOff && used > 0))) { guardBad = 0; return; }
            if (++guardBad < 3) return;
            guardBad = 0;
            int[] n = {-200, -200, -200, -200};
            if (nozOff) for (int k = 0; k < 4; k++) if (guardExp[k + 1] > 0) n[k] = guardExp[k + 1];
            client().temperature(n, bedBad ? guardExp[0] : -200, -200);
            String msg = (bedBad ? String.format(Locale.ROOT, "Стол: было %.0f°, вернул %d° как в файле. ", bed, guardExp[0]) : "") + (nozOff ? "Сопла оказались выключены — включил по файлу." : "");
            log(msg);
            say("🌡 " + Telegram.esc(msg), null);
        } catch (Throwable ignored) { }
    }

    static void agentFix(boolean auto) {
        if (fixing) return;
        fixing = true;
        new Thread(() -> {
            String step = "проверка";
            try {
                FfClient c = client();
                JSONObject d = c.detail();
                String file = d.optString("printFileName", "");
                File sceneDir = new File(data, "scene"), lp = new File(data, "lastprint.gcode");
                if (!SliceInfo.safeName(Scene.output(sceneDir)).equals(file)) throw new java.io.IOException("стол этой печати не пришёл с телефона (нарезано не в приложении или до моста)");
                if (!lp.exists() || !file.equals(cfg.optString("lastPrintName"))) throw new java.io.IOException("файл этой печати не пришёл с телефона");
                List<Double> zs = Resume.layerZ(lp);
                int layer = d.optInt("printLayer", 0);
                if (layer < 1) layer = Resume.layerAt(lp, d.optDouble("printProgress", 0)) + 1;
                double z = zs.get(Math.min(layer, zs.size()) - 1);
                boolean tower = Resume.towerBelow(lp, z);
                say(String.format(Locale.ROOT, "🛠 %sИсправляю: супер-пауза на слое %d (%.2f мм)…", auto ? "Ответа нет. " : "", layer, z), null);
                step = "остановка";
                c.job("cancel");
                long t0 = System.currentTimeMillis();
                boolean told = false;
                while (true) {
                    sleep(5000);
                    if (c.detail().optString("status", "").equalsIgnoreCase("ready")) break;
                    if (!told && System.currentTimeMillis() - t0 > 120000) { told = true; say("👆 Принтер ждёт подтверждения на экране после остановки. Нажмите там «ОК» — сразу продолжу.", null); }
                    if (System.currentTimeMillis() - t0 > 30 * 60000L) throw new java.io.IOException("принтер не освободился за 30 минут");
                }
                step = "нарезка";
                String[] mats = new String[4];
                int[] slot = Agent.slots(c.detail(), mats);
                JSONObject pack = new JSONObject(new String(Files.readAllBytes(new File(app, "pack.json").toPath()), StandardCharsets.UTF_8));
                File engine = new File(app, System.getProperty("os.name", "").toLowerCase(Locale.ROOT).contains("win") ? "CuraEngine.exe" : "CuraEngine");
                File outDir = new File(data, "sliced");
                outDir.mkdirs();
                Agent.Fix fx = Agent.reslice(sceneDir, engine, pack, slot, mats, z, !tower, outDir);
                step = "запуск";
                Files.copy(fx.file.toPath(), lp.toPath(), StandardCopyOption.REPLACE_EXISTING);
                put("lastPrintName", fx.name);
                JSONArray maps = new JSONArray();
                for (SliceInfo.Filament fl : SliceInfo.read(fx.file, fx.name).filaments) {
                    int t = fl.id - 1;
                    maps.put(new JSONObject().put("toolId", t).put("slotId", t + 1).put("materialName", mats[t] == null ? fl.type : mats[t])
                            .put("toolMaterialColor", fl.color.isEmpty() ? "#FFFFFF" : fl.color)
                            .put("slotMaterialColor", slot[t] == 0 ? "#FFFFFF" : String.format("#%06X", slot[t] & 0xFFFFFF)));
                }
                PrintJob.run(c, fx.file, fx.name, false, false, false, maps, (a, b) -> { }, s -> { });
                put("agentMutedFile", "");
                say(String.format(Locale.ROOT, "✅ Продолжаю с %.2f мм. Цвета: %s.", z, fx.report), null);
                log("исправлено: " + fx.name);
            } catch (Throwable e) {
                String msg = "Не получилось на шаге «" + step + "»: " + FfClient.explain(e);
                log(msg);
                say("❌ " + Telegram.esc(msg) + (step.equals("проверка") ? " Печать на паузе." : " Продолжить можно вручную с телефона: «▶▶ Супер-старт»."), null);
            } finally { fixing = false; }
        }, "fix").start();
    }

    static void recordAudio() {
        String u = cfg.optString("cam2Url");
        if (!u.startsWith("rtsp://")) { say("🎙 Доп. камера не подключена (нужна RTSP-камера со звуком).", null); return; }
        new Thread(() -> {
            try (Rtsp r = new Rtsp(u)) {
                File dir = new File(data, "zvuk");
                dir.mkdirs();
                File f = r.recordAudio(dir, String.format(Locale.ROOT, "zvuk_%tY%<tm%<td_%<tH%<tM%<tS", System.currentTimeMillis()), 30);
                if (f == null) { say("🎙 Камера не отдаёт звук по RTSP.", null); return; }
                long chat = cfg.optLong("tgChat", 0);
                if (chat != 0) tg().document(chat, Files.readAllBytes(f.toPath()), f.getName(), "🎙 Звук у принтера, 30 с");
                log("звук записан: " + f.getName());
            } catch (Throwable e) { say("🎙 Звук не записался: " + Telegram.esc(FfClient.explain(e)), null); }
        }, "audio").start();
    }

    static void sleep(long ms) { try { Thread.sleep(ms); } catch (InterruptedException ignored) { } }
}
