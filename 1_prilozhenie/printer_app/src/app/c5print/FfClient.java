package app.c5print;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/**
 * Локальный HTTP-интерфейс Flashforge Creator 5 / 5 Pro (порт 8898, режим LAN).
 * Неофициальный: описан сообществом (Parallel-7/flashforge-api-docs, okets/OrcaMCP).
 * Без зависимостей от Android — проверяется на обычной JVM против тестового сервера.
 */
public class FfClient {
    public interface Progress { void onProgress(long sent, long total); }

    public static class ApiException extends IOException {
        public final int code;
        public ApiException(int code, String message) { super(message); this.code = code; }
    }

    private final String base, serial, checkCode;

    public FfClient(String host, String serial, String checkCode) {
        String h = host.trim();
        if (!h.contains(":")) h = h + ":8898";
        this.base = "http://" + h + "/";
        base0 = this.base;
        this.serial = serial.trim();
        this.checkCode = checkCode.trim();
    }

    /** Прошивка отдаёт целые то числом, то строкой с пробелами, то булевым. */
    public static Integer asInt(Object v) {
        if (v instanceof Boolean) return ((Boolean) v) ? 1 : 0;
        if (v instanceof Integer) return (Integer) v;
        if (v instanceof Long) return ((Long) v).intValue();
        if (v instanceof Double) { double d = (Double) v; return d == Math.rint(d) ? (int) d : null; }
        if (v instanceof String) { try { return Integer.parseInt(((String) v).trim()); } catch (NumberFormatException e) { return null; } }
        return null;
    }

    private JSONObject creds() throws IOException {
        try { return new JSONObject().put("serialNumber", serial).put("checkCode", checkCode); }
        catch (Exception e) { throw new IOException(e); }
    }

