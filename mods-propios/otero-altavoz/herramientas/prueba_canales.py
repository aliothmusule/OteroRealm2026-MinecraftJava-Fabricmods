#!/usr/bin/env python3
"""Prueba de extremo a extremo de los canales fijos (mods-propios/otero-canales) con el servidor de prueba y DOS clientes reales.

Reusa prueba_e2e.py (tono de 440 Hz en lugar del micrófono). Los jugadores entran y salen del canal con clics en los botones reales, y se
comprueba quién oye a quién: "estatico" = voz del canal (a cualquier distancia); "cercania" = voz normal por distancia.
Requisitos: servidor de prueba en marcha con otero-canales en prueba-servidor/mods/.  Uso: python herramientas/prueba_canales.py"""
import json, os, shutil, subprocess, sys, time
import prueba_e2e as e
from prueba_e2e import log, orden, rcon, hasta, estado

e.DIR = os.path.join(e.AQUI, 'build', 'prueba-canales')
BAJA = 0x4000   # prioridad baja: si el servidor de verdad está en marcha en la misma PC, él va primero
LEJOS, CERCA = 'tp Oyente 5000 -60 5000', 'tp Oyente 3 -60 0'


def lanzar(rol):
    """Admin se lanza con Gradle; Oyente, con la misma línea de comandos del juego de Admin (dos Gradle a la vez se bloquean entre sí)."""
    sal = open(os.path.join(e.DIR, 'gradle-%s.log' % rol), 'w')
    if rol == 'admin':
        return subprocess.Popen([e.GRADLE, '--no-daemon', '-q', '-PdirPrueba=' + e.DIR, 'runPruebaAdmin'], cwd=e.AQUI,
                                env=dict(os.environ, JAVA_HOME=e.JAVA_HOME), creationflags=BAJA, stdout=sal, stderr=subprocess.STDOUT)
    r = subprocess.run(['powershell', '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process "
                        "-Filter \"Name='java.exe'\" | Where-Object { $_.CommandLine -match 'altavoz.prueba.rol=admin' } | ForEach-Object { $_.CommandLine }"],
                       capture_output=True, encoding='utf-8')
    linea = r.stdout.strip().splitlines()[0].replace('altavoz.prueba.rol=admin', 'altavoz.prueba.rol=oyente').replace('--username Admin', '--username Oyente')
    return subprocess.Popen(linea, cwd=os.path.join(e.AQUI, 'run', 'oyente'), creationflags=BAJA, stdout=sal, stderr=subprocess.STDOUT)


def canales(rol):
    orden(rol, 'canales')
    return [l for l in estado(rol).splitlines() if 'canales=' in l][-1].split(' ', 1)[1]


def entrar(rol, fila, captura=False):
    orden(rol, 'abrir_v')
    if captura:
        orden(rol, 'captura:1_chat_de_voz')
    orden(rol, 'pulsar:Grupo')
    if captura:
        orden(rol, 'captura:2_lista_de_canales')
    orden(rol, 'fila:%d' % fila); time.sleep(1.5); r = canales(rol)
    if captura:
        orden(rol, 'captura:3_dentro_del_canal')
    orden(rol, 'cerrar'); log('%s -> %s' % (rol, r)); return r


def salirse(rol, captura=False):
    orden(rol, 'abrir_v'); orden(rol, 'pulsar:Grupo'); time.sleep(1)
    if captura:
        orden(rol, 'captura:4_antes_de_salir')
    orden(rol, 'pulsar_ultimo'); time.sleep(1.5); r = canales(rol)
    if captura:
        orden(rol, 'captura:5_despues_de_salir')
    orden(rol, 'cerrar'); log('%s -> %s' % (rol, r)); return r


RES = []


def anota(nombre, ok, detalle=''):
    RES.append(dict(prueba=nombre, ok=bool(ok), detalle=str(detalle))); log('%s  %s  %s' % ('OK   ' if ok else 'FALLA', nombre, detalle))


def voz(etiqueta, nombre, tp, est, cer):
    rcon(tp); e.hablar(etiqueta, 5)
    a, b = e.analizar(e.leer_raw(etiqueta, 'estatico')), e.analizar(e.leer_raw(etiqueta, 'cercania'))
    anota(nombre, a['detectado'] == est and b['detectado'] == cer, 'canal=%s cercania=%s' % (a, b))


