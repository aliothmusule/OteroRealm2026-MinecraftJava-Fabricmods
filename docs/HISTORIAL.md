# Historial de cambios

Registro cronológico de lo que se fue agregando al proyecto (funciones, mods, correcciones y pruebas).
Para la visión general, consulta el [README](../README.md).

## Monitor y comandos remotos (agregado después)
* **Panel web local:** `servidor/MONITOR.bat` → http://127.0.0.1:8765 (solo accesible desde la misma PC). Se inicia solo con `iniciar.sh`
  si hay Python 3 (`MONITOR=false` en `config.env` lo apaga). Mide cada 10 s: ping de estado, **latencia real de la consola** (indica lag
  del hilo principal), CPU/RAM del servidor, RAM libre de la PC, jugadores, errores/avisos del log y retrasos "Can't keep up".
  Historial en `servidor/monitor/datos-AAAAMMDD.jsonl` y alertas en `servidor/monitor/eventos.log`.
  Limitaciones: no da TPS exacto ni el ping de cada jugador (spark no responde por RCON); para la ruta externa usa `MONITOR_EXTERNO`.
* **Comandos con el servidor encendido:** `./comando.sh gamemode creative Nombre` (RCON en 127.0.0.1:25575, clave aleatoria en `servidor/.rcon-pass`;
  **no abras/redirijas el puerto 25575** en el router).
* **Túneles playit:** se crean en tu cuenta de playit.gg y sus direcciones van en `PLAYIT_JAVA` y `PLAYIT_VOZ` de `config.env` (no se publican en el repositorio).
  El agente de playit debe estar abierto mientras se juega. Reinicia el servidor para aplicar `VOZ_HOST`.
* **Diagnóstico 2026-12-04:** con servidor (4 GB) + cliente (6 GB) en la misma PC de 13.9 GB quedaron 0.2 GB libres y CPU al 99 %:
  retrasos de hasta 2 min. No hay CGNAT (la traza sale a IP pública en el salto 2), UPnP no respondió → habilitarlo o abrir puertos en el router.

## Actualización (2026-12-04, noche)
**Mods agregados** (compatibles 1.20.1 Fabric, probados arrancando el servidor y revisados por dependencias; 267 mods en servidor / 346 en cliente):
| Mod | Para qué |
|---|---|
| **Security** (kilhaden) | Estilo SecurityCraft: keypads con código, *Block Reinforcer* (bloques indestructibles salvo para el dueño), minas, cámaras, púas, puertas secretas, trampas. |
| **K-Turrets** + Satako (librería) | 6 torretas y 6 drones de defensa. |
| **Lock & Block** + OPAC (ya estaban) | Tarjetas/lectores, teclados, claims y parties. |
| **Heart Crystals** | Cristales de corazón que suben la vida máxima al usarlos. |
| **Extra Golems** (Fabric) | Decenas de golems (se hacen con *Golem Spell* + calabaza tallada). |
| **Paladin's Furniture** | Muebles funcionales. |
| **Fossils and Archeology: Revival** | Dinosaurios (por fósiles/ADN; es el más pesado: 29 MB). Quitarlo: borrar su jar y el de BOVAW87Z en servidor **y** clientes, o quitarlo de `EXTRAS` y reconstruir. |

> **SecurityCraft de Karmaland no existe para Fabric**: es solo Forge/NeoForge. "Security" + K-Turrets + Lock & Block es lo más parecido en Fabric 1.20.1.
> Si quieres SecurityCraft de verdad habría que cambiar todo el pack a Forge (Better MC [FORGE] BMC4): es otro modpack completo.
> "Willy" no lo pude identificar con certeza; Fossils and Archeology (597 mil descargas) es el dino más completo en Fabric. Alternativas: *Prehistoric Dinosaurs*, *Jurassic Saga*.
> Los corazones de Vegetta pueden ser Heart Crystals; si era otro mod (p. ej. Lifesteal, que roba corazones en PvP) se cambia fácil.

**Marca Otero Realm:** logo (letras recortadas de `iconos/oterorealmicono.jpg`, con transparencia), fondo del menú y de la pantalla de carga
(`iconos/oterofondo.jpg`), título de ventana, ícono del servidor/launcher/ventana. Se regenera con `python herramientas/crear_marca.py`.
Se quitó el *Modpack Update Checker* (avisaba de versiones del Better MC original). El "Bisect Server Hosting" del menú sigue (es del pack original).

