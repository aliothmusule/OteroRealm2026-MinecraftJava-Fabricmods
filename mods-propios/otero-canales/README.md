# Otero Canales

Mod propio de Otero Realm (Fabric 1.20.1, **solo servidor**) para los grupos de Simple Voice Chat. Los jugadores no instalan nada.

## Aviso al entrar o salir

Cuando alguien entra o sale de un grupo (o se desconecta estando dentro), los del grupo y esa persona oyen dos notas cortas, como en Discord:
**mi → la** (suben) al entrar y **la → mi** (bajan) al salir. Funciona en cualquier grupo, también los que crean los jugadores.

- Se manda por el propio chat de voz, a cualquier distancia, y tiene volumen propio: **Avisos de grupo** en los ajustes de volumen del chat de voz.
- No depende solo de los eventos de Simple Voice Chat (el de entrar llega antes de revisar la contraseña y al desconectarse no hay evento de salir):
  cada evento pide revisar en qué grupo quedó el jugador 0.3 s después, y además se revisa a todos cada 2 segundos.

## Canales fijos (opcionales, apagados)

- Cada canal es un grupo **público** (los de afuera que estén cerca oyen y son oídos) y **permanente** (no se borra al quedarse vacío).
- Dentro de un canal la voz llega a cualquier distancia y sin el efecto de cueva de Sound Physics Remastered.
- Los nombres están en `servidor/config/otero_canales.txt`, uno por línea (hasta 24 letras). Se leen al iniciar el servidor; las líneas con `#` no cuentan. Por defecto la lista va vacía (sin canales).

Usa la API oficial de Simple Voice Chat: no modifica su `.jar` ni abre puertos.

## Compilar y probar

```bash
./construir.sh    # compila y copia el .jar a servidor/mods-incluidos
```

Prueba de extremo a extremo (servidor de prueba y dos clientes reales): copiar el `.jar` a `../otero-altavoz/prueba-servidor/mods/`, poner Canal 1 a Canal 4 en su `config/otero_canales.txt`, iniciar ese servidor y correr `python ../otero-altavoz/herramientas/prueba_canales.py` (canales) y `python ../otero-altavoz/herramientas/prueba_avisos.py` (avisos).
