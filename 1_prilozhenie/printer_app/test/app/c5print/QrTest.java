package app.c5print;
public class QrTest {
  public static void main(String[] a) throws Exception {
    String text = "ys7.com\r\nC6N\r\nF12345678\r\nABCDEF";
    com.google.zxing.common.BitMatrix m = new com.google.zxing.qrcode.QRCodeWriter().encode(text, com.google.zxing.BarcodeFormat.QR_CODE, 300, 300);
    int w = 400, h = 360; int[] px = new int[w * h];
    java.util.Arrays.fill(px, 0xFFEEEEEE);                                   // QR на светлом фоне, со сдвигом — как на фото
    for (int y = 0; y < 300; y++) for (int x = 0; x < 300; x++) if (m.get(x, y)) px[(y + 30) * w + x + 50] = 0xFF202020;
    String r = Cam2.qr(px, w, h);
    Rtsp.Qr q = Rtsp.parseQr(r);
    boolean ok = text.equals(r) && q.brand.equals("Ezviz") && q.pass.equals("ABCDEF");
    System.out.println((ok ? "  ✓ " : "  ✗ ") + "QR прочитан и понят: " + q.brand + " " + q.serial + " / код " + q.pass);
    System.exit(ok ? 0 : 1);
  }
}
