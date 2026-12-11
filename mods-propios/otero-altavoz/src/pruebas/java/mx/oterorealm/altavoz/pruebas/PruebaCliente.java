package mx.oterorealm.altavoz.pruebas;

import de.maxhenkel.voicechat.gui.VoiceChatScreen;
import de.maxhenkel.voicechat.gui.VoiceChatScreenBase;
import de.maxhenkel.voicechat.gui.widgets.ToggleImageButton;
import de.maxhenkel.voicechat.voice.client.ClientManager;
import de.maxhenkel.voicechat.voice.common.ClientGroup;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.screen.v1.Screens;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.ConnectScreen;
import net.minecraft.client.gui.screen.DisconnectedScreen;
import net.minecraft.client.gui.screen.TitleScreen;
import net.minecraft.client.gui.widget.ClickableWidget;
import net.minecraft.client.network.ServerAddress;
import net.minecraft.client.network.ServerInfo;
import net.minecraft.client.util.ScreenshotRecorder;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.List;
import java.util.stream.Collectors;

/**
 * SOLO PARA PRUEBAS (no va en el .jar del mod). Cliente controlado por archivos en -Daltavoz.prueba.dir:
 *   fase.txt            "etiqueta|hablar" o "etiqueta|silencio": el Admin manda un tono de 440 Hz mientras dice hablar;
 *                       el Oyente guarda lo que recibe con esa etiqueta.
 *   orden-<rol>.txt     una orden por línea "N orden": abrir_v, boton, cerrar, captura:<nombre>, botones, comando:<texto>, salir;
 *                       para los canales: pulsar:<texto del botón> (clic real), pulsar_ultimo (botón de abajo a la derecha), fila:<n> (clic en la lista), canales.
 *   estado-<rol>.txt    lo que va pasando (conectado a la voz, órdenes hechas, botones vistos).
 */
public class PruebaCliente implements ClientModInitializer {
    static final String ROL = System.getProperty("altavoz.prueba.rol", "");
    static final Path DIR = Path.of(System.getProperty("altavoz.prueba.dir", "."));
    static volatile String etiqueta = "inicio";
    static volatile boolean hablar = false;
    private int ultimaOrden = 0;
    private int ticks = 0;

