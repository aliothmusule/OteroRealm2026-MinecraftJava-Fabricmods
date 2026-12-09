package mx.oterorealm.altavoz;

import de.maxhenkel.voicechat.api.ServerPlayer;
import de.maxhenkel.voicechat.api.VoicechatConnection;
import de.maxhenkel.voicechat.api.VoicechatServerApi;
import de.maxhenkel.voicechat.api.events.MicrophonePacketEvent;
import de.maxhenkel.voicechat.api.packets.MicrophonePacket;
import de.maxhenkel.voicechat.api.packets.StaticSoundPacket;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class AltavozPluginTest {
    private final UUID admin = UUID.randomUUID(), cerca = UUID.randomUUID(), lejos = UUID.randomUUID(),
            sinVoz = UUID.randomUUID(), desconectado = UUID.randomUUID();
    private Estado estado;
    private AltavozPlugin plugin;
    private VoicechatServerApi api;
    private MicrophonePacketEvent evento;
    private StaticSoundPacket paquete;
    private final java.util.Map<UUID, VoicechatConnection> con = new java.util.HashMap<>();

    private VoicechatConnection conexion(UUID id, boolean conectado, boolean desactivado) {
        VoicechatConnection c = mock(VoicechatConnection.class);
        ServerPlayer p = mock(ServerPlayer.class);
        when(p.getUuid()).thenReturn(id);
        when(c.getPlayer()).thenReturn(p);
        when(c.isConnected()).thenReturn(conectado);
        when(c.isDisabled()).thenReturn(desactivado);
        when(api.getConnectionOf(id)).thenReturn(c);
        con.put(id, c);
        return c;
    }

    @BeforeEach
    void preparar() {
        estado = new Estado();
        plugin = new AltavozPlugin(estado);
        api = mock(VoicechatServerApi.class);
        evento = mock(MicrophonePacketEvent.class);
        MicrophonePacket mic = mock(MicrophonePacket.class);
        StaticSoundPacket.Builder<?> builder = mock(StaticSoundPacket.Builder.class);
        paquete = mock(StaticSoundPacket.class);
        doReturn(builder).when(mic).staticSoundPacketBuilder();
        when(builder.build()).thenReturn(paquete);
        when(evento.getPacket()).thenReturn(mic);
        when(evento.getVoicechat()).thenReturn(api);
        VoicechatConnection emisor = conexion(admin, true, false);
        when(evento.getSenderConnection()).thenReturn(emisor);
        for (UUID id : new UUID[]{admin, cerca, lejos, sinVoz, desconectado}) {
            estado.conectar(id);
        }
        conexion(cerca, true, false);
        conexion(lejos, true, false);
        conexion(sinVoz, true, true);          // tiene el chat de voz desactivado
        conexion(desconectado, false, false);  // jugando sin conexión de voz
    }

    @Test
    void conAltavozApagadoNoTocaLaVoz() {
        assertEquals(0, plugin.alHablar(evento));
        verify(evento, never()).cancel();
        verify(api, never()).sendStaticSoundPacketTo(any(), any());
    }

    @Test
    void conAltavozEncendidoLlegaATodosSinDistanciaYSinEco() {
        estado.poner(admin, true);
        assertEquals(2, plugin.alHablar(evento));
        verify(evento).cancel();                                            // no se oye doble por cercanía
        verify(api).sendStaticSoundPacketTo(con.get(cerca), paquete);
        verify(api).sendStaticSoundPacketTo(con.get(lejos), paquete);
        verify(api, never()).sendStaticSoundPacketTo(eq(con.get(admin)), any());        // ni a sí mismo
        verify(api, never()).sendStaticSoundPacketTo(eq(con.get(sinVoz)), any());       // ni a quien desactivó la voz
        verify(api, never()).sendStaticSoundPacketTo(eq(con.get(desconectado)), any()); // ni a quien no tiene voz conectada
    }

    @Test
    void soloAplicaAQuienLoEncendio() {
        estado.poner(cerca, true);           // otro OP lo encendió, el que habla es admin
        assertEquals(0, plugin.alHablar(evento));
        verify(evento, never()).cancel();
    }

    @Test
    void sinEmisorNoHaceNada() {
        when(evento.getSenderConnection()).thenReturn(null);
        estado.poner(admin, true);
        assertEquals(0, plugin.alHablar(evento));
    }

    @Test
    void alApagarloVuelveALaVozNormal() {
        estado.poner(admin, true);
        estado.poner(admin, false);
        assertEquals(0, plugin.alHablar(evento));
        verify(evento, never()).cancel();
    }

    @Test
    void quienSeDesconectaDejaDeRecibirYSeApagaSuAltavoz() {
        estado.poner(admin, true);
        estado.desconectar(lejos);
        assertEquals(1, plugin.alHablar(evento));
        assertTrue(estado.desconectar(admin), "el altavoz se apaga al desconectarse");
        assertFalse(estado.activo(admin));
    }

    @Test
    void alternarConElBoton() {
        assertTrue(estado.poner(admin, null));
        assertFalse(estado.poner(admin, null));
        assertTrue(estado.poner(admin, true));
        assertTrue(estado.poner(admin, true), "encender dos veces lo deja encendido");
    }

    @Test
    void idDelPlugin() {
        assertEquals("otero_altavoz", plugin.getPluginId());
    }
}
