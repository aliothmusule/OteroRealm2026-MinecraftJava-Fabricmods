# Otero Casa

Mod propio de Otero Realm (Fabric 1.20.1, **solo servidor**) encima de las casas de Essential Commands. Las casas se
siguen guardando en Essential Commands (mismos nombres, mismo límite por jugador). Los jugadores no instalan nada.

| Comando | Hace |
|---|---|
| `/sethome nombre` | Igual que `/home set nombre` |
| `/home nombre` | Igual que `/home tp nombre` |
| `/home tp nombre` | Igual que antes, pero con la espera de abajo |

- Ir a una casa tarda **2 s** ("Yendo a tu casa base en 2 segundos…") y después hay que esperar **30 min** para volver a usar
  `/home`. Si lo intenta antes: "⌛ Podrás usar /home otra vez en 29 min 57 s".
- Si la casa no existe, Essential Commands avisa y no se cuenta la espera.
- Las esperas se guardan en `config/otero-casa/esperas.txt` (no se pierden al reiniciar).
- Ajustes en `config/otero-casa/otero-casa.properties`: `espera_segundos`, `enfriamiento_minutos`, `op_sin_enfriamiento`.

Funciona sin mixins: después de que todos los mods registran sus comandos (al arrancar y tras `/reload`) se toma el
ejecutor original de `/home tp home_name` de Essential Commands y se envuelve; Brigadier une los nodos y conserva las
sugerencias de Essential Commands.

## Compilar

```bash
./construir.sh              # compila y corre las pruebas; el .jar queda en build/libs/
./construir.sh --instalar   # además lo copia a servidor/mods-incluidos (se carga al reiniciar el servidor)
```

Probado en el servidor de prueba con Essential Commands 0.35.3 y su configuración real, con un cliente de protocolo:
`/sethome` sin nombre avisa; `/sethome base` guarda; `/home nada` espera 2 s, avisa y no cuenta; `/home base` lleva a los 2 s
y avisa los 30 min; `/home base` y `/home tp base` después quedan bloqueados con el tiempo que falta.
