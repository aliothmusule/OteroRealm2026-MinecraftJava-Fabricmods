# Instrucciones para Claude: instalar el servidor Otero Realm en otra computadora

Este archivo está pensado para que un asistente (Claude Code) instale y verifique el servidor en una computadora nueva, a partir de este repositorio. El repositorio no contiene datos sensibles; los pide al usuario.

## Reglas

1. No pedir, escribir ni publicar direcciones de túnel, IP públicas, nombres de jugadores, contraseñas ni claves. El usuario las coloca a mano en `servidor/config.env`.
2. No hacer pruebas dentro del juego ni instalar EasyAuth. Servidor sin licencia (`ONLINE_MODE=false`).
3. No confirmar acciones destructivas (borrar mundo, respaldos) sin pregunta explícita.
4. Redactar la documentación para amigos con tono técnico e impersonal.

## Procedimiento

1. **Evaluar el equipo.** Ejecutar `servidor/probar-laptop.sh` (Linux o Git Bash) o `servidor/PROBAR-LAPTOP.bat` (Windows). Detalles en [docs/PROBAR-LAPTOP.md](docs/PROBAR-LAPTOP.md).
2. **Instalar.** En `servidor/`: `./instalar.sh`. Descarga Java 17, Fabric y los mods con verificación SHA-512, y copia los mods de `servidor/mods-incluidos/`. Resultado esperado: 0 errores y 282 mods.
3. **Configurar.** Se crea `servidor/config.env` desde `config.env.example`. No fijar `RAM_MAX`, `RAM_MIN`, `VIEW_DISTANCE` ni `SIMULATION_DISTANCE` por criterio propio: usar tal cual lo que genere `probar-laptop` en el paso 1 y registrarlo. `JUGADORES`, `ADMINS` y `PLAYIT_*` los define el usuario.
4. **Conexión.** Elegir UPnP o playit según [docs/GUIA-SERVIDOR.md](docs/GUIA-SERVIDOR.md).
4.1. **Traslado desde otro equipo.** Si el servidor ya existía en otra computadora, pedir al usuario que copie el mundo, `config.env`, `whitelist.json`, `ops.json` y la configuración del chat de voz según [docs/GUIA-SERVIDOR.md §6.1](docs/GUIA-SERVIDOR.md). No pedir ni leer en voz alta su contenido. En `config.env`, conservar los datos del usuario y reemplazar solo los valores de rendimiento por los que genere `probar-laptop` en el equipo nuevo.
5. **Iniciar.** `./iniciar.sh` (o `PANEL.bat` y desde el panel). La primera carga puede tardar varios minutos.
6. **Verificar.** Dejar el servidor 15 minutos sin jugadores y revisar CPU (¿sostiene la frecuencia?) y RAM libre. Pregenerar el mundo con `PREGENERAR.bat` antes de jugar.

## Prueba de rendimiento por LAN

Objetivo: observar cómo se comporta el equipo con la configuración que genera el script, sin ajustes manuales.

1. Ejecutar `probar-laptop` y guardar la salida completa, incluida la configuración recomendada.
2. Instalar (paso 2) y copiar a `config.env` exactamente esos valores.
3. `CONEXION=ninguno` (solo LAN). Obtener la IP local con `hostname -I` y entregarla al usuario junto con el puerto. Si `ufw` está activo, abrir 25565/tcp y 24454/udp.
4. Iniciar el servidor y registrar el tiempo de carga.
5. Con el servidor en reposo 15 minutos, registrar cada 5 minutos: frecuencia de CPU, uso de CPU, RAM usada y libre (`htop`, `free -h`).
6. Si el usuario se conecta, registrar TPS, lag y RAM libre mientras explora.
7. Entregar un resumen con los números, sin interpretar más allá de lo medido.

El resultado del benchmark es orientativo: es una prueba corta y sintética.

## Documentación

- [docs/GUIA-SERVIDOR.md](docs/GUIA-SERVIDOR.md): instalación y conexión del servidor.
- [docs/GUIA-CLIENTE.md](docs/GUIA-CLIENTE.md): instalación del cliente.
- [docs/PROBAR-LAPTOP.md](docs/PROBAR-LAPTOP.md): evaluación de una computadora como servidor.
