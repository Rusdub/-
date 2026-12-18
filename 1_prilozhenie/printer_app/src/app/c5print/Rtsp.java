package app.c5print;

import java.io.BufferedOutputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Минимальный клиент RTSP для IP-камер: проверка адреса (DESCRIBE с паролем Digest/Basic) и запись звука
 * (RTP поверх того же TCP-соединения). Звук G.711 (PCMA/PCMU) сохраняется в WAV, AAC — в .aac (ADTS). Без Android.
 */
public final class Rtsp implements AutoCloseable {
    public final String url, host, user, pass;
    public final int port;
    private Socket s;
    private InputStream in;
    private OutputStream out;
    private int cseq;
    private String auth;                // заголовок Authorization для следующих запросов
    private String realm, nonce, scheme;
    private String session;

    public static final class Track { public String kind = "", codec = "", control = "", config = ""; public int pt, rate = 8000, channels = 1; }

    public static final class Sdp { public String text = ""; public List<Track> tracks = new ArrayList<>(); public String base = ""; }

    public Rtsp(String url) {
        URI u = URI.create(url);
        String ui = u.getRawUserInfo();
        String us = "", pw = "";
        if (ui != null) {
            int i = ui.indexOf(':');
            us = decode(i < 0 ? ui : ui.substring(0, i));
            pw = i < 0 ? "" : decode(ui.substring(i + 1));
        }
        this.user = us; this.pass = pw;
        this.host = u.getHost();
        this.port = u.getPort() > 0 ? u.getPort() : 554;
        String clean = "rtsp://" + host + ":" + port + (u.getRawPath() == null || u.getRawPath().isEmpty() ? "/" : u.getRawPath()) + (u.getRawQuery() == null ? "" : "?" + u.getRawQuery());
        this.url = clean;
    }

    private static String decode(String s) { try { return java.net.URLDecoder.decode(s, "UTF-8"); } catch (Exception e) { return s; } }

    private void connect(int timeoutMs) throws IOException {
        if (s != null) return;
        s = new Socket();
        s.connect(new InetSocketAddress(host, port), timeoutMs);
        s.setSoTimeout(timeoutMs);
        in = new java.io.BufferedInputStream(s.getInputStream(), 1 << 16);
        out = new BufferedOutputStream(s.getOutputStream());
    }

    @Override public void close() {
        try { if (s != null && session != null) send("TEARDOWN", url, null); } catch (Throwable ignored) { }
        try { if (s != null) s.close(); } catch (Throwable ignored) { }
        s = null;
    }

    static final class Resp { int code; Map<String, String> h = new LinkedHashMap<>(); byte[] body = new byte[0]; }

    private void send(String method, String uri, Map<String, String> extra) throws IOException {
        StringBuilder r = new StringBuilder(method).append(' ').append(uri).append(" RTSP/1.0\r\nCSeq: ").append(++cseq).append("\r\nUser-Agent: PechatC5\r\n");
        if (auth != null) r.append("Authorization: ").append(authFor(method, uri)).append("\r\n");
        if (session != null) r.append("Session: ").append(session).append("\r\n");
        if (extra != null) for (Map.Entry<String, String> e : extra.entrySet()) r.append(e.getKey()).append(": ").append(e.getValue()).append("\r\n");
        r.append("\r\n");
        out.write(r.toString().getBytes(StandardCharsets.UTF_8));
        out.flush();
    }

    private Resp read() throws IOException {
        while (true) {
            int b = in.read();
            if (b < 0) throw new IOException("камера закрыла соединение");
            if (b == '$') { skipInterleaved(); continue; }                 // RTP вперемешку с ответом
            StringBuilder line = new StringBuilder().append((char) b);
            String first = readLine(line);
            Resp r = new Resp();
            Matcher m = Pattern.compile("RTSP/1\\.0 (\\d+)").matcher(first);
            if (!m.find()) continue;
            r.code = Integer.parseInt(m.group(1));
            String l;
            while (!(l = readLine(new StringBuilder())).isEmpty()) {
                int i = l.indexOf(':');
                if (i > 0) r.h.put(l.substring(0, i).trim().toLowerCase(Locale.ROOT), l.substring(i + 1).trim());
            }
            int len = 0;
            try { len = Integer.parseInt(r.h.getOrDefault("content-length", "0")); } catch (NumberFormatException ignored) { }
            if (len > 0) { r.body = new byte[len]; new DataInputStream(in).readFully(r.body); }
            return r;
        }
    }

