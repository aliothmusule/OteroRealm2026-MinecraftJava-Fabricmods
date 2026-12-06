#!/usr/bin/env python3
"""Pruebas de servidor/scripts/datos.py (base SQLite del panel) en una carpeta temporal. Uso: python probar_datos.py"""
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'servidor', 'scripts'))
import datos  # noqa: E402

fallos = []


def ok(cond, nombre):
    print(('  ok   ' if cond else '  FALLA ') + nombre)
    if not cond:
        fallos.append(nombre)


def muestra(ts, up=1, cpu=10.0, ram=3000, jug=0):
    return dict(ts=ts, up=up, jugadores=jug, ping_ms=0.4, consola_ms=1.0, lag_10min=0,
                sys=dict(cpu_pct=cpu, ws=ram, load=None if cpu is None else cpu + 5, free=4.0, total=13.9))


with tempfile.TemporaryDirectory() as tmp:
    mon = os.path.join(tmp, 'monitor'); os.makedirs(mon)
    # archivos de versiones anteriores
    now = int(time.time())
    with open(os.path.join(mon, 'datos-20260101.jsonl'), 'w', encoding='utf-8') as f:
        for i in range(5):
            f.write(json.dumps(muestra(now - 7200 + i * 15, cpu=20 + i)) + '\n')
        f.write('esto no es json\n')
    json.dump({'semanal': {'lun': ['16:00-23:30']}, 'avisos': [60, 10]}, open(os.path.join(mon, 'horario.json'), 'w'))
    json.dump({'retencion': True}, open(os.path.join(mon, 'estado.json'), 'w'))
    json.dump({'cfg': {'cada_min': 30}, 'ultimo': 123}, open(os.path.join(mon, 'respaldos.json'), 'w'))
    open(os.path.join(mon, 'admin.log'), 'w', encoding='utf-8').write('2026-12-04 22:35:56 consola list\n2026-12-04 23:00:08 accion gamerule keepInventory true\n')
    open(os.path.join(mon, 'eventos.log'), 'w', encoding='utf-8').write("2026-12-04 22:25:43 LAG: 8 aviso(s) 'Can't keep up'\n")

    db = datos.Datos(os.path.join(mon, 'otero.db'))
    r = db.migrar_archivos(mon)
    ok(r['muestras'] == 5, 'migra 5 muestras del jsonl y descarta la linea mala (%s)' % r.get('muestras'))
    ok(db.ajuste('horario')['semanal']['lun'] == ['16:00-23:30'], 'migra el horario')
    ok(db.ajuste('estado')['retencion'] is True, 'migra el estado')
    ok(db.ajuste('respaldos')['ultimo'] == 123, 'migra la config de respaldos')
    a = db.lista('auditoria'); ok(len(a) == 2 and a[0]['tipo'] == 'accion' and 'keepInventory' in a[0]['texto'], 'migra la auditoria (%s)' % a[:1])
    e = db.lista('eventos'); ok(len(e) == 1 and e[0]['tipo'] == 'LAG', 'migra los eventos')
    ok(os.path.isfile(os.path.join(mon, 'horario.json.migrado')) and not os.path.exists(os.path.join(mon, 'horario.json')), 'renombra lo migrado')
    ok(db.migrar_archivos(mon)['muestras'] == 0, 'migrar de nuevo no duplica nada')

    # escritura y consultas
    for i in range(240):                       # 1 hora, una muestra cada 15 s
        db.guardar(muestra(now - 3600 + i * 15, cpu=10 + (i % 30), ram=3000 + i, jug=i // 100))
    s = db.serie(3600, puntos=60)
    ok(len(s['puntos']) <= 61 and len(s['puntos']) >= 50, 'agrupa 1 h en ~60 tramos (%d)' % len(s['puntos']))
    p = s['puntos'][len(s['puntos']) // 2]
    ok(p['cpu_srv'] is not None and 10 <= p['cpu_srv'] <= 40 and p['ram_srv'] >= 3000, 'cada tramo trae CPU y RAM del servidor')
    ok(p['cpu_pc'] is not None and p['ram_libre'] == 4.0 and p['ram_total'] == 13.9, 'y de la PC')
    ok(s['resumen']['cpu_srv_max'] >= 39 and s['resumen']['jugadores_max'] == 2, 'resumen con maximos (%s)' % s['resumen'])
    ok(db.serie(30 * 86400)['tramo'] >= 10800, 'rango de 30 d usa tramos grandes')
    db.guardar(muestra(now + 1, up=0, cpu=None, ram=None)); db.guardar(dict(ts=now + 2, up=0))
    ok(db.serie(60)['puntos'], 'acepta muestras sin datos de sistema (servidor apagado)')
    disp = db.disponibilidad()
    ok(len(disp) == 96 and disp[-1] in (0, 1) and disp[0] is None, 'disponibilidad: 96 tramos, con huecos donde no hubo datos')

    # ajustes y poda
    db.guardar_ajuste('k', {'a': [1, 2], 'b': 'ñ'}); ok(db.ajuste('k') == {'a': [1, 2], 'b': 'ñ'}, 'ajustes guardan JSON con acentos')
    ok(db.ajuste('no-existe', 'x') == 'x', 'ajuste inexistente devuelve el valor por defecto')
    db.guardar(muestra(now - 40 * 86400)); db.podar(30)
    ok(db.serie(60 * 86400)['resumen']['muestras'] < 250, 'poda lo mas viejo que 30 dias')
    try:
        db.lista('muestras; DROP TABLE muestras'); ok(False, 'rechaza tablas no permitidas')
    except ValueError:
        ok(True, 'rechaza tablas no permitidas')
    db.cerrar()

print('\n%s' % ('TODO BIEN' if not fallos else 'FALLARON: %s' % fallos))
sys.exit(1 if fallos else 0)
