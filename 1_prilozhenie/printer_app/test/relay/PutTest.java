import app.c5print.*; import java.io.*; import java.net.*; import java.lang.reflect.*;
/** Дома после одной сорвавшейся проверки файл обязан идти напрямую, а через мост — только когда принтер правда молчит. */
public class PutTest {
    static boolean by(String u) throws Exception { Method m = FfClient.class.getDeclaredMethod("byBridge", String.class); m.setAccessible(true); return (boolean) m.invoke(null, u); }
    static void ok(boolean b, String s) { System.out.println((b ? "ок   " : "ОШИБКА ") + s); if (!b) bad = true; }
    static boolean bad;
    public static void main(String[] a) throws Exception {
        com.sun.net.httpserver.HttpServer s = com.sun.net.httpserver.HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        final long[] got = {0}; s.createContext("/", x -> { got[0] = x.getRequestBody().readAllBytes().length; byte[] r = "{\"code\":0}".getBytes(); x.sendResponseHeaders(200, r.length); x.getResponseBody().write(r); x.close(); }); s.start();
        int port = s.getAddress().getPort(); String u = "http://192.168.77.5:8898/uploadGcode";
        final int[] p = {port}; FfClient.lan = q -> new URL("http://127.0.0.1:" + p[0] + q.getPath()).openConnection();
        Relay r = new Relay("00112233445566778899aabbccddeeff", false); Relay.link = r; Relay.away = false;
        Field lf = Relay.class.getDeclaredField("links"); lf.setAccessible(true); Object[] ls = (Object[]) lf.get(r);
        Thread hb = new Thread(() -> { while (true) try { for (Object l : ls) for (Field f : l.getClass().getDeclaredFields()) { f.setAccessible(true); if (f.getName().equals("connected")) f.setBoolean(l, true); if (f.getName().equals("lastHb")) f.setLong(l, System.currentTimeMillis()); } Thread.sleep(20); } catch (Exception e) { return; } }); hb.setDaemon(true); hb.start(); Thread.sleep(200);
        ok(r.ready(), "мост на связи"); Relay.fallback(u); ok(Relay.via(u), "после сбоя обычные запросы идут через мост (так и раньше)");
        ok(!by(u), "файл всё равно идёт напрямую"); ok(!Relay.via(u), "сбой забыт, раз принтер ответил");
        Relay.fallback(u); File f = File.createTempFile("put", ".gcode"); try (RandomAccessFile w = new RandomAccessFile(f, "rw")) { w.setLength(30000000); }
        Constructor<?> k = null; for (Constructor<?> q : FfClient.class.getConstructors()) k = q; System.out.println("конструктор " + k);
        FfClient c = (FfClient) k.newInstance("192.168.77.5", "SN", "CC"); long t = System.currentTimeMillis();
        try (InputStream in = new FileInputStream(f)) { c.upload(in, f.length(), "t.gcode", null); }
        ok(got[0] > 30000000, "30 МБ дошли напрямую за " + (System.currentTimeMillis() - t) + " мс, путь: " + FfClient.route);
        Relay.fallback(u); got[0] = 0; c.detail(); ok(got[0] > 0 && !Relay.via(u), "состояние после сбоя дома спрашивается напрямую, сбой забыт");
        s.stop(0); t = System.currentTimeMillis(); ok(by(u), "принтер молчит — через мост, проверка " + (System.currentTimeMillis() - t) + " мс");
        Relay.away = true; ok(by(u), "не дома — через мост"); f.delete(); System.exit(bad ? 1 : 0);
    }
}
