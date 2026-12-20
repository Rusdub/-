package app.c5print;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;
import org.json.JSONObject;

/**
 * Связь «из любого места» через телефон-мост: без своего сервера.
 * Оба телефона подключаются к общедоступному MQTT-серверу; всё, что идёт через него, зашифровано AES-GCM
 * ключом, который знают только эти два телефона (секрет из QR моста). Тема — хеш секрета.
 *  - запрос: основной телефон просит мост сделать HTTP-запрос в домашней сети (принтер, камера, сам мост) — мост отвечает;
 *  - камера: основной телефон просит поток по адресу — мост читает MJPEG дома и пересылает кадры (~3 к/с), пока смотрят.
 * Без зависимостей от Android (кроме org.json): проверяется на компьютере.
 */
public final class Relay {
    public static String[] BROKERS = {"broker.emqx.io", "broker.hivemq.com", "test.mosquitto.org"};
    public static int PORT_TLS = 8883, PORT_PLAIN = 1883;
    public static boolean TLS = true;
    /** Мост: уменьшить кадр для пересылки (на Android — пережатие). */
    public interface Prog { void on(long sent, long total); }
    public interface Shrink { byte[] apply(byte[] jpeg); }
    public static volatile Shrink shrink = j -> j;

    private final boolean server;
    private final String secret, base, me;
    private final SecretKeySpec key;
    private final SecureRandom rnd = new SecureRandom();
    private volatile Socket sock; private volatile OutputStream out;
    private volatile boolean alive = true, connected;
    public volatile String broker = "", state = "не подключено";
    public volatile long lastHb;                         // клиент: когда последний раз слышали мост
    private int pid = 1;
    private final Map<String, LinkedBlockingQueue<byte[]>> waits = new ConcurrentHashMap<>();
    private final Map<String, LinkedBlockingQueue<byte[]>> cams = new ConcurrentHashMap<>();
    private final Map<String, Long> camWant = new ConcurrentHashMap<>();   // мост: адрес → до какого времени слать

    // ------------------------------------------------------------------ куда слать: напрямую или через мост
    public static volatile Relay link;                  // основной телефон: связь с мостом через интернет
    public static volatile boolean away;                // телефон не в Wi-Fi — домашние адреса сразу через мост
    private static final Map<String, Long> failAt = new ConcurrentHashMap<>();

    static String hostOf(String url) { try { return new URL(url).getHost(); } catch (Exception e) { return ""; } }
    static boolean isHome(String host) {
        if (host.startsWith("192.168.") || host.startsWith("10.")) return true;
        if (host.startsWith("172.")) { try { int b = Integer.parseInt(host.split("\\.")[1]); return b >= 16 && b <= 31; } catch (Exception e) { return false; } }
        return false;
    }
    /** Сразу через мост: связь есть, адрес домашний, и телефон не дома (или прямо недавно не достучались). */
    public static boolean via(String url) {
        Relay r = link;
        if (r == null || !r.connected) return false;
        String h = hostOf(url);
        if (!isHome(h)) return false;
        if (away) return true;
        Long f = failAt.get(h);
        return f != null && System.currentTimeMillis() - f < 60000;
    }
    /** Напрямую не достучались — запомнить и сказать, можно ли через мост. */
    public static boolean fallback(String url) {
        String h = hostOf(url);
        if (!isHome(h)) return false;
        failAt.put(h, System.currentTimeMillis());
        Relay r = link;
        return r != null && r.ready();
    }
    public static boolean connectFail(Throwable e) {
        return e instanceof java.net.ConnectException || e instanceof java.net.NoRouteToHostException
                || (e instanceof java.net.SocketTimeoutException && String.valueOf(e.getMessage()).toLowerCase().contains("connect"));
    }
    /** Через мост сейчас что-то шло (для подписи на экране). */
    public static volatile long usedAt;

    public Relay(String secret, boolean server) {
        this.secret = secret; this.server = server;
        this.base = "c5r/" + hex(sha("t" + secret)).substring(0, 24) + "/";
        this.me = Long.toHexString(rnd.nextLong() & 0xffffffffffL);
        this.key = new SecretKeySpec(sha("c5relay" + secret), "AES");
        Thread t = new Thread(this::loop, server ? "relay-srv" : "relay-cli");
        t.setDaemon(true); t.start();
    }

