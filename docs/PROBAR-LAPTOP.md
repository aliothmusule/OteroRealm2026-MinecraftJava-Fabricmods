# Evaluar una computadora como servidor

Procedimiento para comprobar si un equipo puede alojar el servidor Otero Realm.

## Ejecución

| Sistema | Comando |
|---|---|
| Windows | `servidor\PROBAR-LAPTOP.bat` |
| Linux o Git Bash | `./servidor/probar-laptop.sh` |

Duración: unos 40 s. Durante la prueba no debe usarse el equipo y, en portátiles, debe estar conectado al cargador.

## Qué mide

1. **Fase rápida:** rendimiento con un hilo y con todos los hilos.
2. **Fase sostenida:** repite la carga para detectar si el equipo reduce la frecuencia por temperatura.
3. Compara con la computadora donde se midió el servidor real (Athlon 3000G) y recomienda valores de `config.env`.

## Cómo interpretar el resultado

- La prueba es sintética y corta. No mide disco ni memoria. Sirve para descartar equipos claramente insuficientes, no para clasificar uno como "mejor" que otro.
- Procesadores de bajo consumo (serie Y o U) pueden mantener la frecuencia durante segundos y reducirla después de varios minutos.
- La RAM suele ser el límite: con 8 GB, el servidor (6 GB) deja unos 2 GB al sistema.

## Verificación con el servidor en marcha

1. Iniciar el servidor y esperar a que termine de cargar.
2. Mantenerlo 15 minutos sin jugadores.
3. En el Administrador de tareas, comprobar la frecuencia de CPU y la RAM libre.
4. Si la RAM libre queda por debajo de 1 GB o la frecuencia cae de forma marcada, reducir `VIEW_DISTANCE` y `MAX_JUGADORES`, o ampliar la RAM.

## Resultado de referencia

Portátil con Intel Core i5-7Y54 (2 núcleos, 4 hilos) y 7,9 GB de RAM: la prueba rindió por encima de la referencia, sin pérdida en la fase sostenida de 25 s. Limitante: RAM. Configuración propuesta: `RAM_MAX=6G`, `VIEW_DISTANCE=6`, `SIMULATION_DISTANCE=4`, máximo 4 o 5 jugadores; con 16 GB, `VIEW_DISTANCE=8`.
