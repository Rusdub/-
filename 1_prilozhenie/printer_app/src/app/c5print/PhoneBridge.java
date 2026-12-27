package app.c5print;

import android.content.Context;
import android.content.SharedPreferences;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/**
 * «Телефон-мост»: старый телефон у принтера (наше приложение в режиме моста или «КВ Мост») —
 * камера, фонарик, микрофон, голос. Здесь — подключение к нему с основного телефона.
 * Адрес: http://IP:8080/?k=КЛЮЧ (на экране моста).
 */
public final class PhoneBridge {
    private PhoneBridge() { }

    static SharedPreferences p(Context c) { return c.getSharedPreferences("printer", Context.MODE_PRIVATE); }

    /** «IP:порт» моста или пусто. */
    public static String host(Context c) { return p(c).getString("phoneBridge", ""); }
    public static String key(Context c) { return p(c).getString("phoneBridgeKey", ""); }
    public static boolean on(Context c) { return !host(c).isEmpty(); }

    public static String url(Context c, String path) {
        String h = host(c);
        if (h.isEmpty()) return "";
        return "http://" + h + path + (path.contains("?") ? "&" : "?") + "k=" + key(c);
    }

    /** Разбор адреса с экрана моста / из QR: «http://192.168.0.50:8080/?k=727596» или «192.168.0.50 727596». */
    public static String secret(Context c) { return p(c).getString("phoneBridgeSecret", ""); }
    /** Секрет связи через интернет (из QR «&s=…»). */
    public static String parseSecret(String s) {
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("[?&]s=([0-9a-f]{32})").matcher(s == null ? "" : s);
        return m.find() ? m.group(1) : "";
    }
    public static void saveSecret(Context c, String sec) {
        if (sec == null || sec.equals(secret(c))) return;
        p(c).edit().putString("phoneBridgeSecret", sec).apply();
        Relay r = Relay.link; Relay.link = null; if (r != null) r.close();
        link(c);
    }

    /** Основной телефон: держать связь с мостом через интернет (если мост сопряжён). Вызывать почаще — дёшево. */
    public static void link(Context c) {
        boolean wifi = onWifi(c);
        Relay.away = !wifi || !homeNet(c);
        bindLan(c);                // чужая Wi-Fi (кафе, работа) — тоже «вне дома»: всё через мост
        String sec = secret(c);
        if (sec.isEmpty() || !on(c) || host(c).startsWith("127.")) { Relay r = Relay.link; Relay.link = null; if (r != null) r.close(); return; }
        if (Relay.link == null) Relay.link = new Relay(sec, false);
        try {                                             // Wi-Fi ↔ мобильный: старые соединения мертвы, поднять сразу, а не ждать минуту
            android.net.Network n = c.getSystemService(android.net.ConnectivityManager.class).getActiveNetwork();
            long now = n == null ? 0 : n.getNetworkHandle();
            if (now != 0) { if (netWas != 0 && netWas != now) Relay.link.kick(); netWas = now; }
        } catch (Throwable ignored) { }
    }

    private static volatile long netWas;
    /** Строка о связи через интернет. */
    public static String linkLine() {
        Relay r = Relay.link;
        if (r == null) return "";
        return r.ready() ? (Relay.away ? "🌍 вне дома — всё через мост" : "🌍 связь через интернет готова") + (r.modern() ? "" : " · обновите «C5 Мост» на телефоне у принтера") : "🌍 " + r.state;
    }

    public static String[] parse(String s) {
        if (s == null) return null;
        s = s.trim();
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("(\\d{1,3}(?:\\.\\d{1,3}){3})(?::(\\d+))?").matcher(s);
        if (!m.find()) return null;
        String host = m.group(1) + ":" + (m.group(2) != null ? m.group(2) : "8080");
        java.util.regex.Matcher k = java.util.regex.Pattern.compile("[?&]k=([A-Za-z0-9]+)").matcher(s);
        String key = k.find() ? k.group(1) : "";
        if (key.isEmpty()) { java.util.regex.Matcher k2 = java.util.regex.Pattern.compile("\\s([A-Za-z0-9]{4,})\\s*$").matcher(s); if (k2.find()) key = k2.group(1); }
        return new String[]{host, key};
    }