**Panel de administración** (`http://127.0.0.1:8765`, `servidor/MONITOR.bat`): pestañas Resumen, Jugadores (modo de juego, curar, TP, dar items, kick/ban, OP,
whitelist), Servidor (anuncios, día/noche, clima, dificultad, gamerules, guardar, respaldo, reiniciar/apagar), Consola (cualquier comando), Registro y Conexión.
Seguridad: solo 127.0.0.1, token por sesión, validación de Host/Origin, entradas validadas y todo auditado en `servidor/monitor/admin.log`.
Consumo: ~15 s entre mediciones y llamadas directas a Windows (sin PowerShell).

**Conexión lista de dos formas** (`CONEXION=playit | upnp | ambos | ninguno` en `config.env`, se aplica al iniciar): playit usa los túneles ya creados;
upnp abre y cierra los puertos del router solo (necesita UPnP activo en el router). `./conectar.sh direcciones` imprime lo que debes compartir.
`SERVIDOR_IP` en `config-cliente.env` acepta varias direcciones separadas por coma (crea varias entradas en la lista de servidores).

## Panel 2.0 (2026-12-05)
**Abrir:** `servidor/PANEL.bat` (o el acceso directo "Otero Realm - Panel") → http://127.0.0.1:8765. El panel es **independiente del servidor**: sigue vivo cuando el
servidor está apagado, y desde él se puede **encender, apagar y reiniciar**. `INICIAR.bat` lo levanta si no está corriendo.

| Función | Cómo |
|---|---|
| **Botón de energía** (arriba a la derecha) | Encender · Reiniciar/Apagar ahora o "en N min" · Cerrar por horas/días · Forzar cierre (emergencia, con confirmación). |
| **Cuenta atrás con avisos en el juego** | `tellraw` + `title` + sonido a los jugadores en 10, 5, 1 min, 30 s y 10…1 s (configurable). Al llegar a 0: guarda el mundo, expulsa con el motivo y manda `stop`. Botones **Posponer 10 min** y **Cancelar**. |
| **Horario** | Semana pintando cuadros de 30 min + cierres puntuales (de una fecha a otra) + "Cerrar por 1 h / 3 h / 8 h / 1 día / 3 días / 1 semana" + reinicio diario + respaldo antes de cerrar. Interruptor maestro "El horario controla el servidor" (apagado por defecto). |
| **Servidor "Cerrado"** | Mientras el servidor está apagado, `scripts/cerrado.exe` (Rust, ~300 KB, ~4 MB RAM, sin dependencias) ocupa el puerto: la lista de servidores muestra "Servidor cerrado / apagado" con el motivo y **la hora a la que abre**, y al intentar entrar sale el mismo mensaje. Respaldo en Python: `scripts/cerrado.py`. Código fuente: `scripts/cerrado/`. |
| **Avisos para ti** | Banner (rojo = caída inesperada, ámbar = apagado/cuenta atrás/lag, azul = cerrado por horario), notificación del navegador (botón de campana), sonido, estado en el título de la pestaña. Nada sale a internet. |
| **Jugadores** | Modo de juego, curar, alimentar, TP, dar items, mensajes, expulsar, banear, OP, whitelist y **equipo "otero"** (sin fuego amigo; las torretas de K-Turrets no disparan a los miembros del equipo de su dueño). |
| **Ctrl+K** | Paleta de acciones rápidas. Tema claro/oscuro con el botón de la luna. |

Reglas: apagar a mano deja una *retención*: el horario no vuelve a encender solo hasta que pulses **Encender**. Encender a mano en horario cerrado crea una excepción hasta el próximo cambio.

**Pruebas del panel:** `python herramientas/probar_horario.py` (cálculo del horario, 16 pruebas), `python herramientas/probar_panel.py` (34 pruebas de extremo a extremo con un
servidor simulado `herramientas/fake_mc.py`: encender, cuenta atrás con `tellraw/title`, `save-all → kick → stop`, cancelar, posponer, reiniciar, cierre programado que cierra y reabre solo,
seguridad de token/Host) y `python herramientas/aceptacion_real.py` (con Java real).

**Mods agregados después:** The Twilight Forest (port Fabric no oficial 1.4.7, 27 MB), Heart Crystals, Extra Golems, K-Turrets, Security, Paladin's Furniture, Fossils & Archeology.
Dimensiones que ya tenía el pack: The Aether, Deeper and Darker, Eden Ring, Bumblezone, BetterEnd/BetterNether, Bygone Nether.