    private String readLine(StringBuilder sb) throws IOException {
        int b;
        while ((b = in.read()) >= 0 && b != '\n') if (b != '\r') sb.append((char) b);
        if (b < 0 && sb.length() == 0) throw new IOException("камера закрыла соединение");
        return sb.toString();
    }

    private void skipInterleaved() throws IOException {
        DataInputStream d = new DataInputStream(in);
        d.readUnsignedByte();
        int len = d.readUnsignedShort();
        d.skipBytes(len);
    }

    /** Запрос с повтором при 401 (Digest или Basic). */
    private Resp req(String method, String uri, Map<String, String> extra) throws IOException {
        send(method, uri, extra);
        Resp r = read();
        if (r.code == 401 && !user.isEmpty()) {
            String w = r.h.getOrDefault("www-authenticate", "");
            scheme = w.toLowerCase(Locale.ROOT).startsWith("digest") ? "Digest" : "Basic";
            realm = param(w, "realm");
            nonce = param(w, "nonce");
            auth = "yes";
            send(method, uri, extra);
            r = read();
        }
        if (r.h.containsKey("session")) session = r.h.get("session").split(";")[0].trim();
        return r;
    }

    private static String param(String h, String k) {
        Matcher m = Pattern.compile(k + "=\"([^\"]*)\"").matcher(h);
        return m.find() ? m.group(1) : "";
    }

    private String authFor(String method, String uri) {
        if ("Basic".equals(scheme))
            return "Basic " + java.util.Base64.getEncoder().encodeToString((user + ":" + pass).getBytes(StandardCharsets.UTF_8));
        String ha1 = md5(user + ":" + realm + ":" + pass), ha2 = md5(method + ":" + uri);
        return "Digest username=\"" + user + "\", realm=\"" + realm + "\", nonce=\"" + nonce + "\", uri=\"" + uri + "\", response=\"" + md5(ha1 + ":" + nonce + ":" + ha2) + "\"";
    }

    static String md5(String s) {
        try {
            byte[] d = MessageDigest.getInstance("MD5").digest(s.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : d) sb.append(String.format("%02x", b));
            return sb.toString();
        } catch (Exception e) { throw new RuntimeException(e); }
    }

    /** DESCRIBE: описание потоков. Код ответа ≠ 200 — исключение с понятным текстом. */
    public Sdp describe(int timeoutMs) throws IOException {
        connect(timeoutMs);
        Map<String, String> h = new LinkedHashMap<>();
        h.put("Accept", "application/sdp");
        Resp r = req("DESCRIBE", url, h);
        if (r.code == 401) throw new IOException("камера не приняла логин или пароль");
        if (r.code == 404) throw new IOException("на камере нет такого адреса потока");
        if (r.code != 200) throw new IOException("камера ответила " + r.code);
        Sdp sdp = parseSdp(new String(r.body, StandardCharsets.UTF_8));
        sdp.base = r.h.getOrDefault("content-base", url);
        return sdp;
    }

    static Sdp parseSdp(String text) {
        Sdp sdp = new Sdp();
        sdp.text = text;
        Track cur = null;
        for (String l : text.split("\r?\n")) {
            if (l.startsWith("m=")) {
                cur = new Track();
                String[] p = l.substring(2).split(" ");
                cur.kind = p[0];
                if (p.length > 3) try { cur.pt = Integer.parseInt(p[3]); } catch (NumberFormatException ignored) { }
                if (cur.pt == 0) { cur.codec = "PCMU"; }
                if (cur.pt == 8) { cur.codec = "PCMA"; }
                sdp.tracks.add(cur);
            } else if (cur != null && l.startsWith("a=rtpmap:")) {
                String[] p = l.substring(9).split(" ", 2);
                if (p.length == 2) {
                    String[] c = p[1].split("/");
                    cur.codec = c[0].toUpperCase(Locale.ROOT);
                    if (c.length > 1) try { cur.rate = Integer.parseInt(c[1].trim()); } catch (NumberFormatException ignored) { }
                    if (c.length > 2) try { cur.channels = Integer.parseInt(c[2].trim()); } catch (NumberFormatException ignored) { }
                }
            } else if (cur != null && l.startsWith("a=control:")) cur.control = l.substring(10).trim();
            else if (cur != null && l.startsWith("a=fmtp:")) {
                Matcher m = Pattern.compile("config=([0-9A-Fa-f]+)").matcher(l);
                if (m.find()) cur.config = m.group(1);
            }
        }
        return sdp;
    }

