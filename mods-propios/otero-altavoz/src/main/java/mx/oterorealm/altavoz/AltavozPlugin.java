package mx.oterorealm.altavoz;

import de.maxhenkel.voicechat.api.VoicechatConnection;
import de.maxhenkel.voicechat.api.VoicechatPlugin;
import de.maxhenkel.voicechat.api.VoicechatServerApi;
import de.maxhenkel.voicechat.api.events.EventRegistration;
import de.maxhenkel.voicechat.api.events.MicrophonePacketEvent;
import de.maxhenkel.voicechat.api.packets.StaticSoundPacket;

import java.util.UUID;

/**
 * Plugin de Simple Voice Chat (API oficial): si quien habla tiene el altavoz encendido, su voz se cancela por cercanía y se
 * reenvía a cada jugador conectado como sonido estático, que se oye igual sin importar la distancia, la dimensión o si se mueve.
 */
public class AltavozPlugin implements VoicechatPlugin {
    private final Estado estado;

    public AltavozPlugin() {
        this(Estado.GLOBAL);
    }

    AltavozPlugin(Estado estado) {
        this.estado = estado;
    }

    @Override
    public String getPluginId() {
        return Altavoz.ID;
    }

    @Override
    public void registerEvents(EventRegistration registro) {
        registro.registerEvent(MicrophonePacketEvent.class, this::alHablar);
    }

    /** Devuelve a cuántos jugadores reenvió la voz (0 si no aplica). */
    int alHablar(MicrophonePacketEvent evento) {
        VoicechatConnection emisor = evento.getSenderConnection();
        if (emisor == null) {
            return 0;
        }
        UUID id = emisor.getPlayer().getUuid();
        if (!estado.activo(id)) {
            return 0;
        }
        evento.cancel();    // sin esto, los que están cerca lo oirían dos veces
        VoicechatServerApi api = evento.getVoicechat();
        StaticSoundPacket paquete = evento.getPacket().staticSoundPacketBuilder().build();
        int enviados = 0;
        for (UUID otro : estado.conectados()) {
            if (otro.equals(id)) {
                continue;
            }
            VoicechatConnection destino = api.getConnectionOf(otro);
            if (destino == null || !destino.isConnected() || destino.isDisabled()) {
                continue;
            }
            api.sendStaticSoundPacketTo(destino, paquete);
            enviados++;
        }
        return enviados;
    }
}