## Consola pura, respaldos inteligentes y panel unificado (2026-12-05)
**Servidor sin interfaz (consola pura):** `servidor/INICIAR-CONSOLA.bat` o `./iniciar.sh --consola` (también con `MONITOR=false` en `config.env`).
No arranca panel, no necesita Python, **no abre RCON** y los comandos se escriben en esa misma ventana (`list`, `say Hola`, `stop`…). Abre y cierra la conexión
(playit/UPnP) por sí mismo. Verificado con Java real (`herramientas/probar_consola.sh`). Sin panel no hay "Cerrado", horarios ni respaldos automáticos (esos son del panel).
Servidor con panel: `INICIAR.bat` (como antes). Solo el panel: `PANEL.bat`.

**Panel:** ahora son 6 secciones — Inicio · Jugadores · **Servidor** (consola en vivo + registro con filtros + barra de comandos + mundo/clima/reglas, todo en una pantalla) ·
**Respaldos** · Horario · Conexión.

**Respaldos inteligentes** (`scripts/respaldos.py`, sección Respaldos):
* Mide la **actividad** en jugador-minutos y solo respalda si el mundo **cambió**. Dispara por: actividad acumulada (def. 20), "se fue el último jugador" (tras 2 min), o ≥ 6 h con cambios.
  Nunca más seguido que 30 min. Si hay lag o poca RAM libre, **espera** (hasta 2 h).
* **Ligero:** corre en un proceso aparte con prioridad baja; los `.mca` (ya comprimidos) no se recomprimen; el mundo se pausa con `save-off / save-all flush / save-on`.
* **Incremental:** completo cada 3 días y, entre medias, solo los archivos que cambiaron (un incremental de prueba pesó una fracción del completo). Retención por **cadenas** (14 días, tope 10 GB;
  nunca borra la última), así ningún punto de restauración queda roto. Configurable en el panel.
* **Restaurar** siempre a una carpeta nueva (`respaldos/restaurado_<id>`), sin tocar el mundo vivo; por línea de comandos: `python scripts/respaldos.py --restaurar . <id> <destino>` / `--listar .`.
* Pruebas: `python herramientas/probar_respaldos.py` (23 pruebas).

**Bug importante encontrado y corregido:** el mod *Pack Analytics* (telemetría del pack original) dejaba **Java colgado después de `stop`** (3.6 GB sin liberar, y "Reiniciar" nunca volvía a
encender). Se eliminó del pack y además el panel ahora termina a Java si no sale solo tras apagar.
Twilight Forest (port Fabric 1.4.7) ya está incluido y cargando (`twilightforest:twilight_forest`).

**Pruebas con Java real:** `python herramientas/aceptacion_real.py` (apagar con cuenta atrás → Java sale → "Cerrado" → encender → responde) y `bash herramientas/probar_consola.sh` (consola pura).

**AppleSkin** (2026-12-05): muestra saciedad/hambre de lo que vas a comer (Fabric 1.20.1, v2.5.2). Va en cliente y servidor.
Lista completa y ordenada de los 346 mods: [`docs/LISTA-DE-MODS.md`](docs/LISTA-DE-MODS.md) (se regenera con `python herramientas/listar_mods.py <carpeta_mods>`).

