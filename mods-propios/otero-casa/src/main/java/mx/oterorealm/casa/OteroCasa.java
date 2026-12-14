package mx.oterorealm.casa;

import static net.minecraft.server.command.CommandManager.argument;
import static net.minecraft.server.command.CommandManager.literal;

import java.io.IOException;
import java.lang.reflect.Field;
import java.util.function.Predicate;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.Set;
import java.util.UUID;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.mojang.brigadier.tree.ArgumentCommandNode;
import com.mojang.brigadier.tree.CommandNode;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Casas de Otero Realm sobre Essential Commands (las casas se siguen guardando ahí):
 * - /sethome nombre  →  /home set nombre
 * - /home nombre     →  /home tp nombre
 * - Ir a una casa tarda unos segundos y luego hay que esperar para volver a usarlo. /home tp también lo respeta.
 *
 * Se instala después de que todos los mods registraron sus comandos (al arrancar y tras /reload): se toma el ejecutor
 * original de "/home tp home_name" de Essential Commands y se envuelve con la espera.
 */
public class OteroCasa implements ModInitializer {
    public static final Logger LOG = LoggerFactory.getLogger("otero-casa");

    static final String ARG_EC = "home_name";   // nombre del argumento en "/home tp" de Essential Commands

    private int esperaSegundos = 2;
    private long enfriamientoMin = 30;
    private boolean opSinEnfriamiento = false;

    private Path dir;
    private final Map<UUID, Long> listoEn = new HashMap<>();          // cuándo puede volver a usar /home (epoch ms)
    private final Map<UUID, Pendiente> pendientes = new HashMap<>();  // viajes esperando sus segundos
    private final Set<UUID> pasar = new HashSet<>();                  // llamada interna: deja pasar a Essential Commands
    private Command<ServerCommandSource> original;
    private MinecraftServer server;

    private record Pendiente(String casa, int tickFin) {}

    @Override
    public void onInitialize() {
        dir = FabricLoader.getInstance().getConfigDir().resolve("otero-casa");
        leerConfig();
        leerEsperas();
        ServerLifecycleEvents.SERVER_STARTED.register(s -> { server = s; instalar(s); });
        ServerLifecycleEvents.END_DATA_PACK_RELOAD.register((s, r, ok) -> instalar(s));
        ServerLifecycleEvents.SERVER_STOPPING.register(s -> guardarEsperas());
        ServerTickEvents.END_SERVER_TICK.register(this::tick);
    }

    // ---------- comandos ----------

    @SuppressWarnings("unchecked")
    private void instalar(MinecraftServer s) {
        CommandDispatcher<ServerCommandSource> d = s.getCommandManager().getDispatcher();
        CommandNode<ServerCommandSource> home = d.getRoot().getChild("home");
        CommandNode<ServerCommandSource> tp = home == null ? null : home.getChild("tp");
        CommandNode<ServerCommandSource> arg = tp == null ? null : tp.getChild(ARG_EC);
        if (arg == null || arg.getCommand() == null) {
            LOG.warn("Otero Casa: no encontré '/home tp {}' de Essential Commands; no se instala", ARG_EC);
            return;
        }
        if (!(arg.getCommand() instanceof Envoltura)) original = arg.getCommand();
        SuggestionProvider<ServerCommandSource> sugerir =
            arg instanceof ArgumentCommandNode<?, ?> a ? ((ArgumentCommandNode<ServerCommandSource, ?>) a).getCustomSuggestions() : null;

        var nombreCorto = argument("nombre", StringArgumentType.word()).executes(c -> pedir(c, StringArgumentType.getString(c, "nombre")));
        if (sugerir != null) nombreCorto.suggests(sugerir);

        // Mismo camino que Essential Commands ("home" → "tp" → "home_name"): Brigadier une los nodos y deja nuestro ejecutor.
        d.register(literal("home")
            .then(literal("tp").then(argument(ARG_EC, StringArgumentType.word()).executes(new Envoltura())))
            .then(nombreCorto));

        var sethomeNombre = argument("nombre", StringArgumentType.word())
            .executes(c -> interno(c.getSource(), "home set " + StringArgumentType.escapeIfRequired(StringArgumentType.getString(c, "nombre"))));
        d.register(literal("sethome")
            .executes(c -> {
                c.getSource().sendError(Text.literal("Escribe un nombre para tu casa, por ejemplo: /sethome casa"));
                return 0;
            })
            .then(sethomeNombre));

        // /home set y /home tp quedan solo para uso interno (los usan /sethome y /home nombre) y la consola.
        ocultar(home.getChild("set"));
        ocultar(home.getChild("tp"));

        for (ServerPlayerEntity p : s.getPlayerManager().getPlayerList()) s.getCommandManager().sendCommandTree(p);
        LOG.info("Otero Casa: /sethome y /home listos ({} s de espera, {} min entre usos)", esperaSegundos, enfriamientoMin);
    }

