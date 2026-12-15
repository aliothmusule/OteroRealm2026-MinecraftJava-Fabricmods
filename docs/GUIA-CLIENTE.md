# Guía del cliente — cómo entrar a Otero Realm Java Edition 2026

Para jugadores. La versión ilustrada es `GUIA-PASO-A-PASO.pdf`. Para proteger terreno, cofres y puertas: `GUIA-PROTECCION.pdf`. Aviones: `GUIA-AVIONES.pdf`. Vida extra: `GUIA-CORAZONES.pdf`. Accesorios: `GUIA-ACCESORIOS.pdf`. En Mac: importar `OteroRealm2026.mrpack` en Modrinth App o Prism Launcher (el `.bat` es solo para Windows).

## Requisitos

- Windows 10 u 11 (64 bits), 8 GB de RAM o más, 8 GB libres en disco.
- Minecraft Java instalado (launcher oficial o SKLauncher), abierto al menos una vez.
- `OteroRealm2026-Amigos.zip` (lo entrega el administrador).
- Su **nombre de jugador registrado** por el administrador (exacto, con mayúsculas y guiones bajos).

## Instalación (launcher oficial o SKLauncher)

1. Guarde el zip en el Escritorio, clic derecho → **Extraer todo...** → **Extraer**.
2. (Opcional) Abra `config-cliente.env` con el Bloc de notas:
   - `SERVIDOR_IP=` dirección del servidor (ya viene configurada; acepta varias separadas por coma).
   - `RAM_CLIENTE=auto` (elige 3–8 GB según su PC) o un valor fijo como `6G`.
3. Doble clic a **`INSTALAR-CLIENTE.bat`**. Si Windows muestra "Windows protegió su PC": **Más información → Ejecutar de todas formas**.
4. Espere hasta ver **LISTO** (5–30 min la primera vez). Si se corta, vuelva a ejecutarlo: continúa donde quedó.
5. Abra el launcher y elija el perfil **Otero Realm Java Edition 2026** → **JUGAR** (la primera carga tarda varios minutos).
   - **SKLauncher / Legacy Launcher:** elija la versión `fabric-loader-0.19.3-1.20.1` y, como carpeta del juego,
     `%APPDATA%\.minecraft\OteroRealm2026`.
6. **Multijugador** → *Otero Realm Java Edition 2026* → **Unirse al servidor**. Si no aparece: *Añadir servidor* con la dirección dada.

## Alternativa: Modrinth App o Prism Launcher

Importe `OteroRealm2026.mrpack` (*Importar modpack*). Estos launchers piden cuenta Microsoft para iniciar sesión; los jugadores no premium
deben usar el instalador de arriba con SKLauncher.

## Chat de voz

- Por defecto: mantener **Bloq Mayús** para hablar. **V** abre el menú de voz (micrófono, activación por voz).
- Solo se oye a quien esté cerca, salvo dentro de un grupo.
- **Grupos:** **V** → **Grupo** → clic en un grupo para entrar, o crear uno. Sus miembros se oyen a cualquier distancia y sin el efecto de cueva. Para salir: **V** → **Grupo** → botón de la puerta.
- Al entrar o salir alguien del grupo suenan dos notas (suben al entrar, bajan al salir). Su volumen está en **V** → ajustes de volumen → **Avisos de grupo**.
- Icono de enchufe desconectado = la voz no llega al servidor: avise al administrador.
- **Altavoz:** cuando un administrador lo usa, su voz se escucha en todo el servidor y en el chat aparece **[Altavoz]**. No hay que hacer nada.
- Si Windows pregunta por el micrófono, permita el acceso.

## Skins

El servidor no usa cuentas oficiales, por lo que el juego no carga las skins por sí solo. El mod **SkinRestorer** (solo en el servidor) las restaura:

- Con cuenta oficial: la skin se aplica automáticamente al entrar.
- Sin cuenta oficial: escriba `/skin set <nombre de un jugador oficial>` o `/skin set <URL de la imagen>`.
- Para ver las opciones del mod, escriba `/skin` en el chat.

El cliente no necesita instalar nada adicional.

## Problemas frecuentes

| Síntoma | Acción |
|---|---|
| "Cliente incompatible" / "handshake failure" | Ejecute otra vez `INSTALAR-CLIENTE.bat`. |
| "You are not whitelisted" | Pida al administrador que registre su nombre exacto. |
| Minecraft se cierra al abrir | Cierre otros programas; ajuste `RAM_CLIENTE` y reinstale. |
| Pocos FPS | Opciones → Vídeo → distancia de renderizado 8, sin shaders. |
| "REI not yet fully initialized" | El buscador de recetas aún carga; espere 1–3 min. No es un error. |
| Carga muy lenta al abrir | Normal con ~480 mods (varios minutos la primera vez). |
