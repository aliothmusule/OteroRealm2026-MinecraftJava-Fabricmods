#!/usr/bin/env python3
"""Prueba del modo servidor (servidor/scripts/energia.py) sin apagar nada: reloj, sesiones de Windows y apagado simulados.
Uso: python herramientas/probar_energia.py"""
import datetime as dt, os, shutil, sys, tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'servidor', 'scripts'))
import energia   # noqa: E402

ok_total = fallos = 0


def check(nombre, cond, extra=''):
    global ok_total, fallos
    ok_total += 1
    fallos += 0 if cond else 1
    print(('OK    ' if cond else 'FALLA '), nombre, '' if cond else '-> ' + str(extra), flush=True)


class Temporizador:
    """Reemplaza a threading.Timer: se dispara a mano con disparar()."""
    def __init__(self, fn):
        self.fn, self.cancelado = fn, False

    def cancel(self):
        self.cancelado = True

    def disparar(self):
        return None if self.cancelado else self.fn()


QUSER = ''' USERNAME              SESSIONNAME        ID  STATE   IDLE TIME  LOGON TIME
>aliot                 console             1  Active      %s   8/12/2026 18:33
 otro                                      2  Disc        none   8/12/2026 10:00
'''


def main():
    t = os.path.join(tempfile.gettempdir(), 'otero_prueba_energia')
    shutil.rmtree(t, ignore_errors=True)
    os.makedirs(os.path.join(t, 'monitor'))
    est = dict(arriba=False, java=False, resp=False, idle='none', uptime=600, apagados=[], tareas=[], cancel=0,
               avisos=[], suspendida=0, timers=[], despierta=[])
    ctx = dict(raiz=t, arriba=lambda: est['arriba'], java_vivo=lambda: est['java'], respaldando=lambda: est['resp'],
               auditar=lambda x: None, evento=lambda n, x: None, quser=lambda: QUSER % est['idle'],
               uptime_min=lambda: est['uptime'], apagar=lambda s, m: est['apagados'].append((s, m)),
               cancelar=lambda: est.__setitem__('cancel', est['cancel'] + 1) or True,
               correr_tarea=lambda n: est['tareas'].append(n) or 'BIOS en sincronizacion',
               avisar=lambda m: est['avisos'].append(m), suspender=lambda: est.__setitem__('suspendida', est['suspendida'] + 1),
               temporizador=lambda seg, fn: est['timers'].append(Temporizador(fn)) or est['timers'][-1],
               despierta=lambda v: est['despierta'].append(v))
    e = energia.Energia(ctx)
    D = lambda h, m, dia=9: dt.datetime(2026, 12, dia, h, m)

    # ---- lectura de quser ----
    check('quser: sesión activa sin inactividad', energia.sesiones_activas(QUSER % 'none') == [('aliot', 0)])
    check('quser: formatos de inactividad', [energia.minutos_inactivo(x) for x in ('.', '5', '1:05', '2+03:00', 'ninguno')] == [0, 5, 65, 3060, 0])
    check('quser: español "Activo"', energia.sesiones_activas(' USUARIO SESION ID ESTADO\n>aliot console 1 Activo 12 8/12/2026 18:33\n') == [('aliot', 12)])
    check('quser: sesiones desconectadas no cuentan', all(u != 'otro' for u, _ in energia.sesiones_activas(QUSER % '45')))

    # ---- candado desactivado: nunca apaga ----
    check('por defecto el candado está desactivado', e.leer()['activo'] is False)
    check('desactivado: no apaga aunque sea la hora', e.revisar(D(3, 0)) is False and not est['apagados'])

    # ---- activar ----
    check('por defecto suspende (no apaga)', e.leer()['accion'] == 'suspender')
    cfg, sync = e.guardar(dict(activo=True, accion='apagar', apagar='02:45', encender='18:40', dias=[0, 1, 2, 3, 4, 5, 6]))
    check('activar guarda y pide sincronizar el BIOS', cfg['activo'] and est['tareas'] == [energia.TAREA_SYNC], (cfg, est['tareas']))
    try:
        e.guardar(dict(apagar='25:00')); check('rechaza horas inválidas', False)
    except ValueError:
        check('rechaza horas inválidas', True)

    check('antes de la hora: no apaga', e.revisar(D(1, 30)) is False)
    check('fuera de la ventana (8:00): no apaga', e.revisar(D(8, 0)) is False and 'Fuera' in e.espera, e.espera)
    est['arriba'] = True
    check('servidor encendido: espera', e.revisar(D(2, 50)) is False and 'servidor' in e.espera, e.espera)
    est['arriba'] = False; est['resp'] = True
    check('respaldo en curso: espera', e.revisar(D(2, 51)) is False and 'respaldo' in e.espera, e.espera)
    est['resp'] = False; est['idle'] = '5'
    check('alguien usa la PC (5 min inactiva): espera', e.revisar(D(2, 52)) is False and 'usando' in e.espera, e.espera)
    est['idle'] = '45'; est['uptime'] = 10
    check('recién encendida (10 min): espera', e.revisar(D(2, 53)) is False and 'encendió' in e.espera, e.espera)
    est['uptime'] = 600
    check('todo listo: apaga con aviso', e.revisar(D(2, 54)) is True and est['apagados'] and est['apagados'][0][0] == energia.AVISO_S, est['apagados'])
    check('el aviso dice a qué hora vuelve', '18:40' in est['apagados'][0][1])
    check('solo una vez por noche', e.revisar(D(2, 56)) is False and len(est['apagados']) == 1)
    check('cancelar', e.cancelar().startswith('Cancelado') and est['cancel'] == 1 and e.apagado_en is None)
    check('tras cancelar no reintenta esa noche', e.revisar(D(3, 30)) is False and len(est['apagados']) == 1)
    check('la noche siguiente vuelve a apagar', e.revisar(D(2, 50, dia=10)) is True and len(est['apagados']) == 2)

    # ---- ventana que cruza la medianoche ----
    e2 = energia.Energia(dict(ctx, raiz=t))
    e2.guardar(dict(apagar='23:30'))
    check('apagar 23:30: a la 01:00 sigue en ventana', e2.revisar(D(1, 0, dia=11)) is True)

    # ---- suspender (por defecto): aviso, segunda comprobación al terminar y cancelación ----
    e3 = energia.Energia(dict(ctx, raiz=t))
    e3.guardar(dict(accion='suspender', apagar='02:45'))
    apagados_antes = len(est['apagados'])
    check('suspender: avisa y programa la suspensión', e3.revisar(D(2, 50, dia=13)) is True and est['avisos'] and len(est['timers']) == 1, est['avisos'])
    check('suspender: no apaga', len(est['apagados']) == apagados_antes)
    check('suspender: el aviso dice a qué hora vuelve', '18:40' in est['avisos'][-1] and 'suspende' in est['avisos'][-1])
    check('suspender: al terminar el aviso se suspende', est['timers'][-1].disparar() is True and est['suspendida'] == 1)
    e3.revisar(D(2, 50, dia=14)); est['arriba'] = True
    check('suspender: si encienden el servidor durante el aviso, se anula', est['timers'][-1].disparar() is False and est['suspendida'] == 1)
    est['arriba'] = False
    e3.revisar(D(2, 50, dia=15))
    check('suspender: cancelar desde el panel', e3.cancelar().startswith('Cancelado') and est['timers'][-1].cancelado and est['suspendida'] == 1)
    try:
        e3.guardar(dict(accion='hibernar')); check('rechaza acciones inválidas', False)
    except ValueError:
        check('rechaza acciones inválidas', True)
    e3.mantener_despierta(True); e3.mantener_despierta(True); e3.mantener_despierta(False)
    check('mantener despierta: solo cambia cuando cambia el servidor', est['despierta'] == [True, False], est['despierta'])

    # ---- desactivar ----
    e.guardar(dict(activo=False))
    check('desactivar: deja de apagar', e.revisar(D(2, 50, dia=12)) is False and e.espera == '')
    r = e.resumen(D(12, 0))
    check('resumen sin próximo apagado al desactivar', r['proximo_apagado'] is None and r['activo'] is False, r)

    print('\n%d comprobaciones, %d fallos' % (ok_total, fallos))
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
