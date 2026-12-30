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
 * Версия 2 (27.12.2026): связь держится сразу на всех трёх серверах — упал один, работают остальные; молчащая связь замечается
 * и поднимается сама; запрос без ответа повторяется с тем же номером (мост второй раз его не выполняет); файл идёт сжатым,
 * по кускам с подтверждением, и после обрыва продолжается с того же места. Со старой стороной (версия 1) работает по-старому.
 * Без зависимостей от Android (кроме org.json): проверяется на компьютере (test/relay/run.sh).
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
    private volatile boolean alive = true;
    private final Link[] links;
    private volatile Link cur;                           // клиент: через какой сервер сейчас говорим
    private volatile int peer;                           // клиент: версия моста (1 — старый, 2 — новый)
    private volatile long skew;                          // клиент: часы моста минус свои
    public volatile String broker = "", state = "не подключено";
    public volatile long lastHb;                         // клиент: когда последний раз слышали мост
    private final Map<String, LinkedBlockingQueue<byte[]>> waits = new ConcurrentHashMap<>();
    private final Map<String, LinkedBlockingQueue<byte[]>> cams = new ConcurrentHashMap<>();
    private final Map<String, Long> camWant = new ConcurrentHashMap<>();   // мост: адрес → до какого времени слать
    private final Map<String, Link> camLink = new ConcurrentHashMap<>();   // мост: кому слать кадры — через тот сервер, откуда просили
    private static final byte[] BUSY = new byte[0];
    private final java.util.LinkedHashMap<String, byte[]> done = new java.util.LinkedHashMap<>();   // мост: номера запросов и готовые ответы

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
        if (r == null) return false;
        String h = hostOf(url);
        if (!isHome(h)) return false;
        if (away) return true;                           // не дома прямого пути нет: даже если связь моргнула, ждём мост, а не стучимся в пустоту
        if (!r.ready()) return false;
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
    /** Напрямую принтер отвечает — забыть прошлую неудачу, больше не ходить через мост. */
    public static void reached(String url) { failAt.remove(hostOf(url)); }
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
        links = new Link[BROKERS.length];
        for (int i = 0; i < links.length; i++) links[i] = new Link(BROKERS[i], i);
        for (Link l : links) { Thread t = new Thread(l::loop, (server ? "relay-srv-" : "relay-cli-") + l.host); t.setDaemon(true); t.start(); }
        Thread w = new Thread(this::watch, "relay-watch"); w.setDaemon(true); w.start();
    }

    public boolean ready() { return server ? any() != null : best() != null; }
    public boolean modern() { return peer >= 2; }
    public void close() { alive = false; for (Link l : links) l.drop("закрыто"); }
    /** Сменилась сеть (Wi-Fi ↔ мобильный): старые соединения мертвы, поднять заново сразу. */
    public void kick() { for (Link l : links) { l.fails = 0; l.drop("сменилась сеть"); } }

    private Link any() { for (Link l : links) if (l.connected) return l; return null; }
    /** Через какой сервер слышно мост. Держимся одного, пока он хорош. */
    private Link best() {
        long now = System.currentTimeMillis(); Link c = cur;
        if (c != null && c.good(now)) return c;
        Link b = null;
        for (Link l : links) if (l.heard(now) && (b == null || (l.badUntil < b.badUntil) || (l.badUntil == b.badUntil && l.lastHb > b.lastHb))) b = l;
        if (b != null) { cur = b; broker = b.host; }
        return b;
    }
    private Link waitBest(long ms) throws IOException {
        long until = System.currentTimeMillis() + ms; Link l;
        while ((l = best()) == null) {
            if (!alive || System.currentTimeMillis() > until) throw new java.net.ConnectException(any() == null ? "нет интернета или серверы связи не отвечают (" + state + ")" : "мост молчит — проверьте, что телефон у принтера включён и у него есть интернет");
            try { Thread.sleep(200); } catch (InterruptedException e) { throw new IOException("прервано"); }
        }
        return l;
    }

    /** Сторож: связь, которая молчит или в которой застряла отправка, закрывается — поток связи поднимет её заново. */
    private void watch() {
        while (alive) {
            long now = System.currentTimeMillis(); StringBuilder sb = new StringBuilder(); int ok = 0; String err = "";
            for (Link l : links) {
                long w = l.writeAt;
                if (w > 0 && now - w > 15000) l.drop("отправка застряла");
                else if (l.connected && now - l.lastIn > 45000) l.drop("сервер молчит");
                else if (!l.connected && l.openAt > 0 && now - l.openAt > 25000) l.drop("подключение застряло");
                if (l.connected) { ok++; sb.append(sb.length() > 0 ? ", " : "").append(l.host); } else if (!l.err.isEmpty()) err = l.err;
            }
            state = ok > 0 ? "подключено (" + sb + ")" : "нет связи: " + err;
            try { Thread.sleep(1000); } catch (InterruptedException e) { return; }
        }
    }

    // ------------------------------------------------------------------ клиент
    /** HTTP-запрос в домашней сети через мост. Возвращает {код, тип, тело}. */
    public Object[] http(String url, String method, String ctype, byte[] body, int timeoutMs) throws IOException {
        try { return call(new JSONObject().put("t", "http").put("url", url).put("m", method).put("ct", ctype == null ? "" : ctype), body, timeoutMs, null); }
        catch (org.json.JSONException e) { throw new IOException(e); }
    }

    /** Запрос мосту. Новый мост: нет ответа 3 с — тот же номер ещё раз, через другой сервер. via != null — только через этот сервер, без повторов. */
    private Object[] call(JSONObject h, byte[] body, int timeoutMs, Link via) throws IOException {
        usedAt = System.currentTimeMillis();
        String id = Long.toHexString(rnd.nextLong());
        LinkedBlockingQueue<byte[]> q = new LinkedBlockingQueue<>();
        waits.put(id, q);
        try {
            h.put("id", id).put("rt", "res/" + me).put("to", timeoutMs);
            long until = System.currentTimeMillis() + timeoutMs + (via == null ? 8000 : 0); byte[] r = null;
            Link l = via != null ? via : waitBest(Math.min(8000, timeoutMs));
            boolean again = via == null && (peer >= 2 || "GET".equals(h.optString("m")));   // старый мост повторов не узнаёт: повторять можно только чтение
            while (r == null) {
                long now = System.currentTimeMillis();
                if (now >= until) throw new java.net.SocketTimeoutException("мост не ответил через интернет");
                h.put("ts", now + skew);
                boolean sent = false;
                try { l.publish("req", pack2(h, body)); sent = true; } catch (IOException e) { if (via != null) throw new java.net.SocketTimeoutException("связь оборвалась"); }
                long step = !sent ? 300 : again ? Math.min(3000, until - now) : until - now;
                r = q.poll(Math.max(1, step), TimeUnit.MILLISECONDS);
                if (r == null) { if (sent) l.badUntil = System.currentTimeMillis() + 30000; Link b = best(); if (b != null) l = b; }
            }
            Object[] p = unpack(r);
            JSONObject rh = (JSONObject) p[0];
            if (rh.has("err")) throw new java.net.ConnectException("мост: " + rh.optString("err"));
            return new Object[]{rh.optInt("code"), rh.optString("ct"), p[1]};
        } catch (org.json.JSONException e) { throw new IOException(e); }
        catch (InterruptedException e) { throw new IOException("прервано"); }
        finally { waits.remove(id); }
    }

    static final int CH = 16384;
    public static int RATE = 20000;                      // байт/с на один сервер: быстрее бесплатные серверы рвут связь

    /** Файл на принтер через мост. */
    public Object[] upload(String url, java.util.Map<String, String> hdr, byte[] head, InputStream file, long size, byte[] tail,
                           Prog progress) throws IOException {
        waitBest(30000);
        if (size > 300L * 1024 * 1024) throw new IOException("Файл больше 300 МБ — через мост не отправить");
        JSONObject up;
        try {
            JSONObject hj = new JSONObject();
            for (Map.Entry<String, String> e : hdr.entrySet()) hj.put(e.getKey(), e.getValue());
            up = new JSONObject().put("url", url).put("size", size).put("head", new String(head, StandardCharsets.ISO_8859_1)).put("tail", new String(tail, StandardCharsets.ISO_8859_1)).put("hdr", hj);
        } catch (org.json.JSONException e) { throw new IOException(e); }
        return peer >= 2 ? uploadNew(up, file, size, progress) : uploadOld(up, file, size, progress);
    }

    /** Новый мост: сжать, послать куски через все серверы разом, каждый с подтверждением; что уже дошло раньше — не слать. */
    private Object[] uploadNew(JSONObject up, InputStream file, long size, Prog progress) throws IOException {
        File gz = File.createTempFile("relay_send", ".gz");
        try {
            MessageDigest d = MessageDigest.getInstance("SHA-256"); long n0 = 0;
            try (OutputStream o = new java.util.zip.GZIPOutputStream(new java.io.BufferedOutputStream(new java.io.FileOutputStream(gz), 65536), 65536)) {
                byte[] b = new byte[65536]; int n;
                while ((n = file.read(b)) > 0) { o.write(b, 0, n); d.update(b, 0, n); n0 += n; }
            }
            if (n0 != size) throw new IOException("Файл изменился во время отправки");
            final long len = gz.length(); final int total = (int) ((len + CH - 1) / CH);
            final String sha = hex(d.digest()), uid = hex(sha(sha + len)).substring(0, 24);
            try (java.io.RandomAccessFile rf = new java.io.RandomAccessFile(gz, "r")) {
                for (int round = 0; ; round++) {
                    byte[] map = (byte[]) call(new JSONObject().put("t", "have").put("uid", uid).put("len", len).put("n", total), null, 15000, null)[2];
                    final java.util.concurrent.ConcurrentLinkedDeque<Integer> todo = new java.util.concurrent.ConcurrentLinkedDeque<>();
                    for (int i = 0; i < total; i++) if (i >= map.length || map[i] == 0) todo.add(i);
                    final java.util.concurrent.atomic.AtomicInteger got = new java.util.concurrent.atomic.AtomicInteger(total - todo.size());
                    final java.util.concurrent.atomic.AtomicLong lastOk = new java.util.concurrent.atomic.AtomicLong(System.currentTimeMillis());
                    final boolean[] stop = {false}; final String[] why = {""};
                    if (progress != null) progress.on(size * got.get() / total, size);
                    Thread[] ts = new Thread[links.length];
                    for (int j = 0; j < links.length; j++) {
                        final Link l = links[j];
                        ts[j] = new Thread(() -> {
                            while (!stop[0] && alive && got.get() < total) {
                                if (!l.heard(System.currentTimeMillis())) { nap(300); continue; }
                                Integer i = todo.poll();
                                if (i == null) { nap(100); continue; }     // остальные куски в пути у соседей: вернутся — возьмём
                                long t0 = System.currentTimeMillis(); boolean ok = false;
                                try {
                                    byte[] c = new byte[(int) Math.min(CH, len - (long) i * CH)];
                                    synchronized (rf) { rf.seek((long) i * CH); rf.readFully(c); }
                                    ok = (int) call(new JSONObject().put("t", "part").put("uid", uid).put("i", i), c, 10000, l)[0] == 200;
                                } catch (Exception e) { why[0] = String.valueOf(e.getMessage()); }
                                if (ok) { got.incrementAndGet(); lastOk.set(System.currentTimeMillis()); long rest = CH * 1000L / RATE - (System.currentTimeMillis() - t0); if (rest > 0) nap(rest); }
                                else { todo.addFirst(i); nap(1000); }
                            }
                        }, "relay-send-" + j);
                        ts[j].setDaemon(true); ts[j].start();
                    }
                    try {
                        while (got.get() < total) {
                            if (!alive) throw new IOException("связь с мостом закрыта");
                            if (System.currentTimeMillis() - lastOk.get() > 180000) throw new java.net.SocketTimeoutException("3 минуты нет связи с мостом, дошло " + (100L * got.get() / total) + "% (" + why[0] + "). Отправьте ещё раз — продолжится с этого места");
                            Thread.sleep(300);
                            if (progress != null) progress.on(size * got.get() / total, size);
                        }
                    } finally { stop[0] = true; }
                    up.put("t", "up2").put("uid", uid).put("sha", sha);
                    Object[] r = call(up, null, 300000, null);
                    if ((int) r[0] == 409 && round < 2) continue;      // мост чего-то недосчитался — дослать
                    if ((int) r[0] == 409) throw new IOException("файл на мосту собрался не целиком");
                    return r;
                }
            }
        } catch (InterruptedException e) { throw new IOException("прервано"); }
        catch (java.security.NoSuchAlgorithmException | org.json.JSONException e) { throw new IOException(e); }
        finally { gz.delete(); }
    }
    private static void nap(long ms) { try { Thread.sleep(ms); } catch (InterruptedException ignored) { } }

    /** Старый мост (до 1.5): куски строго по порядку, потерялся один — файл с начала. */
    private Object[] uploadOld(JSONObject up, InputStream file, long size, Prog progress) throws IOException {
        if (size > 120L * 1024 * 1024) throw new IOException("Файл больше 120 МБ — обновите «C5 Мост» на телефоне у принтера");
        byte[] all = new byte[(int) size]; int off = 0, r;
        while (off < size && (r = file.read(all, off, (int) size - off)) > 0) off += r;
        if (off != size) throw new IOException("Файл изменился во время отправки");
        final int TRIES = 5; IOException last = null; long best = 0;
        for (int attempt = 0; attempt < TRIES; attempt++) {
            Link l = waitBest(90000);
            if (progress != null) progress.on(0, size);
            String uid = Long.toHexString(rnd.nextLong());
            long sent = 0, t0 = System.currentTimeMillis(); int idx = 0;
            try {
                while (sent < size) {
                    int n = (int) Math.min(CH, size - sent);
                    Object[] res = call(new JSONObject().put("t", "chunk").put("uid", uid).put("i", idx++), java.util.Arrays.copyOfRange(all, (int) sent, (int) sent + n), 28000, l);
                    if ((int) res[0] != 200) throw new IOException("мост не принял часть файла");
                    sent += n;
                    if (progress != null) progress.on(sent, size);
                    long ahead = sent * 1000 / RATE - (System.currentTimeMillis() - t0);
                    if (ahead > 0) Thread.sleep(ahead);
                }
                return call(up.put("t", "up").put("uid", uid), new byte[0], 180000, l);
            } catch (org.json.JSONException e) { throw new IOException(e); }
            catch (InterruptedException e) { throw new IOException("прервано"); }
            catch (java.net.SocketTimeoutException | java.net.ConnectException e) { last = e; best = Math.max(best, sent); l.badUntil = System.currentTimeMillis() + 60000; }
        }
        throw new java.net.SocketTimeoutException("связь с мостом рвётся (" + TRIES + " попыток, дальше всего " + (best * 100 / Math.max(1, size)) + "%). Обновите «C5 Мост» на телефоне у принтера — новый продолжает с места обрыва"
                + (last != null ? ": " + last.getMessage() : ""));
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
                    if (gotAt < askAt - 9000 && cur != null) cur.badUntil = now + 30000;      // кадров нет — попросить через другой сервер
                    Link l = best();
                    if (l == null) askAt = now - 5000;
                    else try { l.publish("req", pack2(new JSONObject().put("t", "cam").put("url", url).put("cid", cid).put("ts", now + skew), new byte[0])); } catch (Exception ignored) { }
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
    private void onRequest(byte[] data, Link from) {
        try {
            Object[] p = unpack(data);
            JSONObject h = (JSONObject) p[0];
            if (h.has("ts") && Math.abs(System.currentTimeMillis() - h.optLong("ts")) > 600000) return;      // старая чужая запись запроса — не выполнять
            String id = h.optString("id");
            if (h.has("ts") && !id.isEmpty()) synchronized (done) {                                          // повтор: второй раз не выполнять, готовый ответ послать снова
                byte[] was = done.get(id);
                if (was != null) { if (was != BUSY) reply(h, was, from); return; }
                done.put(id, BUSY);
                for (java.util.Iterator<Map.Entry<String, byte[]>> it = done.entrySet().iterator(); done.size() > 3000 && it.hasNext(); ) { it.next(); it.remove(); }
            }
            if ("cam".equals(h.optString("t"))) {
                String url = h.getString("url"), cid = h.getString("cid");
                camLink.put(cid, from);
                Long was = camWant.put(url, System.currentTimeMillis() + 15000);
                if (was == null) new Thread(() -> camPump(url, cid), "relay-cam").start();
                return;
            }
            String t = h.optString("t");
            if (t.equals("have") || t.equals("part") || t.equals("up2")) { new Thread(() -> onUpload2(h, (byte[]) p[1], from), "relay-up2").start(); return; }
            if (t.equals("chunk") || t.equals("up")) { new Thread(() -> onUpload(h, (byte[]) p[1], from), "relay-up").start(); return; }
            new Thread(() -> {
                JSONObject r = new JSONObject();
                byte[] body = new byte[0];
                try {
                    r.put("id", h.getString("id"));
                    byte[] b = (byte[]) p[1]; String url = own(h.getString("url")); Object[] a;
                    try { a = ask(url, h, b); }
                    catch (IOException e) { String u2 = connectFail(e) ? moved(url, b) : null; if (u2 == null) throw e; a = ask(u2, h, b); }
                    body = (byte[]) a[2]; r.put("code", a[0]).put("ct", a[1]);
                } catch (Exception e) { try { r.put("err", e.getClass().getSimpleName() + ": " + e.getMessage()); } catch (Exception ignored) { } }
                answer(h, r, body, from);
            }, "relay-http").start();
        } catch (Exception ignored) { }
    }

    private static Object[] ask(String url, JSONObject h, byte[] b) throws IOException {
        HttpURLConnection c = FfClient.open(url);
        try {
            c.setConnectTimeout(6000); c.setReadTimeout(Math.max(3000, h.optInt("to", 15000)));
            c.setRequestMethod(h.optString("m", "GET"));
            if (b != null && b.length > 0) {
                c.setDoOutput(true);
                if (!h.optString("ct").isEmpty()) c.setRequestProperty("Content-Type", h.optString("ct"));
                c.setFixedLengthStreamingMode(b.length);
                try (OutputStream os = c.getOutputStream()) { os.write(b); }
            }
            int code = c.getResponseCode();
            byte[] o = readAll(code >= 400 ? c.getErrorStream() : c.getInputStream());
            return new Object[]{code, c.getContentType() == null ? "" : c.getContentType(), o};
        } finally { c.disconnect(); }
    }

    // ---- адреса дома: роутер иногда меняет их — мост сам находит себя и принтер по-новому
    public static volatile String selfKey = "";          // ключ этого моста: запрос с ним — к самому мосту, какой бы адрес ни стоял
    public static volatile int selfPort = 8080, printerPort = 8898;
    private static final Map<String, String> alias = new ConcurrentHashMap<>();
    private static volatile long scanAt;
    static String own(String url) {
        try {
            URL u = new URL(url); String q = u.getQuery();
            if (!selfKey.isEmpty() && u.getPort() == selfPort && q != null && ("&" + q + "&").contains("&k=" + selfKey + "&")) return new URL(u.getProtocol(), "127.0.0.1", selfPort, u.getFile()).toString();
            String a = alias.get(u.getHost());
            return a == null ? url : new URL(u.getProtocol(), a, u.getPort(), u.getFile()).toString();
        } catch (Exception e) { return url; }
    }
    /** Принтер не ответил по адресу: найти его в домашней сети и проверить серийным номером и кодом из самого запроса. */
    private static String moved(String url, byte[] body) {
        try {
            URL u = new URL(url);
            if (u.getPort() != printerPort || body == null) return null;
            JSONObject j = new JSONObject(new String(body, StandardCharsets.UTF_8));
            if (!j.has("serialNumber")) return null;
            return findPrinter(u, j.optString("serialNumber"), j.optString("checkCode"));
        } catch (Exception e) { return null; }
    }
    private static synchronized String findPrinter(URL u, String sn, String code) throws Exception {
        if (System.currentTimeMillis() - scanAt < 60000) return null;
        scanAt = System.currentTimeMillis();
        java.util.List<String> nets = new java.util.ArrayList<>();
        for (java.net.NetworkInterface ni : java.util.Collections.list(java.net.NetworkInterface.getNetworkInterfaces())) {
            if (!ni.isUp()) continue;
            for (java.net.InetAddress a : java.util.Collections.list(ni.getInetAddresses())) if (a instanceof java.net.Inet4Address && (a.isSiteLocalAddress() || scanLoop && a.isLoopbackAddress())) nets.add(a.getHostAddress().substring(0, a.getHostAddress().lastIndexOf('.') + 1));
        }
        java.util.List<String> open = java.util.Collections.synchronizedList(new java.util.ArrayList<>());
        java.util.concurrent.ExecutorService ex = java.util.concurrent.Executors.newFixedThreadPool(48);
        for (String n : new java.util.LinkedHashSet<>(nets)) for (int i = 1; i < 255; i++) { String ip = n + i; ex.execute(() -> { try (Socket s = new Socket()) { s.connect(new InetSocketAddress(ip, printerPort), 700); open.add(ip); } catch (Exception ignored) { } }); }
        ex.shutdown(); ex.awaitTermination(12, TimeUnit.SECONDS);
        byte[] q = new JSONObject().put("serialNumber", sn).put("checkCode", code).toString().getBytes(StandardCharsets.UTF_8);
        for (String ip : new java.util.ArrayList<>(open)) try {
            Object[] a = ask(new URL("http", ip, printerPort, "/detail").toString(), new JSONObject().put("m", "POST").put("ct", "application/json").put("to", 6000), q);
            if (new JSONObject(new String((byte[]) a[2], StandardCharsets.UTF_8)).optInt("code", -1) != 0) continue;
            for (Map.Entry<String, String> e : alias.entrySet()) if (e.getValue().equals(u.getHost())) e.setValue(ip);
            alias.put(u.getHost(), ip); alias.remove(ip);
            return new URL(u.getProtocol(), ip, u.getPort(), u.getFile()).toString();
        } catch (Exception ignored) { }
        return null;
    }
    static boolean scanLoop;                             // только для проверки на компьютере

    private void answer(JSONObject h, JSONObject r, byte[] body, Link from) {
        try {
            byte[] m = pack2(r, body); String id = h.optString("id");
            if (h.has("ts")) synchronized (done) {
                if (m.length <= 300000) done.put(id, m); else done.remove(id);       // большой ответ не храним: чтение можно выполнить снова
                int i = 0, n = done.size();                                          // старые крупные ответы забыть, а номера помнить: поздний повтор не выполняется
                for (Map.Entry<String, byte[]> e : done.entrySet()) if (i++ < n - 40 && e.getValue().length > 400) e.setValue(BUSY);
            }
            reply(h, m, from);
        } catch (Exception ignored) { }
    }
    private void reply(JSONObject h, byte[] m, Link from) {
        Link l = from.connected ? from : any();
        if (l != null) try { l.publish(h.optString("rt"), m); } catch (Exception ignored) { }
    }

    /** Мост: куски файла в любом порядке; дошедшие помнит на диске (переживает обрыв и перезапуск), потом сам грузит файл на принтер. */
    private static final Object UP = new Object();
    private void onUpload2(JSONObject h, byte[] data, Link from) {
        JSONObject r = new JSONObject(); byte[] body = new byte[0];
        String dir = System.getProperty("java.io.tmpdir", "/data/local/tmp"), uid = h.optString("uid").replaceAll("[^0-9a-f]", "");
        File f = new File(dir, "relay_up2_" + uid + ".gz"), mf = new File(dir, "relay_up2_" + uid + ".map");
        try {
            r.put("id", h.getString("id")); String t = h.optString("t");
            if (t.equals("have")) synchronized (UP) {
                File[] old = new File(dir).listFiles((d, n) -> n.startsWith("relay_up"));
                if (old != null) for (File o : old) if (System.currentTimeMillis() - o.lastModified() > 2 * 86400000L) o.delete();
                int n = h.getInt("n"); long len = h.getLong("len");
                if (n < 1 || n > 40000 || len > (long) n * CH) throw new IOException("неверный размер файла");
                if (mf.length() != n || f.length() != len) {
                    if (new File(dir).getUsableSpace() < len + 20_000_000) throw new IOException("на телефоне-мосту мало места");
                    try (java.io.RandomAccessFile a = new java.io.RandomAccessFile(f, "rw")) { a.setLength(0); a.setLength(len); }
                    try (java.io.FileOutputStream o = new java.io.FileOutputStream(mf)) { o.write(new byte[n]); }
                }
                try (java.io.FileInputStream in = new java.io.FileInputStream(mf)) { body = readAll(in); }
                r.put("code", 200);
            } else if (t.equals("part")) synchronized (UP) {
                int i = h.getInt("i");
                if (i < 0 || i >= mf.length() || (long) i * CH + data.length > f.length()) throw new IOException("неизвестный файл");
                try (java.io.RandomAccessFile a = new java.io.RandomAccessFile(f, "rw")) { a.seek((long) i * CH); a.write(data); }
                try (java.io.RandomAccessFile a = new java.io.RandomAccessFile(mf, "rw")) { a.seek(i); a.write(1); }
                r.put("code", 200);
            } else {
                boolean all = mf.length() > 0;
                if (all) try (java.io.FileInputStream in = new java.io.FileInputStream(mf)) { for (byte b : readAll(in)) all &= b != 0; }
                if (all) {                                                        // весь ли файл и тот ли: сверить до отправки на принтер
                    MessageDigest d = MessageDigest.getInstance("SHA-256"); long n0 = 0;
                    try (InputStream in = new java.util.zip.GZIPInputStream(new java.io.FileInputStream(f), 65536)) { byte[] b = new byte[65536]; int n; while ((n = in.read(b)) > 0) { d.update(b, 0, n); n0 += n; } }
                    catch (IOException e) { n0 = -1; }
                    if (n0 != h.getLong("size") || !hex(d.digest()).equals(h.optString("sha"))) { all = false; f.delete(); mf.delete(); }
                }
                if (!all) r.put("code", 409);
                else {
                    String url = own(h.getString("url")); JSONObject hd = h.getJSONObject("hdr"); Object[] a;
                    try { a = push(url, h, f); }
                    catch (IOException e) { String u2 = connectFail(e) ? findPrinter(new URL(url), hd.optString("serialNumber"), hd.optString("checkCode")) : null; if (u2 == null) throw e; a = push(u2, h, f); }
                    body = (byte[]) a[2]; r.put("code", a[0]).put("ct", a[1]);
                    if ((int) a[0] < 400) { f.delete(); mf.delete(); }                // не принял — файл остаётся, второй раз слать не придётся
                }
            }
        } catch (Exception e) { try { r.put("err", e.getClass().getSimpleName() + ": " + e.getMessage()); } catch (Exception ignored) { } }
        answer(h, r, body, from);
    }
    private static Object[] push(String url, JSONObject h, File gz) throws IOException {
        byte[] head = h.optString("head").getBytes(StandardCharsets.ISO_8859_1), tail = h.optString("tail").getBytes(StandardCharsets.ISO_8859_1);
        HttpURLConnection c = FfClient.open(url);
        try {
            c.setConnectTimeout(6000); c.setReadTimeout(180000); c.setRequestMethod("POST"); c.setDoOutput(true);
            JSONObject hd = h.optJSONObject("hdr");
            if (hd != null) for (java.util.Iterator<String> it = hd.keys(); it.hasNext(); ) { String k = it.next(); c.setRequestProperty(k, hd.optString(k)); }
            c.setFixedLengthStreamingMode(head.length + h.optLong("size") + tail.length);
            try (OutputStream os = c.getOutputStream(); InputStream in = new java.util.zip.GZIPInputStream(new java.io.FileInputStream(gz), 65536)) {
                os.write(head); byte[] b = new byte[65536]; int n; while ((n = in.read(b)) > 0) os.write(b, 0, n); os.write(tail);
            }
            int code = c.getResponseCode();
            byte[] o = readAll(code >= 400 ? c.getErrorStream() : c.getInputStream());
            return new Object[]{code, c.getContentType() == null ? "" : c.getContentType(), o};
        } finally { c.disconnect(); }
    }

    /** Мост: копит файл по кускам и сам загружает его на принтер (из домашней сети). Для старого приложения. */
    private void onUpload(JSONObject h, byte[] data, Link from) {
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
                HttpURLConnection c = FfClient.open(own(h.getString("url")));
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
        answer(h, r, body, from);
    }

    private void camPump(String url, String cid) {
        try {
            final long[] sent = {0};
            CameraHub.read(own(url), 15000, j -> {
                Long until = camWant.get(url);
                if (until == null || System.currentTimeMillis() > until || !alive) return false;
                long now = System.currentTimeMillis();
                if (now - sent[0] < (camWant.size() > 1 ? 1000 : 600)) return true;   // ~1–1,5 кадра/с: больше бесплатный сервер не держит и рвёт связь
                sent[0] = now;
                Link l = camLink.get(cid); if (l == null || !l.connected) l = any();
                if (l != null) try { l.publish("cam/" + cid, seal(shrink.apply(j))); } catch (IOException ignored) { }      // связь моргнула — камеру не бросать
                return true;
            });
        } catch (Throwable ignored) { }
        finally { camWant.remove(url); }
    }

    // ------------------------------------------------------------------ MQTT 3.1.1
    /** Одно соединение с одним сервером. Живёт своей жизнью: упало — поднимается само, остальным не мешает. */
    private final class Link {
        final String host; final int port;
        volatile Socket raw; volatile OutputStream out; volatile boolean connected;
        volatile long lastIn, lastHb, writeAt, openAt, badUntil; volatile int fails; volatile String err = "";
        private final Object nap = new Object(); private int pid = 1;
        Link(String h, int i) { int c = h.indexOf(':'); host = c < 0 ? h : h.substring(0, c); port = c < 0 ? 0 : Integer.parseInt(h.substring(c + 1)); }
        boolean heard(long now) { return connected && now - lastHb < 35000; }
        boolean good(long now) { return heard(now) && badUntil < now; }
        void drop(String why) { if (connected || openAt > 0) err = why; connected = false; Socket s = raw; try { if (s != null) s.close(); } catch (Exception ignored) { } synchronized (nap) { nap.notifyAll(); } }

        void loop() {
            while (alive) {
                long upAt = 0;
                try {
                    openAt = System.currentTimeMillis();
                    InputStream si = connect(); upAt = System.currentTimeMillis(); openAt = 0; lastIn = upAt; err = "";
                    connected = true;
                    long hbAt = 0, pingAt = upAt;
                    DataInputStream in = new DataInputStream(si);
                    while (alive && connected) {
                        long now = System.currentTimeMillis();
                        if (server && now - hbAt > 10000) { hbAt = now; publish("hb", seal((now + ";2").getBytes(StandardCharsets.UTF_8))); }
                        if (now - pingAt > 15000) { pingAt = now; write(new byte[]{(byte) 0xC0, 0}); }
                        int t;
                        try { t = in.read(); } catch (java.net.SocketTimeoutException e) { continue; }
                        if (t < 0) throw new IOException("сервер закрыл связь");
                        raw.setSoTimeout(20000);
                        int len = remLen(in);
                        if (len > 8_000_000) throw new IOException("сбой в потоке");
                        byte[] b = new byte[len]; in.readFully(b);
                        raw.setSoTimeout(1000);
                        lastIn = System.currentTimeMillis();
                        if ((t & 0xF0) == 0x30) {
                            int tl = ((b[0] & 255) << 8) | (b[1] & 255);
                            String topic = new String(b, 2, tl, StandardCharsets.UTF_8);
                            int off = 2 + tl + (((t >> 1) & 3) > 0 ? 2 : 0);
                            onMessage(topic.substring(Math.min(topic.length(), base.length())), java.util.Arrays.copyOfRange(b, off, b.length), this);
                        }
                    }
                } catch (Throwable e) { if (err.isEmpty() || upAt == 0) err = String.valueOf(e.getMessage()); }     // и нехватка памяти тоже: поток связи умирать не должен
                finally {
                    connected = false; openAt = 0; writeAt = 0; lastHb = 0;
                    try { if (raw != null) raw.close(); } catch (Exception ignored) { }
                }
                fails = upAt > 0 && System.currentTimeMillis() - upAt > 60000 ? 0 : fails + 1;
                long pause = Math.min(20000, 1000L << Math.min(5, fails));
                synchronized (nap) { if (alive) try { nap.wait(pause); } catch (InterruptedException e) { return; } }
            }
        }

        private InputStream connect() throws IOException {
            Socket s = null;
            if (TLS) try {
                Socket r = raw = new Socket();
                r.connect(new InetSocketAddress(host, port > 0 ? port : PORT_TLS), 8000);
                r.setSoTimeout(10000);                                     // без предела рукопожатие на моргнувшей сети висело вечно
                javax.net.ssl.SSLSocket ss = (javax.net.ssl.SSLSocket) ((javax.net.ssl.SSLSocketFactory) javax.net.ssl.SSLSocketFactory.getDefault()).createSocket(r, host, port > 0 ? port : PORT_TLS, true);
                ss.startHandshake(); s = ss;
            } catch (IOException e) { try { raw.close(); } catch (Exception ignored) { } if (!alive) throw e; }   // порт закрыт у оператора — без TLS (данные всё равно зашифрованы AES)
            if (s == null) { s = raw = new Socket(); s.connect(new InetSocketAddress(host, port > 0 ? port : PORT_PLAIN), 8000); }
            raw.setTcpNoDelay(true); raw.setSoTimeout(10000);
            out = s.getOutputStream();
            ByteArrayOutputStream v = new ByteArrayOutputStream();
            str(v, "MQTT"); v.write(4); v.write(0x02); v.write(0); v.write(45);    // MQTT 3.1.1, clean session, keepalive 45 с
            str(v, "c5" + me + (server ? "s" : "c"));
            write(packet(0x10, v.toByteArray()));
            DataInputStream in = new DataInputStream(s.getInputStream());
            int t = in.read(); int l = remLen(in); if (l > 1000) throw new IOException("сервер не принял подключение"); byte[] b = new byte[l]; in.readFully(b);
            if (t != 0x20 || l < 2 || b[1] != 0) throw new IOException("сервер не принял подключение");
            ByteArrayOutputStream sv = new ByteArrayOutputStream();
            int id = pid++ & 0x7fff; sv.write(id >> 8); sv.write(id);
            if (server) { str(sv, base + "req"); sv.write(0); }
            else { str(sv, base + "res/" + me); sv.write(0); str(sv, base + "cam/+"); sv.write(0); str(sv, base + "hb"); sv.write(0); }
            write(packet(0x82, sv.toByteArray()));
            raw.setSoTimeout(1000);
            return s.getInputStream();
        }

        void publish(String sub, byte[] payload) throws IOException {
            if (!connected) throw new IOException("нет связи");
            ByteArrayOutputStream v = new ByteArrayOutputStream(payload.length + 64);
            str(v, base + sub);
            v.write(payload, 0, payload.length);
            write(packet(0x30, v.toByteArray()));
        }

        private synchronized void write(byte[] b) throws IOException {
            OutputStream o = out;
            if (o == null) throw new IOException("нет связи");
            writeAt = System.currentTimeMillis();
            try { o.write(b); o.flush(); } finally { writeAt = 0; }
        }
    }

    private void onMessage(String sub, byte[] p, Link l) {
        try {
            if (sub.equals("hb")) {
                String[] v = new String(open(p), StandardCharsets.UTF_8).split(";"); long now = System.currentTimeMillis();
                l.lastHb = lastHb = now; peer = v.length > 1 ? Integer.parseInt(v[1]) : 1; skew = Long.parseLong(v[0]) - now; return;
            }
            if (server && sub.equals("req")) { onRequest(open(p), l); return; }
            if (sub.startsWith("res/")) {
                byte[] d = open(p);
                JSONObject h = (JSONObject) unpack(d)[0];
                LinkedBlockingQueue<byte[]> q = waits.get(h.optString("id"));
                if (q != null) q.offer(d);
                l.lastHb = lastHb = System.currentTimeMillis();
                return;
            }
            if (sub.startsWith("cam/")) {
                LinkedBlockingQueue<byte[]> q = cams.get(sub.substring(4));
                if (q != null) { q.offer(open(p)); l.lastHb = lastHb = System.currentTimeMillis(); }
            }
        } catch (Exception ignored) { }    // чужое или испорченное — молча мимо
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
