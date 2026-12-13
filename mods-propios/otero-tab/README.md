# Otero Tab

Mod propio de Otero Realm (Fabric 1.20.1, **solo servidor**) para la lista de jugadores que sale al apretar Tab.
Los jugadores no instalan nada.

**Arriba**
- ⛏ **Otero Realm** (dorado) **2026** (morado) ⚔
- Horas jugadas (estadística "tiempo jugado" de Minecraft) y ping de quien ve la lista; el ping sale verde (<100 ms),
  amarillo (<250 ms) o rojo.
- Conectados / máximo.

**Cada jugador**
- Corazones: objetivo `otero_vida` (criterio `health`, tipo corazones) en la ranura de la lista del marcador. Los dibuja el
  propio cliente: parpadean al recibir daño y cuentan la vida máxima extra. La absorción (corazones dorados) no entra en
  ese criterio. Si la ranura ya tiene otro objetivo, no se toca y se avisa en el log.
- Iconos junto al nombre: ☣ envenenado, ☠ wither, ♨ en llamas, ❄ congelado. Se revisan cada medio segundo.
- El `[AFK]` y los apodos de Essential Commands se conservan: con algún icono el nombre parte de `getDisplayName()`, igual
  que hace Essential Commands con `nicknames_in_player_list=true`.

**Abajo**
- Un consejo que cambia cada 20 s. Se editan en `config/otero-tab/consejos.txt` (uno por renglón, `#` = comentario,
  las palabras con `/` salen en amarillo). Se leen al arrancar el servidor.
- TPS (verde ≥19, amarillo ≥15, rojo) y el mundo donde está quien ve la lista, en español.

**Cabezas de skin en la lista**

El cliente 1.20.1 solo dibuja las cabezas si la conexión va cifrada (`PlayerListHud.render` →
`ClientConnection.isEncrypted()`), y un servidor en modo offline no cifra. El mod cifra la conexión de quien parece
tener cuenta original, sin cambiar nada más:

- Se decide con el UUID que manda su Minecraft al entrar: versión 4 y distinto del UUID offline = cuenta original.
- Se usa el camino de cifrado de Minecraft (y de Krypton). Solo se salta la consulta a Mojang que haría el modo online;
  el jugador entra con su **mismo UUID offline de siempre** (no pierde inventario ni datos). El servidor no consulta a Mojang.
- Quien tiene cuenta original ve las cabezas de todos (los demás también tienen skin gracias a SkinRestorer). Las cuentas
  no originales entran sin cifrado, como antes, y en su lista no salen cabezas.
- Si a alguien se le pide cifrado y su Minecraft no puede completarlo (le sale "sesión inválida" y se desconecta), su nombre
  se guarda en `config/otero-tab/sin-cifrado.txt` y al volver a intentar entra normal.
- Interruptor: `config/otero-tab/cifrado.properties` → `activo=false` lo apaga (se lee al arrancar).

## Compilar

```bash
./construir.sh              # compila y corre las pruebas; el .jar queda en build/libs/
./construir.sh --instalar   # además lo copia a servidor/mods-incluidos (se carga al reiniciar el servidor)
```

Probado en el servidor de prueba (`../otero-altavoz/prueba-servidor`) con un cliente de protocolo:
- Llega el encabezado y el pie, y al dar veneno el nombre cambia a `Nombre ☣`.
- Con Krypton, SkinRestorer, PacketFixer y Connectivity puestos: cuenta "original" (UUID v4) entra cifrada 5 de 5 veces con
  su UUID offline; cuenta offline entra sin cifrado; una que falla el cifrado queda anotada y al segundo intento entra.
- No probado con un Minecraft original de verdad (falta una cuenta para la prueba).