    public boolean ready() { return connected && (server || System.currentTimeMillis() - lastHb < 35000); }
    public void close() { alive = false; try { if (sock != null) sock.close(); } catch (Exception ignored) { } }

    // ------------------------------------------------------------------ клиент
    /** HTTP-запрос в домашней сети через мост. Возвращает {код, тип, тело}. */
    public Object[] http(String url, String method, String ctype, byte[] body, int timeoutMs) throws IOException {
        if (!connected) throw new java.net.ConnectException("нет связи с мостом через интернет");
        usedAt = System.currentTimeMillis();
        String id = Long.toHexString(rnd.nextLong());
        LinkedBlockingQueue<byte[]> q = new LinkedBlockingQueue<>();
        waits.put(id, q);
        try {
            JSONObject h = new JSONObject().put("id", id).put("rt", "res/" + me).put("t", "http").put("url", url).put("m", method).put("ct", ctype == null ? "" : ctype).put("to", timeoutMs);
            publish("req", pack2(h, body));
            byte[] r = q.poll(timeoutMs + 8000, TimeUnit.MILLISECONDS);
            if (r == null) throw new java.net.SocketTimeoutException("мост не ответил через интернет");
            Object[] p = unpack(r);
            JSONObject rh = (JSONObject) p[0];
            if (rh.has("err")) throw new java.net.ConnectException("мост: " + rh.optString("err"));
            return new Object[]{rh.optInt("code"), rh.optString("ct"), p[1]};
        } catch (org.json.JSONException e) { throw new IOException(e); }
        catch (InterruptedException e) { throw new IOException("прервано"); }
        finally { waits.remove(id); }
    }

    /** Файл на принтер через мост: кусками по 64 КБ на мост, потом мост сам отправляет его multipart-запросом. */
    public Object[] upload(String url, java.util.Map<String, String> hdr, byte[] head, InputStream file, long size, byte[] tail,
                           Prog progress) throws IOException {
        if (!connected) throw new java.net.ConnectException("нет связи с мостом через интернет");
        if (size > 120L * 1024 * 1024) throw new IOException("Файл больше 120 МБ — через мост не отправить");
        byte[] all = new byte[(int) size];                    // целиком в память: при обрыве отправка начинается заново
        int off = 0, r;
        while (off < size && (r = file.read(all, off, (int) size - off)) > 0) off += r;
        if (off != size) throw new IOException("Файл изменился во время отправки");
        // Бесплатный сервер-посредник рвёт связь, если слать быстрее ~25 КБ/с (см. кадры камеры) —
        // поэтому куски по 16 КБ и ровная скорость ~20 КБ/с. Мост (любой версии с 11.12) не меняется.
        final int CH = 16384, RATE = 20000, TRIES = 5;
        IOException last = null; long best = 0; int bestAt = 0;
        for (int attempt = 0; attempt < TRIES; attempt++) {
            if (attempt > 0) {
                long until = System.currentTimeMillis() + 90000;   // ждём, пока связь с мостом восстановится
                while (!connected && System.currentTimeMillis() < until) try { Thread.sleep(500); } catch (InterruptedException e) { throw new IOException("прервано"); }
                if (!connected) break;
                if (progress != null) progress.on(0, size);
            }
            String uid = Long.toHexString(rnd.nextLong());           // новый файл на мосту: кусок 0 начинает его заново
            long sent = 0, t0 = System.currentTimeMillis(); int idx = 0;
            try {
                while (sent < size) {
                    int n = (int) Math.min(CH, size - sent);
                    byte[] chunk = java.util.Arrays.copyOfRange(all, (int) sent, (int) sent + n);
                    Object[] res = call(new JSONObject().put("t", "chunk").put("uid", uid).put("i", idx++), chunk, 20000);
                    if ((int) res[0] != 200) throw new IOException("мост не принял часть файла");
                    sent += n;
                    if (progress != null) progress.on(sent, size);
                    long ahead = sent * 1000 / RATE - (System.currentTimeMillis() - t0);
                    if (ahead > 0) try { Thread.sleep(ahead); } catch (InterruptedException e) { throw new IOException("прервано"); }
                }
                JSONObject h = new JSONObject().put("t", "up").put("uid", uid).put("url", url).put("size", size)
                        .put("head", new String(head, StandardCharsets.ISO_8859_1)).put("tail", new String(tail, StandardCharsets.ISO_8859_1));
                JSONObject hj = new JSONObject();
                for (Map.Entry<String, String> e : hdr.entrySet()) hj.put(e.getKey(), e.getValue());
                h.put("hdr", hj);
                return call(h, new byte[0], 180000);
            } catch (org.json.JSONException e) { throw new IOException(e); }
            catch (java.net.SocketTimeoutException | java.net.ConnectException e) { last = e; if (sent >= best) { best = sent; bestAt = idx; } }   // кусок потерялся — заново с начала
        }
        int total = (int) ((size + CH - 1) / CH);
        throw new java.net.SocketTimeoutException("связь с мостом рвётся (" + TRIES + " попыток, дальше всего — кусок " + bestAt + " из " + total + ", "
                + (best * 100 / Math.max(1, size)) + "%)" + (last != null ? ": " + last.getMessage() : ""));
    }

