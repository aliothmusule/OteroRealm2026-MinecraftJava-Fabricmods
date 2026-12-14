package mx.oterorealm.casa;

/** Textos de tiempo sin clases de Minecraft (se prueban con JUnit). */
public final class Tiempo {
    private Tiempo() {}

    /** Milisegundos a "23 min 10 s", "5 min", "45 s" (redondea hacia arriba al segundo; mínimo "1 s"). */
    public static String falta(long ms) {
        long s = Math.max(1, (ms + 999) / 1000);
        long min = s / 60, seg = s % 60;
        if (min == 0) return seg + " s";
        return seg == 0 ? min + " min" : min + " min " + seg + " s";
    }

    /** "1 segundo" / "2 segundos". */
    public static String segundos(int n) {
        return n == 1 ? "1 segundo" : n + " segundos";
    }

    /** "1 minuto" / "30 minutos". */
    public static String minutos(long n) {
        return n == 1 ? "1 minuto" : n + " minutos";
    }
}