    static String controlUrl(String base, String control) {
        if (control.isEmpty() || control.equals("*")) return base;
        if (control.startsWith("rtsp://")) return control;
        return base.endsWith("/") ? base + control : base + "/" + control;
    }

    /** Есть ли у камеры звук и в каком виде. */
    public static Track audio(Sdp sdp) {
        for (Track t : sdp.tracks) if (t.kind.equals("audio")) return t;
        return null;
    }

    /**
     * Записать звук seconds секунд. Возвращает файл: .wav (G.711) или .aac (AAC). null — у камеры нет поддерживаемого звука.
     */
    public File recordAudio(File dir, String baseName, int seconds) throws IOException {
        Sdp sdp = describe(8000);
        Track a = audio(sdp);
        if (a == null) return null;
        boolean g711 = a.codec.equals("PCMA") || a.codec.equals("PCMU");
        boolean aac = a.codec.equals("MPEG4-GENERIC");
        if (!g711 && !aac) throw new IOException("звук камеры в формате " + a.codec + " — такой пока не записываю");
        String tu = controlUrl(sdp.base, a.control);
        Map<String, String> h = new LinkedHashMap<>();
        h.put("Transport", "RTP/AVP/TCP;unicast;interleaved=0-1");
        Resp r = req("SETUP", tu, h);
        if (r.code != 200) throw new IOException("камера не отдала звук (SETUP " + r.code + ")");
        h.clear();
        h.put("Range", "npt=0.000-");
        r = req("PLAY", sdp.base, h);
        if (r.code != 200) throw new IOException("камера не начала поток (PLAY " + r.code + ")");
        File f = new File(dir, baseName + (g711 ? ".wav" : ".aac"));
        long end = System.currentTimeMillis() + seconds * 1000L;
        DataInputStream d = new DataInputStream(in);
        try (OutputStream o = new BufferedOutputStream(new FileOutputStream(f))) {
            if (g711) o.write(new byte[44]);                                  // заголовок WAV допишем в конце
            long samples = 0;
            int[] aacCfg = aac ? aacConfig(a.config, a.rate, a.channels) : null;
            while (System.currentTimeMillis() < end) {
                int b = d.read();
                if (b < 0) break;
                if (b != '$') { readLine(new StringBuilder().append((char) b)); continue; }   // посторонний ответ — пропустить строку
                int ch = d.readUnsignedByte(), len = d.readUnsignedShort();
                byte[] pkt = new byte[len];
                d.readFully(pkt);
                if (ch != 0 || len < 12) continue;
                int cc = pkt[0] & 0x0F;
                boolean ext = (pkt[0] & 0x10) != 0;
                int off = 12 + cc * 4;
                if (ext && off + 4 <= len) off += 4 + (((pkt[off + 2] & 0xFF) << 8 | (pkt[off + 3] & 0xFF)) * 4);
                int pad = (pkt[0] & 0x20) != 0 ? pkt[len - 1] & 0xFF : 0;
                int n = len - off - pad;
                if (n <= 0) continue;
                if (g711) {
                    byte[] pcm = new byte[n * 2];
                    boolean alaw = a.codec.equals("PCMA");
                    for (int i = 0; i < n; i++) {
                        int v = alaw ? alaw(pkt[off + i]) : ulaw(pkt[off + i]);
                        pcm[i * 2] = (byte) v; pcm[i * 2 + 1] = (byte) (v >> 8);
                    }
                    o.write(pcm);
                    samples += n;
                } else {                                                       // RFC 3640, AAC-hbr: 13 бит размер + 3 бита индекс
                    int hdrBits = ((pkt[off] & 0xFF) << 8) | (pkt[off + 1] & 0xFF);
                    int nh = hdrBits / 16, p = off + 2, data = p + (hdrBits + 7) / 8;
                    for (int k = 0; k < nh && data < off + n; k++) {
                        int size = (((pkt[p + k * 2] & 0xFF) << 8) | (pkt[p + k * 2 + 1] & 0xFF)) >> 3;
                        if (data + size > off + n) break;
                        o.write(adts(aacCfg, size));
                        o.write(pkt, data, size);
                        data += size;
                    }
                }
            }
            o.flush();
            if (g711) { o.close(); wavHeader(f, samples, 8000); }
        }
        return f;
    }

