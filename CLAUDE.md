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
3. **Configurar.** Se crea `servidor/config.env` desde `config.env.example`. Ajustar `RAM_MAX`, `RAM_MIN`, `VIEW_DISTANCE`, `SIMULATION_DISTANCE` y `MAX_JUGADORES` según la recomendación del paso 1. Dejar `JUGADORES`, `ADMINS` y `PLAYIT_*` al usuario.
4. **Conexión.** Elegir UPnP o playit según [docs/GUIA-SERVIDOR.md](docs/GUIA-SERVIDOR.md).
5. **Iniciar.** `./iniciar.sh` (o `PANEL.bat` y desde el panel). La primera carga puede tardar varios minutos.
6. **Verificar.** Dejar el servidor 15 minutos sin jugadores y revisar CPU (¿sostiene la frecuencia?) y RAM libre. Pregenerar el mundo con `PREGENERAR.bat` antes de jugar.

## Criterios

- Mínimo práctico: 8 GB de RAM con `RAM_MAX=6G`; recomendado 16 GB.
- Con menos de 10 GB de RAM: `VIEW_DISTANCE=6`, `SIMULATION_DISTANCE=4`, máximo 4 o 5 jugadores.
- El resultado del benchmark es orientativo: es una prueba corta y sintética. Manda la prueba con el servidor corriendo.

## Documentación

- [docs/GUIA-SERVIDOR.md](docs/GUIA-SERVIDOR.md): instalación y conexión del servidor.
- [docs/GUIA-CLIENTE.md](docs/GUIA-CLIENTE.md): instalación del cliente.
- [docs/PROBAR-LAPTOP.md](docs/PROBAR-LAPTOP.md): evaluación de una computadora como servidor.
