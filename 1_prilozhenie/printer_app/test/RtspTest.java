import app.c5print.Rtsp;
import java.io.File;
public class RtspTest {
    static int fails = 0;
    static void check(boolean ok, String what) { System.out.println((ok ? "  ✓ " : "  ✗ ") + what); if (!ok) fails++; }
    public static void main(String[] a) throws Exception {
        int port = Integer.parseInt(a[0]);
        Rtsp.Qr q = Rtsp.parseQr("ys7.com\r\nC6N\r\nF12345678\r\nABCDEF");
        check(q.brand.equals("Ezviz") && q.serial.equals("F12345678") && q.pass.equals("ABCDEF"), "QR Ezviz: серийный " + q.serial + ", код " + q.pass);
        check(Rtsp.parseQr("rtsp://admin:1@10.0.0.5:554/stream1").url.startsWith("rtsp://"), "QR с готовым rtsp-адресом");
        StringBuilder why = new StringBuilder();
        String u = Rtsp.findStream("127.0.0.1", port, "admin", "ABCDEF", why);
        check(u != null && u.endsWith("/h264/ch1/main/av_stream"), "поток найден перебором адресов: " + u);
        check(Rtsp.findStream("127.0.0.1", port, "admin", "WRONG", why = new StringBuilder()) == null && why.toString().contains("пароль"), "неверный пароль — понятная ошибка: " + why);
        try (Rtsp r = new Rtsp(u)) {
            File f = r.recordAudio(new File(System.getProperty("java.io.tmpdir")), "zvuk", 2);
            check(f != null && f.getName().endsWith(".wav") && f.length() > 16000 * 1.5, "звук записан: " + (f == null ? "-" : f.getName() + " " + f.length() + " байт"));
            byte[] w = java.nio.file.Files.readAllBytes(f.toPath());
            int peak = 0; for (int i = 44; i + 1 < w.length; i += 2) peak = Math.max(peak, Math.abs((short) ((w[i] & 0xFF) | (w[i + 1] << 8))));
            check(peak > 8000 && peak < 14000, "в записи синус ~12000: пик " + peak);
        }
        System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
    }
}