    public static void save(Context c, String host, String key) {
        SharedPreferences.Editor e = p(c).edit().putString("phoneBridge", host).putString("phoneBridgeKey", key);
        String cam = p(c).getString("cam2Url", "");
        if (cam.isEmpty() || cam.contains("/stream.mjpg?k=") || cam.contains("/snapshot.jpg?k="))   // доп. камера — камера моста (если своей нет)
            e.putString("cam2Url", host.isEmpty() ? "" : "http://" + host + "/stream.mjpg?k=" + key);
        e.apply();
    }

    static String get(Context c, String path, int timeoutMs) throws Exception {
        String u = url(c, path);
        if (Relay.via(u)) return relayed(u, timeoutMs);
        try { return direct(u, timeoutMs); }
        catch (Exception e) { if (Relay.connectFail(e) && Relay.fallback(u)) return relayed(u, timeoutMs); throw e; }
    }

    private static String relayed(String u, int timeoutMs) throws Exception {
        Object[] r = Relay.link.http(u, "GET", null, null, timeoutMs);
        int code = (Integer) r[0];
        if (code == 403) throw new Exception("мост не принял ключ — проверьте ключ на экране моста");
        if (code >= 400) throw new Exception("мост ответил " + code);
        return new String((byte[]) r[2], StandardCharsets.UTF_8);
    }

