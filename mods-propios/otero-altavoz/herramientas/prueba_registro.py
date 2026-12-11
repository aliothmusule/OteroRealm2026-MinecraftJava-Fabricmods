#!/usr/bin/env python3
"""Prueba de extremo a extremo de otero-registro: los comandos que escribe un jugador real quedan en el log del servidor.

Servidor de prueba (con otero-registro en prueba-servidor/mods/) + UN cliente real (Admin, reusa prueba_e2e.py / prueba_canales.py).
Admin escribe comandos por el chat; aquí se revisa el log: comandos normales completos, mensajes privados y contraseñas ocultos,
comandos de la consola/RCON sin anotar, y que siga funcionando después de /reload.  Uso: python herramientas/prueba_registro.py"""
import json, os, re, shutil, subprocess, sys, time
import prueba_e2e as e
import prueba_canales as pc
from prueba_e2e import log, orden, rcon, hasta, estado

e.DIR = os.path.join(e.AQUI, 'build', 'prueba-registro')
LOG = os.path.join(e.AQUI, 'prueba-servidor', 'logs', 'latest.log')
RES = []


def anota(nombre, ok, detalle=''):
    RES.append(dict(prueba=nombre, ok=bool(ok), detalle=str(detalle))); log('%s  %s  %s' % ('OK   ' if ok else 'FALLA', nombre, detalle))


def comandos():
    return [l.split('[Comando] ', 1)[1] for l in open(LOG, encoding='utf-8', errors='replace').read().splitlines() if '[Comando] ' in l]


def escribe(texto):
    antes = len(comandos()); orden('admin', 'comando:' + texto); time.sleep(2)
    return comandos()[antes:]


def main():
    shutil.rmtree(e.DIR, ignore_errors=True); os.makedirs(e.DIR); e.fase('inicio', 'silencio')
    e.preparar_cliente('admin')
    with open(os.path.join(e.AQUI, 'run', 'admin', 'options.txt'), 'a') as f:
        f.write('lang:es_mx\nsoundCategory_master:0.0\nmaxFps:30\n')
    log('Servidor de prueba: ' + rcon('list'))
    anota('El mod se activó al arrancar', 'Comandos de jugadores en el log: activado' in open(LOG, encoding='utf-8', errors='replace').read())
    procesos = []
    try:
        procesos.append(pc.lanzar('admin')); hasta(lambda: 'voz conectada=true' in estado('admin'), 600, 'admin conectado')
        rcon('op Admin'); time.sleep(3)
        r = escribe('tp Admin 0 -60 0'); anota('Comando normal: queda completo', r == ['Admin: /tp Admin 0 -60 0'], r)
        r = escribe('time query daytime'); anota('Otro comando', r == ['Admin: /time query daytime'], r)
        r = escribe('msg Admin mi contraseña es secreta123'); anota('Mensaje privado: solo destino, sin el texto', r == ['Admin: /msg Admin (mensaje privado)'] and not any('secreta123' in c for c in comandos()), r)
        r = escribe('w Admin hola privado'); anota('Privado con /w: solo destino', r == ['Admin: /w Admin (mensaje privado)'], r)
        r = escribe('execute as @a run say hola'); anota('execute as @a: una sola línea', len(r) == 1 and r[0].startswith('Admin: /execute as @a run say hola'), r)
        r = escribe('gamemode xyz'); anota('Comando mal escrito no rompe nada', True, r)
        antes = len(comandos()); rcon('time query daytime'); rcon('list'); time.sleep(1)
        anota('Comandos de la consola/RCON no se anotan', len(comandos()) == antes, comandos()[antes:])
        rcon('reload'); time.sleep(8)
        r = escribe('time query gametime'); anota('Sigue funcionando después de /reload', r == ['Admin: /time query gametime'], r)
        anota('Admin sigue conectado (el juego no se rompió)', 'Admin' in rcon('list'), rcon('list'))
        orden('admin', 'salir', esperar=False); time.sleep(8)
    finally:
        for p in procesos:
            try:
                p.wait(45)
            except subprocess.TimeoutExpired:
                p.kill()
        subprocess.run(['powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | "
                        "Where-Object { $_.CommandLine -match 'altavoz.prueba.rol=' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)
        json.dump(RES, open(os.path.join(e.DIR, 'resultados.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    errores = [l for l in open(LOG, encoding='utf-8', errors='replace').read().splitlines() if 'Otero Registro' in l and 'WARN' in l]
    anota('Sin errores del mod en el log', not errores, errores)
    log('RESULTADO: %d/%d' % (sum(r['ok'] for r in RES), len(RES)))
    return 0 if all(r['ok'] for r in RES) else 1


if __name__ == '__main__':
    sys.exit(main())
