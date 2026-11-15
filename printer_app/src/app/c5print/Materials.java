package app.c5print;

/** Температуры нагрева по материалам — из профилей Flashforge для Creator 5 Pro (текстурная PEI-пластина). */
public final class Materials {
    public static final String[] NAMES = {"PLA", "PETG", "ABS", "ASA", "TPU", "PA"};
    public static final int[] NOZZLE = {210, 255, 260, 260, 230, 280};
    public static final int[] BED = {55, 85, 100, 100, 45, 90};

    private Materials() { }

    public static int index(String material) {
        String m = material == null ? "" : material.toUpperCase(java.util.Locale.ROOT).trim();
        for (int i = 0; i < NAMES.length; i++) if (m.startsWith(NAMES[i])) return i;
        return -1;
    }
}
