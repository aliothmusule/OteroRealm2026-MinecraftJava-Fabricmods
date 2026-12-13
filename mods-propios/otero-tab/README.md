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

**Cabezas de skin:** no salen. El cliente 1.20.1 solo las dibuja si la conexión va cifrada
(`PlayerListHud.render` → `ClientConnection.isEncrypted()`), y un servidor en modo offline no cifra.

## Compilar

```bash
./construir.sh              # compila y corre las pruebas; el .jar queda en build/libs/
./construir.sh --instalar   # además lo copia a servidor/mods-incluidos (se carga al reiniciar el servidor)
```

Probado en el servidor de prueba (`../otero-altavoz/prueba-servidor`) con un cliente de protocolo: llega el encabezado y el
pie, y al dar veneno el nombre cambia a `Nombre ☣`.