def main():
    shutil.rmtree(e.DIR, ignore_errors=True); os.makedirs(e.DIR); e.fase('inicio', 'silencio')
    for rol in ('admin', 'oyente'):
        e.preparar_cliente(rol)
        with open(os.path.join(e.AQUI, 'run', rol, 'options.txt'), 'a') as f:
            f.write('lang:es_mx\nsoundCategory_master:0.0\nmaxFps:30\n')
    log('Servidor de prueba: ' + rcon('list'))
    for g in ('doDaylightCycle false', 'doMobSpawning false', 'doWeatherCycle false'):
        rcon('gamerule ' + g)
    rcon('time set noon'); procesos = []
    try:
        for rol in ('admin', 'oyente'):
            log('Lanzando ' + rol); procesos.append(lanzar(rol)); hasta(lambda: 'voz conectada=true' in estado(rol), 600, rol + ' conectado a la voz')
        rcon('op Admin'); rcon('gamemode creative @a'); rcon('tp Admin 0 -60 0'); time.sleep(5)
        todos = 'canales=' + ','.join('Canal %d[publico]' % k for k in (1, 2, 3, 4))
        r = canales('oyente'); anota('La lista trae los 4 canales, públicos', todos in r, r)
        voz('a', 'Sin canal y lejos: no se oyen', LEJOS, False, False)
        voz('b', 'Sin canal y cerca: se oyen normal', CERCA, False, True)
        r = entrar('admin', 0); anota('Admin entra al Canal 1 con clic', 'mio=Canal 1' in r, r)
        voz('c', 'Uno en canal y el otro afuera, cerca: el de afuera lo oye', CERCA, False, True)
        voz('d', 'Uno en canal y el otro afuera, lejos: no se oyen', LEJOS, False, False)
        r = entrar('oyente', 0, True); anota('Oyente entra al Canal 1 con clic', 'mio=Canal 1' in r, r)
        voz('f', 'Mismo canal, lejos (5000 bloques): se oyen', LEJOS, True, False)
        voz('g', 'Mismo canal, cerca: se oyen una sola vez (sin doble)', CERCA, True, False)
        voz('h', 'Mismo canal, en otra dimensión (Nether): se oyen', 'execute in minecraft:the_nether run tp Oyente 0 70 0', True, False); rcon('execute in minecraft:overworld run tp Oyente 3 -60 0')
        r = salirse('oyente', True); anota('Oyente se sale con el botón de la puerta', 'mio=ninguno' in r, r)
        r = entrar('oyente', 1); anota('Oyente entra al Canal 2', 'mio=Canal 2' in r, r)
        voz('i', 'Canales distintos, cerca: se oyen normal', CERCA, False, True)
        voz('j', 'Canales distintos, lejos: no se oyen', LEJOS, False, False)
        r = salirse('admin'); anota('Admin se sale', 'mio=ninguno' in r, r)
        voz('k', 'El de afuera habla cerca y el que está en canal lo oye', CERCA, False, True)
        orden('admin', 'comando:altavoz on'); time.sleep(1)
        voz('l', 'El altavoz sigue llegando a quien está en un canal', LEJOS, True, False)
        orden('admin', 'comando:altavoz off'); r = salirse('oyente')
        r = canales('admin'); anota('Con todos afuera los 4 canales siguen ahí', todos in r, r)
        r = entrar('oyente', 2); rcon('kick Oyente'); time.sleep(4)
        r = canales('admin'); anota('Si alguien se desconecta, el canal no se borra', todos in r, r)
        for rol in ('admin', 'oyente'):
            orden(rol, 'salir', esperar=False)
        time.sleep(8)
    finally:
        for p in procesos:
            try:
                p.wait(45)
            except subprocess.TimeoutExpired:
                p.kill()
        subprocess.run(['powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | "
                        "Where-Object { $_.CommandLine -match 'altavoz.prueba.rol=' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)
        d = os.path.join(e.AQUI, 'run', 'oyente', 'screenshots')
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            shutil.copy(os.path.join(d, f), e.DIR)
        json.dump(RES, open(os.path.join(e.DIR, 'resultados.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log('RESULTADO: %d/%d' % (sum(r['ok'] for r in RES), len(RES)))
    return 0 if all(r['ok'] for r in RES) else 1


if __name__ == '__main__':
    sys.exit(main())
