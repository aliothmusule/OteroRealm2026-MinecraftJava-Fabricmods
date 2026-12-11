#!/usr/bin/env python3
"""Prueba de los avisos de horas y del límite diario de juego (servidor/scripts/limite.py) sin servidor real, con el reloj controlado por la prueba.
Uso: python herramientas/probar_limite.py"""
import json, os, sys, tempfile, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'servidor', 'scripts'))
import datos    # noqa: E402
import limite   # noqa: E402

total = fallos = 0


def check(nombre, cond, extra=''):
    global total, fallos
    total += 1
    fallos += 0 if cond else 1
    print(('OK    ' if cond else 'FALLA '), nombre, '' if cond else '-> ' + str(extra), flush=True)


db = datos.Datos(os.path.join(tempfile.mkdtemp(), 'p.db'))
cmds, aud = [], []
CFG = {'LIMITE_HORAS': '3', 'LIMITE_EXENTOS': 'Jefe', 'AVISO_HORAS': '1,2'}


def nuevo(cfg=CFG):
    return limite.Limite(db, lambda c: (cmds.append(c), ('', 1))[1], aud.append, cfg)


def ts(dia, h, m=0):
    return int(time.mktime((2026, 12, dia, h, m, 0, 0, 0, -1)))


def jugar(lim, desde, minutos, nombres=('Ana',)):
    """Mide cada 15 s; devuelve [(minuto, comando)]."""
    r = []
    for i in range(minutos * 4):
        t = desde + i * 15
        for n in nombres:
            db.con.execute('INSERT OR REPLACE INTO jugador_muestras VALUES (?,?,15,1,0,0,0,"x")', (t, n))
        cmds.clear()
        lim.revisar(t, list(nombres))
        r += [((i + 1) / 4, c) for c in cmds]
    return r


# jornada
check('jornada: 20:00 -> 06:00 de hoy', limite.inicio_jornada(ts(10, 20)) == ts(10, 6))
check('jornada: 01:00 -> 06:00 de ayer', limite.inicio_jornada(ts(11, 1)) == ts(10, 6))
check('jornada: 06:00 en punto', limite.inicio_jornada(ts(11, 6)) == ts(11, 6))

# una noche completa, cruzando la medianoche
L = nuevo()
r = jugar(L, ts(10, 22), 181)
chat = [(m, c) for m, c in r if c.startswith('tellraw')]
check('avisos en 60, 120, 170 y 179 min', [m for m, _ in chat] == [60, 120, 170, 179], chat)
check('solo se avisa al jugador', all(c.startswith('tellraw Ana ') for _, c in chat))
check('primer aviso', 'Llevas 1 hora de juego hoy' in chat[0][1], chat[0])
check('segundo aviso', 'llevas 2 horas' in chat[1][1], chat[1])
check('cuenta atrás', 'Te quedan 10 minutos' in chat[2][1] and 'Te queda 1 minuto' in chat[3][1], chat[2:])
for _, c in r:
    if c.startswith('tellraw') or ' title ' in c or ' subtitle ' in c:
        json.loads(c.split(' ', 2)[2] if c.startswith('tellraw') else c.split(' ', 3)[3])
check('JSON de los mensajes válido', True)
ex = [(m, c) for m, c in r if c.startswith('kick')]
check('expulsa a los 180 min (no a medianoche)', ex and ex[0][0] == 180, ex[:2])
check('motivo con las 3 horas', '3 horas' in ex[0][1] and 'vuelve mañana' in ex[0][1], ex[:1])
check('si vuelve a entrar, lo expulsa otra vez', len(ex) == 5, len(ex))
check('queda en la auditoría', aud and '3 horas' in aud[0], aud[:1])

# reinicio del panel: no repite avisos, sí sigue expulsando
cmds.clear(); nuevo().revisar(ts(11, 1, 30), ['Ana'])
check('tras reiniciar el panel sigue bloqueado', [c.split()[0] for c in cmds] == ['kick'], cmds)
db.con.execute('DELETE FROM jugador_muestras')
for i in range(70 * 4):
    db.con.execute('INSERT OR REPLACE INTO jugador_muestras VALUES (?,"Beto",15,1,0,0,0,"x")', (ts(10, 20) + i * 15,))
cmds.clear(); nuevo().revisar(ts(10, 21, 10), ['Beto'])
check('tras reiniciar el panel no repite avisos', cmds == [], cmds)

# avisos de 1, 3 y 5 horas sin límite
db.con.execute('DELETE FROM jugador_muestras')
r = jugar(nuevo({'LIMITE_HORAS': '0', 'AVISO_HORAS': '1,3,5', 'LIMITE_EXENTOS': 'Ana'}), ts(12, 14), 420)
chat = [(m, c) for m, c in r if c.startswith('tellraw')]
check('sin límite: avisa a 1, 3 y 5 horas, y nada más', [m for m, _ in chat] == [60, 180, 300], chat)
check('sin límite: no expulsa a nadie', not any(c.startswith('kick') for _, c in r))
check('1 hora: solo chat y sonido', [c.split()[0] for m, c in r if m == 60] == ['tellraw', 'execute'], [c for m, c in r if m == 60])
check('3 horas: subtítulo en pantalla', any('subtitle' in c and '3 horas' in c for m, c in r if m == 180))
check('5 horas: título grande', any(' title {' in c and '5 horas' in c for m, c in r if m == 300))
son = [{c.split('playsound ')[1].split()[0] for mm, c in r if mm == m and 'playsound' in c} for m in (60, 180, 300)]
check('cada aviso suena distinto', all(son) and not (son[0] & son[1] | son[1] & son[2] | son[0] & son[2]), son)
check('AVISO_HORAS con basura: se ignora', limite.leer_avisos({'AVISO_HORAS': 'x,-1,,2'}) == {7200: 'suave'})
db.con.execute('DELETE FROM jugador_muestras')

# jornada siguiente, exentos, desactivado, vuelve a medias
cmds.clear(); nuevo().revisar(ts(11, 7), ['Ana', 'Beto'])
check('jornada nueva: cuenta en cero', cmds == [], cmds)
db.con.execute('DELETE FROM jugador_muestras')
check('exento: avisa pero nunca expulsa', {c.split()[0] for _, c in jugar(nuevo(), ts(12, 19), 200, ('jefe',))} == {'tellraw', 'title', 'execute'})
check('LIMITE_HORAS=0: desactivado', jugar(nuevo({'LIMITE_HORAS': '0'}), ts(12, 19), 200) == [])
check('LIMITE_HORAS no válido: desactivado', nuevo({'LIMITE_HORAS': 'x'}).tope == 0)
check('sin configurar: desactivado', nuevo({}).tope == 0)
db.con.execute('DELETE FROM jugador_muestras')
L = nuevo(); a = jugar(L, ts(13, 19), 100); b = jugar(L, ts(13, 23), 81)
check('el tiempo se acumula entre sesiones', [m for m, c in b if c.startswith('kick')][0] == 80, b[-3:])

print('\n%d pruebas, %d fallos' % (total, fallos))
sys.exit(1 if fallos else 0)
