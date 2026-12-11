package mx.oterorealm.canales;

import de.maxhenkel.voicechat.api.Group;
import de.maxhenkel.voicechat.api.VoicechatConnection;
import de.maxhenkel.voicechat.api.VoicechatServerApi;
import de.maxhenkel.voicechat.api.audiochannel.AudioPlayer;
import de.maxhenkel.voicechat.api.audiochannel.StaticAudioChannel;
import de.maxhenkel.voicechat.api.events.CreateGroupEvent;
import de.maxhenkel.voicechat.api.events.EventRegistration;
import de.maxhenkel.voicechat.api.events.GroupEvent;
import de.maxhenkel.voicechat.api.events.JoinGroupEvent;
import de.maxhenkel.voicechat.api.events.LeaveGroupEvent;
import de.maxhenkel.voicechat.api.events.PlayerDisconnectedEvent;
import de.maxhenkel.voicechat.api.events.VoicechatServerStartedEvent;
import de.maxhenkel.voicechat.api.events.VoicechatServerStoppedEvent;
import de.maxhenkel.voicechat.api.opus.OpusEncoder;
import de.maxhenkel.voicechat.api.opus.OpusEncoderMode;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/**
 * Aviso tipo Discord: cuando alguien entra o sale de un grupo de voz (o se desconecta estando dentro), los del grupo y esa persona
 * oyen dos notas cortas, que suben al entrar y bajan al salir. Se manda por el propio chat de voz, así que los jugadores no
 * descargan nada; el volumen se ajusta en "Avisos de grupo" dentro de los ajustes de volumen del chat de voz.
 *
 * No se confía solo en los eventos: el de entrar llega antes de revisar la contraseña y al desconectarse no hay evento de salir.
 * Por eso cada evento pide revisar al jugador un momento después, y además se revisa a todos cada 2 segundos.
 */
final class Avisos {
    static final String CATEGORIA = "avisos_grupo";
    private static final int MUESTREO = 48000, MARCO = 960;
    static final short[] ENTRAR = campanita(659.25, 880.0);   // mi - la, sube
    static final short[] SALIR = campanita(880.0, 659.25);    // la - mi, baja

    private final Map<UUID, UUID> grupoDe = new ConcurrentHashMap<>();   // jugador -> grupo donde lo vimos la última vez
    private volatile VoicechatServerApi api;
    private ScheduledExecutorService reloj;

    void registrar(EventRegistration registro) {
        registro.registerEvent(VoicechatServerStartedEvent.class, e -> iniciar(e.getVoicechat()));
        registro.registerEvent(VoicechatServerStoppedEvent.class, e -> detener());
        // prioridad baja: se ejecuta después de otros plugins; lo que cuenta es el grupo en el que el jugador quedó al final
        registro.registerEvent(JoinGroupEvent.class, this::alCambiar, -100);
        registro.registerEvent(LeaveGroupEvent.class, this::alCambiar, -100);
        registro.registerEvent(CreateGroupEvent.class, this::alCambiar, -100);
        registro.registerEvent(PlayerDisconnectedEvent.class, e -> revisarLuego(e.getPlayerUuid()), -100);
    }

    private void iniciar(VoicechatServerApi api) {
        this.api = api;
        try {
            api.registerVolumeCategory(api.volumeCategoryBuilder()
                    .setId(CATEGORIA)
                    .setName("Avisos de grupo")
                    .setDescription("Sonido cuando alguien entra o sale de tu grupo")
                    .setIcon(icono())
                    .build());
        } catch (RuntimeException e) {
            System.out.println("[Otero Canales] No se pudo registrar el volumen de avisos: " + e);
        }
        reloj = Executors.newSingleThreadScheduledExecutor(r -> {
            Thread t = new Thread(r, "Otero Canales - avisos");
            t.setDaemon(true);
            return t;
        });
        reloj.scheduleWithFixedDelay(() -> List.copyOf(grupoDe.keySet()).forEach(this::revisar), 2, 2, TimeUnit.SECONDS);
    }

    private void detener() {
        if (reloj != null) {
            reloj.shutdownNow();
        }
        grupoDe.clear();
    }

    private void alCambiar(GroupEvent e) {
        VoicechatConnection c = e.getConnection();
        if (c != null && c.getPlayer() != null) {
            revisarLuego(c.getPlayer().getUuid());
        }
    }

    private void revisarLuego(UUID jugador) {
        if (reloj != null && jugador != null) {
            reloj.schedule(() -> revisar(jugador), 300, TimeUnit.MILLISECONDS);
        }
    }

