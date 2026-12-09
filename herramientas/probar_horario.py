#!/usr/bin/env python3
"""Pruebas unitarias del calculo de horario (estado_deseado) del panel. Uso: python probar_horario.py"""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'servidor', 'scripts'))
import control as C

fallos = 0


def check(nombre, cond, extra=''):
    global fallos
    print(('OK   ' if cond else 'FALLA'), nombre, extra if not cond else '')
    fallos += 0 if cond else 1


def H(**kw):
    h = json.loads(json.dumps(C.HORARIO_BASE))
    h.update(kw)
    return h


def sem(**dias):  # dias: lun=[..] ... ; los no indicados quedan cerrados
    nombres = ['lun', 'mar', 'mie', 'jue', 'vie', 'sab', 'dom']
    return {str(i): dias.get(n, []) for i, n in enumerate(nombres)}


T = lambda y, m, d, hh=0, mm=0: dt.datetime(y, m, d, hh, mm)
mie = T(2026, 12, 9)
assert mie.weekday() == 2, 'el 9 dic 2026 debe ser miercoles'

# 1) por defecto abierto siempre
r = C.estado_deseado(mie.replace(hour=12), H())
check('abierto 24/7 por defecto', r['abierto'] and r['hasta'] is None)

# 2) L-V 16:00-23:00
h = H(semanal=sem(**{d: [['16:00', '23:00']] for d in ['lun', 'mar', 'mie', 'jue', 'vie']}))
r = C.estado_deseado(T(2026, 12, 9, 15, 0), h)
check('mie 15:00 cerrado hasta 16:00', (not r['abierto']) and r['hasta'] == T(2026, 12, 9, 16, 0), r)
r = C.estado_deseado(T(2026, 12, 9, 17, 0), h)
check('mie 17:00 abierto hasta 23:00', r['abierto'] and r['hasta'] == T(2026, 12, 9, 23, 0), r)
r = C.estado_deseado(T(2026, 12, 11, 23, 30), h)  # viernes noche
check('vie 23:30 cerrado hasta lunes 16:00', (not r['abierto']) and r['hasta'] == T(2026, 12, 14, 16, 0), r)

# 3) cruce de medianoche (vie 22-24 + sab 00-02)
h = H(semanal=sem(vie=[['22:00', '24:00']], sab=[['00:00', '02:00']]))
r = C.estado_deseado(T(2026, 12, 11, 23, 0), h)
check('cruce de medianoche: abierto hasta sab 02:00', r['abierto'] and r['hasta'] == T(2026, 12, 12, 2, 0), r)

# 4) cierre puntual jue 22:00 -> sab 16:00 sobre semana completa
h = H(cierres=[dict(id='a', desde='2026-12-10T22:00', hasta='2026-12-12T16:00', motivo='Mantenimiento')])
r = C.estado_deseado(T(2026, 12, 10, 21, 0), h)
check('antes del cierre: abierto hasta jue 22:00', r['abierto'] and r['hasta'] == T(2026, 12, 10, 22, 0), r)
r = C.estado_deseado(T(2026, 12, 11, 12, 0), h)
check('durante el cierre: cerrado hasta sab 16:00 con motivo', (not r['abierto']) and r['hasta'] == T(2026, 12, 12, 16, 0) and r['motivo'] == 'Mantenimiento', r)
r = C.estado_deseado(T(2026, 12, 12, 16, 0), h)
check('termina el cierre: abierto otra vez', r['abierto'], r)

# 5) sin horario semanal, solo cierres
h = H(semanal_activo=False, cierres=[dict(id='b', desde='2026-12-09T20:00', hasta='2026-12-09T22:00', motivo='')])
r = C.estado_deseado(T(2026, 12, 9, 21, 0), h)
check('solo cierres: cerrado, motivo por defecto', (not r['abierto']) and r['hasta'] == T(2026, 12, 9, 22, 0) and r['motivo'] == 'Cerrado temporalmente', r)

# 6) cierres encadenados
h = H(cierres=[dict(id='c', desde='2026-12-09T10:00', hasta='2026-12-09T12:00', motivo='x'), dict(id='d', desde='2026-12-09T12:00', hasta='2026-12-09T14:00', motivo='y')])
r = C.estado_deseado(T(2026, 12, 9, 11, 0), h)
check('cierres contiguos se unen: abre a las 14:00', (not r['abierto']) and r['hasta'] == T(2026, 12, 9, 14, 0), r)

# 7) textos
check('duracion 10 min', C.texto_duracion(600) == '10 minutos')
check('duracion 1 minuto', C.texto_duracion(60) == '1 minuto')
check('duracion 3 s', C.texto_duracion(3) == '3 segundos')
check('duracion 2 h', C.texto_duracion(7200) == '2 horas')
check('regreso hoy', C.texto_regreso(T(2026, 12, 9, 16), T(2026, 12, 9, 10)) == 'hoy a las 16:00')
check('regreso manana', C.texto_regreso(T(2026, 12, 10, 16), T(2026, 12, 9, 10)) == 'manana a las 16:00')

# minutos_abierto: el servidor calienta 30 min antes de abrir los puertos (18:30 arranca, 19:00 se puede entrar)
hn = H(activo=True, semanal={str(i): [['00:00', '02:00'], ['18:30', '24:00']] for i in range(7)})
check('minutos_abierto: 18:30 recien abierto', C.minutos_abierto(T(2026, 12, 9, 18, 30), hn) == 0)
check('minutos_abierto: 18:59 -> 29', C.minutos_abierto(T(2026, 12, 9, 18, 59), hn) == 29)
check('minutos_abierto: 19:00 -> 30', C.minutos_abierto(T(2026, 12, 9, 19, 0), hn) == 30)
check('minutos_abierto: 01:00 cruza medianoche (desde 18:30 del dia anterior)', C.minutos_abierto(T(2026, 12, 10, 1, 0), hn) == 390)
check('minutos_abierto: cerrado a las 10:00 -> None', C.minutos_abierto(T(2026, 12, 9, 10, 0), hn) is None)

print('\nRESULTADO:', 'todo bien' if not fallos else '%d fallo(s)' % fallos)
sys.exit(1 if fallos else 0)
