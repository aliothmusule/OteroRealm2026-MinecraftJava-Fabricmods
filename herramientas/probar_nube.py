#!/usr/bin/env python3
"""Prueba de la copia en la nube (servidor/scripts/respaldos.py: sincronizar_nube) sin internet: rclone simulado.
Uso: python herramientas/probar_nube.py"""
import json, os, shutil, sys, tempfile, time, types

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
    t = os.path.join(tempfile.gettempdir(), 'otero_prueba_nube')
    shutil.rmtree(t, ignore_errors=True)
    dest = os.path.join(t, 'respaldos')
    os.makedirs(dest)
    nube, llamadas, estado = {}, [], dict(falla=False)

    def falso(raiz, args, timeout=0):          # rclone simulado: una "nube" en memoria
        llamadas.append(args[0])
        if estado['falla']:
            return types.SimpleNamespace(returncode=1)
        if args[0] == 'copyto':
            nube[args[2].rsplit('/', 1)[1]] = os.path.getsize(args[1])
        elif args[0] == 'deletefile':
            nube.pop(args[1].rsplit('/', 1)[1], None)
        return types.SimpleNamespace(returncode=0)
    respaldos._correr_rclone = falso
    ahora = time.time()
    idx = []

    def respaldo(nombre, tipo, base, dias_atras, mb):
        open(os.path.join(dest, nombre), 'wb').write(b'x' * (mb * 1024))   # 1 "MB" = 1 KB en la prueba
        idx.append(dict(id=nombre, archivo=nombre, tipo=tipo, base=base, ts=ahora - dias_atras * 86400, bytes=mb * 1024 ** 2, archivos=1, motivo='prueba'))
        json.dump(idx, open(os.path.join(dest, 'indice.json'), 'w'))

    cfg = dict(respaldos.CONFIG_BASE, nube=True, nube_dias=30, nube_max_gb=200.0)
    respaldo('c1.zip', 'completo', 'c1', 40, 5000); respaldo('c1-i1.zip', 'incremental', 'c1', 39, 100)
    respaldo('c2.zip', 'completo', 'c2', 10, 5200); respaldo('c2-i1.zip', 'incremental', 'c2', 9, 80)

    txt, sub = respaldos.sincronizar_nube(t, cfg)
    check('sube los respaldos que faltan', {'c2.zip', 'c2-i1.zip'} <= set(nube), list(nube))
    check('sube también el índice', 'indice.json' in nube)
    check('no sube cadenas más viejas que nube_dias (se borrarían enseguida)', 'c1.zip' not in nube and 'c1-i1.zip' not in nube and 'c1.zip' not in sub, list(nube))

    n = llamadas.count('copyto')
    respaldos.sincronizar_nube(t, cfg)
    check('no vuelve a subir lo ya subido', llamadas.count('copyto') == n + 1)     # solo el índice

    respaldo('c2-i2.zip', 'incremental', 'c2', 0, 50)
    estado['falla'] = True
    txt, _ = respaldos.sincronizar_nube(t, cfg)
    check('sin internet: avisa y no marca como subido', 'ERROR' in txt and 'c2-i2.zip' not in json.load(open(os.path.join(dest, 'nube.json'))), txt)
    estado['falla'] = False
    respaldos.sincronizar_nube(t, cfg)
    check('al volver el internet sube lo pendiente', 'c2-i2.zip' in nube)

    respaldo('c3.zip', 'completo', 'c3', 0, 5300)
    txt, _ = respaldos.sincronizar_nube(t, dict(cfg, nube_max_gb=6))
    check('tope de espacio: deja la cadena más nueva aunque se pase', 'c3.zip' in nube and 'c2.zip' not in nube, list(nube))
    check('el resumen dice cuántos borró', 'borrado' in txt, txt)
    print('\n%d comprobaciones, %d fallos' % (ok_total, fallos))
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
