<p align="center">
  <img src="docs/img/logo.png" alt="Otero Realm" width="520">
</p>

# Otero Realm — Java Edition 2026

![Minecraft](https://img.shields.io/badge/Minecraft-1.20.1-62b47a?logo=minecraft&logoColor=white)
![Fabric](https://img.shields.io/badge/Fabric-0.19.3-dbd0b4)
![mods](https://img.shields.io/badge/mods-360-1fbf86)
![Java](https://img.shields.io/badge/Java-17-ed8b00?logo=openjdk&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776ab?logo=python&logoColor=white)
![Rust](https://img.shields.io/badge/Rust-std-dea584?logo=rust&logoColor=black)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4?logo=windows&logoColor=white)
![Licencia](https://img.shields.io/badge/licencia-MIT-blue)

Servidor privado y modpack de Minecraft Java **1.20.1 (Fabric)** para jugar entre amigos, **sin cuenta premium**, con chat de voz por proximidad,
dimensiones, jefes, dragones y protección de bases. Base: **Better MC [FABRIC] – BMC2 v40**.

- **Servidor:** un solo archivo de configuración (`config.env`), arranque con doble clic, reinicio automático si se cae y conexión por **playit.gg** o **UPnP**.
- **Panel de administración:** web local, de diseño moderno, con botón de energía, horarios, cuenta atrás con avisos dentro del juego, consola, registro y respaldos inteligentes.
- **Cliente:** instalador de un clic para los jugadores (`INSTALAR-CLIENTE.bat`), con verificación SHA-512 y perfil de launcher creado automáticamente.

El objetivo central es que **instalar y entrar sea fácil para quien no sabe nada de mods**, y que administrar el servidor consuma lo mínimo.

## Vistas

<p align="center">
  <img src="docs/img/guia-portada.png" alt="Portada de la guía de instalación" width="31%">
  <img src="docs/img/guia-instalacion.png" alt="Pasos de instalación" width="31%">
  <img src="docs/img/guia-problemas.png" alt="Solución de problemas" width="31%">
</p>

<p align="center"><em>Guía de instalación para jugadores (PDF), redactada como instructivo según ISO/IEC/IEEE 82079-1.</em></p>

## Características

| Área | Qué incluye |
|---|---|
| **Modpack** | ~360 mods en el cliente y ~280 en el servidor: dimensiones (Twilight Forest, Aether, Deeper and Darker…), dinosaurios, golems, torretas, muebles, cuadros con tus imágenes y mucho más. Lista completa en [`docs/LISTA-DE-MODS.md`](docs/LISTA-DE-MODS.md). |
| **Voz** | Simple Voice Chat: se oye a quien está cerca (UDP 24454). |
| **Protección** | Whitelist obligatoria, claims y parties (OPAC), teclados con código, torretas y bloques reforzados. |
| **Panel** | Encender, reiniciar y apagar; horario semanal y cierres puntuales; avisos de apagado en el juego; mini-servidor *Cerrado* en Rust; consola y registro en vivo. |
| **Respaldos** | Inteligentes: por actividad de jugadores, incrementales, con retención por cadenas y restauración a carpeta nueva. |
| **Conexión** | playit.gg (funciona con CGNAT) o UPnP, ambos preparados. |
| **Actividad** | Registro por jugador en SQLite: activo/inactivo (AFK), entradas y salidas, muertes, logros y estadísticas del mundo; línea del tiempo por día, mapa de calor y tabla en el panel. |
| **Métricas** | CPU y RAM del servidor y de la PC guardadas en SQLite, con gráfica por rangos (1 h a 30 d) en el panel. |
| **Rendimiento** | Candado de pre-generación (Chunky) ligado a la firma de los mods; prueba para saber si una laptop aguanta (`.bat` en Windows, `.sh` en Linux/Git Bash). |

## Inicio rápido

### Servidor

1. Copia `servidor/config.env.example` a `servidor/config.env` y edítalo: `RAM_MAX`, `JUGADORES=` y `ADMINS=` (nombres exactos).
2. Ejecuta `./instalar.sh` (Git Bash) para bajar Java 17, Fabric y los mods del servidor.
3. Doble clic en `INICIAR.bat` (servidor + panel en `http://127.0.0.1:8765`) o en `INICIAR-CONSOLA.bat` (solo consola).
4. Para jugar desde fuera de casa, `CONECTAR.bat` (playit o UPnP).

Guía completa: [`docs/GUIA-SERVIDOR.md`](docs/GUIA-SERVIDOR.md).

### Jugadores

1. Descomprimir `OteroRealm2026-Amigos.zip`.
2. Doble clic en `INSTALAR-CLIENTE.bat` y esperar el mensaje **LISTO**.
3. Abrir el launcher, elegir el perfil **Otero Realm Java Edition 2026** y entrar por *Multijugador*.

Guía completa: [`docs/GUIA-CLIENTE.md`](docs/GUIA-CLIENTE.md) · Versión ilustrada: `GUIA-PASO-A-PASO.pdf` (se regenera con `python herramientas/crear_guia_pdf.py`). Protección de terreno, cofres y puertas: [`docs/GUIA-PROTECCION.pdf`](docs/GUIA-PROTECCION.pdf) (`python herramientas/crear_guia_proteccion_pdf.py`). Aviones, corazones de cristal y accesorios: [`docs/GUIA-AVIONES.pdf`](docs/GUIA-AVIONES.pdf), [`docs/GUIA-CORAZONES.pdf`](docs/GUIA-CORAZONES.pdf) y [`docs/GUIA-ACCESORIOS.pdf`](docs/GUIA-ACCESORIOS.pdf) (`python herramientas/crear_guias_aventura_pdf.py`).

> Los paquetes (`OteroRealm2026-Amigos.zip`, `-Servidor.zip` y `.mrpack`) se publican en la sección **Releases**, no dentro del repositorio.

## Estructura

| Ruta | Contenido |
|---|---|
| `servidor/` | Servidor listo para usar: `config.env.example`, scripts de arranque, panel y mini-servidor *Cerrado*. |
| `cliente/` | Instalador para jugadores, manifiesto de mods y archivos de configuración. |
| `herramientas/` | Scripts de construcción y de pruebas (Python). |
| `iconos/` | Arte de Otero Realm: ícono, fondo y logo. |
| `docs/` | Guías, lista de mods, bitácora técnica e historial de cambios. |

## Conexión

| Método | Cuándo usarlo | Cómo |
|---|---|---|
| **LAN** | Misma casa | `IP_local:25565` (`./conectar.sh info`). |
| **playit.gg** | Recomendado: no toca el router y sirve con CGNAT | Crear dos túneles (TCP 25565 y UDP 24454) y poner las direcciones en `config.env`. |
| **UPnP** | Router con UPnP y sin CGNAT | `./conectar.sh upnp` abre TCP 25565 y UDP 24454; `./conectar.sh cerrar` los cierra. |

Detalle paso a paso en la [guía del servidor](docs/GUIA-SERVIDOR.md#4-conexión-para-jugar-desde-fuera-de-casa).

## Seguridad

- `online-mode=false` permite entrar sin cuenta de Microsoft, pero **cualquiera que conozca la dirección podría usar el nombre de otro jugador**.
  Por eso `WHITELIST=true` está siempre activa y los administradores se definen en `ADMINS=`.
- El servidor exige que el cliente tenga los mods (lo impone owo-lib): un cliente sin el modpack es rechazado.
- RCON y el panel solo escuchan en `127.0.0.1`. **No abras ni redirijas** los puertos 25575 ni 8765 en el router.
- Este repositorio **no incluye** la whitelist, los operadores, las contraseñas, las direcciones de túneles, el mundo ni los registros (ver `.gitignore`).

## Documentación

| Documento | Para qué |
|---|---|
| [`docs/GUIA-SERVIDOR.md`](docs/GUIA-SERVIDOR.md) | Instalar y administrar el servidor, playit y UPnP. |
| [`docs/GUIA-CLIENTE.md`](docs/GUIA-CLIENTE.md) | Instalar el cliente y conectarse. |
| [`docs/LISTA-DE-MODS.md`](docs/LISTA-DE-MODS.md) | Todos los mods, ordenados. |
| [`docs/HISTORIAL.md`](docs/HISTORIAL.md) | Funciones y cambios por fecha, con las pruebas hechas. |
| [`docs/BITACORA.md`](docs/BITACORA.md) | Decisiones técnicas y resultados de pruebas. |

## Mantenimiento

```bash
# Cambiar de versión de pack o mods
python herramientas/construir_mods.py <pack.mrpack> servidor/mods <carpeta>
python herramientas/crear_paquetes.py <pack.mrpack> <carpeta_mods>

# Revisar dependencias y probar el servidor encendido
python herramientas/revisar_dependencias.py servidor/mods
python herramientas/probar_servidor.py 127.0.0.1 25565 NombreEnWhitelist
```

## Créditos y licencia

Basado en **Better MC [FABRIC]** (Modrinth) y en mods de sus respectivos autores; Minecraft pertenece a Mojang Studios / Microsoft y este proyecto no está afiliado a ellos.
El repositorio **no distribuye ningún `.jar`**: los mods se descargan al instalar. Detalles en [`AVISO-TERCEROS.md`](AVISO-TERCEROS.md).
Los scripts y documentos propios se publican bajo licencia [MIT](LICENSE).
