package mx.oterorealm.registro;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.ResultConsumer;
import com.mojang.brigadier.context.CommandContext;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.class_2168;   // ServerCommandSource
import net.minecraft.class_3222;   // ServerPlayerEntity
import net.minecraft.server.MinecraftServer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.lang.reflect.Field;
import java.util.Locale;
import java.util.Set;

/**
 * Otero Registro (solo servidor): anota en el log cada comando que escribe un jugador, para verlo en la consola del panel
 * (filtro "Comandos"). Minecraft solo registra algunos comandos de administrador; /home, /tpa, etc. no quedaban en ningún lado.
 *
 * Formato: "[Comando] Jugador: /tpa Amigo". Los mensajes privados y las contraseñas no se guardan:
 * "/msg Amigo (mensaje privado)", "/login (oculto)".
 *
 * Funciona envolviendo el ResultConsumer del CommandDispatcher (Brigadier lo llama al terminar cada comando), sin mixins.
 * Al recargar datapacks (/reload) Minecraft crea otro CommandManager, así que se vuelve a instalar.
 * Se compila contra el .jar del servidor con nombres "intermediary" (los mismos que usa Fabric al jugar).
 */
public class Registro implements ModInitializer {
    static final Logger LOG = LoggerFactory.getLogger("Otero Registro");
    static final Set<String> PRIVADOS_CON_DESTINO = Set.of("msg", "tell", "w");
    static final Set<String> PRIVADOS = Set.of("r", "teammsg", "tm", "reply");
    static final Set<String> SECRETOS = Set.of("login", "l", "register", "reg", "changepassword", "changepass", "account", "auth", "password");

    @Override
    public void onInitialize() {
        ServerLifecycleEvents.SERVER_STARTED.register(Registro::instalar);
        ServerLifecycleEvents.END_DATA_PACK_RELOAD.register((server, recursos, ok) -> instalar(server));
    }

    static void instalar(MinecraftServer server) {
        try {
            CommandDispatcher<class_2168> d = server.method_3734().method_9235();   // getCommandManager().getDispatcher()
            Field f = CommandDispatcher.class.getDeclaredField("consumer");
            f.setAccessible(true);
            @SuppressWarnings("unchecked")
            ResultConsumer<class_2168> previo = (ResultConsumer<class_2168>) f.get(d);
            if (previo instanceof Envoltura) {
                return;
            }
            d.setConsumer(new Envoltura(previo));
            LOG.info("[Otero Registro] Comandos de jugadores en el log: activado");
        } catch (ReflectiveOperationException | RuntimeException e) {
            LOG.warn("[Otero Registro] No se pudo activar: " + e);
        }
    }

    /** Llama primero al consumidor original de Minecraft (no cambia nada del juego) y luego anota. Nunca lanza errores. */
    static final class Envoltura implements ResultConsumer<class_2168> {
        private final ResultConsumer<class_2168> previo;
        private String ultimo = "";
        private long cuando;

        Envoltura(ResultConsumer<class_2168> previo) {
            this.previo = previo;
        }

        @Override
        public void onCommandComplete(CommandContext<class_2168> ctx, boolean exito, int resultado) {
            if (previo != null) {
                previo.onCommandComplete(ctx, exito, resultado);
            }
            try {
                class_2168 fuente = ctx.getSource();
                if (!(fuente.method_9228() instanceof class_3222)) {   // getEntity(): solo jugadores (no consola, RCON ni bloques)
                    return;
                }
                String linea = fuente.method_9214() + ": " + limpiar(ctx.getInput()) + (exito ? "" : " (falló)");   // getName()
                long ahora = System.currentTimeMillis();
                if (linea.equals(ultimo) && ahora - cuando < 200) {   // "execute as @a ..." avisa una vez por cada uno
                    return;
                }
                ultimo = linea;
                cuando = ahora;
                LOG.info("[Comando] " + linea);
            } catch (RuntimeException ignorado) {
            }
        }
    }

    /** "/comando args" sin datos privados; recorta lo muy largo. */
    static String limpiar(String entrada) {
        String s = entrada.strip();
        if (s.startsWith("/")) {
            s = s.substring(1);
        }
        String[] p = s.split("\\s+", 3);
        String cmd = p[0].toLowerCase(Locale.ROOT);
        if (cmd.contains(":")) {
            cmd = cmd.substring(cmd.indexOf(':') + 1);   // minecraft:msg -> msg
        }
        if (PRIVADOS_CON_DESTINO.contains(cmd)) {
            s = p[0] + (p.length > 1 ? " " + p[1] : "") + " (mensaje privado)";
        } else if (PRIVADOS.contains(cmd)) {
            s = p[0] + " (mensaje privado)";
        } else if (SECRETOS.contains(cmd)) {
            s = p[0] + " (oculto)";
        }
        if (s.length() > 300) {
            s = s.substring(0, 300) + "…";
        }
        return "/" + s;
    }
}
