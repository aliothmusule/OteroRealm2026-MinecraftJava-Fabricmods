# Guía del servidor — Otero Realm Java Edition 2026

Instalación, arranque y conexión del servidor (Minecraft 1.20.1 + Fabric, sin premium).

## 1. Requisitos

| Elemento | Mínimo | Recomendado |
|---|---|---|
| Sistema | Windows 10/11 (con [Git for Windows](https://git-scm.com/download/win)) o Linux | — |
| RAM | 8 GB | 16 GB (el servidor usa 6 GB de heap por defecto) |
| Disco | 10 GB libres | SSD, 20 GB |
| CPU | 2 núcleos / 4 hilos | Más rápido = carga más corta (en un Athlon 3000G tarda 3–4 min en arrancar) |

Para saber si una laptop aguanta, ejecute la prueba (unos 20 s, sin usar el equipo) y compare el veredicto:

| Sistema | Comando |
|---|---|
| Windows | `PROBAR-LAPTOP.bat` |
| Linux o Git Bash | `./probar-laptop.sh` (no instala nada; usa solo `bash` y `awk`) |

La prueba imprime la configuración recomendada (`RAM_MAX`, distancias, jugadores) y una línea final para pegársela a Claude.

## 2. Instalación

1. Descomprima `OteroRealm2026-Servidor.zip` en una ruta corta (por ejemplo `C:\OteroRealm`).
2. En Git Bash o terminal, dentro de la carpeta, ejecute `./instalar.sh`.
   Descarga Java 17 portable, Fabric 1.20.1 y los mods del servidor (verifica SHA-512).
   *(En la PC donde ya está montado el servidor no hace falta.)*
3. Edite **`config.env`** (es el único archivo de configuración):

| Variable | Qué hace |
|---|---|
| `RAM_MAX` / `RAM_MIN` | Memoria del servidor (por defecto `6G`; no baje de eso con los mods actuales). |
| `JUGADORES=` | Nombres exactos de Minecraft permitidos (whitelist), separados por coma. |
| `ADMINS=` | Nombres con permisos de operador. |
| `MAX_JUGADORES`, `VIEW_DISTANCE`, `SIMULATION_DISTANCE` | Capacidad y distancias (8 y 5 por defecto). |
| `CONEXION` | `playit`, `upnp`, `ambos` o `ninguno` (ver sección 4). |
| `MODPACK_CERRADO` | `true` activa el candado de pre-generación (sección 5). |
| `MONITOR`, `MONITOR_PUERTO` | Panel web (`true`, puerto 8765). |

> `online-mode=false` (no premium). Por eso la **whitelist es obligatoria**: cualquiera podría entrar con el nombre de otro.

## 3. Arranque

| Acción | Cómo |
|---|---|
| Servidor + panel web | `INICIAR.bat` (panel en `http://127.0.0.1:8765`) |
| Solo consola (sin panel, sin Python) | `INICIAR-CONSOLA.bat` |
| Estado sin navegador | `MONITOR-CONSOLA.bat` (ver sección 3.1) |
| Solo el panel | `PANEL.bat` (desde ahí enciende, reinicia o apaga el servidor y programa horarios) |
| Respaldo manual | `RESPALDO.bat` (el panel también respalda según actividad) |
| Agregar jugador | `./agregar-jugador.sh Nombre` o editar `JUGADORES=` |

Comandos de consola sin `/`: `whitelist add Nombre`, `op Nombre`, `stop`.
En la laptop: plan de energía "Alto rendimiento", sin suspensión y conectada al cargador.

El panel permite: encender/reiniciar/apagar (con cuenta atrás y avisos en el juego), horarios semanales y cierres puntuales,
mensaje "Cerrado" para quien entre con el servidor apagado, consola, registro y respaldos inteligentes.

### 3.1 Vía sin Python (equipos con poca RAM)

El panel requiere Python 3 y un navegador. En equipos de 8 GB conviene prescindir de ambos y administrar todo con `.bat`/`.sh`:

| Función | Sin Python |
|---|---|
| Iniciar y detener | `INICIAR-CONSOLA.bat`; se detiene escribiendo `stop` en esa ventana. |
| Conexión (UPnP/playit) | Se abre al iniciar y se cierra al detener, según `CONEXION`. |
| Estado | `MONITOR-CONSOLA.bat [segundos]`: estado, jugadores, avisos de lag, CPU, frecuencia, RAM libre y paginación. Lee `logs/latest.log` y contadores de Windows; no usa RCON ni abre puertos. |
| TPS en detalle | Dentro del juego (operador): `/spark tps` y `/spark health`. |
| Respaldo | `RESPALDO.bat` con el servidor detenido (copia completa en `respaldos/`). |
| Jugadores | `JUGADORES=` en `config.env` o `./agregar-jugador.sh Nombre`. |

Sin Python **no** están disponibles: horarios automáticos, mensaje "Cerrado", respaldos incrementales, la base de datos de rendimiento ni la consola web.

`INICIAR.bat` también funciona sin Python: si el panel no arranca, avisa y se encarga de abrir y cerrar la conexión igual que `INICIAR-CONSOLA.bat`.

Lectura del monitor: una paginación sostenida de miles de páginas/s o una RAM libre por debajo de 0.5 GB indican que el equipo usa el disco como memoria; en ese estado aparecen avisos "Can't keep up" y tirones en el juego.

Al detener el servidor, si Java no termina en 60 s después de guardar el mundo ("All dimensions are saved"), `iniciar.sh` lo cierra y lo trata como apagado normal (sin auto-reinicio). El plazo se ajusta con `APAGADO_TIMEOUT` en `config.env`.

## 4. Conexión para jugar desde fuera de casa

Se elige con `CONEXION` en `config.env`. Ejecute `CONECTAR.bat` para el menú.

### Opción A — playit.gg (recomendada; funciona incluso con CGNAT)

1. `CONECTAR.bat` → opción de playit (descarga el agente).
2. La primera vez abre un enlace: inicie sesión en playit.gg y vincule el agente a su cuenta.
3. En el panel de playit cree **dos túneles**:
   - **Minecraft Java** → TCP, puerto local `25565`.
   - **UDP personalizado** → puerto local `24454` (chat de voz).
4. Copie las direcciones a `config.env`:
   ```
   CONEXION=playit
   PLAYIT_JAVA=su-direccion.tun.ply.gg
   PLAYIT_VOZ=su-direccion-voz.tun.ply.gg:PUERTO
   ```
5. Al iniciar el servidor, el agente se lanza solo y el chat de voz se anuncia con `PLAYIT_VOZ`.
6. Comparta `PLAYIT_JAVA` con los jugadores (va en `SERVIDOR_IP` del cliente).

Si usa el plan gratuito, la dirección puede cambiar o el túnel caducar si se deja de usar: revise `./conectar.sh direcciones`.

### Opción B — UPnP (conexión directa, sin salto extra)

1. `CONEXION=upnp` en `config.env`.
2. `./conectar.sh info` indica si hay CGNAT: si la IP del router no coincide con su IP pública, **UPnP no servirá**; use playit.
3. `./conectar.sh upnp` abre TCP 25565 y UDP 24454 en el router; `./conectar.sh cerrar` los cierra.
   Con `UPNP_SEGUN_SERVIDOR=true` (por defecto) no hace falta: el panel los abre al encender el servidor y los cierra al apagarlo.
4. Los amigos usan su IP pública `IP:25565` (puede cambiar al reiniciar el módem).
5. Permita Java en el firewall de Windows la primera vez, **solo en redes privadas**, con la red de casa configurada como Privada. El tráfico que llega por el router entra por ese adaptador, así que no hace falta permitir redes públicas.

> Que UPnP funcione depende del router: algunos lo traen desactivado o no responden. Si `./conectar.sh info` indica que no responde, actívelo en el router, abra los puertos a mano (TCP 25565 y UDP 24454) o use playit.

### Opción C — Ambos
`CONEXION=ambos` intenta las dos a la vez. `./conectar.sh direcciones` muestra qué dirección dar a cada jugador.

### Misma casa (LAN)
`IP_local:25565` (la muestra `./conectar.sh info`).

## 5. Pre-generar el mapa (opcional)

Reduce el lag al explorar. Tiene **candado**: solo funciona con `MODPACK_CERRADO=true`, para no pre-generar un mundo y luego cambiar mods
(cambiar biomas o estructuras deja el mapa inconsistente). Con el pack ya definitivo:

1. `MODPACK_CERRADO=true` y ajuste `PREGEN_RADIO` (1500 por defecto).
2. De noche y sin jugadores, `PREGENERAR.bat`. Se apaga solo al terminar.
   Para mapas grandes, por partes: `PREGENERAR.bat 1500`, luego `PREGENERAR.bat 3000` y `PREGENERAR.bat 5000` (radio en bloques).
   Cada etapa salta los chunks ya generados y queda registrada; se puede parar entre etapas.
3. Si cambia algún mod después, el candado lo detecta: al iniciar avisa y al pre-generar se niega a continuar. En ambos casos indica qué mods se agregaron (`+`) o quitaron (`-`) respecto a la pre-generación. Opciones:
   - **Los mods que cambiaron no tocan el terreno** (skins, comandos, rendimiento, interfaz): `./pregenerar.sh --confirmar` (o `PREGENERAR.bat --confirmar`). Registra los mods actuales como vigentes sin regenerar nada.
   - **Alguno cambia biomas, estructuras o minerales:** respalde y borre la carpeta del mundo para pre-generar de cero.
   - `--forzar` pre-genera sobre lo existente bajo su responsabilidad (mezcla terreno viejo y nuevo).

   El registro queda en `servidor/monitor/`: `pregen.txt` (estado), `pregen-mods.txt` (lista de mods vigente) y `pregen-historial.txt` (cada pre-generación y confirmación con sus cambios).

### 5.0 Registro de actividad sin abrir el panel

El registro de jugadores y métricas lo hace el panel en segundo plano cada 15 s: no hace falta tener el navegador abierto.
`PANEL.bat` abre una ventana ligera de Edge solo para consultarlo. En modo consola (`INICIAR-CONSOLA.bat`), con `DATOS_EN_CONSOLA=true`,
un recolector sin interfaz guarda los mismos datos; al abrir el panel, el recolector le cede el lugar.

### 5.1 Modo dedicado (Windows)

Para una PC que funciona casi solo como servidor, `MODO-DEDICADO.bat` (una vez; pide permisos de administrador) activa el plan Alto rendimiento,
evita la suspensión con el cargador (también al cerrar la tapa), pone en manual SysMain y Windows Search y excluye de Defender la carpeta del servidor y su Java.
`MODO-DEDICADO.bat revertir` lo deshace. Con `MODO_DEDICADO=true`, en cada arranque se cierran las apps de `CERRAR_APPS` y Java sube a `PRIORIDAD_JAVA`.

### 5.2 Modo servidor: suspensión y encendido automáticos

Para que la PC solo esté encendida en el horario de juego:

1. `MODO-SERVIDOR.bat instalar` una sola vez (pide permisos de administrador). Requiere un BIOS de HP con *BIOS Power-On*.
2. En el panel, sección Horario: horario del servidor y tarjeta *Encendido y apagado de la PC* (hora de apagado, hora de encendido y días).
3. El candado de la barra superior (o `MODO-SERVIDOR.bat activar` / `desactivar`) cambia entre **modo servidor** y **uso personal**.

Fuera de horario la PC **se suspende** (por defecto) o **se apaga** (opción en la tarjeta). Suspendida (~1-2 W) conserva la sesión de Windows,
la terminal de Claude Code y su Remote Control, que se reconecta solo al despertar; la despierta un temporizador de Windows a la hora de encendido.
Apagada, la enciende el BIOS y el panel arranca solo sin iniciar sesión (la PC queda en la pantalla de bloqueo), pero la sesión se pierde.
Solo se duerme o apaga si el servidor ya cerró, no hay respaldo en curso y nadie la está usando, con 120 s de aviso cancelables desde el panel.
Mientras el servidor está encendido, el panel impide que Windows se duerma por inactividad.

## 6. Mantenimiento

**Respaldos en Google Drive.** Una sola vez: descargar rclone (rclone.org) en `servidor/_rclone/rclone.exe` y conectar la cuenta con
`servidor/_rclone/rclone.exe config create gdrive drive scope=drive.file --config servidor/_rclone/rclone.conf` (abre el navegador para autorizar).
Luego, en el panel, sección Respaldos, activar *Subir a Drive*. Los archivos quedan en `OteroRealm2026/respaldos` de Mi unidad.
`rclone.conf` contiene el permiso de acceso: no se comparte ni se sube a GitHub.

**Llave propia de Google para rclone (pendiente, gratis).** La llave compartida de rclone para Google Drive se retira en 2026; el panel lo recuerda en
*Recomendaciones* hasta que se configure una propia:

1. En console.cloud.google.com, crear un proyecto (por ejemplo *Otero Realm respaldos*). No pide tarjeta.
2. *APIs y servicios → Biblioteca*: habilitar **Google Drive API**.
3. *Pantalla de consentimiento de OAuth*: tipo **Externo**, nombre de la app y correo; alcance `.../auth/drive.file`; agregarse como usuario de prueba y
   después **Publicar la app** (en modo prueba el permiso caduca cada 7 días).
4. *Credenciales → Crear credenciales → ID de cliente de OAuth*, tipo **App de escritorio**. Copiar el ID y el secreto.
5. En `servidor/_rclone/`:
   `rclone.exe config update gdrive client_id=<ID> client_secret=<SECRETO> --config rclone.conf` y luego
   `rclone.exe config reconnect gdrive: --config rclone.conf` (abre el navegador para volver a autorizar).


**Datos del panel (SQLite).** Todo lo que administra el panel vive en un único archivo, `servidor/monitor/otero.db`: mediciones de CPU y RAM
(del servidor y de la PC), jugadores y latencia cada 15 s; eventos; auditoría de acciones; y los ajustes del horario, del estado de energía y de los respaldos.
La gráfica **Rendimiento en el tiempo** (Inicio) consulta esa base por rangos de 1 h, 6 h, 24 h, 7 d y 30 d. Se conservan 30 días.
Al actualizar, los archivos antiguos (`datos-*.jsonl`, `horario.json`, `admin.log`…) se importan solos y quedan renombrados a `.migrado`.
Siguen siendo archivos los que leen otros programas: `config.env`, `whitelist.json`, `ops.json` y `cerrado.txt`.


- Respaldos: carpeta `servidor/respaldos` (cadenas incrementales; restauración a carpeta nueva desde el panel).
- Registro: `servidor/logs/latest.log` (también visible en el panel).
- Actualizar mods: regenerar con `herramientas/construir_mods.py` y `crear_paquetes.py`, y avisar a los jugadores para que ejecuten de nuevo el instalador.
- Servidor tarda en abrir tras iniciar (3–4 min en equipos modestos): el panel muestra "Arrancando" hasta que está listo.


### 6.1 Trasladar el servidor a otra computadora

El repositorio contiene todo lo que se regenera (scripts, configuración de mods, manifiesto). Lo siguiente **no** está en GitHub y se copia a mano, con el servidor detenido:

| Copiar | Ruta en `servidor/` |
|---|---|
| Mundo | `OteroRealm2026/` (o el valor de `NOMBRE_MUNDO`) |
| Ajustes propios | `config.env` |
| Jugadores y administradores | `whitelist.json`, `ops.json` |
| Chat de voz | `config/voicechat/voicechat-server.properties` |
| Respaldos (opcional) | `respaldos/` |

Pasos:

1. En el equipo actual: detener el servidor y ejecutar `RESPALDO.bat`.
2. Copiar los archivos de la tabla a una memoria USB o a la nube.
3. En el equipo nuevo: clonar el repositorio e instalar según la sección 2 (`probar-laptop`, `instalar.sh`).
4. Pegar los archivos copiados en las mismas rutas dentro de `servidor/`.
5. Revisar `config.env`: `RAM_MAX`, `RAM_MIN` y las distancias se toman de lo que recomiende `probar-laptop` en el equipo nuevo, no del anterior.
6. Configurar la conexión (sección 4). La dirección pública cambia: compartir la nueva con los jugadores.
7. Iniciar y comprobar que el mundo carga con las construcciones existentes.

Los jugadores no reinstalan nada por el cambio de equipo; solo actualizan la dirección del servidor en Multijugador.

## 7. Problemas frecuentes

| Síntoma | Acción |
|---|---|
| Jugador: "You are not whitelisted" | Revise `JUGADORES=` (nombre exacto) y reinicie o use `whitelist add`. |
| Jugador: "handshake failure" / cliente incompatible | Debe ejecutar de nuevo `INSTALAR-CLIENTE.bat` (mods distintos). |
| Voz con icono desconectado | Falta túnel UDP (playit) o puerto UDP 24454 abierto; revise `PLAYIT_VOZ`. |
| Servidor congelado sin errores (el registro se detiene; al pulsar una tecla salta "Can't keep up" con miles de ticks) | Una selección en la ventana de consola pausa el proceso (QuickEdit de Windows). `iniciar.sh` desactiva QuickEdit en su propia ventana; si aparece el aviso de que no pudo, no haga clic dentro de la ventana y, si el título dice "Seleccionar", pulse Esc. |
| Puerto ocupado / servidor duplicado | Cierre el servidor anterior; el panel evita duplicados. |
| Se queda sin memoria | Suba `RAM_MAX`; con ~480 mods, 6G es el mínimo. |
| REI muestra "not yet fully initialized" en el cliente | Es la carga del buscador de recetas; desaparece solo en 1–3 min. |
