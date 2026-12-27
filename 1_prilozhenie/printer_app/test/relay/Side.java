import app.c5print.Relay; import java.io.*; import java.util.*;
/** Одна сторона связи отдельным процессом: java Side server|client секрет порты ключ. Клиент слушает команды со стандартного ввода. */
public class Side {
    public static void main(String[] a) throws Exception {
        Relay.TLS = false; String[] p = a[2].split(","); Relay.BROKERS = new String[p.length];
        boolean old; try { Relay.class.getField("RATE"); old = false; } catch (NoSuchFieldException e) { old = true; }
        if (old) { Relay.PORT_PLAIN = Integer.parseInt(p[0]); Relay.BROKERS = new String[]{"127.0.0.1"}; } else for (int i = 0; i < p.length; i++) Relay.BROKERS[i] = "127.0.0.1:" + p[i];
        if (!old) { Relay.class.getField("selfKey").set(null, a[3]); Relay.class.getField("printerPort").setInt(null, 18898); java.lang.reflect.Field f = Relay.class.getDeclaredField("scanLoop"); f.setAccessible(true); f.setBoolean(null, true); if (a.length > 4) Relay.class.getField("RATE").setInt(null, Integer.parseInt(a[4])); }
        Relay r = new Relay(a[1], a[0].equals("server")); System.out.println("start"); BufferedReader in = new BufferedReader(new InputStreamReader(System.in)); String l;
        while ((l = in.readLine()) != null) { String[] c = l.split(" "); long t = System.currentTimeMillis(); String o;
            try {
                if (c[0].equals("ready")) o = "" + r.ready();
                else if (c[0].equals("get")) { Object[] x = r.http(c[1], "GET", null, null, 8000); o = x[0] + " " + new String((byte[]) x[2]); }
                else if (c[0].equals("post")) { Object[] x = r.http(c[1], "POST", "application/json", c[2].getBytes(), 8000); o = x[0] + " " + new String((byte[]) x[2]); }
                else if (c[0].equals("cam")) { final int[] n = {0}; final long[] gap = {0, t}; long end = t + 25000;
                    r.stream(c[1], j -> { long now = System.currentTimeMillis(); gap[0] = Math.max(gap[0], now - gap[1]); gap[1] = now; n[0]++; return now < end; }); o = "200 кадров " + n[0] + ", самый долгий перерыв " + gap[0] + " мс"; }
                else { File f = new File(c[2]); Map<String, String> h = new LinkedHashMap<>(); h.put("serialNumber", "SN1"); h.put("checkCode", "77"); final long[] first = {-1};
                    Object[] x = r.upload(c[1], h, "HEAD".getBytes(), new FileInputStream(f), f.length(), "TAIL".getBytes(), (s, n) -> { if (first[0] < 0) first[0] = s * 100 / n; }); o = x[0] + " " + new String((byte[]) x[2]) + " начал с " + first[0] + "%"; }
            } catch (Throwable e) { o = "ОШИБКА " + e; }
            System.out.println((System.currentTimeMillis() - t) + " мс | " + o); }
        if (a[0].equals("server")) Thread.sleep(Long.MAX_VALUE);
    }
}
