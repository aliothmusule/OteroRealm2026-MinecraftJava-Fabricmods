package mx.oterorealm.casa;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class TiempoTest {
    @Test
    void falta() {
        assertEquals("1 s", Tiempo.falta(0));
        assertEquals("1 s", Tiempo.falta(200));
        assertEquals("45 s", Tiempo.falta(45_000));
        assertEquals("30 min", Tiempo.falta(30 * 60_000));
        assertEquals("23 min 10 s", Tiempo.falta((23 * 60 + 10) * 1000L));
        assertEquals("23 min 10 s", Tiempo.falta((23 * 60 + 9) * 1000L + 1));
    }

    @Test
    void palabras() {
        assertEquals("1 segundo", Tiempo.segundos(1));
        assertEquals("2 segundos", Tiempo.segundos(2));
        assertEquals("1 minuto", Tiempo.minutos(1));
        assertEquals("30 minutos", Tiempo.minutos(30));
    }
}
