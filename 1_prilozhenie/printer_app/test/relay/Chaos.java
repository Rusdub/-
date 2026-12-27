import java.io.*; import java.net.*; import java.util.*; import java.util.concurrent.*;
/** Маленький MQTT-сервер для проверки связи с мостом. Умеет портиться: терять сообщения, замолкать не закрывая связь, рвать, выключаться. */
public class Chaos {
    final int port; volatile double loss; volatile boolean mute, off; ServerSocket ss; final Random rnd = new Random(7);
    final Set<C> cs = ConcurrentHashMap.newKeySet();
    class C { Socket s; OutputStream o; Set<String> subs = ConcurrentHashMap.newKeySet(); LinkedBlockingQueue<byte[]> q = new LinkedBlockingQueue<>(); volatile boolean dead; }
    Chaos(int port) throws IOException {
        this.port = port; ss = new ServerSocket(port, 50, InetAddress.getByName("127.0.0.1"));
        Thread t = new Thread(() -> { while (true) try { Socket s = ss.accept(); if (off) { s.close(); continue; } C c = new C(); c.s = s; c.o = s.getOutputStream(); run(() -> serve(c)); run(() -> { try { while (true) c.o.write(c.q.take()); } catch (Exception e) { } }); } catch (IOException e) { return; } }); t.setDaemon(true); t.start();
    }
    static void run(Runnable r) { Thread t = new Thread(r); t.setDaemon(true); t.start(); }
    /** «Мёртвая» связь: сокеты открыты, но больше ничего не ходит — так выглядит сбой роутера. */
    void freeze() { for (C c : cs) c.dead = true; }
    void kill() { for (C c : cs) try { c.s.close(); } catch (IOException e) { } }
    void serve(C c) {
        cs.add(c);
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(c.s.getInputStream()))) {
            while (true) {
                int t = in.read(); if (t < 0) return; int m = 1, l = 0, d; do { d = in.read(); l += (d & 127) * m; m *= 128; } while ((d & 128) != 0);
                byte[] b = new byte[l]; in.readFully(b); if (c.dead || mute) continue;
                switch (t & 0xF0) {
                    case 0x10: c.q.add(new byte[]{0x20, 2, 0, 0}); break;
                    case 0xC0: c.q.add(new byte[]{(byte) 0xD0, 0}); break;
                    case 0x80: { int i = 2; while (i < l) { int n = ((b[i] & 255) << 8) | (b[i + 1] & 255); c.subs.add(new String(b, i + 2, n)); i += 3 + n; } c.q.add(new byte[]{(byte) 0x90, 3, b[0], b[1], 0}); break; }
                    case 0x30: {
                        int n = ((b[0] & 255) << 8) | (b[1] & 255); String tp = new String(b, 2, n); if (rnd.nextDouble() < loss) break;
                        ByteArrayOutputStream p = new ByteArrayOutputStream(); p.write(0x30); int k = l; do { int e = k % 128; k /= 128; if (k > 0) e |= 128; p.write(e); } while (k > 0); p.write(b);
                        for (C x : cs) if (!x.dead) for (String s : x.subs) if (s.equals(tp) || s.endsWith("+") && tp.startsWith(s.substring(0, s.length() - 1))) { x.q.add(p.toByteArray()); break; }
                    }
                }
            }
        } catch (Exception e) { } finally { cs.remove(c); try { c.s.close(); } catch (IOException e) { } }
    }
}