    private static String readAll(InputStream in) throws IOException {
        if (in == null) return "";
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] b = new byte[8192];
        int n;
        while ((n = in.read(b)) > 0) bo.write(b, 0, n);
        return new String(bo.toByteArray(), StandardCharsets.UTF_8);
    }

    /** Успех — только code (или err) == 0 в теле ответа; HTTP 200 сам по себе ничего не значит. */
    private static JSONObject parse(int http, String body) throws IOException {
        JSONObject o;
        try { o = new JSONObject(body); }
        catch (Exception e) { throw new ApiException(-1000, "Принтер ответил не JSON (HTTP " + http + ", " + body.length() + " знаков: «" + body.substring(0, Math.min(60, body.length())) + "…" + body.substring(Math.max(0, body.length() - 60)) + "»)"); }
        Object c = o.has("code") ? o.opt("code") : o.opt("err");
        Integer code = asInt(c);
        if (code == null || code != 0) {
            String msg = o.optString("message", o.optString("msg", ""));
            throw new ApiException(code == null ? -1001 : code, msg.isEmpty() ? "Ошибка " + c : msg);
        }
        return o;
    }

    private JSONObject post(String endpoint, JSONObject body, int readTimeoutMs) throws IOException {
        String url = base + endpoint;
        if (Relay.away && Relay.via(url)) return relayed(url, body, readTimeoutMs);      // дома — всегда сначала напрямую: раньше один сбой на минуту уводил всё на мост (31.12.2026)
        try { JSONObject o = direct(endpoint, body, readTimeoutMs); Relay.reached(url); return o; }
        catch (IOException e) {
            if (Relay.connectFail(e) && Relay.fallback(url)) return relayed(url, body, readTimeoutMs);
            throw e;
        }
    }

    /** Не дома: тот же запрос делает телефон-мост в домашней сети. */
    private static JSONObject relayed(String url, JSONObject body, int readTimeoutMs) throws IOException {
        Object[] r = Relay.link.http(url, "POST", "application/json", body.toString().getBytes(StandardCharsets.UTF_8), readTimeoutMs);
        return parse((Integer) r[0], new String((byte[]) r[2], StandardCharsets.UTF_8));
    }

    private JSONObject direct(String endpoint, JSONObject body, int readTimeoutMs) throws IOException {
        HttpURLConnection c = open(base + endpoint);
        try {
            c.setConnectTimeout(6000);
            c.setReadTimeout(readTimeoutMs);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/json");
            byte[] data = body.toString().getBytes(StandardCharsets.UTF_8);
            c.setFixedLengthStreamingMode(data.length);
            try (OutputStream os = c.getOutputStream()) { os.write(data); }
            int http = c.getResponseCode();
            String text = readAll(http >= 400 ? c.getErrorStream() : c.getInputStream());
            return parse(http, text);
        } finally { c.disconnect(); }
    }

    /** Полное состояние принтера. Данные лежат в detail либо на верхнем уровне. */
    public JSONObject detail() throws IOException { return detail(15000); }
    public JSONObject detail(int waitMs) throws IOException {
        JSONObject o = post("detail", creds(), waitMs);
        JSONObject d = o.optJSONObject("detail");
        return d != null ? d : o;
    }

    private void control(String cmd, JSONObject args) throws IOException {
        try {
            post("control", creds().put("payload", new JSONObject().put("cmd", cmd).put("args", args)), 15000);
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    /** action: pause | continue | cancel. Ответ «успех» — лишь подтверждение приёма: результат смотреть в detail. */
    public void job(String action) throws IOException {
        try { control("jobCtl_cmd", new JSONObject().put("jobID", "").put("action", action)); }
        catch (org.json.JSONException e) { throw new IOException(e); }
    }

    public void light(boolean on) throws IOException {
        try { control("lightControl_cmd", new JSONObject().put("status", on ? "open" : "close")); }
        catch (org.json.JSONException e) { throw new IOException(e); }
    }

    /**
     * Температуры: nozzles — 4 значения (головки 1–4), platform — стол, chamber — камера (только Pro).
     * −200 — «не менять», 0 — выключить.
     */
    public void temperature(int[] nozzles, int platform, int chamber) throws IOException {
        try {
            JSONArray n = new JSONArray();
            for (int i = 0; i < 4; i++) n.put(nozzles != null && i < nozzles.length ? nozzles[i] : -200);
            control("temperatureCtl_cmd", new JSONObject().put("nozzles", n).put("platform", platform).put("chamber", chamber)
                    .put("rightNozzle", -200).put("leftNozzle", -200));
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    /** Скорость печати в процентах (остальные поля -200 = «не менять»). Работает только во время печати. */
    public void speed(int percent) throws IOException {
        try {
            control("printerCtl_cmd", new JSONObject().put("zAxisCompensation", -200.0).put("speed", percent)
                    .put("chamberFan", -200).put("coolingFan", -200));
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    /** Вентиляторы, проценты 0–100: cooling — обдув модели, chamber — вентилятор камеры; −200 — «не менять». */
    public void fans(int cooling, int chamber) throws IOException {
        try {
            control("printerCtl_cmd", new JSONObject().put("zAxisCompensation", -200.0).put("speed", -200)
                    .put("chamberFan", chamber).put("coolingFan", cooling));
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    /** Файлы на принтере: имена + (если прошивка отдаёт) время, вес, инструменты. */
    public JSONObject gcodeList() throws IOException { return post("gcodeList", creds(), 15000); }

    /**
     * Запуск сохранённого файла. mappings — по одному элементу на каждый инструмент файла:
     * {toolId (с нуля), slotId (с единицы), materialName, toolMaterialColor, slotMaterialColor}.
     */
    public void printGcode(String fileName, boolean leveling, boolean flowCalibration, boolean timeLapse,
                           JSONArray mappings) throws IOException {
        try {
            JSONObject b = creds().put("fileName", fileName)
                    .put("levelingBeforePrint", leveling)
                    .put("flowCalibration", flowCalibration);
            if (timeLapse) b.put("timeLapseVideo", true);
            boolean has = mappings != null && mappings.length() > 0;
            b.put("useMatlStation", has).put("gcodeToolCnt", has ? mappings.length() : 0)
                    .put("materialMappings", has ? mappings : new JSONArray());
            post("printGcode", b, 30000);
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    /** Каким путём идёт (или шёл последний раз) файл — для экрана. */
    public static volatile String route = "";
    /**
     * Большой файл — через мост или напрямую. Дома всегда сначала прямой путь: одна сорвавшаяся проверка за последнюю минуту
     * не повод гнать 30 МБ через интернет. Мост — только если принтер по Wi-Fi не ответил три раза подряд.
     */
    static boolean byBridge(String url) {
        if (Relay.away) return Relay.via(url);
        for (int k = 0; k < 3; k++) {
            HttpURLConnection c = null;
            try { c = open(url); c.setConnectTimeout(3000); c.connect(); Relay.reached(url); return false; }
            catch (IOException e) { if (k < 2) try { Thread.sleep(400); } catch (InterruptedException x) { break; } }
            finally { if (c != null) c.disconnect(); }
        }
        return Relay.fallback(url);
    }

    /**
     * Загрузка файла БЕЗ запуска печати (printNow=false) и без привязки катушек:
     * привязки из загрузки принтер держит в памяти до конца следующей печати, поэтому
     * они передаются только в printGcode.
     */
    public void upload(InputStream file, long size, String fileName, Progress progress) throws IOException {
        String boundary = "----c5print" + Long.toHexString(System.nanoTime());
        byte[] head = ("--" + boundary + "\r\n"
                + "Content-Disposition: form-data; name=\"gcodeFile\"; filename=\"" + fileName + "\"\r\n"
                + "Content-Type: application/octet-stream\r\n\r\n").getBytes(StandardCharsets.UTF_8);
        byte[] tail = ("\r\n--" + boundary + "--\r\n").getBytes(StandardCharsets.UTF_8);
        boolean most = byBridge(base + "uploadGcode");
        route = most ? "через мост и интернет — это медленно" : "напрямую по Wi-Fi";
        if (most) {                                            // не дома (или принтер по Wi-Fi молчит) — файл идёт через телефон-мост
            if (Relay.link == null) throw new IOException("Вы не дома, а мост не подключён — файл отправить нельзя.");
            java.util.Map<String, String> hd = new java.util.LinkedHashMap<>();
            hd.put("Content-Type", "multipart/form-data; boundary=" + boundary);
            hd.put("serialNumber", serial); hd.put("checkCode", checkCode); hd.put("fileSize", Long.toString(size));
            hd.put("printNow", "false"); hd.put("levelingBeforePrint", "false"); hd.put("flowCalibration", "false");
            hd.put("firstLayerInspection", "false"); hd.put("timeLapseVideo", "false"); hd.put("useMatlStation", "false"); hd.put("gcodeToolCnt", "0");
            Object[] r;
            try { r = Relay.link.upload(base + "uploadGcode", hd, head, file, size, tail, progress == null ? null : progress::onProgress); }
            catch (java.net.ConnectException e) { throw new IOException("Мост: " + e.getMessage() + ". Если мост старой версии — обновите на нём приложение «C5 Мост»."); }
            catch (java.net.SocketTimeoutException e) { throw new IOException("Файл через мост не дошёл: " + e.getMessage() + ". Проверьте интернет на телефоне у принтера и попробуйте ещё раз."); }
            parse((int) r[0], new String((byte[]) r[2], StandardCharsets.UTF_8));
            return;
        }
        HttpURLConnection c = open(base + "uploadGcode");
        try {
            c.setConnectTimeout(6000);
            c.setReadTimeout(180000);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "multipart/form-data; boundary=" + boundary);
            c.setRequestProperty("serialNumber", serial);
            c.setRequestProperty("checkCode", checkCode);
            c.setRequestProperty("fileSize", Long.toString(size));
            c.setRequestProperty("printNow", "false");
            c.setRequestProperty("levelingBeforePrint", "false");
            c.setRequestProperty("flowCalibration", "false");
            c.setRequestProperty("firstLayerInspection", "false");
            c.setRequestProperty("timeLapseVideo", "false");
            c.setRequestProperty("useMatlStation", "false");
            c.setRequestProperty("gcodeToolCnt", "0");
            c.setFixedLengthStreamingMode(head.length + size + tail.length);
            long sent = 0;
            try (OutputStream os = c.getOutputStream()) {
                os.write(head);
                byte[] b = new byte[65536];
                int n;
                while ((n = file.read(b)) > 0) {
                    os.write(b, 0, n);
                    sent += n;
                    if (progress != null) progress.onProgress(sent, size);
                }
                if (sent != size) throw new IOException("Файл изменился во время отправки");
                os.write(tail);
            }
            int http = c.getResponseCode();
            parse(http, readAll(http >= 400 ? c.getErrorStream() : c.getInputStream()));
        } finally { c.disconnect(); }
    }

    /** Понятное описание ошибки для экрана. */
    static volatile String base0 = "http://192.168.0.1/";
    /** Домашние адреса (192.168…, 10.…) — только через Wi-Fi, даже если Android по умолчанию шлёт всё в мобильный интернет. */
    public interface Opener { java.net.URLConnection open(URL u) throws IOException; }
    public static volatile Opener lan = null;
    public static HttpURLConnection open(String url) throws IOException {
        URL u = new URL(url); Opener o = lan;
        return (HttpURLConnection) (o != null && Relay.isHome(u.getHost()) ? o.open(u) : u.openConnection());
    }
    public static String explain(Throwable e) {
        if (e instanceof ApiException) {
            ApiException a = (ApiException) e;
            String m = a.getMessage() == null ? "" : a.getMessage();
            if (a.code == 2 || m.toLowerCase().contains("busy"))
                return "Принтер занят. Если печать закончилась — подтвердите это на экране принтера и снимите деталь.";
            if (a.code == 3 || m.toLowerCase().contains("unauthor") || m.toLowerCase().contains("check"))
                return "Принтер не принял серийный номер или код доступа. Проверьте их в настройках (регистр букв важен).";
            if (a.code == -2) return "Камера работает, управление выключено: на принтере выключен режим LAN. Включите его на экране принтера. "
                    + "Пока он выключен, ИИ следит только по камере и предупредит о браке, но поставить паузу не сможет.";
            if (a.code == -1000) return "Принтер прислал неразборчивый ответ: похоже, сбоит его программа. Если повторится, выключите принтер на 30 секунд и включите"
                    + " (во время печати не выключайте).\n\n[" + m + "]";
            return "Принтер ответил ошибкой " + a.code + ": " + m;
        }
        String why = "";
        { Throwable t = e; while (t.getCause() != null && t.getCause() != t) t = t.getCause();
          String m = String.valueOf(t.getMessage()).toLowerCase();
          why = "\n\n[" + t.getClass().getSimpleName() + ": " + t.getMessage() + " · " + base0 + "]\n"
                  + (m.contains("refused") ? "Адрес отвечает, но порт 8898 закрыт — на принтере выключен режим LAN (Настройки → Сеть → LAN-режим / «Только LAN»). Камера при этом может работать."
                  : m.contains("unreachable") || m.contains("no route") ? "Телефон не видит эту сеть: сеть Wi-Fi без интернета Samsung может переключать приложения на мобильные данные — отключите «Автопереключение на мобильные данные» или проверьте, что телефон и принтер в одной подсети (192.168.0.x)."
                  : m.contains("timed out") || m.contains("timeout") ? "Принтер не отвечает вовремя: проверьте IP на экране принтера (он мог поменяться), перезапустите принтер/роутер."
                  : ""); }
        if (e instanceof java.net.SocketTimeoutException || e instanceof java.net.ConnectException
                || e instanceof java.net.NoRouteToHostException || e instanceof java.net.UnknownHostException)
            return Relay.link != null && Relay.away
                    ? "Нет связи с принтером через телефон-мост. Мост дома включён и в Wi-Fi? Принтер включён?"
                    : "Нет связи с принтером. Телефон должен быть в той же сети Wi-Fi, на принтере включён режим LAN, IP-адрес верный."
                    + (Relay.link == null ? "" : " Вне дома приложение работает через телефон-мост — он подключается сам.") + why;
        return "Ошибка: " + e.getMessage();
    }
}