    private Object[] call(JSONObject h, byte[] body, int timeoutMs) throws IOException {
        usedAt = System.currentTimeMillis();
        String id = Long.toHexString(rnd.nextLong());
        LinkedBlockingQueue<byte[]> q = new LinkedBlockingQueue<>();
        waits.put(id, q);
        try {
            h.put("id", id).put("rt", "res/" + me).put("to", timeoutMs);
            publish("req", pack2(h, body));
            byte[] r = q.poll(timeoutMs + 8000, TimeUnit.MILLISECONDS);
            if (r == null) throw new java.net.SocketTimeoutException("мост не ответил через интернет");
            Object[] p = unpack(r);
            JSONObject rh = (JSONObject) p[0];
            if (rh.has("err")) throw new java.net.ConnectException("мост: " + rh.optString("err"));
            return new Object[]{rh.optInt("code"), rh.optString("ct"), p[1]};
        } catch (org.json.JSONException e) { throw new IOException(e); }
        catch (InterruptedException e) { throw new IOException("прервано"); }
        finally { waits.remove(id); }
    }

    /** Поток кадров камеры по адресу в домашней сети. sink вернул false — хватит. */
    public void stream(String url, CameraHub.Sink sink) throws IOException {
        String cid = hex(sha(url)).substring(0, 12);
        LinkedBlockingQueue<byte[]> q = new LinkedBlockingQueue<>();
        cams.put(cid, q);
        try {
            long askAt = 0, gotAt = System.currentTimeMillis();
            while (alive) {
                long now = System.currentTimeMillis();
                if (now - askAt > 6000) {
                    askAt = now;
                    if (connected) try { publish("req", pack2(new JSONObject().put("t", "cam").put("url", url).put("cid", cid), new byte[0])); } catch (Exception ignored) { }
                }
                byte[] f = q.poll(1000, TimeUnit.MILLISECONDS);
                if (f != null) { gotAt = now; byte[] last = f; while ((f = q.poll()) != null) last = f; if (!sink.frame(last)) return; }
                else if (now - gotAt > 20000) throw new IOException("камера через мост не даёт кадров");
                if (Thread.currentThread().isInterrupted()) return;
            }
        } catch (InterruptedException e) { /* выход */ }
        finally { cams.remove(cid); }
    }

    // ------------------------------------------------------------------ мост
    private void onRequest(byte[] data) {
        try {
            Object[] p = unpack(data);
            JSONObject h = (JSONObject) p[0];
            if ("cam".equals(h.optString("t"))) {
                String url = h.getString("url"), cid = h.getString("cid");
                Long was = camWant.put(url, System.currentTimeMillis() + 15000);
                if (was == null) new Thread(() -> camPump(url, cid), "relay-cam").start();
                return;
            }
            if ("chunk".equals(h.optString("t")) || "up".equals(h.optString("t"))) { new Thread(() -> onUpload(h, (byte[]) p[1]), "relay-up").start(); return; }
            new Thread(() -> {
                JSONObject r = new JSONObject();
                byte[] body = new byte[0];
                try {
                    r.put("id", h.getString("id"));
                    HttpURLConnection c = FfClient.open(h.getString("url"));
                    try {
                        c.setConnectTimeout(6000); c.setReadTimeout(Math.max(3000, h.optInt("to", 15000)));
                        c.setRequestMethod(h.optString("m", "GET"));
                        if (p[1] != null && ((byte[]) p[1]).length > 0) {
                            c.setDoOutput(true);
                            if (!h.optString("ct").isEmpty()) c.setRequestProperty("Content-Type", h.optString("ct"));
                            byte[] b = (byte[]) p[1];
                            c.setFixedLengthStreamingMode(b.length);
                            try (OutputStream os = c.getOutputStream()) { os.write(b); }
                        }
                        int code = c.getResponseCode();
                        InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
                        body = readAll(in);
                        r.put("code", code).put("ct", c.getContentType() == null ? "" : c.getContentType());
                    } finally { c.disconnect(); }
                } catch (Exception e) { try { r.put("err", e.getClass().getSimpleName() + ": " + e.getMessage()); } catch (Exception ignored) { } }
                try { publish(h.optString("rt"), pack2(r, body)); } catch (Exception ignored) { }
            }, "relay-http").start();
        } catch (Exception ignored) { }
    }

