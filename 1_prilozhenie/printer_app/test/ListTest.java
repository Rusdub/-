import app.c5print.*; import java.io.*; import java.net.*; import java.nio.file.*;
/** Битый список файлов и обрезанный файл: java ListTest порт хороший.gcode */
public class ListTest {
    static void garble(String u, int n) throws Exception { HttpURLConnection c = (HttpURLConnection) new URL(u + "_garble").openConnection(); c.setRequestMethod("POST"); c.setDoOutput(true);
        c.getOutputStream().write(("{\"serialNumber\":\"SNTEST0000001\",\"checkCode\":\"AbCd1234\",\"n\":" + n + "}").getBytes()); c.getInputStream().readAllBytes(); }
    public static void main(String[] a) throws Exception {
        String h = "127.0.0.1:" + a[0]; int n = Integer.parseInt(a[2]); FfClient c = new FfClient(h, "SNTEST0000001", "AbCd1234"); File f = new File(a[1]);
        if (n < 0) { byte[] b = Files.readAllBytes(f.toPath()); f = File.createTempFile("cut", ".gcode"); Files.write(f.toPath(), java.util.Arrays.copyOf(b, b.length / 3)); }
        else garble("http://" + h + "/", n);
        try { PrintJob.run(c, f, "z.gcode", false, false, false, new org.json.JSONArray(), null, s -> System.out.println("  " + s)); System.out.println("n=" + n + ": ЗАПУЩЕНО"); }
        catch (Exception e) { System.out.println("n=" + n + ": отказ — " + e.getMessage()); }
    }
}
