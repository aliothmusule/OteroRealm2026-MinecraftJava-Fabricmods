#!/usr/bin/env python3
"""Enciende el servidor REAL desde el panel, espera 'Done', busca errores de los mods indicados en el registro y lo vuelve a apagar.
Uso: python prueba_arranque.py [palabra1 palabra2 ...]   (palabras a buscar en lineas ERROR/Exception, ej: naturalist mythic)
Requiere el panel corriendo y el servidor apagado y NADIE jugando."""
import json, re, sys, time, urllib.request

PANEL = 'http://127.0.0.1:8765'
claves = [c.lower() for c in sys.argv[1:]] or ['naturalist', 'mythic', 'immersive_aircraft', 'alloy']
TOK = re.search(r'name="token" content="([^"]+)"', urllib.request.urlopen(PANEL + '/').read().decode()).group(1)


def api(path, body=None):
    r = urllib.request.Request(PANEL + path, json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json', 'X-Token': TOK})
    try:
        return json.loads(urllib.request.urlopen(r, timeout=30).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


fase = lambda: api('/api/estado')['fase']
if fase() == 'encendido':
    print('el servidor ya estaba encendido; no lo toco'); sys.exit(2)
print('encender ->', api('/api/poder', {'accion': 'iniciar'}).get('salida'))
t0 = time.time()
while fase() != 'encendido':
    if time.time() - t0 > 720:
        print('FALLA: no arranco en 12 min'); sys.exit(1)
    time.sleep(3)
print('OK encendido en %.0f s' % (time.time() - t0), flush=True)
time.sleep(5)
lineas = api('/api/log?n=500&f=')['lineas'] if False else open('servidor/logs/latest.log', encoding='utf-8', errors='replace').read().splitlines()
malas = [l for l in lineas if re.search(r'/ERROR]|Exception|Caused by', l) and 'valid types are' not in l and any(c in l.lower() for c in claves)]
print('errores relacionados con %s: %d' % (claves, len(malas)))
for l in malas[:12]:
    print('  ', l[:200])
cargados = [c for c in claves if any(c in l.lower() for l in lineas)]
print('mods mencionados en el registro de arranque:', cargados)
print('apagando…', api('/api/poder', {'accion': 'apagar', 'segundos': 0, 'motivo': 'fin de prueba'}).get('salida'))
while fase() not in ('apagado', 'cerrado'):
    time.sleep(3)
print('RESULTADO:', 'sin errores de esos mods' if not malas else 'revisar errores')