    /** Мост: копит файл по кускам и сам загружает его на принтер (из домашней сети). */
    private void onUpload(JSONObject h, byte[] data) {
        JSONObject r = new JSONObject();
        byte[] body = new byte[0];
        File f = new File(System.getProperty("java.io.tmpdir", "/data/local/tmp"), "relay_up_" + h.optString("uid").replaceAll("[^0-9a-f]", "") + ".bin");
        try {
            r.put("id", h.getString("id"));
            if ("chunk".equals(h.optString("t"))) {
                try (java.io.FileOutputStream o = new java.io.FileOutputStream(f, h.optInt("i") > 0)) { if (data != null) o.write(data); }
                r.put("code", 200);
            } else {
                byte[] head = h.optString("head").getBytes(StandardCharsets.ISO_8859_1), tail = h.optString("tail").getBytes(StandardCharsets.ISO_8859_1);
                if (f.length() != h.optLong("size")) throw new IOException("файл дошёл не целиком");
                HttpURLConnection c = FfClient.open(h.getString("url"));
                try {
                    c.setConnectTimeout(6000); c.setReadTimeout(180000);
                    c.setRequestMethod("POST"); c.setDoOutput(true);
                    JSONObject hd = h.optJSONObject("hdr");
                    if (hd != null) for (java.util.Iterator<String> it = hd.keys(); it.hasNext(); ) { String k = it.next(); c.setRequestProperty(k, hd.getString(k)); }
                    c.setFixedLengthStreamingMode(head.length + f.length() + tail.length);
                    try (OutputStream os = c.getOutputStream(); java.io.FileInputStream in = new java.io.FileInputStream(f)) {
                        os.write(head);
                        byte[] b = new byte[65536]; int n;
                        while ((n = in.read(b)) > 0) os.write(b, 0, n);
                        os.write(tail);
                    }
                    int code = c.getResponseCode();
                    body = readAll(code >= 400 ? c.getErrorStream() : c.getInputStream());
                    r.put("code", code).put("ct", c.getContentType() == null ? "" : c.getContentType());
                } finally { c.disconnect(); f.delete(); }
            }
        } catch (Exception e) { f.delete(); try { r.put("err", e.getClass().getSimpleName() + ": " + e.getMessage()); } catch (Exception ignored) { } }
        try { publish(h.optString("rt"), pack2(r, body)); } catch (Exception ignored) { }
    }

    private void camPump(String url, String cid) {
        try {
            final long[] sent = {0};
            CameraHub.read(url, 15000, j -> {
                Long until = camWant.get(url);
                if (until == null || System.currentTimeMillis() > until || !alive) return false;
                long now = System.currentTimeMillis();
                if (now - sent[0] < (camWant.size() > 1 ? 1000 : 600)) return true;   // ~1–1,5 кадра/с: больше бесплатный сервер не держит и рвёт связь
                sent[0] = now;
                try { publish("cam/" + cid, seal(shrink.apply(j))); } catch (Exception e) { return false; }
                return true;
            });
        } catch (Throwable ignored) { }
        finally { camWant.remove(url); }
    }

