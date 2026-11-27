package app.c5print;
import java.io.*;
import java.nio.file.Files;
import java.util.*;
import java.util.zip.*;
public class TempFixTest {
  static int fails = 0;
  static void check(boolean ok, String w) { System.out.println((ok ? "  ✓ " : "  ✗ ") + w); if (!ok) fails++; }
  public static void main(String[] a) throws Exception {
    // файл «под PLA», два сопла, смены сопла с дежурной температурой — как у Orca/Flash Studio
    String g = String.join("\n",
      "; generated for PLA", "M140 S55", "M104 S220 T0", "M104 S220 T1", "M190 S55", "M109 S220 T0", "T0",
      ";LAYER_CHANGE", "G1 X10 Y10 E1", "M104 S210 ; first layer done", "G1 X20 Y20 E1",
      "M104 S150 T0 ; idle", "T1", "M109 S210 T1", "G1 X30 Y30 E1", "M104 S150 T1", "T0", "M109 S210", "G1 X40 E1",
      "SET_HEATER_TEMPERATURE HEATER=extruder1 TARGET=210", "SET_HEATER_TEMPERATURE HEATER=heater_bed TARGET=60", "M104 S0 T0", "M140 S0", "");
    File in = File.createTempFile("pla", ".gcode"), out = File.createTempFile("petg", ".gcode");
    Files.write(in.toPath(), g.getBytes("UTF-8"));
    Map<Integer, Integer> want = new HashMap<>(); want.put(0, TempFix.nozzle("PETG")); want.put(1, TempFix.nozzle("PETG"));
    TempFix.Result r = TempFix.fix(in, out, want, TempFix.bed("PETG"));
    String o = new String(Files.readAllBytes(out.toPath()), "UTF-8");
    System.out.println("    исправлено строк: " + r.lines);
    check(o.contains("M109 S235 T1") && o.contains("\nM109 S235\n") && o.contains("M104 S245 T0"), "рабочие 210 → 235, первый слой 220 → 245 (разница сохранена)");
    check(o.contains("M104 S150 T0 ; idle") && o.contains("M104 S150 T1") && o.contains("M104 S0 T0") && o.contains("M140 S0"), "дежурные 150 и выключение — не тронуты");
    check(o.contains("M140 S75") && o.contains("M190 S75") && o.contains("heater_bed TARGET=80"), "стол 55/60 → под PETG");
    check(o.contains("HEATER=extruder1 TARGET=235"), "SET_HEATER_TEMPERATURE тоже");
    // .gcode.3mf: md5 пересчитан
    File z = File.createTempFile("pla", ".gcode.3mf"), zo = File.createTempFile("petg", ".gcode.3mf");
    try (ZipOutputStream zs = new ZipOutputStream(new FileOutputStream(z))) {
      zs.putNextEntry(new ZipEntry("Metadata/plate_1.gcode")); zs.write(g.getBytes("UTF-8")); zs.closeEntry();
      zs.putNextEntry(new ZipEntry("Metadata/plate_1.gcode.md5")); zs.write(TempFix.md5(in).getBytes("UTF-8")); zs.closeEntry();
      zs.putNextEntry(new ZipEntry("Metadata/slice_info.config")); zs.write("<config/>".getBytes("UTF-8")); zs.closeEntry();
    }
    TempFix.Result rz = TempFix.fix(z, zo, want, TempFix.bed("PETG"));
    String gz = null, mz = null;
    try (ZipFile zf = new ZipFile(zo)) {
      gz = new String(TempFix.readAll(zf.getInputStream(zf.getEntry("Metadata/plate_1.gcode"))), "UTF-8");
      mz = new String(TempFix.readAll(zf.getInputStream(zf.getEntry("Metadata/plate_1.gcode.md5"))), "UTF-8");
      check(zf.getEntry("Metadata/slice_info.config") != null, "остальное в 3MF на месте");
    }
    File chk = File.createTempFile("chk", ".gcode"); Files.write(chk.toPath(), gz.getBytes("UTF-8"));
    check(rz.lines == r.lines && gz.equals(o), "в .gcode.3mf — то же исправление");
    check(mz.equals(TempFix.md5(chk)), "md5 внутри 3MF пересчитан");
    System.out.println(fails == 0 ? "ВСЁ ХОРОШО" : "ОШИБОК: " + fails);
  }
}
