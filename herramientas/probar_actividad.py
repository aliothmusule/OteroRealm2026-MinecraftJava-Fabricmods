#!/usr/bin/env python3
"""Prueba del registro de actividad de jugadores (servidor/scripts/actividad.py) sin servidor real:
simula 'list', 'data get entity' por RCON y líneas del registro, con el reloj controlado por la prueba.
Uso: python herramientas/probar_actividad.py [--demo]   (--demo deja una base con datos de ejemplo en %TEMP%/otero_actividad_demo)"""
import json, os, shutil, sys, tempfile, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'servidor', 'scripts'))
import actividad   # noqa: E402
import datos       # noqa: E402

ok_total = fallos = 0


def check(nombre, cond, extra=''):
    global ok_total, fallos
    ok_total += 1
    fallos += 0 if cond else 1
    print(('OK    ' if cond else 'FALLA '), nombre, '' if cond else '-> ' + str(extra), flush=True)


class FakeRcon:
    """Responde como Minecraft 1.20.1 a 'data get entity <n> Pos|Rotation|Dimension'."""
    def __init__(self):
        self.pos, self.rot, self.dim = {}, {}, {}

    def __call__(self, cmd):
        p = cmd.split()
        if p[:3] == ['data', 'get', 'entity']:
            n, ruta = p[3], p[4]
            if n not in self.pos:
                return 'No entity was found', 1
            if ruta == 'Pos':
                return '%s has the following entity data: [%sd, %sd, %sd]' % ((n,) + tuple(self.pos[n])), 1
            if ruta == 'Rotation':
                return '%s has the following entity data: [%sf, %sf]' % ((n,) + tuple(self.rot[n])), 1
            if ruta == 'Dimension':
                return '%s has the following entity data: "%s"' % (n, self.dim[n]), 1
        return '', 1


