package mx.oterorealm.tab;

import java.util.Locale;
import java.util.Map;

/** Cálculos y textos sin clases de Minecraft (se prueban con JUnit). */
public final class Formato {
    private Formato() {}

    /** Nivel para colorear: 0 = bien (verde), 1 = regular (amarillo), 2 = mal (rojo). */
    public static int nivelPing(int ms) {
        if (ms < 100) return 0;
        if (ms < 250) return 1;
        return 2;
    }

    public static int nivelTps(double tps) {
        if (tps >= 19.0) return 0;
        if (tps >= 15.0) return 1;
        return 2;
    }

    /** TPS a partir de los milisegundos promedio por tick (máximo 20). */
    public static double tps(float msPorTick) {
        if (msPorTick <= 50f) return 20.0;
        return 1000.0 / msPorTick;
    }

    public static String tpsTexto(double tps) {
        return String.format(Locale.ROOT, "%.1f", tps);
    }

    /** Ticks de la estadística "tiempo jugado" a "34 h 12 min" (o "12 min" si no llega a una hora). */
    public static String horas(long ticks) {
        long min = Math.max(0, ticks) / 20 / 60;
        long h = min / 60;
        return h > 0 ? h + " h " + (min % 60) + " min" : min + " min";
    }

    private static final Map<String, String> MUNDOS = Map.ofEntries(
        Map.entry("minecraft:overworld", "Superficie"),
        Map.entry("minecraft:the_nether", "Nether"),
        Map.entry("minecraft:the_end", "End"),
        Map.entry("twilightforest:twilight_forest", "Twilight Forest"),
        Map.entry("aether:the_aether", "Aether"),
        Map.entry("the_bumblezone:the_bumblezone", "Bumblezone"),
        Map.entry("edenring:edenring", "Edenring"),
        Map.entry("deeperdarker:otherside", "Otherside"),
        Map.entry("fossil:anu_lair", "Guarida de Anu"),
        Map.entry("fossil:treasure_room", "Cuarto del tesoro"),
        Map.entry("ad_astra:moon", "Luna"),
        Map.entry("ad_astra:mars", "Marte"),
        Map.entry("ad_astra:venus", "Venus"),
        Map.entry("ad_astra:mercury", "Mercurio"),
        Map.entry("ad_astra:glacio", "Glacio"),
        Map.entry("ad_astra:earth_orbit", "Órbita de la Tierra"),
        Map.entry("ad_astra:moon_orbit", "Órbita de la Luna"),
        Map.entry("ad_astra:mars_orbit", "Órbita de Marte"),
        Map.entry("ad_astra:venus_orbit", "Órbita de Venus"),
        Map.entry("ad_astra:mercury_orbit", "Órbita de Mercurio"),
        Map.entry("ad_astra:glacio_orbit", "Órbita de Glacio"));

    /** Nombre en español de la dimensión; si no se conoce, la parte final del id con mayúscula ("void" → "Void"). */
    public static String mundo(String id) {
        String n = MUNDOS.get(id);
        if (n != null) return n;
        String p = id.substring(id.indexOf(':') + 1).replace('_', ' ');
        return p.isEmpty() ? id : Character.toUpperCase(p.charAt(0)) + p.substring(1);
    }

    /** Índice del consejo que toca: cambia cada {@code cadaTicks}. */
    public static int consejo(long tickServidor, int cadaTicks, int total) {
        if (total <= 0) return -1;
        return (int) ((tickServidor / cadaTicks) % total);
    }
}
