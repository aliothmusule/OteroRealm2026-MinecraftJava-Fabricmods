package mx.oterorealm.tab.mixin;

import mx.oterorealm.tab.Cifrado;
import mx.oterorealm.tab.OteroTab;
import net.minecraft.network.ClientConnection;
import net.minecraft.network.packet.c2s.login.LoginHelloC2SPacket;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerLoginNetworkHandler;
import net.minecraft.text.Text;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Cifra la conexión en modo offline para que el cliente dibuje las cabezas en la lista (ver {@link Cifrado}).
 *
 * 1. onHello: si toca cifrar, Minecraft toma su camino del modo online (estado KEY y pide la llave). Se hace dentro de la
 *    misma decisión de Minecraft para que el hilo del servidor nunca vea un READY_TO_ACCEPT a medias.
 * 2. onKey: Minecraft (y Krypton) montan el cifrado igual que siempre; solo se evita el hilo que preguntaría a Mojang
 *    (cambiaría el UUID por el de la cuenta original). El perfil sigue siendo offline y se acepta como siempre.
 * 3. Si el cliente se va sin mandar la llave (su Minecraft no pudo), se anota para no volver a pedírselo.
 */
@Mixin(ServerLoginNetworkHandler.class)
public abstract class ServerLoginNetworkHandlerMixin {
    @Shadow ServerLoginNetworkHandler.State state;
    @Shadow @Final MinecraftServer server;
    @Shadow @Final ClientConnection connection;

    @Unique private boolean oteroTab$cifrando;
    @Unique private String oteroTab$nombre;

    @Inject(method = "onHello", at = @At("HEAD"))
    private void oteroTab$decidir(LoginHelloC2SPacket packet, CallbackInfo ci) {
        oteroTab$nombre = packet.name();
        oteroTab$cifrando = !server.isOnlineMode() && !connection.isLocal() && server.getKeyPair() != null
            && Cifrado.pedir(packet.name(), packet.profileId());
    }

    /** Si toca cifrar, Minecraft sigue su propio camino del modo online (pide la llave) en lugar de aceptar de una vez. */
    @Redirect(method = "onHello", at = @At(value = "INVOKE", target = "Lnet/minecraft/server/MinecraftServer;isOnlineMode()Z"))
    private boolean oteroTab$comoOnline(MinecraftServer srv) {
        return srv.isOnlineMode() || oteroTab$cifrando;
    }

    @Redirect(method = "onKey", at = @At(value = "INVOKE", target = "Ljava/lang/Thread;start()V"))
    private void oteroTab$sinPreguntarAMojang(Thread hilo) {
        if (oteroTab$cifrando) {
            state = ServerLoginNetworkHandler.State.READY_TO_ACCEPT;
            OteroTab.LOG.debug("Otero Tab: conexión cifrada para {}", oteroTab$nombre);
        } else {
            hilo.start();
        }
    }

    @Inject(method = "onDisconnected", at = @At("HEAD"))
    private void oteroTab$noPudo(Text razon, CallbackInfo ci) {
        if (oteroTab$cifrando && state == ServerLoginNetworkHandler.State.KEY) {
            Cifrado.fallo(oteroTab$nombre);
        }
    }
}