    /** Requisito que solo deja pasar a la consola y a nuestras llamadas internas (los jugadores no ven el comando). */
    private final class SoloInterno implements Predicate<ServerCommandSource> {
        final Predicate<ServerCommandSource> antes;
        SoloInterno(Predicate<ServerCommandSource> antes) { this.antes = antes; }
        @Override
        public boolean test(ServerCommandSource s) {
            ServerPlayerEntity p = s.getPlayer();
            return antes.test(s) && (p == null || pasar.contains(p.getUuid()));
        }
    }

    /** Cambia el requisito del nodo (Brigadier no trae forma pública de hacerlo). Si falla, el comando queda visible. */
    private void ocultar(CommandNode<ServerCommandSource> nodo) {
        if (nodo == null || nodo.getRequirement() instanceof SoloInterno) return;
        try {
            Field f = CommandNode.class.getDeclaredField("requirement");
            f.setAccessible(true);
            f.set(nodo, new SoloInterno(nodo.getRequirement()));
        } catch (ReflectiveOperationException | RuntimeException e) {
            LOG.warn("Otero Casa: no pude ocultar /home {} (sigue visible)", nodo.getName(), e);
        }
    }

    /** Ejecutor de "/home tp home_name": si es nuestra llamada interna pasa directo a Essential Commands; si no, espera. */
    private final class Envoltura implements Command<ServerCommandSource> {
        @Override
        public int run(CommandContext<ServerCommandSource> c) throws CommandSyntaxException {
            ServerPlayerEntity p = c.getSource().getPlayer();
            if (p == null || pasar.contains(p.getUuid())) return original.run(c);
            return pedir(c, StringArgumentType.getString(c, ARG_EC));
        }
    }

    private int pedir(CommandContext<ServerCommandSource> c, String casa) throws CommandSyntaxException {
        ServerPlayerEntity p = c.getSource().getPlayerOrThrow();
        UUID id = p.getUuid();
        if (pendientes.containsKey(id)) {
            p.sendMessage(Text.literal("Ya vas en camino a tu casa.").formatted(Formatting.GRAY));
            return 0;
        }
        long falta = listoEn.getOrDefault(id, 0L) - System.currentTimeMillis();
        if (falta > 0 && !exento(p)) {
            p.sendMessage(Text.literal("⌛ Podrás usar /home otra vez en ").formatted(Formatting.GOLD)
                .append(Text.literal(Tiempo.falta(falta)).formatted(Formatting.YELLOW)));
            return 0;
        }
        pendientes.put(id, new Pendiente(casa, c.getSource().getServer().getTicks() + esperaSegundos * 20));
        p.sendMessage(Text.literal("⌂ Yendo a tu casa ").formatted(Formatting.GOLD)
            .append(Text.literal(casa).formatted(Formatting.YELLOW))
            .append(Text.literal(" en " + Tiempo.segundos(esperaSegundos) + "…").formatted(Formatting.GOLD)));
        return 1;
    }

