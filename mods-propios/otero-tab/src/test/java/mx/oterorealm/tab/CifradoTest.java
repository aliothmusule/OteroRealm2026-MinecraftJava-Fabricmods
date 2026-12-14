package mx.oterorealm.tab;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.Test;

class CifradoTest {
    @Test
    void uuidOfflineEsVersion3() {
        assertEquals(3, Cifrado.uuidOffline("Steve").version());
    }

    @Test
    void pareceOriginal() {
        assertTrue(Cifrado.pareceOriginal("Steve", Optional.of(UUID.fromString("8667ba71-b85a-4004-af54-457a9734eed7"))));
        assertFalse(Cifrado.pareceOriginal("Steve", Optional.of(Cifrado.uuidOffline("Steve"))));
        assertFalse(Cifrado.pareceOriginal("Steve", Optional.empty()));
    }
}
