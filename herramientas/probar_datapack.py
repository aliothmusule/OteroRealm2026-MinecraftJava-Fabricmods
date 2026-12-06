#!/usr/bin/env python3
"""Comprueba si un datapack de Paxi esta activo SIN cambiar nada: 'datapack enable <id>' responde "already enabled" si ya esta activo
y "Unknown data pack" si no existe. Enciende el servidor real desde el panel y lo apaga al terminar. Uso: python probar_datapack.py Otero_sin_televisores.zip"""
import json, re, sys, time, urllib.request

PANEL = 'http://127.0.0.1:8765'
nombre = sys.argv[1] if len(sys.argv) > 1 else 'Otero_sin_televisores.zip'
TOK = re.search(r'name="token" content="([^"]+)"', urllib.request.urlopen(PANEL + '/').read().decode()).group(1)


def api(path, body=None):
    r = urllib.request.Request(PANEL + path, json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json', 'X-Token': TOK})
    try:
        return json.loads(urllib.request.urlopen(r, timeout=30).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


fase = lambda: api('/api/estado')['fase']
print('encender ->', api('/api/poder', {'accion': 'iniciar'}).get('salida'), flush=True)
t0 = time.time()
while fase() != 'encendido':
    if time.time() - t0 > 900:
        print('FALLA: no arranco'); sys.exit(1)
    time.sleep(3)
print('encendido en %.0f s' % (time.time() - t0), flush=True)
time.sleep(5)
for ident in ['paxi:' + nombre, 'paxi/' + nombre, 'file/' + nombre, nombre]:
    out = (api('/api/cmd', {'cmd': 'datapack enable "%s"' % ident}).get('salida') or '').strip()
    print('  %-42s -> %s' % (ident, out[:140]))
print('\nPacks que contienen "paxi" en la lista disponible:')
out = api('/api/cmd', {'cmd': 'datapack list available'}).get('salida') or ''
print('  ', out[:300].replace('\n', ' '))
print('\napagando…', api('/api/poder', {'accion': 'apagar', 'segundos': 0, 'motivo': 'fin de prueba'}).get('salida'))
while fase() not in ('apagado', 'cerrado'):
    time.sleep(3)
print('listo')
