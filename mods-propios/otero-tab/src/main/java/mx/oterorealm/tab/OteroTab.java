package mx.oterorealm.tab;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.network.packet.s2c.play.PlayerListHeaderS2CPacket;
import net.minecraft.network.packet.s2c.play.PlayerListS2CPacket;
import net.minecraft.scoreboard.Scoreboard;
import net.minecraft.scoreboard.ScoreboardCriterion;
import net.minecraft.scoreboard.ScoreboardObjective;
import net.minecraft.scoreboard.ServerScoreboard;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.stat.Stats;
import net.minecraft.text.MutableText;
import net.minecraft.text.Style;
import net.minecraft.text.Text;
import net.minecraft.text.TextColor;
import net.minecraft.util.Formatting;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Lista de jugadores (Tab) de Otero Realm, solo del lado del servidor:
 * - Encabezado: título, horas jugadas y ping de quien la ve, conectados.
 * - Pie: consejo que cambia cada 20 s, TPS y mundo donde está quien la ve.
 * - Corazones de cada jugador (objetivo de vida del marcador en la ranura de la lista; los dibuja el propio cliente).
 * - Iconos de estado junto al nombre (ver {@link Estado} y el mixin).
 */
public class OteroTab implements ModInitializer {
    public static final Logger LOG = LoggerFactory.getLogger("otero-tab");

    static final String OBJETIVO = "otero_vida";
    static final int CADA_ENCABEZADO = 20;   // ticks: 1 vez por segundo
    static final int CADA_ESTADO = 10;       // ticks: revisar veneno/wither/fuego/hielo
    static final int CADA_CONSEJO = 400;     // ticks: 20 s

    static final TextColor DORADO = TextColor.fromRgb(0xFFAA00);
    static final TextColor MORADO = TextColor.fromRgb(0xB040FF);
    static final Formatting[] NIVEL = {Formatting.GREEN, Formatting.YELLOW, Formatting.RED};

    static final String[] CONSEJOS_INICIALES = {
        "# Un consejo por renglón. Cambian cada 20 segundos en la parte de abajo de la lista (Tab).",
        "# Las palabras que empiezan con / salen en amarillo. Los renglones con # no se muestran.",
        "Usa /tpa y el nombre de alguien para pedir ir con esa persona",
        "Guarda tu casa con /sethome y un nombre; regresa con /home y ese nombre (cada 30 min)",
        "Con /back regresas a donde estabas antes de teletransportarte",
        "Reclama tu terreno para que nadie rompa lo tuyo (mira la GUIA-PROTECCION)",
        "Las waystones te llevan a las otras waystones que ya descubriste",
        "En invierno casi nada crece: siembra en invernadero (mira la GUIA-CULTIVOS)",
    };

    private final Map<UUID, String> estados = new HashMap<>();
    private List<String> consejos = List.of();

