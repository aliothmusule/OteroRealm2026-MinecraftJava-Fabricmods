# Bitácora técnica — Otero Realm Java Edition 2026

Fecha de construcción: 2026‑12‑04. Equipo del admin: Athlon 3000G (2C/4T), 16 GB (13.9 GB útiles), Vega 3, Windows 11.

## 1. Decisiones
| Tema | Decisión | Motivo |
|---|---|---|
| Modpack | **Better MC [FABRIC] BMC2 v40** (MC 1.20.1, loader 0.19.3) | En Modrinth el BMC Fabric es BMC2/BMC3. "BMC4 Fabric" (del chat) no existe: BMC4 = Forge, BMC5 = NeoForge. 1.20.1 tiene mejor soporte de mods. |
| Voz | Simple Voice Chat 2.6.22 (release) | Último *release* para 1.20.1 Fabric. |
| Pre‑generación | Chunky 1.3.146 | Descarga CPU de la laptop. |
| "Seguridad" | Lock & Block Security + OPAC (ya en pack) | Lock & Block = teclados/tarjetas/láseres; la protección de cofres/bases son los *claims* de OPAC. |
| MOTD animado | MiniMOTD, 4 MOTDs con degradados que rotan | El MOTD vanilla es estático. |
| No premium | `online-mode=false` + whitelist con UUID offline + ops | Evita suplantación de nombres si se filtra la IP. |
| Scripts | `.sh` (Git Bash/Linux) + `.bat` que los llaman; instalador de amigos en PowerShell | Los amigos no necesariamente tienen Git ni Java. |
| Java | Temurin 17 portable en `servidor/_java` (se descarga solo si falta) | MC 1.20.1 requiere Java 17. |

## 2. Hallazgos importantes
* El `.mrpack` oficial **marca todos los archivos como `server: required`**; no se puede confiar en él para saber qué es solo‑cliente.
  `construir_mods.py` consulta la API de Modrinth (`server_side` de cada proyecto) y excluye los `unsupported` (77 mods solo‑cliente: Sodium, Iris, Xaero, etc.).
* Además se excluye `forge-config-screens` del servidor (declara servidor pero depende de Mod Menu, solo‑cliente).
* El pack **no trae** librerías que varios mods necesitan (Balm, TerraBlender, Trinkets, Lavender); el script resuelve dependencias `required` y las agrega.
* El pack trae 20 jars en `overrides/mods` (Dungeons Arise, etc.): se incluyen (3 solo‑cliente se quitan del servidor: clientcrafting, gpumemleakfix, memorysettings).
* `certain-questing-additions` y `ftb-quests-freeze-fix` piden FTB Quests, que el pack no incluye (habrían crasheado el cliente): **eliminados**.
* owo‑lib exige handshake: un cliente sin los mods es rechazado (deseado).
* UPnP: el router de esta casa no respondió a la detección SSDP (solo se consultó, **no se abrió ningún puerto**).

## 3. Pruebas realizadas (entorno aislado: copia en carpeta temporal, sin Docker/WSL disponibles)
| Prueba | Resultado |
|---|---|
| Arranque del servidor con Java 17 + Fabric + 243 mods | ✅ "Done" en 146 s (primer arranque, 5 GB) / 44 s (arranques siguientes). |
| Chunky vía `pregenerar.sh --pregen 48` | ✅ 49 chunks generados y apagado automático. |
| Puertos | ✅ TCP 25565 y UDP 24454 (Simple Voice Chat) escuchando. |
| Ping de servidor | ✅ versión 1.20.1, ícono presente, MOTD con degradados rotando. |
| `whitelist.json` / `ops.json` | ✅ UUID offline (v3) correctos; lista vacía válida. |
| Rechazo de cliente sin mods | ✅ ("handshake failure", owo‑lib). |
| `instalar.sh` (restaurar mods borrados) | ✅ re‑descarga y verifica SHA‑512. |
| Dependencias estáticas (`revisar_dependencias.py`) | ✅ servidor 259 mods / cliente 339 mods: 0 faltantes. |
| `instalar-cliente.ps1` en esta PC | ✅ 344 archivos verificados, perfil creado con 6 GB, `launcher_profiles.json` válido (respaldo `.bak-otero`). |
| `servers.dat` generado | ✅ estructura NBT válida (revisado a nivel de bytes). |

## 4. NO probado (hay que verificarlo con el juego real)
* **Login real de un jugador** y la conexión de voz de extremo a extremo (se necesita el cliente de Minecraft con sesión).
* **Arranque del cliente con los mods** (solo se revisaron dependencias; render/shaders no ejecutados).
* **UPnP abriendo puertos** y **túnel playit.gg** (requieren tu router / tu cuenta).
* Funcionamiento de Lock & Block y claims OPAC en partida; mundos con dimensiones Aether/Twilight tras mucho juego.
* El servidor no se probó en la laptop real (rendimiento depende de su CPU).

