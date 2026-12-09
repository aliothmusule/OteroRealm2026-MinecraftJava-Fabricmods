package mx.oterorealm.altavoz;

import java.util.Collections;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Quién tiene el altavoz encendido y quién está conectado. Lo escriben el hilo del servidor (comando, entradas y salidas)
 * y lo lee el hilo de voz de Simple Voice Chat, por eso usa conjuntos concurrentes y no la lista de jugadores del servidor.
 */
public final class Estado {
    public static final Estado GLOBAL = new Estado();

    private final Set<UUID> activos = ConcurrentHashMap.newKeySet();
    private final Set<UUID> conectados = ConcurrentHashMap.newKeySet();

    public boolean activo(UUID jugador) {
        return activos.contains(jugador);
    }

    /** Enciende o apaga; null alterna. Devuelve el estado final. */
    public boolean poner(UUID jugador, Boolean encender) {
        boolean nuevo = encender != null ? encender : !activos.contains(jugador);
        if (nuevo) {
            activos.add(jugador);
        } else {
            activos.remove(jugador);
        }
        return nuevo;
    }

    public void conectar(UUID jugador) {
        conectados.add(jugador);
    }

    /** Devuelve true si tenía el altavoz encendido (se apaga al desconectarse). */
    public boolean desconectar(UUID jugador) {
        conectados.remove(jugador);
        return activos.remove(jugador);
    }

    public Set<UUID> conectados() {
        return Collections.unmodifiableSet(conectados);
    }
}