    static int ulaw(byte b) {
        int u = ~b & 0xFF, t = ((u & 0x0F) << 3) + 0x84;
        t <<= (u & 0x70) >> 4;
        return (u & 0x80) != 0 ? 0x84 - t : t - 0x84;
    }

    static int alaw(byte b) {
        int a = (b ^ 0x55) & 0xFF, t = (a & 0x0F) << 4, seg = (a & 0x70) >> 4;
        if (seg == 0) t += 8; else if (seg == 1) t += 0x108; else t = (t + 0x108) << (seg - 1);
        return (a & 0x80) != 0 ? t : -t;
    }

    static void wavHeader(File f, long samples, int rate) throws IOException {
        try (RandomAccessFile r = new RandomAccessFile(f, "rw")) {
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            long data = samples * 2;
            b.write("RIFF".getBytes(StandardCharsets.US_ASCII)); le(b, 36 + data, 4); b.write("WAVEfmt ".getBytes(StandardCharsets.US_ASCII));
            le(b, 16, 4); le(b, 1, 2); le(b, 1, 2); le(b, rate, 4); le(b, rate * 2L, 4); le(b, 2, 2); le(b, 16, 2);
            b.write("data".getBytes(StandardCharsets.US_ASCII)); le(b, data, 4);
            r.seek(0);
            r.write(b.toByteArray());
        }
    }

    private static void le(ByteArrayOutputStream b, long v, int n) { for (int i = 0; i < n; i++) b.write((int) (v >> (8 * i)) & 0xFF); }

    /** {профиль, индекс частоты, каналы} из AudioSpecificConfig. */
    static int[] aacConfig(String hex, int rate, int ch) {
        int[] rates = {96000, 88200, 64000, 48000, 44100, 32000, 24000, 22050, 16000, 12000, 11025, 8000, 7350};
        if (hex != null && hex.length() >= 4) {
            int v = Integer.parseInt(hex.substring(0, 4), 16);
            return new int[]{(v >> 11) & 0x1F, (v >> 7) & 0x0F, (v >> 3) & 0x0F};
        }
        int fi = 4;
        for (int i = 0; i < rates.length; i++) if (rates[i] == rate) fi = i;
        return new int[]{2, fi, ch};
    }

    static byte[] adts(int[] cfg, int size) {
        int len = size + 7, prof = Math.max(1, cfg[0]) - 1;
        return new byte[]{(byte) 0xFF, (byte) 0xF1, (byte) ((prof << 6) | (cfg[1] << 2) | ((cfg[2] >> 2) & 1)),
                (byte) (((cfg[2] & 3) << 6) | (len >> 11)), (byte) ((len >> 3) & 0xFF), (byte) (((len & 7) << 5) | 0x1F), (byte) 0xFC};
    }

    // ------------------------------------------------------------------ поиск камеры
    /** Частые адреса потоков у IP-камер (Hikvision/Ezviz, Tapo, Dahua/Imou, Reolink, ONVIF-общие). */
    public static final String[] PATHS = {"/h264/ch1/main/av_stream", "/H.264", "/h264_stream", "/Streaming/Channels/101", "/stream1", "/cam/realmonitor?channel=1&subtype=0",
            "/h264Preview_01_main", "/live/ch00_0", "/onvif1", "/live", "/11", "/"};