    private void tick(MinecraftServer s) {
        if (pendientes.isEmpty()) return;
        int ahora = s.getTicks();
        for (Iterator<Map.Entry<UUID, Pendiente>> it = pendientes.entrySet().iterator(); it.hasNext(); ) {
            Map.Entry<UUID, Pendiente> e = it.next();
            if (ahora < e.getValue().tickFin()) continue;
            it.remove();
            ServerPlayerEntity p = s.getPlayerManager().getPlayer(e.getKey());
            if (p == null || !p.isAlive()) continue;
            int r = interno(p.getCommandSource(), "home tp " + StringArgumentType.escapeIfRequired(e.getValue().casa()));
            if (r > 0 && !exento(p)) {
                listoEn.put(p.getUuid(), System.currentTimeMillis() + enfriamientoMin * 60_000L);
                guardarEsperas();
                p.sendMessage(Text.literal("Podrás volver a usar /home en " + Tiempo.minutos(enfriamientoMin) + ".").formatted(Formatting.GRAY));
            }
        }
    }

    /** Ejecuta un comando oculto de Essential Commands como el jugador (o la consola). */
    private int interno(ServerCommandSource fuente, String comando) {
        ServerPlayerEntity p = fuente.getPlayer();
        if (p != null) pasar.add(p.getUuid());
        try {
            return fuente.getServer().getCommandManager().executeWithPrefix(fuente, comando);
        } finally {
            if (p != null) pasar.remove(p.getUuid());
        }
    }

    private boolean exento(ServerPlayerEntity p) {
        return opSinEnfriamiento && p.hasPermissionLevel(2);
    }

    // ---------- archivos ----------

    private void leerConfig() {
        Path f = dir.resolve("otero-casa.properties");
        try {
            Files.createDirectories(dir);
            if (!Files.exists(f)) {
                Files.write(f, List.of(
                    "# Casas (/sethome y /home). Se lee al arrancar el servidor.",
                    "# Segundos que tarda en llevarte a tu casa.",
                    "espera_segundos=2",
                    "# Minutos que hay que esperar para volver a usar /home.",
                    "enfriamiento_minutos=30",
                    "# true = los administradores (OP) no esperan los minutos.",
                    "op_sin_enfriamiento=false"), StandardCharsets.UTF_8);
            }
            Properties p = new Properties();
            try (var r = Files.newBufferedReader(f, StandardCharsets.UTF_8)) { p.load(r); }
            esperaSegundos = Math.max(0, Math.min(60, Integer.parseInt(p.getProperty("espera_segundos", "2").strip())));
            enfriamientoMin = Math.max(0, Long.parseLong(p.getProperty("enfriamiento_minutos", "30").strip()));
            opSinEnfriamiento = Boolean.parseBoolean(p.getProperty("op_sin_enfriamiento", "false").strip());
        } catch (IOException | NumberFormatException e) {
            LOG.warn("Otero Casa: no pude leer {}; uso 2 s y 30 min", f, e);
        }
    }

    private void leerEsperas() {
        Path f = dir.resolve("esperas.txt");
        if (!Files.exists(f)) return;
        long ahora = System.currentTimeMillis();
        try {
            for (String l : Files.readAllLines(f, StandardCharsets.UTF_8)) {
                String[] x = l.strip().split(" ");
                if (x.length != 2 || l.startsWith("#")) continue;
                try {
                    long t = Long.parseLong(x[1]);
                    if (t > ahora) listoEn.put(UUID.fromString(x[0]), t);
                } catch (IllegalArgumentException ignored) { }
            }
        } catch (IOException e) {
            LOG.warn("Otero Casa: no pude leer {}", f, e);
        }
    }

    private synchronized void guardarEsperas() {
        long ahora = System.currentTimeMillis();
        List<String> l = new ArrayList<>();
        l.add("# UUID y cuándo puede volver a usar /home (milisegundos). Se llena solo.");
        listoEn.forEach((id, t) -> { if (t > ahora) l.add(id + " " + t); });
        try {
            Files.createDirectories(dir);
            Files.write(dir.resolve("esperas.txt"), l, StandardCharsets.UTF_8);
        } catch (IOException e) {
            LOG.warn("Otero Casa: no pude guardar las esperas", e);
        }
    }
}
