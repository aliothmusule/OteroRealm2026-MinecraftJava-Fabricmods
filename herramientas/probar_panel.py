#!/usr/bin/env python3
"""Prueba de extremo a extremo del panel (control de energia, cuenta atras, 'Cerrado', horario) contra un servidor SIMULADO.
No toca el servidor real: crea una copia minima en una carpeta temporal con otros puertos.
Uso: python probar_panel.py [--corto]     (--corto omite la prueba de cierre programado, ~4 min)"""
import json, os, re, shutil, socket, struct, subprocess, sys, tempfile, time, urllib.request, urllib.error

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRV = os.path.join(RAIZ, 'servidor')
T = os.path.join(tempfile.gettempdir(), 'otero_prueba_panel')
P_MC, P_RCON, P_WEB = 25570, 25580, 8770
CORTO = '--corto' in sys.argv
DEMO = '--demo' in sys.argv
ok_total = fallos = 0


def check(nombre, cond, extra=''):
    global ok_total, fallos
    ok_total += 1
    fallos += 0 if cond else 1
    print(('OK    ' if cond else 'FALLA '), nombre, '' if cond else '-> ' + str(extra), flush=True)
    return cond


def limpiar():
    ps = ("Get-CimInstance Win32_Process | Where-Object { ($_.CommandLine -like '*otero_prueba_panel*' -or $_.CommandLine -like '*fake_mc.py*' -or $_.CommandLine -like '*--puerto 8770*') -and $_.ProcessId -ne %d } "
          "| ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }" % os.getpid())
    subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True)


def preparar():
    limpiar()
    time.sleep(1)
    shutil.rmtree(T, ignore_errors=True)
    os.makedirs(os.path.join(T, 'logs'))
    shutil.copytree(os.path.join(SRV, 'scripts'), os.path.join(T, 'scripts'), ignore=shutil.ignore_patterns('target', '__pycache__'))
    shutil.copy(os.path.join(SRV, 'server-icon.png'), T)
    shutil.copy(os.path.join(RAIZ, 'herramientas', 'fake_mc.py'), T)
    cfg = open(os.path.join(SRV, 'config.env'), encoding='utf-8').read()
    for k, v in dict(PUERTO=P_MC, RCON_PUERTO=P_RCON, MONITOR_PUERTO=P_WEB, CONEXION='ninguno').items():
        cfg = re.sub(r'^%s=.*$' % k, '%s=%s' % (k, v), cfg, flags=re.M)
    open(os.path.join(T, 'config.env'), 'w', encoding='utf-8').write(cfg)
    open(os.path.join(T, '.rcon-pass'), 'w').write('clave-de-prueba')
    open(os.path.join(T, 'iniciar.sh'), 'w', newline='\n').write(
        '#!/usr/bin/env bash\ncd "$(dirname "$0")"; mkdir -p logs\nwhile true; do\n  : > logs/.arrancando\n'
        '  python fake_mc.py %d %d clave-de-prueba 4\n  rm -f logs/.arrancando\n  if [ -f .reiniciar ]; then rm -f .reiniciar; sleep 2; continue; fi\n  break\ndone\n' % (P_MC, P_RCON))


# ---------- clientes ----------
def web(path, body=None, token=None, host=None):
    h = {'Content-Type': 'application/json'}
    if token:
        h['X-Token'] = token
    if host:
        h['Host'] = host
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (P_WEB, path), json.dumps(body).encode() if body is not None else None, h)
    try:
        r = urllib.request.urlopen(req, timeout=15)
        return r.status, json.loads(r.read() or b'{}') if 'json' in r.headers.get('Content-Type', '') else r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def varint(n):
    b = b''
    while True:
        t = n & 0x7F
        n >>= 7
        b += bytes([t | (0x80 if n else 0)])
        if not n:
            return b


def ping_mc():
    """Devuelve el JSON de estado del puerto de Minecraft o None."""
    try:
        s = socket.create_connection(('127.0.0.1', P_MC), 4)
        s.settimeout(4)
        h = b'localhost'
        hs = varint(763) + varint(len(h)) + h + struct.pack('>H', P_MC) + varint(1)
        s.sendall(varint(len(hs) + 1) + b'\x00' + hs + b'\x01\x00')
        n = sh = 0
        while True:
            c = s.recv(1)[0]
            n |= (c & 0x7F) << sh
            sh += 7
            if not c & 0x80:
                break
        d = b''
        while len(d) < n:
            d += s.recv(n - len(d))
        i = 1
        while d[i] & 0x80:
            i += 1
        i += 1
        return json.loads(d[i:])
    except Exception:
        return None


