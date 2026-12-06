#!/usr/bin/env python3
"""Pruebas de los respaldos inteligentes: decision por actividad, incrementales, restauracion fiel y retencion.
Trabaja sobre un mundo FALSO en una carpeta temporal. Uso: python probar_respaldos.py"""
import os, shutil, sys, tempfile, time, json, hashlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'servidor', 'scripts'))
import respaldos as R

fallos = 0


def check(n, c, extra=''):
    global fallos
    fallos += 0 if c else 1
    print('OK    ' if c else 'FALLA ', n, '' if c else '-> %s' % extra)


# ---------- decision ----------
cfg = dict(R.CONFIG_BASE)
now = 1_000_000.0
est = lambda **k: dict(dict(ultimo=now - 3600, actividad_min=0, se_vacio=None, pospuesto_desde=None), **k)
check('sin cambios -> no respalda', R.decidir(est(actividad_min=100), cfg, now, 3, False, 10, 8)[0] is False)
check('muy pronto -> no respalda', R.decidir(est(ultimo=now - 600, actividad_min=100), cfg, now, 3, True, 10, 8)[0] is False)
h, r = R.decidir(est(actividad_min=25), cfg, now, 3, True, 10, 8)
check('actividad alta + cambios -> respalda', h and 'actividad' in r, r)
check('poca actividad -> espera', R.decidir(est(actividad_min=5), cfg, now, 2, True, 10, 8)[0] is False)
h, r = R.decidir(est(actividad_min=6, se_vacio=now - 200), cfg, now, 0, True, 10, 8)
check('se vacio despues de jugar -> respalda', h and 'vacio' in r, r)
check('se vacio hace 30 s -> espera', R.decidir(est(actividad_min=6, se_vacio=now - 30), cfg, now, 0, True, 10, 8)[0] is False)
h, r = R.decidir(est(ultimo=now - 7 * 3600), cfg, now, 0, True, 10, 8)
check('7 h con cambios -> respalda aunque nadie juegue', h and 'h con cambios' in r, r)
h, r = R.decidir(est(actividad_min=50), cfg, now, 3, True, 900, 8)
check('PC con lag -> pospone', (not h) and 'pospuesto' in r, r)
h, r = R.decidir(est(actividad_min=50, pospuesto_desde=now - 3 * 3600), cfg, now, 3, True, 900, 8)
check('pospuesto mas de 2 h -> lo hace igual', h, r)
check('automatico apagado -> nunca', R.decidir(est(actividad_min=100), dict(cfg, auto=False), now, 3, True, 1, 8)[0] is False)

# ---------- mundo falso, incrementales y restauracion ----------
T = os.path.join(tempfile.gettempdir(), 'otero_prueba_resp')
shutil.rmtree(T, ignore_errors=True)
W = os.path.join(T, 'MundoPrueba')
os.makedirs(os.path.join(W, 'region'))
os.makedirs(os.path.join(T, 'monitor'))
escribir = lambda p, b: open(os.path.join(W, p), 'wb').write(b)
leer = lambda p: open(os.path.join(W, p), 'rb').read()
escribir('level.dat', b'nivel-v1'); escribir('region/r.0.0.mca', os.urandom(40000)); escribir('region/r.1.0.mca', os.urandom(30000)); escribir('stats.json', b'{"a":1}')
r1 = R.trabajo(T, 'MundoPrueba', 'prueba 1')
check('primer respaldo es completo con 4 archivos', r1['tipo'] == 'completo' and r1['archivos'] == 4, r1)
snap1 = {p: hashlib.md5(leer(p)).hexdigest() for p in ['level.dat', 'region/r.0.0.mca', 'region/r.1.0.mca', 'stats.json']}
time.sleep(1.1)
escribir('region/r.0.0.mca', os.urandom(41000)); escribir('nuevo.txt', b'hola')
r2 = R.trabajo(T, 'MundoPrueba', 'prueba 2')
check('segundo es incremental solo con los 2 que cambiaron', r2['tipo'] == 'incremental' and r2['archivos'] == 2 and r2['base'] == r1['id'], r2)
check('el incremental pesa mucho menos que el completo', r2['bytes'] < r1['bytes'] * 0.8, (r2['bytes'], r1['bytes']))
snap2 = {p: hashlib.md5(leer(p)).hexdigest() for p in ['level.dat', 'region/r.0.0.mca', 'region/r.1.0.mca', 'stats.json', 'nuevo.txt']}
time.sleep(1.1)
os.remove(os.path.join(W, 'stats.json')); escribir('level.dat', b'nivel-v2')
r3 = R.trabajo(T, 'MundoPrueba', 'prueba 3')
check('tercero registra el archivo borrado', r3['tipo'] == 'incremental' and r3['borrados'] == 1, r3)
check('hay_cambios detecta modificaciones', R.hay_cambios(T, 'MundoPrueba', r3['ts'] - 5) is True)
check('hay_cambios sin cambios = False', R.hay_cambios(T, 'MundoPrueba', time.time() + 5) is False)

def hashes(base, nombres):
    return {p: (hashlib.md5(open(os.path.join(base, p), 'rb').read()).hexdigest() if os.path.exists(os.path.join(base, p)) else None) for p in nombres}
nombres = ['level.dat', 'region/r.0.0.mca', 'region/r.1.0.mca', 'stats.json', 'nuevo.txt']
out1 = R.restaurar(T, r1['id'], os.path.join(T, 'rest1'))
check('restaurar punto 1 = estado original', hashes(out1, nombres[:4]) == snap1, hashes(out1, nombres[:4]))
check('en el punto 1 aun no existe nuevo.txt', not os.path.exists(os.path.join(out1, 'nuevo.txt')))
out2 = R.restaurar(T, r2['id'], os.path.join(T, 'rest2'))
check('restaurar punto 2 = estado 2', hashes(out2, nombres) == snap2)
out3 = R.restaurar(T, r3['id'], os.path.join(T, 'rest3'))
actual = hashes(W, nombres)
check('restaurar punto 3 = mundo actual (con el borrado)', hashes(out3, nombres) == actual and not os.path.exists(os.path.join(out3, 'stats.json')))
try:
    R.restaurar(T, r1['id'], os.path.join(T, 'rest1')); check('no pisa una carpeta existente', False)
except ValueError:
    check('no pisa una carpeta existente', True)

# ---------- retencion por cadenas ----------
idx = R.listar(T)
for r in idx:   # envejecer la cadena 1 y crear una segunda
    r['ts'] -= 30 * 86400
json.dump(idx, open(os.path.join(T, 'respaldos', 'indice.json'), 'w'))
time.sleep(1.1); escribir('region/r.1.0.mca', os.urandom(31000))
r4 = R.trabajo(T, 'MundoPrueba', 'prueba 4', forzar_completo=True)
ids = {r['id'] for r in R.listar(T)}
check('cadena vieja (30 dias) se elimina completa y la nueva se queda', ids == {r4['id']} and len(os.listdir(os.path.join(T, 'respaldos'))) >= 1, ids)
cfg2 = dict(R.CONFIG_BASE, max_gb=0.00001)
R.podar(T, cfg2)
check('la ultima cadena nunca se borra aunque pase el tope de espacio', {r['id'] for r in R.listar(T)} == {r4['id']})

shutil.rmtree(T, ignore_errors=True)
print('\nRESULTADO:', 'todo bien' if not fallos else '%d fallo(s)' % fallos)
sys.exit(1 if fallos else 0)
