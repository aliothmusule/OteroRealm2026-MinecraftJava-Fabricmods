# Otero Canales

Mod propio de Otero Realm (Fabric 1.20.1, **solo servidor**) que deja canales de voz fijos en Simple Voice Chat. Los jugadores no instalan nada: los canales aparecen en su lista de grupos.

- Cada canal es un grupo **público** (los de afuera que estén cerca oyen y son oídos) y **permanente** (no se borra al quedarse vacío).
- Dentro de un canal la voz llega a cualquier distancia y sin el efecto de cueva de Sound Physics Remastered.
- Los nombres están en `servidor/config/otero_canales.txt`, uno por línea (hasta 24 letras). Se leen al iniciar el servidor; si el archivo no existe, se crea con Canal 1 a Canal 4.

Usa la API oficial de Simple Voice Chat: no modifica su `.jar` ni abre puertos.

## Compilar y probar

```bash
./construir.sh    # compila y copia el .jar a servidor/mods-incluidos
```

Prueba de extremo a extremo (servidor de prueba y dos clientes reales): copiar el `.jar` a `../otero-altavoz/prueba-servidor/mods/`, iniciar ese servidor y correr `python ../otero-altavoz/herramientas/prueba_canales.py`.