    static void anotar(String texto) {
        try {
            Files.writeString(DIR.resolve("estado-" + ROL + ".txt"), System.currentTimeMillis() + " " + texto + "\n",
                    StandardCharsets.UTF_8, StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        } catch (IOException ignorado) {
        }
    }

    @Override
    public void onInitializeClient() {
        if (ROL.isEmpty()) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(cliente -> {
            if (++ticks % 5 != 0) {
                return;
            }
            reconectar(cliente);
            leerFase();
            leerOrdenes(cliente);
        });
    }

    /** En una PC ocupada el primer intento puede pasarse del límite de 30 s del servidor: se vuelve a intentar. */
    private void reconectar(MinecraftClient cliente) {
        if (cliente.currentScreen instanceof DisconnectedScreen && ticks % 100 == 0) {
            anotar("reconectando");
            ConnectScreen.connect(new TitleScreen(), cliente, ServerAddress.parse("127.0.0.1:25590"),
                    new ServerInfo("prueba", "127.0.0.1:25590", false), false);
        }
    }

    private void leerFase() {
        try {
            String[] f = Files.readString(DIR.resolve("fase.txt"), StandardCharsets.UTF_8).trim().split("\\|");
            etiqueta = f[0];
            hablar = f.length > 1 && f[1].equals("hablar");
        } catch (IOException | ArrayIndexOutOfBoundsException ignorado) {
        }
    }

    private void leerOrdenes(MinecraftClient cliente) {
        List<String> lineas;
        try {
            lineas = Files.readAllLines(DIR.resolve("orden-" + ROL + ".txt"), StandardCharsets.UTF_8);
        } catch (IOException e) {
            return;
        }
        for (String l : lineas) {
            String[] p = l.trim().split(" ", 2);
            if (p.length < 2) {
                continue;
            }
            int n = Integer.parseInt(p[0]);
            if (n <= ultimaOrden) {
                continue;
            }
            ultimaOrden = n;
            ejecutar(cliente, p[1]);
            anotar("orden " + n + " hecha: " + p[1]);
            return;     // una orden por vuelta, para que la pantalla alcance a dibujarse entre órdenes
        }
    }

    private static ToggleImageButton botonAltavoz(MinecraftClient cliente) {
        if (!(cliente.currentScreen instanceof VoiceChatScreen v)) {
            return null;
        }
        int x = v.getGuiLeft() + 6 + 3 * 22;   // misma posición que usa AltavozCliente
        for (ClickableWidget w : Screens.getButtons(v)) {
            if (w instanceof ToggleImageButton t && t.getX() == x) {
                return t;
            }
        }
        return null;
    }

    private void ejecutar(MinecraftClient cliente, String orden) {
        switch (orden.split(":", 2)[0]) {
            case "abrir_v" -> cliente.setScreen(new VoiceChatScreen());
            case "cerrar" -> cliente.setScreen(null);
            case "boton" -> {
                ToggleImageButton b = botonAltavoz(cliente);
                anotar(b == null ? "boton: NO ENCONTRADO" : "boton: pulsado");
                if (b != null) {
                    b.onPress();
                }
            }
            case "botones" -> {
                int total = cliente.currentScreen == null ? -1 : Screens.getButtons(cliente.currentScreen).size();
                anotar("botones en pantalla=" + total + " altavoz=" + (botonAltavoz(cliente) != null ? "SI" : "NO"));
            }
            case "captura" -> {
                String nombre = orden.split(":", 2)[1] + ".png";
                ScreenshotRecorder.saveScreenshot(cliente.runDirectory, nombre, cliente.getFramebuffer(), t -> anotar("captura " + nombre));
            }
            case "comando" -> {
                if (cliente.player != null) {
                    cliente.player.networkHandler.sendChatCommand(orden.split(":", 2)[1]);
                }
            }
            case "pulsar" -> {
                String texto = orden.split(":", 2)[1];
                ClickableWidget w = Screens.getButtons(cliente.currentScreen).stream()
                        .filter(b -> b.getMessage().getString().equals(texto)).findFirst().orElse(null);
                clicEn(cliente, w, texto);
            }
            case "pulsar_ultimo" -> clicEn(cliente, Screens.getButtons(cliente.currentScreen).stream()
                    .max((a, b) -> Integer.compare(a.getX() + a.getY(), b.getX() + b.getY())).orElse(null), "último");
            case "fila" -> {
                if (cliente.currentScreen instanceof VoiceChatScreenBase v) {
                    int n = Integer.parseInt(orden.split(":", 2)[1]);
                    clic(cliente, v.getGuiLeft() + 60, v.getGuiTop() + 16 + 36 * n + 18);
                }
            }
            case "canales" -> {
                ClientGroup mio = ClientManager.getPlayerStateManager().getGroup();
                anotar("canales=" + ClientManager.getGroupManager().getGroups().stream()
                        .map(g -> g.getName() + (g.getType() == de.maxhenkel.voicechat.api.Group.Type.OPEN ? "[publico]" : "[otro]"))
                        .sorted().collect(Collectors.joining(",")) + " mio=" + (mio == null ? "ninguno" : mio.getName())
                        + " pantalla=" + (cliente.currentScreen == null ? "ninguna" : cliente.currentScreen.getTitle().getString()));
            }
            case "salir" -> cliente.scheduleStop();
            default -> anotar("orden desconocida: " + orden);
        }
    }

    private static void clicEn(MinecraftClient cliente, ClickableWidget w, String texto) {
        if (w == null) {
            anotar("pulsar " + texto + ": NO ENCONTRADO");
            return;
        }
        clic(cliente, w.getX() + w.getWidth() / 2.0, w.getY() + w.getHeight() / 2.0);
    }

    /** Clic izquierdo en la pantalla abierta, igual que si lo hiciera el jugador con el mouse. */
    private static void clic(MinecraftClient cliente, double x, double y) {
        if (cliente.currentScreen != null) {
            anotar("clic -> " + cliente.currentScreen.mouseClicked(x, y, 0));
        }
    }
}
