# Otero Registro

Mod propio de Otero Realm (Fabric 1.20.1, **solo servidor**) que anota en el log cada comando que escribe un jugador. Minecraft solo
registra algunos comandos de administrador; los demás (`/home`, `/tpa`, etc.) no quedaban en ningún lado. Los jugadores no instalan nada.

- Formato: `[Comando] Jugador: /tpa Amigo`. Si el comando falla se agrega `(falló)`.
- Privacidad: `/msg`, `/tell`, `/w` guardan solo el destino (`/msg Amigo (mensaje privado)`); `/r`, `/teammsg`, `/tm` solo el nombre del
  comando; `/login`, `/register` y parecidos se guardan como `(oculto)`.
- No anota lo que llega por la consola, RCON ni bloques de comandos (solo jugadores).
- En el panel: Consola → filtro **Comandos** (y **Chat** para los mensajes del chat).

Funciona envolviendo el `ResultConsumer` del `CommandDispatcher` de Brigadier (sin mixins) y se vuelve a instalar tras `/reload`.

## Compilar y probar

```bash
./construir.sh    # compila contra el .jar del servidor (nombres intermediary) y copia el .jar a servidor/mods-incluidos
```

Prueba de extremo a extremo (servidor de prueba y un cliente real que escribe los comandos): copiar el `.jar` a
`../otero-altavoz/prueba-servidor/mods/`, iniciar ese servidor y correr `python ../otero-altavoz/herramientas/prueba_registro.py`.
