package mx.oterorealm.altavoz.pruebas;

import de.maxhenkel.voicechat.api.VoicechatPlugin;
import de.maxhenkel.voicechat.api.events.ClientReceiveSoundEvent;
import de.maxhenkel.voicechat.api.events.ClientSoundEvent;
import de.maxhenkel.voicechat.api.events.ClientVoicechatConnectionEvent;
import de.maxhenkel.voicechat.api.events.EventRegistration;

import java.io.IOException;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.StandardOpenOption;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/**
 * SOLO PARA PRUEBAS. Plugin de cliente de Simple Voice Chat:
 * - Admin: mientras la fase dice "hablar", reemplaza el micrófono por un tono de 440 Hz (48 kHz, mono).
 * - Oyente: guarda el audio recibido (PCM 16 bits) en recibido-<etiqueta>-<estatico|cercania>.raw para analizarlo después.
 *   El audio estático que no viene de Admin (p. ej. el aviso de grupo de otero-canales) se guarda además en ...-aviso.raw.
 */
public class PruebaVoz implements VoicechatPlugin {
    private static final int HZ = 440, MUESTREO = 48000;
    private static final UUID ADMIN = UUID.nameUUIDFromBytes("OfflinePlayer:Admin".getBytes(StandardCharsets.UTF_8));
    private long fase = 0;

    @Override
    public String getPluginId() {
        return "otero_altavoz_pruebas";
    }

    @Override
    public void registerEvents(EventRegistration registro) {
        registro.registerEvent(ClientVoicechatConnectionEvent.class, e -> PruebaCliente.anotar("voz conectada=" + e.isConnected()));
        registro.registerEvent(ClientSoundEvent.class, this::microfono);
        registro.registerEvent(ClientReceiveSoundEvent.StaticSound.class, e -> {
            guardar(e, "estatico");
            if (!ADMIN.equals(e.getId())) {
                guardar(e, "aviso");
            }
        });
        registro.registerEvent(ClientReceiveSoundEvent.EntitySound.class, e -> guardar(e, "cercania"));
        registro.registerEvent(ClientReceiveSoundEvent.LocationalSound.class, e -> guardar(e, "posicional"));
    }

    private void microfono(ClientSoundEvent e) {
        if (!"admin".equals(PruebaCliente.ROL)) {
            return;
        }
        short[] audio = new short[e.getRawAudio().length];
        if (PruebaCliente.hablar) {
            for (int i = 0; i < audio.length; i++, fase++) {
                audio[i] = (short) (Math.sin(2 * Math.PI * HZ * fase / MUESTREO) * 12000);
            }
        }
        e.setRawAudio(audio);   // en silencio manda ceros: el micrófono real nunca se oye en la prueba
    }

    private void guardar(ClientReceiveSoundEvent e, String tipo) {
        if (!"oyente".equals(PruebaCliente.ROL)) {
            return;
        }
        short[] audio = e.getRawAudio();
        ByteBuffer b = ByteBuffer.allocate(audio.length * 2).order(ByteOrder.LITTLE_ENDIAN);
        for (short s : audio) {
            b.putShort(s);
        }
        try (OutputStream o = Files.newOutputStream(PruebaCliente.DIR.resolve("recibido-" + PruebaCliente.etiqueta + "-" + tipo + ".raw"),
                StandardOpenOption.CREATE, StandardOpenOption.APPEND)) {
            o.write(b.array());
        } catch (IOException ignorado) {
        }
    }
}