    // ------------------------------------------------------------------ MQTT 3.1.1
    private void loop() {
        int bi = 0;
        while (alive) {
            String host = BROKERS[bi % BROKERS.length];
            long upAt = 0; boolean deaf = false;
            try {
                connect(host); upAt = System.currentTimeMillis();
                broker = host; state = "подключено (" + host + ")";
                long hbAt = 0, pingAt = System.currentTimeMillis(), since = System.currentTimeMillis();
                DataInputStream in = new DataInputStream(sock.getInputStream());
                sock.setSoTimeout(1000);
                while (alive) {
                    long now = System.currentTimeMillis();
                    if (server && now - hbAt > 10000) { hbAt = now; publish("hb", seal(("" + now).getBytes(StandardCharsets.UTF_8))); }
                    if (now - pingAt > 20000) { pingAt = now; write(new byte[]{(byte) 0xC0, 0}); }
                    if (!server && now - since > 30000 && now - lastHb > 30000) { deaf = true; throw new IOException("мост не слышен на " + host); }   // мост на другом сервере — следующий
                    int t;
                    try { t = in.read(); } catch (java.net.SocketTimeoutException e) { continue; }
                    if (t < 0) throw new IOException("сервер закрыл связь");
                    sock.setSoTimeout(30000);
                    int len = remLen(in);
                    byte[] b = new byte[len]; in.readFully(b);
                    sock.setSoTimeout(1000);
                    if ((t & 0xF0) == 0x30) {
                        int tl = ((b[0] & 255) << 8) | (b[1] & 255);
                        String topic = new String(b, 2, tl, StandardCharsets.UTF_8);
                        int off = 2 + tl + (((t >> 1) & 3) > 0 ? 2 : 0);
                        byte[] payload = java.util.Arrays.copyOfRange(b, off, b.length);
                        onMessage(topic.substring(Math.min(topic.length(), base.length())), payload);
                    }
                }
            } catch (Exception e) {
                state = "нет связи: " + e.getMessage();
            } finally {
                connected = false;
                try { if (sock != null) sock.close(); } catch (Exception ignored) { }
            }
            boolean stay = upAt > 0 && !deaf && System.currentTimeMillis() - upAt > 60000;   // связь была и оборвалась — тот же сервер, второй телефон там
            if (!stay) bi++;
            try { Thread.sleep(stay ? 1500 : bi % BROKERS.length == 0 ? 5000 : 500); } catch (InterruptedException e) { return; }
        }
    }

    private void onMessage(String sub, byte[] p) {
        try {
            if (sub.equals("hb")) { open(p); lastHb = System.currentTimeMillis(); return; }
            if (server && sub.equals("req")) { onRequest(open(p)); return; }
            if (sub.startsWith("res/")) {
                byte[] d = open(p);
                JSONObject h = (JSONObject) unpack(d)[0];
                LinkedBlockingQueue<byte[]> q = waits.get(h.optString("id"));
                if (q != null) q.offer(d);
                lastHb = System.currentTimeMillis();
                return;
            }
            if (sub.startsWith("cam/")) {
                LinkedBlockingQueue<byte[]> q = cams.get(sub.substring(4));
                if (q != null) { q.offer(open(p)); lastHb = System.currentTimeMillis(); }
            }
        } catch (Exception ignored) { }    // чужое или испорченное — молча мимо
    }

    private void connect(String host) throws IOException {
        Socket s;
        s = null;
        if (TLS) try {
            s = javax.net.ssl.SSLSocketFactory.getDefault().createSocket();
            s.connect(new InetSocketAddress(host, PORT_TLS), 8000);
            ((javax.net.ssl.SSLSocket) s).startHandshake();
        } catch (IOException e) { try { if (s != null) s.close(); } catch (Exception ignored) { } s = null; }   // порт закрыт у оператора — без TLS (данные всё равно зашифрованы AES)
        if (s == null) { s = new Socket(); s.connect(new InetSocketAddress(host, PORT_PLAIN), 8000); }
        s.setTcpNoDelay(true);
        s.setSoTimeout(10000);
        sock = s; out = s.getOutputStream();
        String cid = "c5" + me + (server ? "s" : "c");
        ByteArrayOutputStream v = new ByteArrayOutputStream();
        str(v, "MQTT"); v.write(4); v.write(0x02); v.write(0); v.write(45);    // MQTT 3.1.1, clean session, keepalive 45 с
        str(v, cid);
        write(packet(0x10, v.toByteArray()));
        DataInputStream in = new DataInputStream(s.getInputStream());
        int t = in.read(); int l = remLen(in); byte[] b = new byte[l]; in.readFully(b);
        if (t != 0x20 || l < 2 || b[1] != 0) throw new IOException("сервер не принял подключение");
        ByteArrayOutputStream sv = new ByteArrayOutputStream();
        int id = pid++; sv.write(id >> 8); sv.write(id);
        if (server) { str(sv, base + "req"); sv.write(0); }
        else { str(sv, base + "res/" + me); sv.write(0); str(sv, base + "cam/+"); sv.write(0); }
        str(sv, base + "hb"); sv.write(0);
        write(packet(0x82, sv.toByteArray()));
        connected = true;
    }

