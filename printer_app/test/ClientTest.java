import app.c5print.FfClient;
import app.c5print.SliceInfo;
import app.c5print.CameraHub;
import app.c5print.AiWatch;
import app.c5print.Gcode;
import app.c5print.Telegram;
import app.c5print.BedCheck;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.io.PrintWriter;
import java.util.zip.*;

public class ClientTest {
    static int fails = 0;
    static void check(String what, boolean ok) { System.out.println((ok ? "  ok   " : "  FAIL ") + what); if (!ok) fails++; }

    static byte[] jpeg(int n, int seed) {          // «кадр»: маркеры начала и конца, внутри без 0xFF
        byte[] b = new byte[n];
        java.util.Random r = new java.util.Random(seed);
        for (int i = 0; i < n; i++) b[i] = (byte) r.nextInt(200);
        b[0] = (byte) 0xFF; b[1] = (byte) 0xD8; b[n - 2] = (byte) 0xFF; b[n - 1] = (byte) 0xD9;
        return b;
    }

    static double sumE(File f) throws IOException {          // сумма выдавливания на ходах с X/Y внутри модели
        double s = 0; boolean body = false;
        for (String l : java.nio.file.Files.readAllLines(f.toPath())) {
            if (l.startsWith(";start_gcode end") || l.startsWith(";LAYER_CHANGE")) body = true;
            if (l.startsWith(";end_gcode")) break;
            if (!body || !l.startsWith("G1 ") || !(l.contains(" X") || l.contains(" Y"))) continue;
            java.util.regex.Matcher m = java.util.regex.Pattern.compile(" E(-?[\\d.]+)").matcher(l);
            if (m.find()) { double v = Double.parseDouble(m.group(1)); if (v > 0) s += v; }
        }
        return s;
    }