**Más mods (2026-12-05):** Naturalist (47 animales), Immersive Aircraft (aviones/dirigibles), Mythic Metals (+Alloy Forgery), Enderman Overhaul (+20 endermans; arregla los avisos de
Ender's Delight) y **Essential Commands** (`/home /tpa /back /warp /spawn`, **solo servidor**: los jugadores no lo instalan; `SERVER_ONLY` en `construir_mods.py`).
Candidatos investigados y pendientes de decidir: EasyAuth (login para no premium), Ledger (rollback anti-grief), Lootr, Better Combat, Simply Swords, Wizards + Spell Engine,
Traveler's Backpack, Botania, Ad Astra, True Ending. Ver `herramientas/investigar_mods.py`.

**Cuadros con tus imágenes y GIF (2026-12-05):**
* **Immersive Paintings** — arrastra una imagen, usa una captura o pega una URL y se vuelve un cuadro (pixelado estilo Minecraft). Funciona en servidor: las imágenes se guardan en el mundo
  (límites de ancho de banda/almacenamiento en su archivo de config). Imágenes estáticas, no animadas.
* **Vista** — televisiones que reproducen **GIF/video**: cassettes con GIF incluidos (se agregan más con datapack/resourcepack) y el bloque *Wave Gate* que muestra una URL directa (`.gif`, `.mp4`…);
  el Wave Gate es solo creativo salvo que se active en su config. Aviso: con shaders de Iris los TV se ven peor, y cada jugador descarga el medio desde esa URL (su IP queda expuesta al sitio que lo aloje).

**Corrección:** el panel ya no puede abrirse dos veces (en Windows el puerto se podía abrir duplicado y los dos paneles se estorbaban): si ya hay uno, el segundo sale solo.

## Candado de pre-generación y guía para amigos (2026-12-05)
**Candado (`MODPACK_CERRADO` en `servidor/config.env`, por defecto `false`).** Pre-generar con Chunky fija el terreno con los mods de ese momento; mods agregados después solo
afectan al terreno nuevo. Por eso `PREGENERAR.bat` / `iniciar.sh --pregen`:
* **se niega** mientras el candado esté cerrado (`false`): ponlo en `true` solo cuando el modpack sea definitivo;
* al terminar guarda en `monitor/pregen.txt` la **firma de los mods** (nombre + tamaño de cada jar), el radio, el mundo y la fecha;
* si ya está pre-generado con los **mismos** mods y radio suficiente → dice "no hace falta" y sale;
* si los mods **cambiaron** desde entonces → se niega (código 4) y explica: borrar el mundo y pre-generar de cero, o `--forzar` para seguir sobre lo existente (terreno mezclado);
* al arrancar normal avisa si la pre-generación quedó desactualizada, y el panel (Inicio → Recomendaciones) muestra el estado: sin pre-generar / vigente / desactualizada.
`PREGEN_RADIO` baja a 1500 (mapa de 3000x3000). El panel y bash calculan la misma firma (verificado).

**Guía para amigos:** `cliente/LEEME-PASO-A-PASO.pdf` (13 páginas, letra grande, dibujos; también `dist/GUIA-PASO-A-PASO.pdf`). Va dentro de `OteroRealm2026-Amigos.zip`.
Se regenera con `python herramientas/crear_guia_pdf.py` (requiere `pip install reportlab`).

**Datapack sin televisores:** `Otero_sin_televisores.zip` (Paxi) quita del crafteo TV, Big TV y TV Box de WATERFrAMES; quedan Marco, Proyector y Control remoto. Comprobado: el servidor lo reporta activo.

## Métricas en SQLite y prueba de laptop en `.sh` (2026-12-05)
* **Base única del panel** (`servidor/scripts/datos.py` → `monitor/otero.db`, solo biblioteca estándar): mediciones (CPU y RAM del servidor y de la PC, jugadores, ping y lag),
  eventos, auditoría y ajustes (horario, estado, respaldos). Reemplaza `datos-*.jsonl`, `horario.json`, `estado.json`, `respaldos.json`, `admin.log` y `eventos.log`;
  se migran solos al primer arranque. Quedan como archivos `config.env`, `whitelist.json`, `ops.json` y `cerrado.txt`, porque los leen bash, Minecraft y el mini-servidor en Rust.
* **Gráfica "Rendimiento en el tiempo"** en Inicio: CPU, RAM o jugadores; rangos 1 h / 6 h / 24 h / 7 d / 30 d; huecos cuando el servidor estuvo apagado; tooltip al pasar el ratón.
  API: `GET /api/metricas?rango=…` y `GET /api/auditoria`.
* **Pruebas:** `python herramientas/probar_datos.py` (16 comprobaciones) y `probar_panel.py` (ahora 40, con la API de métricas y la migración).
* **`servidor/probar-laptop.sh`:** misma prueba que `PROBAR-LAPTOP.bat`, para Linux o Git Bash; mide con `awk`, toma el mejor de 3 intentos y recomienda `config.env`.

## Registro de actividad de jugadores, UPnP según el servidor y modo dedicado (2026-12-08)
* **Sección Actividad del panel** (`servidor/scripts/actividad.py`, tablas `jugador_muestras`, `jugador_eventos` y `jugador_dias` de `otero.db`):
  en cada medición (15 s) se guarda, por jugador conectado, si está **activo o inactivo** (sin moverse, girar la cámara ni escribir durante `AFK_MINUTOS`, 5 por defecto),
  su posición y dimensión. Del registro del servidor se toman entradas, salidas (con el motivo), muertes y logros; el chat solo cuenta como actividad (no se guarda el texto).
  Al pasar a inactivo se corrigen hacia atrás las mediciones desde el último movimiento, así el tiempo inactivo es exacto.
  Resumen diario por jugador con las estadísticas del mundo (`<mundo>/stats/<uuid>.json`: horas, km, bloques minados, mobs, crafteos).
  Vista: línea del tiempo del día (tramos activo/inactivo, muertes y logros), barras de horas por día, mapa de calor jugador × día (7/30/90 días), tabla por jugador y eventos.
  API: `GET /api/actividad?dia=AAAA-MM-DD` y `GET /api/actividad/historial?dias=N`. El detalle por medición se conserva 180 días; eventos y resúmenes, siempre.
  Prueba: `python herramientas/probar_actividad.py` (20 comprobaciones; `--demo` deja una base de ejemplo).
* **UPnP según el servidor:** con `CONEXION=upnp` (o `ambos`) y `UPNP_SEGUN_SERVIDOR=true`, el panel abre TCP 25565 y UDP 24454 solo mientras el servidor está encendido o arrancando
  y los cierra tras 30 s apagado (un reinicio no los cierra); mientras sigue encendido los reabre cada hora. Queda en Auditoría y Eventos.
* **Modo dedicado (Windows):** `MODO-DEDICADO.bat` (una vez, como administrador): plan Alto rendimiento, sin suspensión ni acción de tapa con el cargador,
  SysMain y Windows Search en manual y exclusión de Defender para la carpeta del servidor y su Java. `MODO-DEDICADO.bat revertir` lo deshace (estado en `monitor/modo-dedicado.json`).
  En cada arranque, con `MODO_DEDICADO=true`, se cierran las apps de `CERRAR_APPS` y Java sube a `PRIORIDAD_JAVA` (AboveNormal).
* **Datos también en modo consola:** con `DATOS_EN_CONSOLA=true`, `INICIAR-CONSOLA.bat` lanza un recolector sin interfaz (`monitor.py --solo-datos`) que guarda
  métricas y actividad en `otero.db` igual que el panel, sin servidor web ni navegador. Deja RCON activo para preguntar quién está conectado.
  Se cierra solo si se abre el panel (que sigue midiendo) o con el servidor 5 min apagado; un candado evita dos recolectores.
* **Panel ligero:** `PANEL.bat` y `MONITOR.bat` abren Edge en modo aplicación con perfil propio (`monitor/navegador`), sin extensiones ni sincronización.
  Cerrar la ventana no detiene el registro: lo hace el panel en segundo plano; con la ventana oculta o minimizada la página deja de pedir datos.
* **Marca:** el título de la consola pasa del arcoíris a un degradado amarillo-dorado y el MOTD a amarillo/dorado.

## Modo servidor: apagado tras el cierre y encendido por BIOS (2026-12-08)
* **Candado "Modo servidor"** (barra superior del panel, tarjeta *Encendido y apagado de la PC* en Horario, y `MODO-SERVIDOR.bat activar|desactivar`).
  Activado: desde `apagar` (02:45 por defecto, ventana de 4 h) el panel apaga la PC con 120 s de aviso cuando el servidor está apagado, no hay respaldo
  en curso, nadie la usa (sesión activa con menos de 20 min de inactividad) y lleva más de 30 min encendida; una vez por noche, cancelable.
  El BIOS (HP *BIOS Power-On*) la enciende a la hora `encender` los días elegidos. Desactivado (uso personal): no se apaga ni se enciende sola
  y no se cierran apps ni se sube la prioridad de Java al arrancar el servidor. Estado en `monitor/modo-servidor.json`.
* **`MODO-SERVIDOR.bat instalar`** (una vez, administrador): tarea `Otero Realm\Panel` que arranca el panel al encender **sin iniciar sesión**
  (S4U, sin guardar contraseña; la PC queda en la pantalla de bloqueo) y tarea `Otero Realm\Energia` (privilegios altos) que lleva la hora y los días
  al BIOS por WMI y fija las horas activas de Windows Update, verificando lo escrito (`monitor/modo-servidor-bios.txt`). `desinstalar` lo quita todo.
* Probado en HP ProBook 645 G4 (BIOS Q82 01.24): *BIOS Power-On* por días y hora, sin contraseña de BIOS. Prueba: `python herramientas/probar_energia.py` (23 comprobaciones).

## Otero Altavoz: un OP habla a todos por el chat de voz (2026-12-08)
* **Mod propio** `mods-propios/otero-altavoz/` (código fuente en el repo; `.jar` en `servidor/mods-incluidos/` y `cliente/payload/mods/`).
  Botón con megáfono en la ventana de Simple Voice Chat (tecla V), **solo para OP**, con la misma clase de botón del mod (gris apagado, dorado encendido),
  y comando `/altavoz [on|off]`. Encendido: la voz del OP se oye igual para todos los conectados (sonido estático de la API oficial de Simple Voice Chat),
  sin importar distancia ni dimensión, y sin eco para los que están cerca. Aviso en pantalla y en el chat. No modifica Simple Voice Chat ni abre puertos.
* **Pruebas:** 8 JUnit (lógica de reenvío) y prueba de extremo a extremo con servidor de prueba y **dos clientes de Minecraft reales**: el micrófono del
  Admin se reemplazó por un tono de 440 Hz y el Oyente lo recibió por el canal correcto en los 6 escenarios (apagado lejos/cerca, encendido a 5000 bloques,
  en el Nether y a 3 bloques sin eco, apagado de nuevo); botón oculto y comando rechazado para no OP. `herramientas/prueba_e2e.py` + `generar_reporte.py`.

## Modo servidor: suspender en vez de apagar (2026-12-08)
* Nueva opción **"Fuera de horario la PC se suspende / se apaga"** (por defecto, suspender). Suspendida conserva la sesión de Windows y la terminal
  de Claude Code con Remote Control, que se reconecta sola al despertar. Aviso de 120 s (mensaje de Windows) y segunda comprobación antes de dormir:
  si en ese tiempo se enciende el servidor o alguien usa la PC, se anula; también se cancela desde el panel.
* `MODO-SERVIDOR.bat` (sincronización): tarea `Otero Realm\Despertar` con *WakeToRun* a la hora de encendido, temporizadores de activación permitidos
  con cargador, el mantenimiento automático y la tarjeta de red ya no despiertan la PC. El BIOS Power-On queda como respaldo si la PC estaba apagada.
* El panel pide a Windows que no se duerma mientras el servidor está encendido o arrancando (`SetThreadExecutionState`).
* Prueba: `probar_energia.py` (32 comprobaciones).

## Respaldos en Google Drive (2026-12-09)
* **Copia en la nube con rclone** (`servidor/_rclone/`, ignorado por git): después de cada respaldo se sube el archivo nuevo a
  `OteroRealm2026/respaldos` en Google Drive y el índice. En la nube se conservan cadenas enteras (`nube_dias`, 30 por defecto, y `nube_max_gb`);
  nunca se borra la última. Si falla (sin internet), se reintenta en el siguiente respaldo; no se suben cadenas que de todos modos se borrarían.
  La subida espera a que no haya jugadores (ver 2026-12-10) y el modo servidor no duerme la PC mientras hay una subida en curso.
* Permiso mínimo de Drive (`scope=drive.file`): rclone solo ve los archivos que él sube. Se revoca en myaccount.google.com/permissions.
* Panel → Respaldos → tarjeta *Copia en Google Drive* (activar, días, tope, *Subir ahora*). API: `POST /api/respaldos {"accion": "nube"}`.
* Prueba: `python herramientas/probar_nube.py` (8 comprobaciones, rclone simulado).
* **Avisos en el chat durante un respaldo** (con el servidor encendido): "[Respaldo] Guardando una copia del mundo… puede haber un tirón breve." al empezar
  y "[Respaldo] Copia del mundo lista." al terminar. Si falla no se avisa a los jugadores (queda en el panel). Se desactivan en Respaldos
  (*Avisar en el chat del juego*). Prueba: `python herramientas/probar_avisos_respaldo.py` (8 comprobaciones).

## Calentamiento antes de abrir (2026-12-09)
* Con horario activo, los puertos UPnP se abren `CALENTAR_MIN` (30) minutos después de que empieza el periodo abierto: el servidor arranca a las
  18:30, carga y se estabiliza sin jugadores, y desde las 19:00 se puede entrar desde fuera (en la LAN, antes). Encendido a mano fuera de horario: abre enseguida.
* Horario por defecto del servidor: 18:30-02:00. El modo servidor despierta la PC a las 18:20.
* `control.minutos_abierto()` (periodos que cruzan la medianoche cuentan como uno) y pruebas en `probar_horario.py`.

## Sonido al encender (2026-12-09)
* Al empezar a encender el servidor (`iniciar.sh`, no en pre-generación) suena en la PC `scripts/sonidos/encendiendo.wav`: 5 s, arpegio tipo campana
  de síntesis propia (`herramientas/crear_sonidos.py`, sin licencias de terceros). Lo reproduce la tarea `Otero Realm\Sonido` (sesión interactiva,
  `pythonw scripts/sonido.py`), así suena aunque el servidor corra sin sesión. `SONIDOS=false` en `config.env` lo apaga. `MODO-SERVIDOR.bat instalar` la registra.

## Textos internos en pantalla (gui.xaero..., text.rei...) (2026-12-09)
* El cliente mostraba nombres internos en el minimapa, REI y biomas. Language Reload solo usa como respaldo los idiomas de `fallbacks`, y
  `cliente/payload/config/languagereload.json` lo llevaba vacío: lo que no está en es_mx no caía al inglés. Ahora: `["es_es", "en_us"]`.
* A quien ya instaló: volver a ejecutar `INSTALAR-CLIENTE.bat` (sobrescribe la configuración) o `ARREGLAR-IDIOMA.bat`.

## Límite diario de juego (2026-12-10)
* `LIMITE_HORAS` en `config.env` (0 = sin límite): máximo de horas conectado por jugador y jornada, por bienestar. Al cumplir cada hora se avisa al
  jugador en pantalla y en el chat; también 10 y 1 minuto antes. Al llegar al límite se le expulsa con el motivo y, si vuelve a entrar, en la
  siguiente medición (15 s) se le expulsa otra vez, hasta la jornada siguiente.
* La jornada empieza a las `LIMITE_REINICIO` (06:00), no a medianoche. Cuenta el tiempo conectado (también el inactivo) desde `jugador_muestras`, así que
  se conserva al reiniciar el panel o el servidor. `LIMITE_EXENTOS`: jugadores sin límite. Lo aplica el panel: con el panel cerrado no hay límite.
* Prueba: `python herramientas/probar_limite.py`.

## Avisos en Discord y puerto ocupado al encender (2026-12-10)
* `DISCORD_WEBHOOK` en `config.env` (vacío = sin avisos): el panel publica en el canal cuando el servidor abre, 10 minutos antes de cerrar o reiniciar,
  al cerrar (con la hora de apertura si hay horario), al reiniciar y si se cae. Con el panel cerrado no hay avisos. La URL es secreta: se lee de
  `config.env` en cada envío y no se escribe en registros. Al pegarla con el servidor abierto se publica un mensaje de confirmación.
* El servidor no abría (`FAILED TO BIND TO PORT`): `iniciar.sh` tarda casi un minuto en lanzar Java y el panel solo lo daba por "arrancando" 25 s;
  después volvía a poner el mini-servidor `Cerrado` en el 25565. Ahora cuenta como arrancando mientras `iniciar.sh` siga vivo.
* Prueba: `python herramientas/probar_discord.py` (18 comprobaciones).

## La subida a Drive espera a que no haya jugadores (2026-12-10)
* La copia a Drive usaba toda la subida de internet fuera de 18:30-02:30 y, con el servidor abierto todo el día, daba lag a quien jugaba: el ping
  al módem pasaba de 23 a 471 ms mientras el servidor iba a 20 TPS. Ahora solo sube con el servidor vacío o apagado desde hace 5 minutos; si entra
  alguien a media subida, se corta y ese archivo se vuelve a subir después. *Subir ahora* del panel sigue la misma regla.
* El respaldo local no cambia. Prueba: `python herramientas/probar_nube.py` (14 comprobaciones).

## Panel: "Más acciones" se cerraba solo (2026-12-10)
* La sección Jugadores rehacía todas las tarjetas en cada actualización: cerraba "Más acciones" y borraba lo escrito. Ahora solo agrega, quita o cambia
  la tarjeta de quien entra, sale o cambia de OP.

## Cofre normal y mochilas (2026-12-10)
* **Problema:** 8 tablas en la mesa de crafteo daban el cofre de madera de Charm (o de BetterEnd, BetterNether y Eden Ring) y no `minecraft:chest`,
  así que no se podían fabricar las mochilas de Inmis. El `inmis_recipe_fix.zip` del modpack es de 1.21 y no carga en 1.20.1.
* **Solución:** `Otero_cofres.zip` (Paxi, sólo en el servidor; lo genera `herramientas/crear_datapack_cofres.py`). Las tablas dan el cofre normal,
  el cofre decorativo se hace con 9 tablas (los 9 cuadros llenos; los de BetterNether carmesí y distorsionado, con 8 y la esquina inferior derecha vacía)
  y las mochilas aceptan cualquier cofre de madera.
* Comprobado en el servidor con `/reload`: todas las recetas de anillo dan `minecraft:chest` y ningún objeto se quedó sin receta. Los jugadores reciben las recetas
  al conectarse, sin descargar nada. Se usan sólo tablas (y no cofre + tabla) para que la sierra de Sawmill conserve sus atajos; las diferencias restantes
  (asientos y mesas de madera del End y del Nether) no llevan cofre: cambian con `/reload`.

## Avisos de horas jugadas (2026-12-10)
* `AVISO_HORAS=1,3,5` en `config.env` (vacío = sin avisos): al cumplir esas horas de juego en la jornada, el panel avisa solo a ese jugador. 1 hora: mensaje
  en el chat; 3 horas: también en pantalla; 5 horas: título grande en rojo. Cada uno con su sonido de Minecraft (nada que descargar).
* Es independiente de `LIMITE_HORAS`: con el límite en 0 nadie es expulsado. Antes el aviso de cada hora solo existía con el límite activo.
* `LIMITE_EXENTOS` libra del límite, no de los avisos. Prueba: `python herramientas/probar_limite.py` (28 comprobaciones).

## Canales de voz fijos (2026-12-10)
* **Mod propio, solo servidor:** `mods-propios/otero-canales/`. Al iniciar crea en Simple Voice Chat los grupos de `servidor/config/otero_canales.txt`
  (Canal 1 a 4), públicos y permanentes. Los jugadores no descargan nada: tecla V → Grupo → clic en el canal.
* Motivo: Sound Physics Remastered tapa la voz en las cuevas. La voz entre miembros de un mismo grupo no lleva ese efecto y llega a cualquier distancia.
* Prueba: `mods-propios/otero-altavoz/herramientas/prueba_canales.py`, con dos clientes reales y clics en los botones (19 comprobaciones).

## Aviso al entrar o salir de un grupo de voz (2026-12-11)
* `otero-canales` 1.1.0: cuando alguien entra o sale de un grupo de Simple Voice Chat (o se desconecta estando dentro), los del grupo y esa persona
  oyen dos notas cortas, como en Discord: suben al entrar y bajan al salir. Va por el propio chat de voz (los jugadores no descargan nada) y tiene
  volumen propio, **Avisos de grupo**, en los ajustes de volumen del chat de voz. Sirve para cualquier grupo, también los que crean los jugadores.
* Los canales fijos quedan apagados: la lista de `servidor/config/otero_canales.txt` va vacía (se reactivan quitando el `#` de un nombre).
* Prueba: `mods-propios/otero-altavoz/herramientas/prueba_avisos.py`, con dos clientes reales y clics en los botones.

## Conexión: UPnP corregido y nombre fijo con Porkbun (2026-12-11)
* **UPnP:** `Upnp.java` buscaba el router sin fijar el adaptador y se rendía si otro aparato (una TV) respondía primero; desde el 8 de diciembre
  el panel marcaba "con errores". Al reconectarse el módem cambió la IP pública y se perdió la apertura de puertos. Corregido (PR #77).
* **Nombre fijo:** `scripts/ddns_porkbun.py`. Con `DDNS_DOMINIO`, `DDNS_SUBDOMINIO`, `PORKBUN_API_KEY` y `PORKBUN_SECRET_KEY` en `config.env`,
  el panel revisa la IP pública cada 5 minutos (por IPv4) y actualiza el registro A en Porkbun si cambió. `config.env` se relee en cada revisión.
  Prueba manual: `python scripts/ddns_porkbun.py`. La voz no necesita cambios (`voice_host` vacío = usa la misma dirección que el juego).

## Consola del panel: chat, comandos y sin ruido de RCON (2026-12-11)
* **RCON:** el panel abría una conexión por cada consulta (cada 10 s) y cada una dejaba 2 líneas "Thread RCON Client" en el log
  (1,770 de 4,782 líneas). Ahora usa una sola conexión que se queda abierta y se reconecta sola; la consola del panel además oculta esas líneas.
* **Filtros nuevos** en la consola del panel: **Chat** (`<Jugador> mensaje`) y **Comandos**.
* **`otero-registro`** (mod propio, solo servidor): anota cada comando que escribe un jugador (`[Comando] Jugador: /tpa Amigo`), sin el texto de
  mensajes privados ni contraseñas. Prueba: `mods-propios/otero-altavoz/herramientas/prueba_registro.py`.
