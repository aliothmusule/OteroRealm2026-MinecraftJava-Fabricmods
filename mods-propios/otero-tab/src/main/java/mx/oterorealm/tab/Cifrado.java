package mx.oterorealm.tab;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.Properties;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Cabezas de skin en la lista: el cliente 1.20.1 solo las dibuja si la conexión va cifrada, y un servidor offline no cifra.
 * Aquí se decide a quién pedirle cifrado al entrar. NO cambia la cuenta ni el UUID (sigue siendo offline) ni se consulta
 * a Mojang desde el servidor; solo se cifra la conexión.
 *
 * Solo se pide a quien parece tener cuenta original (su Minecraft manda un UUID versión 4 distinto del offline). Si aun así
 * su Minecraft no puede completar el cifrado (le sale "sesión inválida"), su nombre se guarda en sin-cifrado.txt y ya no se
 * le vuelve a pedir: al intentar de nuevo entra normal.
 */
public final class Cifrado {
    private Cifrado() {}

    private static volatile boolean activo = true;
    private static final Set<String> SIN_CIFRADO = ConcurrentHashMap.newKeySet();
    private static Path archivoSin;

    /** UUID que Minecraft le da a un jugador en modo offline. */
    public static UUID uuidOffline(String nombre) {
        return UUID.nameUUIDFromBytes(("OfflinePlayer:" + nombre).getBytes(StandardCharsets.UTF_8));
    }

    /** ¿Parece cuenta original? UUID versión 4 y distinto del offline. */
    public static boolean pareceOriginal(String nombre, Optional<UUID> id) {
        return id.isPresent() && id.get().version() == 4 && !id.get().equals(uuidOffline(nombre));
    }

    public static boolean pedir(String nombre, Optional<UUID> id) {
        return activo && !SIN_CIFRADO.contains(nombre.toLowerCase(Locale.ROOT)) && pareceOriginal(nombre, id);
    }

    /** Su Minecraft cerró la conexión sin completar el cifrado: no volver a pedírselo. */
    public static void fallo(String nombre) {
        if (SIN_CIFRADO.add(nombre.toLowerCase(Locale.ROOT))) {
            OteroTab.LOG.info("Otero Tab: {} no pudo cifrar la conexión; la próxima vez entra sin cifrado (sin cabezas en su lista)", nombre);
            guardar();
        }
    }

    static void cargar(Path dir) {
        Path conf = dir.resolve("cifrado.properties");
        archivoSin = dir.resolve("sin-cifrado.txt");
        try {
            Files.createDirectories(dir);
            if (!Files.exists(conf)) {
                Files.write(conf, List.of(
                    "# Cabezas de skin en la lista (Tab): se cifra la conexión de quien tiene cuenta original.",
                    "# false = apagado (nadie ve cabezas en la lista, como antes). Se lee al arrancar el servidor.",
                    "activo=true"), StandardCharsets.UTF_8);
            }
            Properties p = new Properties();
            try (var r = Files.newBufferedReader(conf, StandardCharsets.UTF_8)) { p.load(r); }
            activo = !"false".equalsIgnoreCase(p.getProperty("activo", "true").strip());
            SIN_CIFRADO.clear();
            if (Files.exists(archivoSin)) {
                for (String l : Files.readAllLines(archivoSin, StandardCharsets.UTF_8)) {
                    l = l.strip();
                    if (!l.isEmpty() && !l.startsWith("#")) SIN_CIFRADO.add(l.toLowerCase(Locale.ROOT));
                }
            }
            OteroTab.LOG.info("Otero Tab: cabezas en la lista {} ({} jugadores sin cifrado)", activo ? "activadas" : "apagadas", SIN_CIFRADO.size());
        } catch (IOException e) {
            OteroTab.LOG.warn("Otero Tab: no pude leer la configuración de cifrado; queda apagado", e);
            activo = false;
        }
    }

    private static synchronized void guardar() {
        if (archivoSin == null) return;
        List<String> l = new ArrayList<>();
        l.add("# Jugadores cuyo Minecraft no pudo cifrar la conexión (cuentas no originales). A ellos no se les pide cifrado.");
        l.add("# Se agregan solos. Borra un nombre para volver a intentarlo con esa persona.");
        SIN_CIFRADO.stream().sorted().forEach(l::add);
        try {
            Files.write(archivoSin, l, StandardCharsets.UTF_8);
        } catch (IOException e) {
            OteroTab.LOG.warn("Otero Tab: no pude guardar {}", archivoSin, e);
        }
    }
}
