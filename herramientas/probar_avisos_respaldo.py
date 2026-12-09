#!/usr/bin/env python3
"""Prueba de los avisos en el chat del juego durante un respaldo (servidor/scripts/respaldos.py) con servidor y respaldo simulados.
Uso: python herramientas/probar_avisos_respaldo.py"""
import json, os, shutil, sys, tempfile, types

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'servidor', 'scripts'))
import respaldos   # noqa: E402

ok_total = fallos = 0


def check(nombre, cond, extra=''):
    global ok_total, fallos
    ok_total += 1
    fallos += 0 if cond else 1
    print(('OK    ' if cond else 'FALLA '), nombre, '' if cond else '-> ' + str(extra), flush=True)


def main():
    t = os.path.join(tempfile.gettempdir(), 'otero_prueba_avisos')
    shutil.rmtree(t, ignore_errors=True)
    os.makedirs(os.path.join(t, 'monitor'))
    est = dict(arriba=True, falla=False, comandos=[])
    reg = dict(id='r1', archivo='r1.zip', tipo='incremental', base='c1', ts=1, bytes=1048576, archivos=3, motivo='prueba')

    def trabajo_falso(cmd, **kw):            # el proceso hijo que hace el .zip
        if est['falla']:
            return types.SimpleNamespace(returncode=1, stdout='', stderr='disco lleno')
        return types.SimpleNamespace(returncode=0, stdout=json.dumps(reg) + '\n', stderr='')
    respaldos.subprocess.run = trabajo_falso
    respaldos.time.sleep = lambda s: None
    r = respaldos.Respaldos(dict(raiz=t, mundo=lambda: 'Mundo', rcon=lambda c: est['comandos'].append(c), arriba=lambda: est['arriba'],
                                 auditar=lambda x: None, pc=lambda: (0, 8), python='python'))
    chat = lambda: [c for c in est['comandos'] if c.startswith('tellraw')]

    r._hacer('prueba', False)
    c = chat()
    check('avisa al empezar y al terminar', len(c) == 2 and 'Guardando una copia' in c[0] and 'Copia del mundo lista' in c[1], c)
    check('el aviso dice que puede haber un tirón', 'tirón' in c[0])
    orden = est['comandos']
    check('avisa antes de pausar el guardado del mundo', orden.index(c[0]) < orden.index('save-off'), orden)
    check('el aviso es JSON válido para tellraw', json.loads(c[0].split(' ', 2)[2])[1]['text'] == '[Respaldo] ')

    est['comandos'].clear(); est['falla'] = True
    r._hacer('prueba', False)
    c = chat()
    check('si falla, no dice "lista" (solo el aviso de inicio)', len(c) == 1 and 'Guardando' in c[0], c)
    check('si falla, reactiva el guardado del mundo', 'save-on' in est['comandos'])

    est['comandos'].clear(); est['falla'] = False; est['arriba'] = False
    r._hacer('prueba', False)
    check('con el servidor apagado no manda nada al chat', chat() == [], est['comandos'])

    est['arriba'] = True; est['comandos'].clear()
    r.set_cfg(dict(avisar=False))
    r._hacer('prueba', False)
    check('con los avisos desactivados no manda nada al chat', chat() == [] and 'save-off' in est['comandos'], est['comandos'])
    print('\n%d comprobaciones, %d fallos' % (ok_total, fallos))
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