    public void publish(String sub, byte[] payload) throws IOException {
        if (!connected) throw new IOException("нет связи");
        ByteArrayOutputStream v = new ByteArrayOutputStream(payload.length + 64);
        str(v, base + sub);
        v.write(payload, 0, payload.length);
        write(packet(0x30, v.toByteArray()));
    }

    private void write(byte[] b) throws IOException {
        OutputStream o = out;
        if (o == null) throw new IOException("нет связи");
        synchronized (this) { o.write(b); o.flush(); }
    }

    private static byte[] packet(int type, byte[] body) {
        ByteArrayOutputStream p = new ByteArrayOutputStream(body.length + 5);
        p.write(type);
        int l = body.length;
        do { int d = l % 128; l /= 128; if (l > 0) d |= 128; p.write(d); } while (l > 0);
        p.write(body, 0, body.length);
        return p.toByteArray();
    }

    private static int remLen(InputStream in) throws IOException {
        int m = 1, v = 0, d;
        do { d = in.read(); if (d < 0) throw new IOException("обрыв"); v += (d & 127) * m; m *= 128; } while ((d & 128) != 0);
        return v;
    }

    private static void str(ByteArrayOutputStream o, String s) {
        byte[] b = s.getBytes(StandardCharsets.UTF_8);
        o.write(b.length >> 8); o.write(b.length); o.write(b, 0, b.length);
    }

    // ------------------------------------------------------------------ упаковка и шифр
    static byte[] pack(JSONObject h, byte[] body) {
        byte[] hb = h.toString().getBytes(StandardCharsets.UTF_8);
        if (body == null) body = new byte[0];
        byte[] r = new byte[4 + hb.length + body.length];
        r[0] = (byte) (hb.length >> 24); r[1] = (byte) (hb.length >> 16); r[2] = (byte) (hb.length >> 8); r[3] = (byte) hb.length;
        System.arraycopy(hb, 0, r, 4, hb.length);
        System.arraycopy(body, 0, r, 4 + hb.length, body.length);
        return r;
    }

    static Object[] unpack(byte[] d) throws org.json.JSONException {
        int n = ((d[0] & 255) << 24) | ((d[1] & 255) << 16) | ((d[2] & 255) << 8) | (d[3] & 255);
        return new Object[]{new JSONObject(new String(d, 4, n, StandardCharsets.UTF_8)), java.util.Arrays.copyOfRange(d, 4 + n, d.length)};
    }

    byte[] seal(byte[] plain) throws IOException {
        try {
            byte[] iv = new byte[12]; rnd.nextBytes(iv);
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.ENCRYPT_MODE, key, new GCMParameterSpec(128, iv));
            byte[] e = c.doFinal(plain);
            byte[] r = new byte[12 + e.length];
            System.arraycopy(iv, 0, r, 0, 12); System.arraycopy(e, 0, r, 12, e.length);
            return r;
        } catch (Exception e) { throw new IOException(e); }
    }

    byte[] open(byte[] sealed) throws Exception {
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.DECRYPT_MODE, key, new GCMParameterSpec(128, sealed, 0, 12));
        return c.doFinal(sealed, 12, sealed.length - 12);
    }

    private byte[] pack2(JSONObject h, byte[] b) throws IOException { return seal(pack(h, b)); }

    static byte[] readAll(InputStream in) throws IOException {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        if (in == null) return new byte[0];
        byte[] b = new byte[16384]; int n;
        while ((n = in.read(b)) > 0) { bo.write(b, 0, n); if (bo.size() > 4_000_000) break; }
        return bo.toByteArray();
    }

    static byte[] sha(String s) {
        try { return MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8)); }
        catch (Exception e) { throw new RuntimeException(e); }
    }

    static String hex(byte[] b) { StringBuilder s = new StringBuilder(); for (byte x : b) s.append(String.format("%02x", x)); return s.toString(); }

    public static String newSecret() { byte[] b = new byte[16]; new SecureRandom().nextBytes(b); return hex(b); }
}