    public static void main(String[] a) throws Exception {
        String host = "127.0.0.1:" + a[0];
        FfClient c = new FfClient(host, "SNTEST0000001", "AbCd1234");

        JSONObject d = c.detail();
        check("состояние читается: ready", d.optString("status").equals("ready"));
        check("слоты: 4, номер-строка разобран", FfClient.asInt(d.getJSONObject("matlStationInfo").getJSONArray("slotInfos").getJSONObject(1).opt("slotId")) == 2);

        try { new FfClient(host, "SNTEST0000001", "abcd1234").detail(); check("неверный код отклонён", false); }
        catch (FfClient.ApiException e) { check("неверный код отклонён (code " + e.code + ")", e.code == 3 && FfClient.explain(e).contains("код доступа")); }
        try { new FfClient("127.0.0.1:1", "x", "y").detail(); check("нет связи → ошибка", false); }
        catch (IOException e) { check("нет связи → понятное сообщение", FfClient.explain(e).contains("Нет связи")); }

        // нарезанный файл как из слайсера: gcode + slice_info с двумя пластиками
        File f = File.createTempFile("job", ".gcode.3mf");
        byte[] gcode = new byte[300_000];
        new java.util.Random(1).nextBytes(gcode);
        try (ZipOutputStream z = new ZipOutputStream(new FileOutputStream(f))) {
            z.putNextEntry(new ZipEntry("Metadata/plate_1.gcode")); z.write(gcode); z.closeEntry();
            z.putNextEntry(new ZipEntry("Metadata/slice_info.config"));
            z.write(("<?xml version=\"1.0\"?><config><header><header_item key=\"X-BBL-Client-Type\" value=\"slicer\"/></header><plate>"
                    + "<metadata key=\"index\" value=\"1\"/><metadata key=\"printer_model_id\" value=\"Flashforge Creator 5 Pro\"/>"
                    + "<metadata key=\"prediction\" value=\"20500\"/><metadata key=\"weight\" value=\"104.30\"/>"
                    + "<filament id=\"1\" tray_info_idx=\"\" type=\"PETG\" color=\"#7C1D2B\" used_m=\"33.1\" used_g=\"100.90\" />"
                    + "<filament id=\"2\" tray_info_idx=\"\" type=\"PETG\" color=\"#D1A24AFF\" used_m=\"1.1\" used_g=\"3.40\" />"
                    + "</plate></config>").getBytes("UTF-8"));
            z.closeEntry();
        }
        String name = SliceInfo.safeName("Ваза «Капля» стол 1.gcode.3mf");
        check("имя для принтера латиницей: " + name, name.matches("[A-Za-z0-9._-]+") && name.endsWith(".gcode.3mf"));
        SliceInfo si = SliceInfo.read(f, name);
        check("файл распознан как нарезанный, 1 стол", si.sliced && si.plates == 1);
        check("время и вес: " + SliceInfo.hms(si.seconds) + ", " + si.grams + " г", si.seconds == 20500 && Math.abs(si.grams - 104.3) < 1e-6);
        check("пластики: 2, цвета " + si.filaments.get(0).color + " " + si.filaments.get(1).color,
                si.filaments.size() == 2 && si.filaments.get(1).id == 2 && si.filaments.get(1).color.equals("#D1A24A") && si.filaments.get(0).type.equals("PETG"));
        File proj = File.createTempFile("proj", ".3mf");
        try (ZipOutputStream z = new ZipOutputStream(new FileOutputStream(proj))) { z.putNextEntry(new ZipEntry("3D/3dmodel.model")); z.write(1); z.closeEntry(); }
        check("проект без нарезки отклоняется", !SliceInfo.read(proj, "x.3mf").sliced);

        if (a.length > 1) {
            SliceInfo g = SliceInfo.read(new File(a[1]), "x.gcode");
            check("простой .gcode: " + SliceInfo.hms(g.seconds) + ", " + g.grams + " г, пластик " + (g.filaments.isEmpty() ? "?" : g.filaments.get(0).id + " " + g.filaments.get(0).type + " " + g.filaments.get(0).color),
                    g.sliced && g.seconds > 0 && g.grams > 0 && g.filaments.size() == 1 && g.filaments.get(0).type.equals("PETG"));
        }
        if (a.length > 1) {                                       // перенос/поворот/масштаб настоящей нарезки
            File src = new File(a[1]);
            Gcode.Model m0 = Gcode.parse(src, 400000);
            File dst = File.createTempFile("trf", ".gcode");
            Gcode.transform(src, dst, m0.cx(), m0.cy(), 30, -20, 90, 1.2);
            Gcode.Model m1 = Gcode.parse(dst, 400000);
            double[] box = Gcode.transformedBox(m0, 30, -20, 90, 1.2);
            check(String.format("нарезка разобрана: %d слоёв, %d отрезков, габарит %.0f×%.0f, высота %.1f", m0.layers.size(), m0.segments, m0.x1 - m0.x0, m0.y1 - m0.y0, m0.zmax),
                    m0.layers.size() > 400 && m0.zmax > 90);
            check(String.format("после поворота 90° и 120%%: габарит %.0f×%.0f (ждём %.0f×%.0f), высота %.1f (ждём %.1f)", m1.x1 - m1.x0, m1.y1 - m1.y0,
                    (m0.y1 - m0.y0) * 1.2, (m0.x1 - m0.x0) * 1.2, m1.zmax, m0.zmax * 1.2),
                    Math.abs((m1.x1 - m1.x0) - (m0.y1 - m0.y0) * 1.2) < 1.5 && Math.abs((m1.y1 - m1.y0) - (m0.x1 - m0.x0) * 1.2) < 1.5
                            && Math.abs(m1.zmax - m0.zmax * 1.2) < 0.3 && Math.abs(m1.x0 - box[0]) < 1.5 && Math.abs(m1.y1 - box[3]) < 1.5);
            double e0 = sumE(src), e1 = sumE(dst);
            check(String.format("выдавливание ×1,44: было %.0f мм, стало %.0f мм", e0, e1), Math.abs(e1 / e0 - 1.44) < 0.03);
            String head = new String(java.nio.file.Files.readAllBytes(dst.toPath()), "UTF-8").substring(0, 3000);
            check("стартовая линия прочистки не сдвинута", head.contains("G1 X256 Y0 Z0.2 F6000") && head.contains("G1 X216 E10"));
        }
        final long[] last = {0};
        try (InputStream in = new FileInputStream(f)) { c.upload(in, f.length(), name, (s, t) -> last[0] = s); }
        check("загрузка дошла целиком (" + f.length() + " байт)", last[0] == f.length());
        JSONObject list = c.gcodeList();
        check("файл виден в списке принтера", list.getJSONArray("gcodeList").toString().contains(name));
        check("после загрузки принтер НЕ печатает", c.detail().optString("status").equals("ready"));

        JSONArray maps = new JSONArray()
                .put(new JSONObject().put("toolId", 0).put("slotId", 1).put("materialName", "PETG").put("toolMaterialColor", "#7C1D2B").put("slotMaterialColor", "#7C1D2B"))
                .put(new JSONObject().put("toolId", 1).put("slotId", 2).put("materialName", "PETG").put("toolMaterialColor", "#D1A24A").put("slotMaterialColor", "#D1A24A"));
        c.printGcode(name, true, false, false, maps);
        d = c.detail();
        check("печать запущена: " + d.optString("printFileName"), d.optString("status").equals("printing") && d.optString("printFileName").equals(name));
        c.job("pause");   check("пауза", c.detail().optString("status").equals("pause"));
        c.job("continue"); check("продолжить", c.detail().optString("status").equals("printing"));
        try (InputStream in = new FileInputStream(f)) { c.upload(in, f.length(), "second.gcode.3mf", null); check("во время печати загрузка отклонена", false); }
        catch (FfClient.ApiException e) { check("во время печати загрузка отклонена", e.code == 2 && FfClient.explain(e).contains("занят")); }
        c.job("cancel");  check("стоп", c.detail().optString("status").equals("cancel"));
        c.speed(60);      check("скорость 60%", c.detail().optInt("printSpeedAdjust") == 60);
        c.light(true);    check("свет", c.detail().optString("lightStatus").equals("open"));
        // камера: поток MJPEG с Content-Length и без него, кадры режутся на границах чтения
        byte[] f1 = jpeg(5000, 1), f2 = jpeg(70000, 2), f3 = jpeg(900, 3);
        for (boolean withLen : new boolean[]{true, false}) {
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            for (byte[] fr : new byte[][]{f1, f2, f3}) {
                bo.write(("--boundarydonotcross\r\nContent-Type: image/jpeg\r\n" + (withLen ? "Content-Length: " + fr.length + "\r\n" : "") + "X-Timestamp: 1.0\r\n\r\n").getBytes("ISO-8859-1"));
                bo.write(fr); bo.write("\r\n".getBytes());
            }
            final java.util.List<byte[]> got = new java.util.ArrayList<>();
            final byte[] all = bo.toByteArray();
            InputStream dribble = new InputStream() {           // отдаём по 1000 байт, как сеть
                int pos = 0;
                @Override public int read() { return pos < all.length ? all[pos++] & 0xFF : -1; }
                @Override public int read(byte[] b, int o, int l) { if (pos >= all.length) return -1; int n = Math.min(Math.min(l, 1000), all.length - pos); System.arraycopy(all, pos, b, o, n); pos += n; return n; }
            };
            try { CameraHub.parse(dribble, j -> { got.add(j); return got.size() < 3; }); } catch (IOException e) { }
            check("камера: 3 кадра разобраны " + (withLen ? "по Content-Length" : "по маркерам"),
                    got.size() == 3 && java.util.Arrays.equals(got.get(0), f1) && java.util.Arrays.equals(got.get(1), f2) && java.util.Arrays.equals(got.get(2), f3));
        }
        // слежение камерой: запрос к Claude API (имитация проверяет заголовки и форму тела)
        AiWatch.BASE = "http://" + host;
        AiWatch.Result r1 = AiWatch.check("sk-test", AiWatch.OPUS, f1, "40%, слой 200 из 496");
        check("ИИ (Opus): нормальный кадр → брака нет: " + r1.reason, !r1.unknown && !r1.problem);
        byte[] bad = java.util.Arrays.copyOf(f1, f1.length + 9);
        System.arraycopy("SPAGHETTI".getBytes(), 0, bad, f1.length, 9);
        AiWatch.Result r2 = AiWatch.check("sk-test", AiWatch.HAIKU, bad, "40%");
        check("ИИ (Haiku): плохой кадр → брак, уверенность " + r2.confidence + ": " + r2.reason, r2.problem && r2.confidence >= 0.6);
        try { AiWatch.check("sk-wrong", AiWatch.OPUS, f1, "x"); check("ИИ: неверный ключ → ошибка", false); }
        catch (IOException e) { check("ИИ: неверный ключ → понятная ошибка", e.getMessage().contains("ключ")); }
        // Google Gemini: тот же запрос, ключ AIza… — модель выбирается по ключу; -latest нет → запасная модель
        AiWatch.GBASE = "http://" + host;
        check("ИИ: ключ AIza → Gemini Flash-Lite", AiWatch.GEMINI_LITE.equals(AiWatch.model("", "AIzaTEST")) && AiWatch.OPUS.equals(AiWatch.model(AiWatch.GEMINI, "sk-ant-x")));
        AiWatch.Result g1 = AiWatch.check("AIzaTEST", AiWatch.model("", "AIzaTEST"), f1, "40%");
        check("ИИ (Gemini): нормальный кадр → брака нет: " + g1.reason, !g1.unknown && !g1.problem);
        AiWatch.Quality gq = AiWatch.quality("AIzaTEST", AiWatch.GEMINI_LITE, bad, "40%");
        check("ИИ (Gemini): лапша → брак " + gq.confidence + ", скорость " + gq.speed, gq.problem && gq.confidence >= 0.6 && "same".equals(gq.speed));
        try { AiWatch.check("AIzaWRONG", AiWatch.GEMINI, f1, "x"); check("ИИ (Gemini): неверный ключ → ошибка", false); }
        catch (IOException e) { check("ИИ (Gemini): неверный ключ → понятная ошибка: " + e.getMessage(), e.getMessage().contains("ключ Google")); }

        // температура: −200 = не менять
        c.temperature(new int[]{255, -200, -200, -200}, 85, -200);
        check("нагрев отправлен", true);

        // G-code: габарит и сдвиг
        File g = File.createTempFile("tst", ".gcode");
        try (PrintWriter w = new PrintWriter(g, "UTF-8")) {
            w.println("G1 X256 Y0 Z0.2 F6000\nG1 X216 E10\n;start_gcode end\n;LAYER_CHANGE\nG1 X100 Y100 F3000\nG1 X140 Y100 E1.2\nG1 X140 Y130 E1.0 ; периметр\nG1 X100 Y130 E1\nG1 E-.8\nG1 X10 Y10");
        }
        double[] fp = Gcode.footprint(g);
        check("габарит печати 100..140 × 100..130", fp != null && fp[0] == 100 && fp[1] == 100 && fp[2] == 140 && fp[3] == 130);
        File g2 = File.createTempFile("tst", ".gcode");
        Gcode.shift(g, g2, 50, -20);
        String sh = new String(java.nio.file.Files.readAllBytes(g2.toPath()), "UTF-8");
        check("сдвиг: стартовая линия на месте, модель сдвинута, комментарии целы",
                sh.contains("G1 X256 Y0 Z0.2") && sh.contains("G1 X150.000 Y80.000") && sh.contains("Y110.000 E1.0 ; периметр") && sh.contains("G1 E-.8"));
        double[] fp2 = Gcode.footprint(g2);
        check("габарит после сдвига 150..190", fp2 != null && Math.abs(fp2[0] - 150) < 1e-6 && Math.abs(fp2[2] - 190) < 1e-6);
        double[] spot = Gcode.findSpot(fp, new double[][]{{100, 90, 200, 200}}, 25);
        double[] moved = spot == null ? null : new double[]{fp[0] + spot[0], fp[1] + spot[1], fp[2] + spot[0], fp[3] + spot[1]};
        check("место рядом с предметом найдено и не пересекается",
                moved != null && (moved[2] <= 75 || moved[0] >= 225 || moved[3] <= 65 || moved[1] >= 225) && moved[0] >= 8 && moved[2] <= 248);
        check("на занятом целиком столе места нет", Gcode.findSpot(fp, new double[][]{{0, 0, 256, 256}}, 25) == null);

        // проверка стола по снимку
        int[] ref = new int[64 * 48], same = new int[64 * 48], other = new int[64 * 48];
        for (int i = 0; i < ref.length; i++) { ref[i] = 100 + i % 7; same[i] = ref[i] + 2; other[i] = (i / 64 > 20 && i % 64 > 20 && i % 64 < 44) ? 230 : ref[i]; }
        check("стол пуст по снимку", BedCheck.reference(ref, same).empty);
        BedCheck.Result br = BedCheck.reference(ref, other);
        check("стол занят по снимку: " + br.reason, !br.empty);

        // Telegram
        Telegram.BASE = "http://" + host;
        Telegram tg = new Telegram("TOKEN");
        check("Telegram: имя бота", tg.botName().equals("my_printer_bot"));
        org.json.JSONArray ups = tg.updates(0, 1);
        check("Telegram: приходят сообщения и нажатия кнопок", ups.length() == 2 && ups.getJSONObject(1).getJSONObject("callback_query").getString("data").equals("status"));
        tg.send(42, "<b>тест</b>", Telegram.keyboard(new String[][][]{{{"📊 Статус", "status"}}}));
        tg.photo(42, f1, "кадр", null);
        check("Telegram: сообщение с кнопками и фото отправлены", true);
        try { new Telegram("WRONG").botName(); check("Telegram: чужой токен отклонён", false); }
        catch (IOException e) { System.out.println("    сообщение: " + e.getMessage()); check("Telegram: неверный токен — понятная ошибка", e.getMessage().contains("токен")); }

        System.out.println(fails == 0 ? "ВСЕ ПРОВЕРКИ ПРОШЛИ" : "ОШИБОК: " + fails);
        System.exit(fails == 0 ? 0 : 1);
    }
}
