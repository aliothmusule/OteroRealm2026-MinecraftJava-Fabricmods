package mx.oterorealm.tab;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class FormatoTest {
    @Test
    void horas() {
        assertEquals("0 min", Formato.horas(0));
        assertEquals("12 min", Formato.horas(12 * 60 * 20));
        assertEquals("34 h 12 min", Formato.horas((34 * 60 + 12) * 60 * 20L));
        assertEquals("1 h 0 min", Formato.horas(60 * 60 * 20));
        assertEquals("0 min", Formato.horas(-5));
    }

    @Test
    void ping() {
        assertEquals(0, Formato.nivelPing(0));
        assertEquals(0, Formato.nivelPing(99));
        assertEquals(1, Formato.nivelPing(100));
        assertEquals(1, Formato.nivelPing(249));
        assertEquals(2, Formato.nivelPing(250));
    }

    @Test
    void tps() {
        assertEquals(20.0, Formato.tps(10f));
        assertEquals(20.0, Formato.tps(50f));
        assertEquals(10.0, Formato.tps(100f), 1e-9);
        assertEquals("20.0", Formato.tpsTexto(20.0));
        assertEquals(0, Formato.nivelTps(19.5));
        assertEquals(1, Formato.nivelTps(16));
        assertEquals(2, Formato.nivelTps(10));
    }

    @Test
    void mundo() {
        assertEquals("Superficie", Formato.mundo("minecraft:overworld"));
        assertEquals("Órbita de Marte", Formato.mundo("ad_astra:mars_orbit"));
        assertEquals("Void", Formato.mundo("algo:void"));
        assertEquals("Mi mundo", Formato.mundo("x:mi_mundo"));
    }

    @Test
    void consejo() {
        assertEquals(-1, Formato.consejo(1000, 400, 0));
        assertEquals(0, Formato.consejo(399, 400, 3));
        assertEquals(1, Formato.consejo(400, 400, 3));
        assertEquals(0, Formato.consejo(1200, 400, 3));
    }
}
