#!/usr/bin/env python3
"""Prueba de extremo a extremo del aviso de grupo (mods-propios/otero-canales): sonido al entrar o salir alguien de un grupo de voz.

Servidor de prueba + DOS clientes reales (reusa prueba_e2e.py y prueba_canales.py). Admin y Oyente entran y salen con clics en los
botones reales; Oyente graba aparte el audio estático que no viene de Admin (el aviso) y aquí se mide: "entrar" = dos notas que
suben (mi-la), "salir" = dos notas que bajan (la-mi), "nada" = no llegó aviso.
Requisitos: servidor de prueba en marcha con otero-canales 1.1.0 y canales "Canal 1..4" en su config.  Uso: python herramientas/prueba_avisos.py"""
import json, os, shutil, subprocess, sys, time
import numpy as np
import prueba_e2e as e
import prueba_canales as pc
from prueba_e2e import log, orden, rcon, hasta, estado

e.DIR = os.path.join(e.AQUI, 'build', 'prueba-avisos')
MI, LA = 659.25, 880.0
RES = []


def anota(nombre, ok, detalle=''):
    RES.append(dict(prueba=nombre, ok=bool(ok), detalle=str(detalle))); log('%s  %s  %s' % ('OK   ' if ok else 'FALLA', nombre, detalle))


pc.anota = anota   # pc.voz() anota aquí


def nota(m):
    """Frecuencia más fuerte de un tramo (Hz)."""
    v = np.asarray(m, dtype=float) * np.hanning(len(m))
    f = np.fft.rfftfreq(len(v) * 4, 1 / e.MUESTREO)
    return float(f[np.argmax(np.abs(np.fft.rfft(v, len(v) * 4)))])


def oido(etiqueta):
    m = e.leer_raw(etiqueta, 'aviso')
    if not m or np.sqrt(np.mean(np.square(np.asarray(m, dtype=float)))) < 200:
        return 'nada', {}
    x = np.asarray(m, dtype=float); ini = int(np.argmax(np.abs(x) > 1000))
    a, b = nota(x[ini + 480:ini + 5280]), nota(x[ini + 8640:ini + 18000])   # 10-110 ms y 180-375 ms desde que empieza a sonar
    dur = round(len(m) / e.MUESTREO, 2); pico = int(np.max(np.abs(x)))
    cerca = lambda f, g: abs(f - g) < 25
    tipo = 'entrar' if cerca(a, MI) and cerca(b, LA) else 'salir' if cerca(a, LA) and cerca(b, MI) else 'raro'
    return tipo, dict(notas='%.0f->%.0f Hz' % (a, b), segundos=dur, pico=pico)


def paso(etiqueta, nombre, esperado, accion):
    """Etiqueta la grabación, hace la acción con clics reales y revisa el aviso que oyó Oyente (uno solo: medio segundo)."""
    e.fase(etiqueta, 'silencio'); time.sleep(1); accion(); time.sleep(2.5)
    tipo, info = oido(etiqueta)
    if tipo != 'nada':
        e.a_wav(etiqueta, 'aviso')
    anota(nombre, tipo == esperado and (tipo == 'nada' or info['segundos'] <= 0.65), '%s %s' % (tipo, info))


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
            log('Lanzando ' + rol); procesos.append(pc.lanzar(rol)); hasta(lambda: 'voz conectada=true' in estado(rol), 600, rol + ' conectado a la voz')
        rcon('op Admin'); rcon('gamemode creative @a'); rcon('tp Admin 0 -60 0'); rcon('tp Oyente 5000 -60 5000'); time.sleep(5)
        paso('a', 'Admin entra a un grupo y Oyente está afuera: Oyente no oye aviso', 'nada', lambda: pc.entrar('admin', 0))
        paso('b', 'Oyente entra al grupo de Admin: oye el aviso de entrar', 'entrar', lambda: pc.entrar('oyente', 0))
        pc.voz('v', 'La voz del grupo sigue funcionando', pc.LEJOS, True, False)
        anota('Mientras hablan no suena ningún aviso', oido('v')[0] == 'nada', oido('v'))
        rcon('execute in minecraft:the_nether run tp Oyente 0 70 0')
        paso('c', 'Admin se sale (Oyente en el Nether): Oyente oye el aviso de salir', 'salir', lambda: pc.salirse('admin'))
        paso('d', 'Admin vuelve a entrar: Oyente oye el aviso de entrar', 'entrar', lambda: pc.entrar('admin', 0))
        rcon('execute in minecraft:overworld run tp Oyente 5000 -60 5000')
        paso('e', 'Admin se sale otra vez: aviso de salir', 'salir', lambda: pc.salirse('admin'))
        paso('f', 'Admin entra a OTRO grupo: Oyente no oye nada', 'nada', lambda: pc.entrar('admin', 1))
        paso('g', 'Admin sale de ese otro grupo: Oyente no oye nada', 'nada', lambda: pc.salirse('admin'))
        paso('h', 'Admin entra al grupo de Oyente: aviso de entrar', 'entrar', lambda: pc.entrar('admin', 0))
        paso('i', 'Admin se desconecta estando en el grupo: aviso de salir', 'salir', lambda: rcon('kick Admin'))
        paso('j', 'Oyente se sale (queda solo): oye su propio aviso de salir', 'salir', lambda: pc.salirse('oyente'))
        paso('k', 'Oyente entra solo a un grupo vacío: oye su propio aviso de entrar', 'entrar', lambda: pc.entrar('oyente', 3))
        paso('l', 'Oyente se sale: aviso de salir', 'salir', lambda: pc.salirse('oyente'))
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
        json.dump(RES, open(os.path.join(e.DIR, 'resultados.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log('RESULTADO: %d/%d' % (sum(r['ok'] for r in RES), len(RES)))
    return 0 if all(r['ok'] for r in RES) else 1


if __name__ == '__main__':
    sys.exit(main())
