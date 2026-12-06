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
4. Anotar los valores medidos (frecuencia de CPU, RAM libre) en el registro de pruebas. Los ajustes de configuración se deciden después, con los datos.

## Registro de pruebas

Cada prueba se anota con: equipo, RAM, salida del script, configuración que generó, tiempo de carga del servidor y mediciones en reposo y con jugador. Los valores de RAM y distancias no se fijan antes de medir.

| Equipo | RAM | Resultado del script | Servidor en reposo | Con jugador |
|---|---|---|---|---|
| Portátil i5-7Y54 (2 núcleos, 4 hilos), Zorin OS, LAN | 8 GB (no ampliable) | pendiente | pendiente | pendiente |