## 5. Archivos de configuración generados / ajustados
* `servidor/config.env` → genera `server.properties` en cada inicio (motd, whitelist, distancias 8/5, online‑mode=false, `enforce-secure-profile=false`, `spawn-protection=0`).
* `config/voicechat/voicechat-server.properties` ← puerto, distancia, códec, `voice_host` desde `config.env`.
* `config/MiniMOTD/main.conf`: 4 MOTDs, ícono `otero` (64×64 del ícono del servidor), `max-players-enabled=false`.
* `server-icon.png` (64×64) y `iconos/oterorealm.ico` (acceso directo y paquetes) a partir de `oterorealm2026.jpg`.
* JVM: G1GC con flags tipo Aikar, `-Xms/-Xmx` de `config.env`.
* Perfil del launcher: `-Xmx6G -Xms2G` + G1 (RAM calculada por `RAM_CLIENTE=auto`: <6→3G, <9→4G, <12→5G, <20→6G, ≥20→8G).
* `options.txt` del cliente: `renderDistance:8`, `maxFps:120` (PC modesta).

## 6. Cambios hechos en tu PC fuera de esta carpeta
* `%APPDATA%\.minecraft\versions\fabric-loader-0.19.3-1.20.1\` (Fabric).
* `%APPDATA%\.minecraft\OteroRealm2026\` (mods, configs, resourcepacks; ≈0.6 GB).
* `%APPDATA%\.minecraft\launcher_profiles.json`: se agregó el perfil `otero-realm-2026` (copia previa: `launcher_profiles.json.bak-otero`).
* No se instaló Java en el sistema (solo el portable de `servidor/_java`). No se abrió ningún puerto ni se tocó el router/firewall.

## 7. Cómo reconstruir todo desde cero
```
python herramientas/construir_mods.py <BMC2.mrpack> servidor/mods cliente/minecraft/mods   # baja y verifica mods
python herramientas/crear_paquetes.py <BMC2.mrpack> cliente/minecraft/mods                 # genera dist/
```
(El `.mrpack` original: Modrinth → Better MC [FABRIC] – BMC2 → v40.)

## 8. Pendientes sugeridos
1. Decidir método de conexión (playit recomendado) y rellenar `SERVIDOR_IP` en `cliente/config-cliente.env`, luego regenerar `dist/`.
2. Poner los nombres reales en `JUGADORES=` / `ADMINS=`.
3. Primera partida de prueba con 2 personas (voz, claims, Lock & Block).
4. Mover esta carpeta fuera de OneDrive o excluir `servidor/mods`, `servidor/_java` y `dist/`.

## 9. Actualización 2026-12-04 (noche)
* Mods nuevos: Security 0.1.7 (beta), K-Turrets 1.0.9 (+Satako, que Modrinth no declara como dependencia), Heart Crystals, Extra Golems Fabric 20.1.0.3,
  Paladin's Furniture 1.5.0, Fossils and Archeology Revival 9.3.4 (+ librería BOVAW87Z). Quitado: Modpack Update Checker.
  Prueba: servidor arranca ("Done" 41–46 s), 267/346 mods sin dependencias faltantes. Aviso en log: Extra Golems reporta
  "Registry golemsfabric:behavior/modifier was empty after loading" (probablemente inofensivo; verificar en juego con Golem Spell + calabaza).
* Marca: `herramientas/crear_marca.py` recorta las letras OTERO/REALM de `oterorealmicono.jpg` (segmentación por contorno negro + piedra), genera
  `betterm.png` (logo del menú), `oterofondo.jpg`, `loading.jpg`, íconos de ventana y del servidor, `.ico`. FancyMenu: fondo tipo imagen, texto de versión y título de ventana renombrados;
  `bcc.json` (comprobador de compatibilidad cliente/servidor) = "Otero Realm Java Edition 2026" 1.0.0 en ambos lados.
  Limitación: el recorte deja un par de píxeles de otros objetos (mota morada a la derecha de la última "O"); se puede retocar a mano en `betterm.png`.
* Panel: ver README. Bug corregido: en Windows `python3` es un atajo de Microsoft Store; `iniciar.sh` ahora prueba `python`, `python3`, `py` antes de usarlos.
* Operación: se encontraron y detuvieron servidores duplicados de pruebas anteriores (bucles de auto-reinicio huérfanos). Para reiniciar usa el panel o `./comando.sh stop`
  con el servidor lanzado por `iniciar.sh` (no vuelvas a lanzar `iniciar.sh` si ya hay uno corriendo).
* No probado: golems y torretas en partida, claims/Security en partida, voz por playit con un amigo, UPnP real, el menú renderizado en el juego (solo se revisaron los archivos).

## 10. Panel 2.0 y "Cerrado" (2026-12-05)
* Arquitectura: el panel (`scripts/monitor.py` + `scripts/control.py`) pasa a ser el supervisor; `iniciar.sh` ya no arranca/mata el monitor ni toca la conexión.
  `panel.sh`/`PANEL.bat` levantan el panel y `conectar.sh auto`. Estado en `monitor/estado.json`, horario en `monitor/horario.json`, auditoría en `monitor/admin.log`.
* `scripts/cerrado/` (Rust, std): responde status, ping y login; lee `monitor/cerrado.txt` en cada conexión. Compilado con `cargo build --release` (perfil `opt-level="z"`, LTO, strip): 296 KB.
* Interfaz nueva en `scripts/panel/{index.html,app.css,app.js}`: CSP estricta (`default-src 'self'`, sin estilos ni scripts en línea), tokens de diseño, riel lateral/barra inferior móvil, bento grid, paleta Ctrl+K.
* Errores encontrados y corregidos gracias a las pruebas: (1) el aviso "Cerrado" contaba como servidor encendido; (2) un guardado parcial del horario borraba la semana; (3) durante el apagado el horario
  lanzaba otra cuenta atrás; (4) `java_vivo` daba falsos "arrancando" al leer el log (ahora usa el marcador `logs/.arrancando`, que `iniciar.sh` borra cuando Java termina).
* Limitaciones: la interfaz móvil solo se validó por CSS (no en un teléfono); el panel solo escucha en 127.0.0.1 (en la laptop se abre desde la propia laptop); `cerrado.exe` es de Windows x64
  (en Linux usar `cargo build --release` o el respaldo `cerrado.py`).

## 11. Consola pura, respaldos inteligentes y correcciones (2026-12-05)
* `iniciar.sh --consola` / `INICIAR-CONSOLA.bat`: sin panel ni Python; `RCON_ACTIVO=false` (el server.properties no abre RCON); llama a `conectar.sh auto/parar` por su cuenta.
* `scripts/respaldos.py`: decisión pura `decidir()` (probada), trabajo en subproceso de baja prioridad, incrementales por manifiesto (mtime+tamaño), borrados registrados, cadenas y retención.
  Primer respaldo real automático: 296 archivos, 13.3 MB. Panel: sección Respaldos (reglas, puntos, restaurar a carpeta nueva).
* UI: Consola + Registro + Mundo se fusionaron en "Servidor"; `hashchange` para navegar por URL; correcciones del detector de caídas (un apagado nuestro ya no cuenta como caída).
* Hallazgo con `jcmd Thread.print`: único hilo no-daemon vivo `pool-N-thread-1` (executor de Pack Analytics) → JVM no terminaba. Eliminado el mod (`DROP` en `construir_mods.py`) + `_matar_java_colgado()` en `control.py`.
* `fase()` ahora usa solo el marcador `logs/.arrancando` (lo crea y borra `iniciar.sh`).
* Pruebas: horario 16, respaldos 23, panel 34 (servidor simulado), aceptación real (Java), consola pura real (9 comprobaciones).
* Pendiente/no probado: interfaz en teléfono, restauración de un respaldo real a un mundo jugable, respaldos con jugadores conectados de verdad, voz por playit con un amigo.

## 12. Cierre de sesión (2026-12-05)
* Mods agregados y verificados arrancando con Java real: Naturalist, Immersive Aircraft, Mythic Metals (+Alloy Forgery), Enderman Overhaul, Essential Commands (solo servidor, `SERVER_ONLY`),
  Immersive Paintings y Vista. 353 mods en el cliente / 274 en el servidor, 0 dependencias faltantes. Arranque en esta PC: ~3 min (177 s).
* Panel: `Servidor(ThreadingHTTPServer)` con `allow_reuse_address=False` y bind antes de iniciar hilos → un segundo panel sale solo (en Windows SO_REUSEADDR permitía duplicados).
* `dist/` regenerado con todo. Pendientes: Ad Astra / True Ending / Botania (decisión del usuario), EasyAuth/Ledger/Lootr (recomendados, sin agregar), prueba en juego de golems/torretas/claims/voz.

## 13. Mods finales y mediciones (2026-12-05)
* Agregados: WATERFrAMES 2.1.22 (+WATERMeDIA **2.1.36 fijado** con `PIN`, la 3.x es otra API; +WATERViSION, CreativeCore), Ad Astra (+Botarium), True Ending, Botania. Quitado: Vista.
* Medición con Java real en esta PC (Athlon 3000G, 4 hilos), sin jugadores, RAM_MAX=6G: arranque 178-227 s (~2.3 núcleos, ~410 s de CPU); reposo **0.09-0.15 núcleos (2-4 % de la PC)**;
  RAM real 3.5-4.5 GB (con 4 GB de tope el heap se saturaba); apagado limpio en ~11 s (sin matar Java).
* Registro de arranque: sin silencios largos (trabajo continuo de CPU). ~127 s de inicialización de 483 mods, 20 602 loot tables (11 s), Chipped 2 838 bloques; REI también corre en el servidor.
* Fallo corregido: RCON parte las respuestas >4096 bytes; `monitor.rcon()` ya las une. `datapack list` no sirve para ver el pack de Paxi: se usa `datapack enable "<nombre>"` ("already enabled").
* Fallo corregido: al matar un Java colgado el bucle de `iniciar.sh` lo reiniciaba; ahora el panel escribe `.apagar`.
* Scripts nuevos: `medir_recursos.py`, `probar_datapack.py`, `prueba_arranque.py`, `probar-laptop.ps1` (+`PROBAR-LAPTOP.bat`), `crear_guia_pdf.py`, `crear_datapack_sin_tv.py`.
* Defaults: RAM 6G (mínimo para este pack), 8 jugadores, visión 8 / simulación 5.
