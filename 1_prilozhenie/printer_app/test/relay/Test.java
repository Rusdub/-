import java.io.*; import java.nio.file.*; import java.util.*; import java.security.*; import com.sun.net.httpserver.*; import java.net.*;
/** Проверка связи телефон ↔ мост на поддельных серверах и поддельном принтере. */
public class Test {
    static Chaos[] B; static int bad; static volatile int prints; static volatile String got = "";
    static class P { Process p; BufferedReader r; PrintWriter w; P(String cp, String... a) throws Exception { List<String> c = new ArrayList<>(List.of("java", "-Dstdout.encoding=UTF-8", "-Dfile.encoding=UTF-8", "-Djava.io.tmpdir=" + System.getenv("TD") + "/" + a[0], "-cp", cp, "Side")); c.addAll(List.of(a)); p = new ProcessBuilder(c).redirectError(ProcessBuilder.Redirect.DISCARD).start(); r = new BufferedReader(new InputStreamReader(p.getInputStream(), "UTF-8")); w = new PrintWriter(p.getOutputStream(), true); r.readLine(); }
        String ask(String s) throws Exception { w.println(s); return r.readLine(); } void send(String s) { w.println(s); } String line() throws Exception { return r.readLine(); } void kill() { p.destroyForcibly(); } }
    static long wait(P c, int max) throws Exception { long t = System.currentTimeMillis(); while (System.currentTimeMillis() - t < max * 1000L) { if (c.ask("ready").endsWith("true")) return (System.currentTimeMillis() - t) / 100; Thread.sleep(200); } return -1; }
    static void ok(boolean v, String s) { System.out.println((v ? "✓ " : "✗ ") + s); if (!v) bad++; }
    public static void main(String[] a) throws Exception {
        String N = a[0], O = a[1], part = a[2]; int b0 = Integer.parseInt(a[3]); Path f = Paths.get(System.getenv("TD"), "f.gcode"); String sha = hex(Files.readAllBytes(f));
        B = new Chaos[]{new Chaos(b0), new Chaos(b0 + 1), new Chaos(b0 + 2)}; String ports = b0 + "," + (b0 + 1) + "," + (b0 + 2), S = "ab" + b0;
        String ip = "127.0.0." + (b0 % 200 + 5); HttpServer h = HttpServer.create(new InetSocketAddress(ip, 18898), 0); h.setExecutor(java.util.concurrent.Executors.newCachedThreadPool());
        h.createContext("/", x -> { byte[] q = x.getRequestBody().readAllBytes(); String p = x.getRequestURI().getPath(), o = "{\"code\":0}"; if (p.equals("/printGcode")) prints++; if (p.equals("/uploadGcode")) got = hex(Arrays.copyOfRange(q, 4, q.length - 4)); if (p.equals("/detail") && !new String(q).contains("SN1")) o = "{\"code\":5}"; x.sendResponseHeaders(200, o.length()); x.getResponseBody().write(o.getBytes()); x.close(); }); h.start();
        String U = "http://" + ip + ":18898", J = " {\"serialNumber\":\"SN1\",\"checkCode\":\"77\"}";
        if (part.equals("svyaz")) {
            P s = new P(N, "server", S, ports, "k1"), c = new P(N, "client", S, ports, "");
            ok(wait(c, 20) >= 0, "связались"); String r = c.ask("post " + U + "/detail" + J); ok(r.contains("200"), "запрос: " + r);
            B[0].kill(); B[0].off = true; r = c.ask("post " + U + "/detail" + J); ok(r.contains("200"), "первый сервер упал: " + r);
            B[1].freeze(); r = c.ask("post " + U + "/detail" + J); ok(r.contains("200"), "второй завис, не закрыв связь: " + r);
            for (Chaos b : B) b.loss = .15; int n = 0; prints = 0; for (int i = 0; i < 8; i++) if (c.ask("post " + U + "/printGcode" + J).contains("200")) n++;
            ok(n == 8 && prints == 8, "теряется 15 % сообщений: команд дошло " + n + " из 8, принтер выполнил " + prints); for (Chaos b : B) b.loss = 0;
            r = c.ask("post http://127.0.0.250:18898/detail" + J); ok(r.contains("200"), "у принтера сменился адрес, мост нашёл сам: " + r);
            B[0].off = false; for (Chaos b : B) b.freeze(); long t = System.currentTimeMillis(); Thread.sleep(40000); long w = wait(c, 60); ok(w >= 0, "все три зависли молча: связь поднялась сама через " + (System.currentTimeMillis() - t) / 1000 + " с");
            s.kill(); c.kill();
        } else if (part.equals("fail")) {
            P s = new P(N, "server", S, ports, "k1", "150000"), c = new P(N, "client", S, ports, "", "150000"); wait(c, 20);
            for (Chaos b : B) b.loss = .05; long t = System.currentTimeMillis(); c.send("up " + U + "/uploadGcode " + f); Thread.sleep(5000); B[0].kill(); B[1].freeze(); Thread.sleep(3000); for (Chaos b : B) { b.kill(); b.off = true; } Thread.sleep(8000); for (Chaos b : B) b.off = false;
            String r = c.line(); ok(r.contains("200") && got.equals(sha), "файл при потерях 5 % и двух обрывах: " + r + ", совпал до байта: " + got.equals(sha));
            got = ""; for (Chaos b : B) b.loss = 0; Files.write(f.resolveSibling("g.gcode"), concat(Files.readAllBytes(f), "\n;x\n".getBytes())); String sg = hex(Files.readAllBytes(f.resolveSibling("g.gcode")));
            c.send("up " + U + "/uploadGcode " + f.resolveSibling("g.gcode")); Thread.sleep(3000); c.kill(); s.kill(); s = new P(N, "server", S, ports, "k1", "150000"); c = new P(N, "client", S, ports, "", "150000"); wait(c, 20);
            r = c.ask("up " + U + "/uploadGcode " + f.resolveSibling("g.gcode")); ok(r.contains("200") && got.equals(sg) && !r.endsWith("с 0%"), "оба приложения убиты посреди файла, отправил ещё раз: " + r); s.kill(); c.kill();
        } else if (part.equals("kamera")) {
            h.createContext("/cam", x -> { x.getResponseHeaders().set("Content-Type", "multipart/x-mixed-replace; boundary=B"); x.sendResponseHeaders(200, 0); byte[] j = new byte[9000]; j[0] = (byte) 0xFF; j[1] = (byte) 0xD8; j[8998] = (byte) 0xFF; j[8999] = (byte) 0xD9; try (OutputStream o = x.getResponseBody()) { while (true) { o.write(("--B\r\nContent-Type: image/jpeg\r\nContent-Length: 9000\r\n\r\n").getBytes()); o.write(j); o.write("\r\n".getBytes()); o.flush(); Thread.sleep(200); } } catch (Exception e) { } });
            P s = new P(N, "server", S, ports, "k1"), c = new P(N, "client", S, ports, ""); wait(c, 20); c.send("cam " + U + "/cam"); Thread.sleep(8000); B[0].freeze(); Thread.sleep(6000); B[1].kill(); String r = c.line(); ok(r.contains("200"), "камера, посреди показа один сервер завис, другой оборвал: " + r); s.kill(); c.kill();
        } else if (part.equals("staryi")) {          // как было до 1.5: связь молча умерла — мост этого не замечает
            P s = new P(O, "server", S, ports, "k1"), c = new P(O, "client", S, ports, ""); ok(wait(c, 40) >= 0, "старые версии связались"); B[0].freeze(); Thread.sleep(40000); long w = wait(c, 60); ok(w < 0, "старая версия после зависания связи за 100 с " + (w < 0 ? "НЕ поднялась — это и есть «перестаёт без причины»" : "поднялась")); s.kill(); c.kill();
        } else {
            P s = new P(N, "server", S, ports, "k1"), c = new P(O, "client", S, ports, ""); ok(wait(c, 40) >= 0 && c.ask("post " + U + "/detail" + J).contains("200"), "старое приложение + новый мост"); String r = c.ask("up " + U + "/uploadGcode " + f.resolveSibling("m.gcode")); ok(r.contains("200"), "  файл: " + r); s.kill(); c.kill();
            s = new P(O, "server", S, ports, "k1"); c = new P(N, "client", S, ports, ""); ok(wait(c, 40) >= 0 && c.ask("post " + U + "/detail" + J).contains("200"), "новое приложение + старый мост"); r = c.ask("up " + U + "/uploadGcode " + f.resolveSibling("m.gcode")); ok(r.contains("200"), "  файл: " + r); s.kill(); c.kill();
        }
        System.exit(bad);
    }
    static byte[] concat(byte[] a, byte[] b) { byte[] r = Arrays.copyOf(a, a.length + b.length); System.arraycopy(b, 0, r, a.length, b.length); return r; }
    static String hex(byte[] b) { try { return String.format("%064x", new java.math.BigInteger(1, MessageDigest.getInstance("SHA-256").digest(b))); } catch (Exception e) { return ""; } }
}
