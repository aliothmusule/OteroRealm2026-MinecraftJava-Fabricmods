#!/usr/bin/env python3
"""Prueba de los avisos de Discord (servidor/scripts/avisos_discord.py) sin publicar nada: los envíos son simulados.
Uso: python herramientas/probar_discord.py"""
import os, sys, tempfile, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'servidor', 'scripts'))
import avisos_discord   # noqa: E402
import datos            # noqa: E402

total = fallos = 0


def check(nombre, cond, extra=''):
    global total, fallos
    total += 1
    fallos += 0 if cond else 1
    print(('OK    ' if cond else 'FALLA '), nombre, '' if cond else '-> ' + str(extra), flush=True)


URL = 'https://discord.com/api/webhooks/123456/clave_de-prueba'
db = datos.Datos(os.path.join(tempfile.mkdtemp(), 'p.db'))
env, aud = [], []
conf = dict(url=URL)


def nuevo():
    return avisos_discord.Discord(db, lambda: conf['url'], aud.append, lambda u, t, x, c: (env.append((t, x)), '')[1])


def paso(abierto, fase='encendido', cuenta=None, regreso='', caida=None, ahora=1000):
    env.clear()
    d.revisar(abierto, fase, cuenta, regreso, caida, ahora)
    time.sleep(0.05)
    return list(env)


d = nuevo()
check('cerrado desde el principio no publica', paso(False, 'cerrado') == [])
r = paso(True)
check('al abrir publica una vez', len(r) == 1 and 'abierto' in r[0][0], r)
check('seguir abierto no repite', paso(True) == [])
d = nuevo()
check('reiniciar el panel no repite', paso(True) == [])
c = dict(tipo='cerrar', fin=1000 + 1500)
check('cuenta atrás lejana no publica', paso(True, 'cuenta_atras', c) == [])
r = paso(True, 'cuenta_atras', c, ahora=1905)
check('a 10 minutos del cierre avisa', len(r) == 1 and 'cierra en 10 minutos' in r[0][0], r)
check('el aviso previo no se repite', paso(True, 'cuenta_atras', c, ahora=1920) == [])
check('mientras apaga espera', paso(False, 'apagando') == [] and paso(False, 'apagando') == [] and paso(False, 'apagando') == [])
check('una sola medición abajo no basta', paso(False, 'cerrado') == [])
r = paso(False, 'cerrado', regreso='hoy a las 19:00')
check('cerrado con hora de regreso', len(r) == 1 and 'cerrado' in r[0][0] and 'hoy a las 19:00' in r[0][1], r)
check('seguir cerrado no repite', paso(False, 'cerrado') == [])
paso(True)
r = paso(True, 'cuenta_atras', dict(tipo='reiniciar', fin=1060))
check('aviso previo de reinicio, en singular', len(r) == 1 and 'reinicia en 1 minuto' in r[0][0] and 'minutos' not in r[0][0], r)
paso(False, 'arrancando')
r = paso(False, 'arrancando')
check('reinicio', len(r) == 1 and 'reiniciando' in r[0][0], r)
paso(True)
paso(False, 'arrancando', caida='10:00:00')
r = paso(False, 'arrancando', caida='10:00:00')
check('caída', len(r) == 1 and 'se cayó' in r[0][0], r)
conf['url'] = ''
check('sin webhook no publica', paso(True) == [] and paso(True) == [])
conf['url'] = URL
check('al pegar el webhook con el servidor abierto confirma', len(paso(True)) == 1 and paso(True) == [])
check('la URL no aparece en la auditoría', aud and not any('webhooks' in x or 'clave' in x for x in aud), aud)
e = avisos_discord.enviar('https://ejemplo.com/api/webhooks/1/abc', 't', 'x', 0)
check('rechaza URL ajenas sin mostrarla', e and 'ejemplo' not in e, e)
print('%d comprobaciones, %d fallos' % (total, fallos))
sys.exit(1 if fallos else 0)