    private static String direct(String u, int timeoutMs) throws Exception {
        HttpURLConnection h = FfClient.open(u);
        try {
            h.setConnectTimeout(Math.min(4000, timeoutMs)); h.setReadTimeout(timeoutMs);
            int code = h.getResponseCode();
            InputStream in = code >= 400 ? h.getErrorStream() : h.getInputStream();
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] b = new byte[8192]; int n;
            if (in != null) while ((n = in.read(b)) > 0) bo.write(b, 0, n);
            String s = new String(bo.toByteArray(), StandardCharsets.UTF_8);
            if (code == 403) throw new Exception("мост не принял ключ — проверьте ключ на экране моста");
            if (code >= 400) throw new Exception("мост ответил " + code);
            return s;
        } finally { h.disconnect(); }
    }

    public static JSONObject status(Context c) throws Exception { return new JSONObject(get(c, "/status", 5000)); }
    /** printing — сообщить мосту, что идёт печать (его свой анализ кадров учится и следит). */
    public static JSONObject status(Context c, boolean printing) throws Exception { return new JSONObject(get(c, "/status" + (printing ? "?p=1" : ""), 5000)); }
    /** Передать мосту принтер: мост сам подключится и будет следить. */
    public static void config(Context c, String ip, String sn, String code) throws Exception {
        get(c, "/config?ip=" + URLEncoder.encode(ip, "UTF-8") + "&sn=" + URLEncoder.encode(sn, "UTF-8") + "&code=" + URLEncoder.encode(code, "UTF-8"), 5000);
    }
    /** Телефон в Wi-Fi? false — сидит на мобильном интернете (5G/4G): домашний мост и принтер ему не видны. */
    /** Телефон в той же сети, что и принтер (одинаковые первые три числа адреса). Не знаем — считаем, что дома. */
    /** Найти Wi-Fi с адресом из подсети принтера и слать домашние запросы именно через неё. */
    static void bindLan(Context c) {
        try {
            String pr = p(c).getString("ip", "").trim();
            String pre = pr.isEmpty() || pr.indexOf('.') < 0 ? "" : pr.substring(0, pr.lastIndexOf('.') + 1);
            android.net.ConnectivityManager cm = c.getSystemService(android.net.ConnectivityManager.class);
            android.net.Network best = null;
            for (android.net.Network n : cm.getAllNetworks()) {
                android.net.NetworkCapabilities nc = cm.getNetworkCapabilities(n);
                if (nc == null || !(nc.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI) || nc.hasTransport(android.net.NetworkCapabilities.TRANSPORT_ETHERNET))) continue;
                android.net.LinkProperties lp = cm.getLinkProperties(n); if (lp == null) continue;
                for (android.net.LinkAddress a : lp.getLinkAddresses())
                    if (a.getAddress() instanceof java.net.Inet4Address && (best == null || (!pre.isEmpty() && a.getAddress().getHostAddress().startsWith(pre)))) best = n;
            }
            final android.net.Network n = best;
            FfClient.lan = n == null ? null : n::openConnection;
        } catch (Throwable e) { FfClient.lan = null; }
    }

    public static boolean homeNet(Context c) {
        try {
            String pr = p(c).getString("ip", "").trim();
            if (pr.isEmpty()) return true;
            String pre = pr.substring(0, pr.lastIndexOf('.') + 1);
            android.net.ConnectivityManager cm = c.getSystemService(android.net.ConnectivityManager.class);
            boolean any = false;
            for (android.net.Network n : cm.getAllNetworks()) {
                android.net.NetworkCapabilities nc = cm.getNetworkCapabilities(n);
                if (nc == null || !nc.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI)) continue;
                for (android.net.LinkAddress a : cm.getLinkProperties(n).getLinkAddresses())
                    if (a.getAddress() instanceof java.net.Inet4Address) { any = true; if (a.getAddress().getHostAddress().startsWith(pre)) return true; }
            }
            return !any;
        } catch (Throwable e) { return true; }
    }

    public static boolean onWifi(Context c) {
        try {
            android.net.ConnectivityManager cm = c.getSystemService(android.net.ConnectivityManager.class);
            for (android.net.Network n : cm.getAllNetworks()) {
                android.net.NetworkCapabilities nc = cm.getNetworkCapabilities(n);
                if (nc != null && (nc.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI) || nc.hasTransport(android.net.NetworkCapabilities.TRANSPORT_ETHERNET))) return true;
            }
            return false;
        } catch (Throwable e) { return true; }
    }

    public static final String NO_WIFI = "Этот телефон сейчас на мобильном интернете (5G/4G), не в Wi-Fi. Мост и принтер видны только из домашней Wi-Fi — включите Wi-Fi и подключитесь к той же сети, что и мост. Вне дома — управление через Telegram «Мост».";

    public static boolean isEye(String k) { return "chaos".equals(k) || "stall".equals(k) || "gone".equals(k); }
    public static JSONArray events(Context c) throws Exception { return new JSONArray(get(c, "/events", 5000)); }
    public static boolean torch(Context c, boolean on) throws Exception { return new JSONObject(get(c, "/torch?on=" + (on ? 1 : 0), 5000)).optBoolean("torch", on); }
    /** Управление камерой моста: zoom/dzoom/dexp/focus/front/res/fps/q/rot. Пустой запрос — только узнать настройки. */
    public static JSONObject cam(Context c, String q) throws Exception { return new JSONObject(get(c, "/cam" + (q == null || q.isEmpty() ? "" : "?" + q), 8000)); }
    public static void speak(Context c, String text) throws Exception { get(c, "/speak?text=" + URLEncoder.encode(text, "UTF-8"), 5000); }
    public static byte[] snapshot(Context c) { return on(c) ? CameraHub.grab(url(c, "/snapshot.jpg"), 6000) : null; }

    /** Кадр для ИИ: если темно — фонарик на время снимка. */
    public static byte[] snapshotLit(Context c) {
        if (!on(c)) return null;
        byte[] j = snapshot(c);                                   // будит камеру моста (она спит, пока не смотрят)
        try {
            JSONObject st = status(c);
            double luma = st.optDouble("luma", -1);
            if (!st.optBoolean("torch", false) && luma >= 0 && luma < 45) {
                torch(c, true);
                try { Thread.sleep(1500); } catch (InterruptedException ignored) { }
                byte[] lit = snapshot(c);
                torch(c, false);
                if (lit != null) return lit;
            }
        } catch (Exception ignored) { }
        return j;
    }

    public static String kindRu(String k) {
        switch (k == null ? "" : k) {
            case "knock": case "стук": return "стук";
            case "grind": case "скрежет": return "скрежет / пропуск шагов";
            case "squeal": case "писк": return "писк";
            case "silence": case "тишина": return "тишина 2 мин — печать встала?";
            case "overheat": case "перегрев": return "перегрев телефона-моста";
            case "chaos": return "хаос на столе — путаница нитей или сбитая деталь?";
            case "stall": return "картинка 10 мин не меняется — печать встала?";
            case "gone": return "детали не видно — сорвало со стола?";
            default: return k;
        }
    }

    public static String line(JSONObject st) {
        if (st == null) return "";
        return String.format(Locale.ROOT, "звук %s · свой анализ камеры: %s · движение %.0f%% · батарея %d%%%s",
                st.optString("sound", "норма"), st.optString("eye", "—"), st.optDouble("motion", 0) * 100, st.optInt("battery", 0), st.optBoolean("charging", true) ? "" : " (не заряжается!)");
    }
}