    /** Попробовать адреса потока на камере; первый, где DESCRIBE отвечает 200, — рабочий. null — не нашли. */
    public static String findStream(String host, int port, String user, String pass, StringBuilder why) {
        for (String p : PATHS) {
            String u = "rtsp://" + (user.isEmpty() ? "" : enc(user) + ":" + enc(pass) + "@") + host + ":" + port + p;
            try (Rtsp r = new Rtsp(u)) {
                r.describe(4000);
                return u;
            } catch (IOException e) {
                if (why != null && (why.length() == 0 || e.getMessage().contains("пароль"))) { why.setLength(0); why.append(e.getMessage()); }
                if (e.getMessage() != null && e.getMessage().contains("пароль") && p.equals(PATHS[PATHS.length - 1])) return null;
            } catch (Throwable ignored) { }
        }
        return null;
    }

    static String enc(String s) { try { return java.net.URLEncoder.encode(s, "UTF-8"); } catch (Exception e) { return s; } }

    /** Адреса в домашней сети с открытым портом RTSP (554). prefix — «192.168.0.». */
    public static List<String> scan(String prefix, int timeoutMs) {
        List<String> found = java.util.Collections.synchronizedList(new ArrayList<>());
        java.util.concurrent.ExecutorService ex = java.util.concurrent.Executors.newFixedThreadPool(48);
        for (int i = 1; i < 255; i++) {
            final String ip = prefix + i;
            ex.execute(() -> {
                try (Socket so = new Socket()) { so.connect(new InetSocketAddress(ip, 554), timeoutMs); found.add(ip); } catch (Throwable ignored) { }
            });
        }
        ex.shutdown();
        try { ex.awaitTermination(timeoutMs * 8L + 2000, java.util.concurrent.TimeUnit.MILLISECONDS); } catch (InterruptedException ignored) { }
        List<String> r = new ArrayList<>(found);
        r.sort((a, b) -> Integer.compare(Integer.parseInt(a.substring(a.lastIndexOf('.') + 1)), Integer.parseInt(b.substring(b.lastIndexOf('.') + 1))));
        return r;
    }

    // ------------------------------------------------------------------ QR-код камеры
    /** Что удалось понять из QR: готовый адрес, или логин/пароль/серийный номер для поиска в сети. */
    public static final class Qr { public String url = "", user = "admin", pass = "", serial = "", brand = ""; }

    public static Qr parseQr(String text) {
        Qr q = new Qr();
        String t = text == null ? "" : text.trim();
        Matcher m = Pattern.compile("(rtsp://\\S+|https?://\\S+)").matcher(t);
        if (m.find()) { q.url = m.group(1); return q; }
        if (t.startsWith("c5cam:")) {                                           // свой формат: c5cam:host=…;user=…;pass=…
            for (String kv : t.substring(6).split(";")) {
                int i = kv.indexOf('=');
                if (i < 0) continue;
                String k = kv.substring(0, i), v = kv.substring(i + 1);
                if (k.equals("url")) q.url = v; else if (k.equals("user")) q.user = v; else if (k.equals("pass")) q.pass = v;
            }
            return q;
        }
        // Ezviz / Hikvision: строки вида «ys7.com\r\nC6N\r\nF12345678\r\nABCDEF» — серийный номер и код проверки (он же пароль RTSP)
        String[] lines = t.split("[\\r\\n]+");
        if (lines.length >= 3 && (t.toLowerCase(Locale.ROOT).contains("ezviz") || t.toLowerCase(Locale.ROOT).contains("ys7") || t.toLowerCase(Locale.ROOT).contains("hik"))) {
            q.brand = "Ezviz";
            for (String l : lines) {
                String x = l.trim();
                if (x.matches("[A-Z]{1,3}\\d{6,}|\\d{9}")) q.serial = x;
                else if (x.matches("[A-Z]{6}")) q.pass = x;
            }
            return q;
        }
        if (t.toLowerCase(Locale.ROOT).contains("tapo") || t.toLowerCase(Locale.ROOT).contains("tp-link")) q.brand = "Tapo";
        if (t.toLowerCase(Locale.ROOT).contains("xiaomi") || t.toLowerCase(Locale.ROOT).contains("mi.com")) q.brand = "Xiaomi";
        return q;
    }
}