def main():
    demo = '--demo' in sys.argv
    carpeta = os.path.join(tempfile.gettempdir(), 'otero_actividad_demo' if demo else 'otero_actividad_prueba')
    shutil.rmtree(carpeta, ignore_errors=True)
    os.makedirs(os.path.join(carpeta, 'monitor'))
    os.makedirs(os.path.join(carpeta, 'Mundo', 'stats'))

    # UUID sin licencia: el mismo que calcula Minecraft (UUID.nameUUIDFromBytes("OfflinePlayer:Notch"))
    check('uuid offline igual al de Minecraft', actividad.uuid_offline('Notch') == 'b50ad385-829d-3141-a216-7e7d7539ba7f', actividad.uuid_offline('Notch'))

    db = datos.Datos(os.path.join(carpeta, 'monitor', 'otero.db'))
    rc = FakeRcon()
    # el reloj de la prueba arranca ayer a las 20:00 (así hay dos días de datos)
    ayer = actividad.dia_de(time.time() - 86400)
    t0 = actividad.inicio_dia(ayer) + 20 * 3600
    act = actividad.Actividad(db, carpeta, lambda: 'Mundo', rc, afk_min=5, intervalo=15)
    act.inicio = t0 - 60

    def paso(ts, nombres):
        act.muestra(ts, nombres)

    # Alex entra a las 20:00, camina 10 min, se queda quieto 12 min, vuelve a moverse 5 min y sale.
    # Steve entra a las 20:05, se mueve 20 min, escribe en el chat estando quieto, muere, logra algo y sale.
    rc.pos['Alex'], rc.rot['Alex'], rc.dim['Alex'] = [0.5, 64.0, 0.5], [0.0, 0.0], 'minecraft:overworld'
    act.linea(t0, 'Alex joined the game')
    ts = t0
    for i in range(0, 27 * 4):            # 27 min de mediciones cada 15 s
        ts = t0 + 15 * (i + 1)
        m = (ts - t0) / 60
        if m < 10 or m >= 22:
            rc.pos['Alex'] = [rc.pos['Alex'][0] + 1, 64.0, 0.5]
        nombres = ['Alex']
        if 5 <= m < 25:
            if 'Steve' not in rc.pos:
                rc.pos['Steve'], rc.rot['Steve'], rc.dim['Steve'] = [100.0, 70.0, -20.0], [90.0, 10.0], 'minecraft:the_nether'
                act.linea(ts, 'Steve joined the game')
            if m < 15:
                rc.rot['Steve'] = [rc.rot['Steve'][0] + 5, 10.0]
            elif 17 <= m < 18:
                act.linea(ts, '[Not Secure] <Steve> hola a todos')
            nombres.append('Steve')
        elif 'Steve' in rc.pos and m >= 25:
            act.linea(ts - 20, 'Steve was slain by Zombie')
            act.linea(ts - 10, 'Steve has made the advancement [We Need to Go Deeper]')
            act.linea(ts - 5, 'Steve lost connection: Disconnected')
            act.linea(ts - 5, 'Steve left the game')
            del rc.pos['Steve']
        paso(ts, nombres)
    act.linea(ts + 5, 'Alex left the game')
    paso(ts + 15, [])

    # Hoy: Alex juega 30 min seguidos a las 10:00
    hoy_ini = actividad.inicio_dia(actividad.dia_de(time.time())) + 10 * 3600
    rc.pos['Alex'] = [0.0, 64.0, 0.0]
    act.linea(hoy_ini, 'Alex joined the game')
    for i in range(120):
        rc.pos['Alex'] = [rc.pos['Alex'][0] + 1, 64.0, 0.0]
        paso(hoy_ini + 15 * (i + 1), ['Alex'])

    # estadísticas del mundo de Alex (formato de <mundo>/stats/<uuid>.json)
    json.dump({'stats': {'minecraft:custom': {'minecraft:play_time': 72000 * 3, 'minecraft:walk_one_cm': 150000, 'minecraft:sprint_one_cm': 50000,
                                             'minecraft:mob_kills': 7, 'minecraft:deaths': 1, 'minecraft:jump': 42},
                         'minecraft:mined': {'minecraft:stone': 120, 'minecraft:dirt': 30}, 'minecraft:crafted': {'minecraft:stick': 8}},
               'DataVersion': 3465}, open(os.path.join(carpeta, 'Mundo', 'stats', actividad.uuid_offline('Alex') + '.json'), 'w'))
    act.actualizar_resumen(todos=True)

    # ---------- comprobaciones ----------
    d = act.dia(ayer)
    j = {x['nombre']: x for x in d['jugadores']}
    check('ayer: dos jugadores en la línea del tiempo', set(j) == {'Alex', 'Steve'}, list(j))
    a = j['Alex']
    check('Alex: ~27 min conectado', 26.5 <= a['online_min'] <= 27.5, a['online_min'])
    # quieto de 10:00 a 22:00 -> 12 min inactivo (se corrige hacia atrás desde el último movimiento)
    check('Alex: ~12 min inactivo', 11.5 <= a['online_min'] - a['activo_min'] <= 12.5, a['online_min'] - a['activo_min'])
    check('Alex: tramos activo/inactivo/activo', [t[2] for t in a['tramos']] == [1, 0, 1], a['tramos'])
    check('Alex: una sola sesión', a['sesiones'] == 1, a['sesiones'])
    s = j['Steve']
    check('Steve: ~20 min conectado', 19.5 <= s['online_min'] <= 20.5, s['online_min'])
    # quieto desde el min 15, escribe en el chat hasta el 17:45 y sale en el 25 -> ~7 min inactivo (sin el chat serían 10)
    check('Steve: el chat cuenta como actividad (~7 min inactivo)', 6.5 <= s['online_min'] - s['activo_min'] <= 7.75, s['online_min'] - s['activo_min'])
    tipos = [e['tipo'] for e in s['eventos']]
    check('Steve: eventos entra/muerte/logro/sale', all(t in tipos for t in ('entra', 'muerte', 'logro', 'sale')), tipos)
    sale = [e for e in s['eventos'] if e['tipo'] == 'sale'][0]
    check('Steve: motivo de salida', sale['detalle'] == 'Disconnected', sale)
    check('Steve: última dimensión Nether', s['ultima']['dim'] == 'minecraft:the_nether', s['ultima'])
    check('chat no guardado en eventos', not any('hola' in e['detalle'] for e in d['eventos']))

    # releer el log al reiniciar el panel no duplica eventos
    n_antes = len(d['eventos'])
    act.linea(t0, 'Alex joined the game')
    check('sin eventos duplicados', len(act.dia(ayer)['eventos']) == n_antes)

    h = act.historial(30)
    hj = {x['nombre']: x for x in h['jugadores']}
    check('historial: 30 días terminando hoy', len(h['dias']) == 30 and h['dias'][-1] == actividad.dia_de(time.time()), h['dias'][-3:])
    check('historial: Alex jugó 2 días', hj['Alex']['dias_jugados'] == 2, hj['Alex'])
    check('historial: Alex ~57 min en total', 56 <= hj['Alex']['total_min'] <= 58, hj['Alex']['total_min'])
    check('historial: Steve 1 muerte y 1 logro', hj['Steve']['muertes'] == 1 and hj['Steve']['logros'] == 1, hj['Steve'])
    st = hj['Alex']['stats'] or {}
    check('stats del mundo: 3 h, 2 km, 150 bloques, 7 mobs', st.get('horas') == 3 and st.get('km') == 2 and st.get('minados') == 150 and st.get('mobs') == 7, st)
    check('historial: orden por última vez (Alex primero)', h['jugadores'][0]['nombre'] == 'Alex')

    db.podar()
    check('podar conserva el detalle reciente', len(act.dia(ayer)['jugadores']) == 2)
    db.cerrar()
    print('\n%d comprobaciones, %d fallos' % (ok_total, fallos))
    if demo:
        print('Base de ejemplo en', os.path.join(carpeta, 'monitor', 'otero.db'))
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
