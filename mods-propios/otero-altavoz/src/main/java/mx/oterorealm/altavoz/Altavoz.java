package mx.oterorealm.altavoz;

import com.mojang.brigadier.exceptions.CommandSyntaxException;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.networking.v1.PacketByteBufs;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.Identifier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.UUID;

/**
 * Lado servidor: comando /altavoz [on|off] (solo OP, nivel 2 o más), avisos en el chat y estado para el botón del cliente.
 * La voz la reenvía {@link AltavozPlugin}; el botón de la ventana de la V solo ejecuta este comando.
 */
public class Altavoz implements ModInitializer {
    public static final String ID = "otero_altavoz";
    public static final Logger LOG = LoggerFactory.getLogger("Otero Altavoz");
    /** Paquete servidor -> cliente con el estado del altavoz del jugador (para pintar el botón y el aviso). */
    public static final Identifier ESTADO = new Identifier(ID, "estado");
    public static final int NIVEL_OP = 2;

    @Override
    public void onInitialize() {
        Estado estado = Estado.GLOBAL;
        CommandRegistrationCallback.EVENT.register((dispatcher, registro, entorno) -> dispatcher.register(
                CommandManager.literal("altavoz")
                        .requires(fuente -> fuente.hasPermissionLevel(NIVEL_OP))
                        .executes(ctx -> cambiar(ctx.getSource(), null))
                        .then(CommandManager.literal("on").executes(ctx -> cambiar(ctx.getSource(), true)))
                        .then(CommandManager.literal("off").executes(ctx -> cambiar(ctx.getSource(), false)))));
        ServerPlayConnectionEvents.JOIN.register((handler, sender, servidor) -> estado.conectar(handler.player.getUuid()));
        ServerPlayConnectionEvents.DISCONNECT.register((handler, servidor) -> {
            if (estado.desconectar(handler.player.getUuid())) {
                servidor.getPlayerManager().broadcast(aviso(handler.player.getName().getString() + " dejó de hablar a todos (se desconectó)", false), false);
            }
        });
        LOG.info("Otero Altavoz listo: /altavoz para OP");
    }

    private static int cambiar(ServerCommandSource fuente, Boolean encender) throws CommandSyntaxException {
        ServerPlayerEntity jugador = fuente.getPlayerOrThrow();
        UUID id = jugador.getUuid();
        boolean antes = Estado.GLOBAL.activo(id);
        boolean nuevo = Estado.GLOBAL.poner(id, encender);
        String nombre = jugador.getName().getString();
        if (antes != nuevo) {
            fuente.getServer().getPlayerManager().broadcast(aviso(nuevo
                    ? nombre + " está hablando a todos por el altavoz"
                    : nombre + " dejó de hablar a todos", nuevo), false);
            LOG.info("{} {} el altavoz", nombre, nuevo ? "encendió" : "apagó");
        }
        jugador.sendMessage(Text.literal(nuevo ? "Altavoz ENCENDIDO: todos te escuchan" : "Altavoz apagado: vuelves a hablar por cercanía")
                .formatted(nuevo ? Formatting.GOLD : Formatting.GRAY), true);
        enviarEstado(jugador, nuevo);
        return 1;
    }

    private static Text aviso(String texto, boolean encendido) {
        return Text.literal("[Altavoz] ").formatted(Formatting.GOLD, Formatting.BOLD)
                .append(Text.literal(texto).formatted(encendido ? Formatting.YELLOW : Formatting.GRAY));
    }

    private static void enviarEstado(ServerPlayerEntity jugador, boolean activo) {
        if (!ServerPlayNetworking.canSend(jugador, ESTADO)) {
            return;     // cliente sin el mod: no pasa nada, el comando funciona igual
        }
        PacketByteBuf buf = PacketByteBufs.create();
        buf.writeBoolean(activo);
        ServerPlayNetworking.send(jugador, ESTADO, buf);
    }
}
