package mx.oterorealm.canales;

import de.maxhenkel.voicechat.api.Group;
import de.maxhenkel.voicechat.api.VoicechatPlugin;
import de.maxhenkel.voicechat.api.VoicechatServerApi;
import de.maxhenkel.voicechat.api.events.EventRegistration;
import de.maxhenkel.voicechat.api.events.VoicechatServerStartedEvent;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Plugin de Simple Voice Chat (API oficial), solo servidor. Los jugadores no necesitan este mod.
 * - Al arrancar la voz crea los canales de config/otero_canales.txt como grupos públicos y permanentes (no se borran al quedarse
 *   vacíos). Por defecto la lista está vacía.
 * - Avisos: suena un aviso corto cuando alguien entra o sale de un grupo (ver {@link Avisos}).
 */
public class Canales implements VoicechatPlugin {
    private final Avisos avisos = new Avisos();

    static final Path ARCHIVO = Path.of("config", "otero_canales.txt");
    static final int MAX_NOMBRE = 24;   // límite de Simple Voice Chat
    static final String INICIAL = """
            # Canales de voz fijos: un nombre por línea (hasta 24 letras), sin el # del inicio. Se leen al iniciar el servidor.
            # Canal 1
            # Canal 2
            """;

    @Override
    public String getPluginId() {
        return "otero_canales";
    }

    @Override
    public void registerEvents(EventRegistration registro) {
        registro.registerEvent(VoicechatServerStartedEvent.class, evento -> crear(evento.getVoicechat()));
        avisos.registrar(registro);
    }

    private static void crear(VoicechatServerApi api) {
        for (String nombre : nombres(leer(ARCHIVO))) {
            try {
                api.groupBuilder()
                        // id fijo por nombre: el canal es el mismo en cada arranque
                        .setId(UUID.nameUUIDFromBytes(("otero_canales:" + nombre).getBytes(StandardCharsets.UTF_8)))
                        .setName(nombre)
                        .setPersistent(true)
                        .setType(Group.Type.OPEN)
                        .build();
                System.out.println("[Otero Canales] Canal de voz creado: " + nombre);
            } catch (RuntimeException e) {
                System.out.println("[Otero Canales] No se pudo crear el canal \"" + nombre + "\": " + e);
            }
        }
    }

    /** Lee el archivo; si no existe lo crea con los canales iniciales. Un problema de disco nunca detiene la voz. */
    static String leer(Path archivo) {
        try {
            if (Files.notExists(archivo)) {
                Files.createDirectories(archivo.toAbsolutePath().getParent());
                Files.writeString(archivo, INICIAL);
            }
            return Files.readString(archivo);
        } catch (IOException e) {
            System.out.println("[Otero Canales] No se pudo leer " + archivo + ": " + e);
            return INICIAL;
        }
    }

    /** Nombres válidos: sin comentarios, sin líneas vacías, sin repetidos y recortados al máximo permitido. */
    static List<String> nombres(String texto) {
        List<String> salida = new ArrayList<>();
        for (String linea : texto.split("\\R")) {
            String n = linea.replace("﻿", "").strip();
            if (n.isEmpty() || n.startsWith("#")) {
                continue;
            }
            if (n.length() > MAX_NOMBRE) {
                n = n.substring(0, MAX_NOMBRE).strip();
            }
            if (!salida.contains(n)) {
                salida.add(n);
            }
        }
        return salida;
    }
}
