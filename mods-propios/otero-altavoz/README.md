# Otero Altavoz

Mod propio de Otero Realm (Fabric 1.20.1) para que un **OP hable a todos** por Simple Voice Chat, sin importar la distancia, la dimensión ni si los jugadores se mueven. Sirve para avisos generales sin pasar a Discord.

| Apagado (gris) | Encendido (dorado) | Aviso en pantalla | Sin OP: no hay botón |
|---|---|---|---|
| ![](docs/admin_v_apagado.png) | ![](docs/admin_v_encendido.png) | ![](docs/admin_hud_altavoz.png) | ![](docs/oyente_v_sin_boton.png) |

## Uso

- **Botón:** en la ventana de Simple Voice Chat (tecla **V**) aparece un megáfono junto a los botones de micrófono, bocina y volúmenes. Solo lo ven los OP (nivel 2 o más). Gris = apagado, dorado = encendido.
- **Comando:** `/altavoz` alterna; `/altavoz on` y `/altavoz off`. Solo OP.
- Mientras está encendido, el OP ve el aviso **ALTAVOZ: todos te escuchan** arriba en pantalla, y en el chat de todos aparece **[Altavoz] Nombre está hablando a todos**. Al apagarlo o al desconectarse se avisa igual.

## Cómo funciona

| Parte | Qué hace |
|---|---|
| `AltavozPlugin` (servidor) | Plugin de la **API oficial** de Simple Voice Chat. Si quien habla tiene el altavoz encendido, cancela su voz por cercanía y la reenvía a cada jugador conectado como **sonido estático** (se oye igual sin importar la distancia). No se envía a sí mismo ni a quien tiene la voz desactivada. |
| `Altavoz` (servidor) | Comando `/altavoz`, avisos en el chat y estado para el botón (paquete `otero_altavoz:estado`). |
| `AltavozCliente` (cliente) | Agrega el botón a la ventana de la V con la misma clase de botón del mod (`ToggleImageButton`) y muestra el aviso en pantalla. |

No modifica el `.jar` de Simple Voice Chat. El servidor no exige el mod al cliente: quien no lo tenga oye el altavoz igual (con su Simple Voice Chat normal) y solo le falta el botón. No abre puertos nuevos: usa el mismo canal UDP de la voz (24454).

## Compilar y probar

```bash
./construir.sh                       # compila, corre las 8 pruebas JUnit y copia el .jar a servidor/mods-incluidos y cliente/payload/mods
python herramientas/crear_iconos.py  # vuelve a dibujar los íconos (Pillow)
```

Prueba de extremo a extremo con audio real (servidor de prueba + dos clientes de Minecraft):

```bash
# 1) servidor de prueba en prueba-servidor/ (Fabric + Fabric API + Simple Voice Chat + este mod; puertos 25590, RCON 25591, voz 24464)
# 2) python herramientas/prueba_e2e.py      -> build/prueba-e2e/resultados.json, .wav y capturas
# 3) python herramientas/generar_reporte.py -> build/prueba-e2e/reporte.html
```

El código de `src/pruebas/` es un mod aparte solo para esa prueba (reemplaza el micrófono del Admin por un tono de 440 Hz y graba lo que recibe el Oyente); no entra en el `.jar`.
