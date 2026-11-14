import app.c5print.FfClient;
import app.c5print.SliceInfo;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.util.zip.*;

public class ClientTest {
    static int fails = 0;
    static void check(String what, boolean ok) { System.out.println((ok ? "  ok   " : "  FAIL ") + what); if (!ok) fails++; }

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
        System.out.println(fails == 0 ? "ВСЕ ПРОВЕРКИ ПРОШЛИ" : "ОШИБОК: " + fails);
        System.exit(fails == 0 ? 0 : 1);
    }
}