    @Override
    public void onInitialize() {
        Cifrado.cargar(FabricLoader.getInstance().getConfigDir().resolve("otero-tab"));
        ServerLifecycleEvents.SERVER_STARTED.register(server -> {
            consejos = leerConsejos();
            prepararCorazones(server);
        });
        ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> estados.remove(handler.player.getUuid()));
        ServerTickEvents.END_SERVER_TICK.register(this::tick);
    }

    private void tick(MinecraftServer server) {
        int t = server.getTicks();
        if (t % CADA_ESTADO == 0) revisarEstados(server);
        if (t % CADA_ENCABEZADO == 0) {
            List<ServerPlayerEntity> jugadores = server.getPlayerManager().getPlayerList();
            if (jugadores.isEmpty()) return;
            Text consejo = consejo(t);
            String tps = Formato.tpsTexto(Formato.tps(server.getTickTime()));
            int nivelTps = Formato.nivelTps(Formato.tps(server.getTickTime()));
            for (ServerPlayerEntity p : jugadores) {
                try {
                    p.networkHandler.sendPacket(new PlayerListHeaderS2CPacket(
                        encabezado(p, server), pie(p, consejo, tps, nivelTps)));
                } catch (RuntimeException e) {
                    LOG.debug("No se pudo mandar la lista a {}", p.getUuid(), e);
                }
            }
        }
    }

    // ---------- encabezado y pie ----------

    private static MutableText gris(String s) { return Text.literal(s).formatted(Formatting.GRAY); }
    private static MutableText blanco(String s) { return Text.literal(s).formatted(Formatting.WHITE); }

    static Text encabezado(ServerPlayerEntity p, MinecraftServer server) {
        long ticks = p.getStatHandler().getStat(Stats.CUSTOM.getOrCreateStat(Stats.PLAY_TIME));
        int ping = Math.max(0, p.pingMilliseconds);
        return Text.empty()
            .append(Text.literal("\n"))
            .append(Text.literal("⛏ ").setStyle(Style.EMPTY.withColor(DORADO)))
            .append(Text.literal("Otero Realm").setStyle(Style.EMPTY.withColor(DORADO).withBold(true)))
            .append(Text.literal(" 2026").setStyle(Style.EMPTY.withColor(MORADO).withBold(true)))
            .append(Text.literal(" ⚔").setStyle(Style.EMPTY.withColor(MORADO)))
            .append(Text.literal("\n\n"))
            .append(Text.literal("⌚ ").formatted(Formatting.AQUA)).append(gris("Has jugado: ")).append(blanco(Formato.horas(ticks)))
            .append(gris("     "))
            .append(Text.literal("⚡ ").formatted(Formatting.YELLOW)).append(gris("Tu ping: "))
            .append(Text.literal(ping + " ms").formatted(NIVEL[Formato.nivelPing(ping)]))
            .append(Text.literal("\n"))
            .append(Text.literal("☺ ").formatted(Formatting.YELLOW)).append(gris("Conectados: "))
            .append(blanco(String.valueOf(server.getCurrentPlayerCount()))).append(gris(" / " + server.getMaxPlayerCount()))
            .append(Text.literal("\n"));
    }

    static Text pie(ServerPlayerEntity p, Text consejo, String tps, int nivelTps) {
        MutableText t = Text.empty().append(Text.literal("\n"));
        if (consejo != null) t.append(consejo).append(Text.literal("\n"));
        String mundo = Formato.mundo(p.getWorld().getRegistryKey().getValue().toString());
        return t.append(gris("Rendimiento: ")).append(Text.literal(tps + " TPS").formatted(NIVEL[nivelTps]))
            .append(Text.literal("   ·   ").formatted(Formatting.DARK_GRAY))
            .append(gris("Mundo: ")).append(blanco(mundo))
            .append(Text.literal("\n"));
    }

    private Text consejo(int tick) {
        int i = Formato.consejo(tick, CADA_CONSEJO, consejos.size());
        if (i < 0) return null;
        MutableText t = Text.literal("✦ ").formatted(Formatting.YELLOW);
        String[] palabras = consejos.get(i).split(" ", -1);
        for (int k = 0; k < palabras.length; k++) {
            String w = palabras[k];
            t.append(w.startsWith("/") ? Text.literal(w).formatted(Formatting.YELLOW) : gris(w));
            if (k < palabras.length - 1) t.append(gris(" "));
        }
        return t.append(Text.literal(" ✦").formatted(Formatting.YELLOW));
    }

    static List<String> leerConsejos() {
        Path archivo = FabricLoader.getInstance().getConfigDir().resolve("otero-tab").resolve("consejos.txt");
        try {
            if (!Files.exists(archivo)) {
                Files.createDirectories(archivo.getParent());
                Files.write(archivo, List.of(CONSEJOS_INICIALES), StandardCharsets.UTF_8);
            }
            List<String> r = new ArrayList<>();
            for (String l : Files.readAllLines(archivo, StandardCharsets.UTF_8)) {
                l = l.strip();
                if (!l.isEmpty() && !l.startsWith("#")) r.add(l);
            }
            LOG.info("Otero Tab: {} consejos cargados", r.size());
            return List.copyOf(r);
        } catch (IOException e) {
            LOG.warn("Otero Tab: no pude leer {}", archivo, e);
            return List.of();
        }
    }

    // ---------- corazones ----------

    static void prepararCorazones(MinecraftServer server) {
        ServerScoreboard sb = server.getScoreboard();
        ScoreboardObjective obj = sb.getNullableObjective(OBJETIVO);
        if (obj == null) {
            obj = sb.addObjective(OBJETIVO, ScoreboardCriterion.HEALTH, Text.literal("Vida"), ScoreboardCriterion.RenderType.HEARTS);
        }
        ScoreboardObjective actual = sb.getObjectiveForSlot(Scoreboard.LIST_DISPLAY_SLOT_ID);
        if (actual == null) {
            sb.setObjectiveSlot(Scoreboard.LIST_DISPLAY_SLOT_ID, obj);
            LOG.info("Otero Tab: corazones activados en la lista de jugadores");
        } else if (actual != obj) {
            LOG.warn("Otero Tab: la lista ya muestra el objetivo '{}'; no se ponen los corazones", actual.getName());
        }
    }

    // ---------- iconos de estado ----------

    private void revisarEstados(MinecraftServer server) {
        for (ServerPlayerEntity p : server.getPlayerManager().getPlayerList()) {
            String nueva = Estado.clave(p);
            String vieja = estados.put(p.getUuid(), nueva);
            if (vieja != null && !vieja.equals(nueva) || vieja == null && !nueva.isEmpty()) {
                server.getPlayerManager().sendToAll(new PlayerListS2CPacket(PlayerListS2CPacket.Action.UPDATE_DISPLAY_NAME, p));
            }
        }
    }
}