def esperar(cond, tmax, paso=1.0):
    fin = time.time() + tmax
    while time.time() < fin:
        try:
            v = cond()
        except Exception:
            v = None
        if v:
            return v
        time.sleep(paso)
    return None


def rcon_log():
    try:
        return open(os.path.join(T, 'logs', 'rcon.log'), encoding='utf-8').read()
    except OSError:
        return ''


def texto_motd(j):
    if not j:
        return ''
    d = j.get('description', '')
    return d if isinstance(d, str) else d.get('text', '')


# ---------- prueba ----------
preparar()
panel = subprocess.Popen([sys.executable, os.path.join('scripts', 'monitor.py'), '--puerto', str(P_WEB)], cwd=T,
                         stdout=open(os.path.join(T, 'logs', 'panel.out'), 'w'), stderr=subprocess.STDOUT)
try:
    if DEMO:   # deja el panel de prueba encendido (servidor simulado) para revisar la interfaz a mano
        esperar(lambda: web('/api/estado')[0] == 200, 20)
        tok = re.search(r'name="token" content="([^"]+)"', web('/')[1]).group(1)
        web('/api/poder', {'accion': 'iniciar'}, tok)
        print('DEMO listo: http://127.0.0.1:%d' % P_WEB, flush=True)
        time.sleep(int(os.environ.get('DEMO_SEG', '1800')))
        sys.exit(0)
    check('el panel arranca', esperar(lambda: web('/api/estado')[0] == 200, 20))
    code, html = web('/')
    m = re.search(r'name="token" content="([^"]+)"', html if isinstance(html, str) else '')
    tok = m.group(1) if m else ''
    check('la pagina trae token y estaticos', bool(tok) and web('/static/app.js')[0] == 200 and web('/static/app.css')[0] == 200)
    check('POST sin token es rechazado', web('/api/poder', {'accion': 'iniciar'})[0] == 403)
    check('POST con Host falso es rechazado', web('/api/poder', {'accion': 'iniciar'}, tok, 'evil.com')[0] == 403)
    check('API rechaza accion desconocida', web('/api/poder', {'accion': 'borrar_todo'}, tok)[0] == 400)

    # 1) apagado -> "Cerrado/apagado" en el puerto
    fase = lambda: web('/api/estado')[1].get('fase')
    check('fase inicial: apagado', fase() == 'apagado', fase())
    mot = esperar(lambda: ping_mc(), 40)
    check('mini-servidor Cerrado responde con aviso de apagado', mot and 'apagado' in texto_motd(mot).lower() and mot['version']['name'] == 'Cerrado', mot)

    # 2) encender desde el panel
    check('POST iniciar acepta', web('/api/poder', {'accion': 'iniciar'}, tok)[1].get('ok'))
    check('fase pasa por arrancando', esperar(lambda: fase() == 'arrancando', 10))
    check('fase llega a encendido', esperar(lambda: fase() == 'encendido', 60), fase())
    st = ping_mc()
    check('el puerto ahora lo atiende el servidor real (no Cerrado)', st and 'FAKE' in texto_motd(st), st)
    check('mini-servidor Cerrado se detuvo', esperar(lambda: web('/api/estado')[1].get('cerrado_activo') is False, 30))

    # 2b) metricas en SQLite: se guardan CPU/RAM y se consultan por rango
    esperar(lambda: web('/api/metricas?rango=1h')[1].get('resumen', {}).get('muestras', 0) >= 1, 30)
    m = web('/api/metricas?rango=1h')[1]
    check('/api/metricas devuelve puntos agrupados', bool(m.get('puntos')) and m.get('tramo', 0) >= 15, str(m)[:200])
    check('las mediciones guardan RAM de la PC y jugadores', any(p.get('ram_total') for p in m['puntos']), str(m['puntos'][-1:]))
    check('rango desconocido cae al valor por defecto (24 h)', web('/api/metricas?rango=999d')[1].get('hasta', 0) - web('/api/metricas?rango=999d')[1].get('desde', 0) in (86400, 86401))
    check('la base otero.db existe y no quedan jsonl de datos', os.path.isfile(os.path.join(T, 'monitor', 'otero.db')) and not [f for f in os.listdir(os.path.join(T, 'monitor')) if f.endswith('.jsonl')])
    check('/api/auditoria responde', 'auditoria' in web('/api/auditoria')[1])

    # 3) apagar con cuenta atras de 12 s y avisos
    web('/api/horario', {'activo': False, 'avisos': [10, 5, 3, 2, 1]}, tok)
    check('un guardado parcial del horario conserva lo demas', len(web('/api/horario')[1]['semanal']['0']) == 1)
    check('el horario vive en la base (ya no hay horario.json)', not os.path.exists(os.path.join(T, 'monitor', 'horario.json')))
    r = web('/api/poder', {'accion': 'apagar', 'segundos': 12, 'motivo': 'Prueba'}, tok)[1]
    check('apagar en 12 s inicia cuenta atras', r.get('ok'), r)
    check('fase cuenta_atras con restante', esperar(lambda: web('/api/estado')[1].get('cuenta', {}).get('restante', 99) <= 12, 5))
    check('el servidor termina apagado', esperar(lambda: fase() == 'apagado', 60), fase())
    log = rcon_log()
    check('RCON recibio avisos tellraw y title', 'tellraw @a' in log and 'title @a' in log, log[-400:])
    check('RCON recibio save-all, kick y stop en orden', re.search(r'save-all flush[\s\S]*kick @a[\s\S]*stop', log) is not None)
    mot = esperar(lambda: (lambda j: j if j and j['version']['name'] == 'Cerrado' else None)(ping_mc()), 40)
    check('al apagar manual vuelve el aviso (Cerrado)', mot is not None, mot)
    check('apagado manual deja retencion', web('/api/estado')[1].get('retencion') is True)

    # 4) cancelar y posponer
    web('/api/poder', {'accion': 'iniciar'}, tok)
    check('vuelve a encender', esperar(lambda: fase() == 'encendido', 60))
    web('/api/poder', {'accion': 'apagar', 'segundos': 40, 'motivo': 'x'}, tok)
    time.sleep(1)
    r1 = web('/api/estado')[1]['cuenta']['restante']
    web('/api/poder', {'accion': 'posponer', 'segundos': 30}, tok)
    r2 = web('/api/estado')[1]['cuenta']['restante']
    check('posponer suma tiempo', r2 > r1 + 20, (r1, r2))
    web('/api/poder', {'accion': 'cancelar'}, tok)
    check('cancelar vuelve a encendido sin cuenta', esperar(lambda: fase() == 'encendido' and 'cuenta' not in web('/api/estado')[1], 5))
    time.sleep(4)
    check('el servidor sigue vivo tras cancelar', ping_mc() is not None)

    # 5) reiniciar (via .reiniciar)
    web('/api/poder', {'accion': 'reiniciar', 'segundos': 0}, tok)
    check('reinicio: pasa por apagado/arrancando', esperar(lambda: fase() in ('arrancando', 'apagando', 'apagado'), 30))
    check('reinicio: vuelve a encendido', esperar(lambda: fase() == 'encendido', 90), fase())
    n = subprocess.run(['powershell', '-NoProfile', '-Command', "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*fake_mc.py*' } | Measure-Object).Count"], capture_output=True, text=True).stdout.strip()
    check('un solo servidor tras reiniciar (sin duplicados)', n == '1', n)

    if not CORTO:
        # 6) cierre programado: aviso 60 s, cierra, muestra Cerrado con hora de regreso, reabre solo
        r = web('/api/poder', {'accion': 'cerrar_por', 'duracion': 120, 'segundos': 60, 'motivo': 'Mantenimiento de prueba'}, tok)[1]
        check('cerrar_por acepta', r.get('ok'), r)
        check('el horario queda activo con el cierre', esperar(lambda: web('/api/horario')[1].get('activo') and web('/api/horario')[1].get('cierres'), 5))
        check('cuenta atras por horario', esperar(lambda: web('/api/estado')[1].get('cuenta'), 100, 2), web('/api/estado')[1])
        check('el servidor se apaga solo', esperar(lambda: fase() in ('apagado', 'cerrado'), 150, 2), fase())
        mot = esperar(lambda: (lambda j: j if j and j['version']['name'] == 'Cerrado' else None)(ping_mc()), 45)
        check('aviso "Cerrado" muestra motivo y hora de apertura', mot and 'cerrado' in texto_motd(mot).lower() and 'abre' in texto_motd(mot).lower(), texto_motd(mot))
        check('fase = cerrado (por horario)', fase() == 'cerrado', fase())
        check('el horario lo vuelve a abrir solo', esperar(lambda: fase() == 'encendido', 240, 3), fase())
finally:
    panel.terminate()
    limpiar()
print('\nRESULTADO: %d pruebas, %d fallo(s)' % (ok_total, fallos))
sys.exit(1 if fallos else 0)