    /** Siempre corre en el hilo de "reloj" (uno solo), así que no hay dos revisiones a la vez. */
    private void revisar(UUID jugador) {
        try {
            VoicechatConnection c = api.getConnectionOf(jugador);
            Group g = c == null ? null : c.getGroup();
            UUID ahora = g == null ? null : g.getId();
            UUID antes = ahora == null ? grupoDe.remove(jugador) : grupoDe.put(jugador, ahora);
            if (Objects.equals(antes, ahora)) {
                return;
            }
            if (antes != null) {
                List<VoicechatConnection> oyen = miembros(antes, jugador);
                if (ahora == null && c != null && c.isConnected()) {
                    oyen.add(c);   // quien se sale también oye que salió (si se cambió de grupo, oye solo el de entrar)
                }
                sonar(SALIR, oyen);
            }
            if (ahora != null) {
                List<VoicechatConnection> oyen = miembros(ahora, jugador);
                if (c.isConnected()) {
                    oyen.add(c);
                }
                sonar(ENTRAR, oyen);
            }
        } catch (RuntimeException e) {
            System.out.println("[Otero Canales] Error en el aviso de grupo: " + e);
        }
    }

    /** Quienes están ahora mismo en ese grupo con la voz conectada, sin contar a "menos". */
    private List<VoicechatConnection> miembros(UUID grupo, UUID menos) {
        List<VoicechatConnection> salida = new ArrayList<>();
        for (Map.Entry<UUID, UUID> m : grupoDe.entrySet()) {
            if (m.getKey().equals(menos) || !grupo.equals(m.getValue())) {
                continue;
            }
            VoicechatConnection c = api.getConnectionOf(m.getKey());
            if (c != null && c.isConnected() && c.getGroup() != null && grupo.equals(c.getGroup().getId())) {
                salida.add(c);
            }
        }
        return salida;
    }

    private void sonar(short[] sonido, List<VoicechatConnection> oyen) {
        if (oyen.isEmpty()) {
            return;
        }
        StaticAudioChannel canal = api.createStaticAudioChannel(UUID.randomUUID());
        if (canal == null) {
            return;
        }
        canal.setCategory(CATEGORIA);
        canal.setBypassGroupIsolation(true);   // también se oye en grupos aislados
        oyen.forEach(canal::addTarget);
        OpusEncoder codificador = api.createEncoder(OpusEncoderMode.AUDIO);
        AudioPlayer reproductor = api.createAudioPlayer(canal, codificador, sonido);
        reproductor.setOnStopped(codificador::close);
        reproductor.startPlaying();
    }

    /** Dos notas de campana (con un poco de armónico), la segunda empieza 0.12 s después. Medio segundo en total. */
    static short[] campanita(double primera, double segunda) {
        int paso = (int) (0.12 * MUESTREO), largo = (int) (0.38 * MUESTREO);
        int total = (paso + largo + MARCO - 1) / MARCO * MARCO;
        double[] mezcla = new double[total];
        double[] notas = {primera, segunda};
        for (int k = 0; k < notas.length; k++) {
            for (int i = 0; i < largo && k * paso + i < total; i++) {
                double t = (double) i / MUESTREO;
                double env = Math.min(1, t / 0.004) * Math.exp(-t / 0.11);
                mezcla[k * paso + i] += env * (Math.sin(2 * Math.PI * notas[k] * t) + 0.25 * Math.sin(4 * Math.PI * notas[k] * t));
            }
        }
        short[] salida = new short[total];
        for (int i = 0; i < total; i++) {
            salida[i] = (short) Math.max(-32767, Math.min(32767, mezcla[i] / 1.25 * 9000));
        }
        return salida;
    }

    /** Campana amarilla de 16x16 para el control de volumen (ARGB, indexado [x][y]). */
    static int[][] icono() {
        String[] dibujo = {
                "................",
                ".......##.......",
                "......####......",
                ".....######.....",
                "....########....",
                "....########....",
                "....########....",
                "....########....",
                "...##########...",
                "..############..",
                "..############..",
                "................",
                "......####......",
                ".......##.......",
                "................",
                "................"};
        int[][] icono = new int[16][16];
        for (int y = 0; y < 16; y++) {
            for (int x = 0; x < 16; x++) {
                icono[x][y] = dibujo[y].charAt(x) == '#' ? 0xFFFFD23F : 0;
            }
        }
        return icono;
    }
}
