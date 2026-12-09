package mx.oterorealm.altavoz.cliente;

import de.maxhenkel.voicechat.gui.VoiceChatScreen;
import de.maxhenkel.voicechat.gui.widgets.ToggleImageButton;
import mx.oterorealm.altavoz.Altavoz;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.fabricmc.fabric.api.client.screen.v1.ScreenEvents;
import net.fabricmc.fabric.api.client.screen.v1.Screens;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.tooltip.Tooltip;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

/**
 * Lado cliente: botón "altavoz" en la ventana de Simple Voice Chat (tecla V), solo para OP, con la misma clase de botón
 * que usa el mod (ToggleImageButton: ícono gris apagado / dorado encendido) y un aviso arriba mientras está encendido.
 */
public class AltavozCliente implements ClientModInitializer {
    private static final Identifier ICONO = new Identifier(Altavoz.ID, "textures/icons/altavoz_button.png");
    private static volatile boolean activo = false;

    @Override
    public void onInitializeClient() {
        ClientPlayNetworking.registerGlobalReceiver(Altavoz.ESTADO, (cliente, handler, buf, sender) -> {
            boolean valor = buf.readBoolean();
            cliente.execute(() -> activo = valor);
        });
        ClientPlayConnectionEvents.DISCONNECT.register((handler, cliente) -> activo = false);

        ScreenEvents.AFTER_INIT.register((cliente, pantalla, ancho, alto) -> {
            if (!(pantalla instanceof VoiceChatScreen ventana) || cliente.player == null || !cliente.player.hasPermissionLevel(Altavoz.NIVEL_OP)) {
                return;
            }
            // Fila inferior de la ventana (195 x 76): silenciar, desactivar y volúmenes van en x + 6, + 28 y + 50; el altavoz, a continuación.
            int x = ventana.getGuiLeft() + 6 + 3 * (20 + 2);
            int y = ventana.getGuiTop() + 76 - 6 - 20;
            ToggleImageButton boton = new ToggleImageButton(x, y, ICONO, () -> activo, b -> alternar(cliente), b -> b.setTooltip(Tooltip.of(
                    Text.literal(activo ? "Altavoz ENCENDIDO: todos te escuchan.\nClic para volver a hablar por cercanía."
                            : "Altavoz: hablar a todos los jugadores, estén donde estén (solo OP)."))));
            Screens.getButtons(pantalla).add(boton);
        });

        HudRenderCallback.EVENT.register((contexto, delta) -> {
            MinecraftClient cliente = MinecraftClient.getInstance();
            if (!activo || cliente.player == null || cliente.options.hudHidden) {
                return;
            }
            contexto.drawCenteredTextWithShadow(cliente.textRenderer, Text.literal("ALTAVOZ: todos te escuchan"),
                    contexto.getScaledWindowWidth() / 2, 4, 0xFFC83D);
        });
    }

    private static void alternar(MinecraftClient cliente) {
        if (cliente.player == null) {
            return;
        }
        activo = !activo;     // se ve al instante; el servidor confirma el estado real con el paquete ESTADO
        cliente.player.networkHandler.sendChatCommand("altavoz " + (activo ? "on" : "off"));
    }
}
