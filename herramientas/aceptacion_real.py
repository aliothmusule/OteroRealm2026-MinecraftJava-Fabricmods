#!/usr/bin/env python3
"""Prueba de aceptacion con el servidor REAL (Java + mods) manejado desde el panel.
Ciclo: [si esta encendido] apagar con cuenta atras -> Java debe SALIR solo -> el puerto muestra "Cerrado" -> encender -> Java responde.
Requiere el panel corriendo y NADIE jugando (apaga y enciende el servidor real)."""
import json, re, subprocess, sys, time, urllib.request

PANEL = 'http://127.0.0.1:8765'
html = urllib.request.urlopen(PANEL + '/').read().decode()
TOK = re.search(r'name="token" content="([^"]+)"', html).group(1)


def api(path, body=None):
    req = urllib.request.Request(PANEL + path, json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json', 'X-Token': TOK})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=20).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


fase = lambda: api('/api/estado')['fase']


def espera(cond, tmax, msg):
    t0 = time.time()
    while time.time() - t0 < tmax:
        if cond():
            print('OK    %s (%.0f s)' % (msg, time.time() - t0), flush=True)
            return True
        time.sleep(2)
    print('FALLA %s (fase=%s)' % (msg, fase()), flush=True)
    return False


def sonda():
    return subprocess.run([sys.executable, '-I', 'herramientas/probar_servidor.py', '127.0.0.1', '25565', 'PruebaOtero'], capture_output=True, text=True, encoding='utf-8').stdout


def java_vivo():
    ps = "(Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | Where-Object { $_.CommandLine -like '*fabric-server-launch*' } | Measure-Object).Count"
    return int(subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True).stdout.strip() or 0) > 0


ok = True
print('fase inicial:', fase())
if fase() == 'encendido':
    jug = api('/api/estado')
    r = api('/api/poder', {'accion': 'apagar', 'segundos': 10, 'motivo': 'Prueba de aceptacion'})
    print('apagar ->', r)
    ok &= espera(lambda: fase() in ('apagando', 'cuenta_atras'), 20, 'cuenta atras / apagando')
    ok &= espera(lambda: fase() in ('apagado', 'cerrado'), 240, 'servidor apagado')
    ok &= espera(lambda: not java_vivo(), 120, 'el proceso Java SALIO (sin quedar colgado)')
    ok &= espera(lambda: 'version=Cerrado' in sonda(), 60, 'el puerto muestra el aviso Cerrado')
print('--- encendiendo desde el panel')
print('iniciar ->', api('/api/poder', {'accion': 'iniciar'}))
ok &= espera(lambda: fase() == 'arrancando', 20, 'fase arrancando')
ok &= espera(lambda: fase() == 'encendido', 600, 'servidor real encendido')
m = sonda()
real = 'PING ok' in m and 'version=Cerrado' not in m and 'icono=si' in m
print('OK   ' if real else 'FALLA', 'el puerto lo atiende Java (no el aviso Cerrado)')
ok &= real
ok &= espera(lambda: api('/api/estado').get('cerrado_activo') is False, 10, 'mini-servidor Cerrado detenido')
print('\nRESULTADO:', 'TODO BIEN' if ok else 'HAY FALLOS')
sys.exit(0 if ok else 1)
