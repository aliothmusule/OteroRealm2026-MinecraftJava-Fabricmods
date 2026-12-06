#!/usr/bin/env python3
"""Enciende el servidor REAL desde el panel, mide CPU y RAM (arranque + reposo sin jugadores), revisa errores de datapacks/mods y lo apaga.
CPU en 'nucleos': 1.0 = un nucleo completo ocupado (esta PC tiene 4 hilos). Uso: python medir_recursos.py [segundos_de_reposo=120]"""
import json, os, re, statistics, subprocess, sys, time, urllib.request

PANEL = 'http://127.0.0.1:8765'
REPOSO = int(sys.argv[1]) if len(sys.argv) > 1 else 120
TOK = re.search(r'name="token" content="([^"]+)"', urllib.request.urlopen(PANEL + '/').read().decode()).group(1)
HILOS = os.cpu_count() or 4


def api(path, body=None):
    r = urllib.request.Request(PANEL + path, json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json', 'X-Token': TOK})
    try:
        return json.loads(urllib.request.urlopen(r, timeout=30).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


def java():
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | Where-Object { $_.CommandLine -like '*fabric-server-launch*' } | ForEach-Object "
          "{ $p = Get-Process -Id $_.ProcessId; '{0}|{1}|{2}|{3}' -f $_.ProcessId, $p.CPU, $p.WorkingSet64, $p.PeakWorkingSet64 }")
    o = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True).stdout.strip().splitlines()
    if not o:
        return None
    pid, cpu, ws, pk = o[0].split('|')
    return int(pid), float(cpu.replace(',', '.')), int(ws) / 1048576, int(pk) / 1048576


fase = lambda: api('/api/estado')['fase']
if fase() == 'encendido':
    print('ya esta encendido; no lo toco'); sys.exit(2)
t0 = time.time()
print('encender ->', api('/api/poder', {'accion': 'iniciar'}).get('salida'), flush=True)
while fase() != 'encendido':
    if time.time() - t0 > 900:
        print('FALLA: no arranco en 15 min'); sys.exit(1)
    time.sleep(3)
boot = time.time() - t0
j = java()
print('\n== ARRANQUE (hasta "Done") ==')
print('  tiempo: %.0f s' % boot)
if j:
    print('  CPU total gastada: %.0f s  ->  promedio %.2f nucleos (de %d hilos = %.0f%% de la PC)' % (j[1], j[1] / boot, HILOS, 100 * j[1] / boot / HILOS))
    print('  RAM al terminar: %.0f MB  | pico: %.0f MB' % (j[2], j[3]))
time.sleep(20)   # que termine de asentarse
a = java(); ta = time.time()
muestras, vistos = [], set()
fin = time.time() + REPOSO
while time.time() < fin:
    d = api('/api')['actual']; s = d.get('sys') or {}
    if d.get('ts') not in vistos and s:
        vistos.add(d['ts']); muestras.append(s)
    time.sleep(5)
b = java(); tb = time.time()
print('\n== EN REPOSO (sin jugadores, %d s) ==' % REPOSO)
if a and b:
    n = (b[1] - a[1]) / (tb - ta)
    print('  CPU del servidor: %.2f nucleos (%.1f%% de la PC)' % (n, 100 * n / HILOS))
    print('  RAM del servidor: %.0f MB (limite RAM_MAX configurado)' % b[2])
cpu = [m['cpu_pct'] for m in muestras if m.get('cpu_pct') is not None]
if cpu:
    print('  panel: CPU servidor prom %.1f%% / max %.1f%% de la PC' % (statistics.mean(cpu), max(cpu)))
if muestras:
    print('  PC: RAM libre prom %.1f GB (min %.1f) de %.1f | CPU total PC prom %.0f%% / max %.0f%%' % (
        statistics.mean(m['free'] for m in muestras), min(m['free'] for m in muestras), muestras[-1].get('total', 0),
        statistics.mean(m['load'] for m in muestras if m.get('load') is not None), max(m['load'] for m in muestras if m.get('load') is not None)))
act = api('/api')['actual']
print('  latencia de consola: %s ms | retrasos "Can\'t keep up" en 10 min: %s' % (act.get('consola_ms'), act.get('lag_10min')))

print('\n== DATAPACKS (consola del servidor) ==')
r = api('/api/cmd', {'cmd': 'datapack list enabled'})
sal = r.get('salida') or ''
print('   packs activos:', re.search(r'There are (\d+)', sal).group(1) if re.search(r'There are (\d+)', sal) else '?', '| largo de la respuesta:', len(sal))
print('   packs de Paxi (config/paxi/datapacks):', [x for x in re.findall(r'\[([^\]]*)\]', sal) if 'paxi' in x.lower()][:4], '...')
print('  datapack Otero_sin_televisores activo:', 'Otero_sin_televisores' in (r.get('salida') or ''))
print('\n== REGISTRO ==')
log = open('servidor/logs/latest.log', encoding='utf-8', errors='replace').read().splitlines()
raros = [l for l in log if re.search(r'/ERROR\]|Exception', l) and re.search(r'waterframes|watermedia|watervision|creativecore|ad_astra|botania|botarium|tru\.e|televis|paxi', l, re.I) and 'valid types are' not in l]
print('  errores de WATERFrAMES/Ad Astra/Botania/True Ending/datapacks:', len(raros))
for l in raros[:8]:
    print('   ', l[:210])
print('  datapack sin televisores cargado:', any('Otero_sin_televisores' in l for l in log))
for cfg in ['servidor/config/waterframes-common.toml', 'servidor/config/waterframes.toml']:
    if os.path.exists(cfg):
        print('  config', cfg, ':'); [print('     ', l.rstrip()[:110]) for l in open(cfg, encoding='utf-8', errors='replace').read().splitlines() if re.search(r'whitelist|enabled|survival|permission|imgur|domain|op|everyone', l, re.I)][:20]
print('\napagando…', api('/api/poder', {'accion': 'apagar', 'segundos': 0, 'motivo': 'fin de medicion'}).get('salida'))
while fase() not in ('apagado', 'cerrado'):
    time.sleep(3)
print('listo (servidor apagado)')
