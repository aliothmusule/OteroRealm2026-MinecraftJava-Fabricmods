#!/usr/bin/env python3
"""Panel de administracion y monitor de Otero Realm (solo biblioteca estandar, consumo minimo).

- Mide el servidor cada 15 s (ping, latencia de consola, CPU/RAM, log) y lo guarda en monitor/.
- Sirve un panel web en http://127.0.0.1:8765 con acciones de admin (kick, ban, gamemode, consola...).
Seguridad: solo escucha en 127.0.0.1; valida Host/Origin (anti DNS-rebinding/CSRF); toda accion exige un token
que solo recibe la pagina del panel; todo se audita en monitor/admin.log; los datos de entrada se validan.
Uso: python scripts/monitor.py [--puerto 8765] [--externo host:puerto] [--intervalo 15] [--solo-datos]
--solo-datos: recolector sin interfaz (lo lanza el modo consola): mide y guarda en otero.db, sin web, horario ni respaldos.
  Sale solo si se abre el panel (que sigue midiendo) o si el servidor lleva 5 min apagado."""
import argparse, atexit, datetime as dt, hashlib, hmac, json, os, re, secrets, socket, struct, subprocess, sys, threading, time, zipfile
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actividad
import avisos_discord
import control
import datos
import ddns_porkbun
import energia
import limite
import respaldos

DB = None   # base SQLite del panel (monitor/otero.db); se abre en __main__ cuando el puerto ya es nuestro
ACT = None  # registro de actividad de los jugadores (actividad.py), usa la misma base
LIM = None  # límite de horas de juego por día (limite.py)
DIS = None  # avisos de apertura y cierre en Discord (avisos_discord.py)
ENE = None  # modo servidor: apagado de la PC tras el cierre y encendido por BIOS (energia.py)
ap = argparse.ArgumentParser()
ap.add_argument('--puerto', type=int, default=8765)
ap.add_argument('--externo', default='')
ap.add_argument('--intervalo', type=int, default=15)
ap.add_argument('--solo-datos', action='store_true')
args = ap.parse_args()


def leer_cfg():
    d = {}
    try:
        for l in open(os.path.join(RAIZ, 'config.env'), encoding='utf-8'):
            l = l.strip()
            if l and not l.startswith('#') and '=' in l:
                k, v = l.split('=', 1)
                d[k] = re.split(r'\s+#', v)[0].strip()
    except OSError:
        pass
    return d


CFG = leer_cfg()
PUERTO = int(CFG.get('PUERTO', 25565))
RCON_PUERTO = int(CFG.get('RCON_PUERTO', 25575))
PANEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'panel')
LOG = os.path.join(RAIZ, 'logs', 'latest.log')
MON = os.path.join(RAIZ, 'monitor')
os.makedirs(MON, exist_ok=True)
TOKEN = secrets.token_urlsafe(24)
WIN = os.name == 'nt'


# ============ protocolo Minecraft (ping) y RCON ============
def vi(n):
    b = b''
    while True:
        t = n & 0x7F
        n >>= 7
        b += bytes([t | (0x80 if n else 0)])
        if not n:
            return b


def rvi(s):
    n = sh = 0
    while True:
        b = s.recv(1)
        if not b:
            raise EOFError
        n |= (b[0] & 0x7F) << sh
        sh += 7
        if not b[0] & 0x80:
            return n


def pkt(pid, data=b''):
    body = vi(pid) + data
    return vi(len(body)) + body


def estado_mc(host, port, timeout=5):
    t0 = time.perf_counter()
    s = socket.create_connection((host, port), timeout)
    try:
        s.settimeout(timeout)
        h = host.encode()
        s.sendall(pkt(0, vi(763) + vi(len(h)) + h + struct.pack('>H', port) + vi(1)) + pkt(0))
        ln = rvi(s)
        data = b''
        while len(data) < ln:
            data += s.recv(ln - len(data))
        i = 0
        while data[i] & 0x80:
            i += 1
        i += 1
        j = sh = 0
        while True:
            b = data[i]; i += 1
            j |= (b & 0x7F) << sh; sh += 7
            if not b & 0x80:
                break
        info = json.loads(data[i:i + j])
        t1 = time.perf_counter()
        s.sendall(pkt(1, struct.pack('>q', 1)))
        s.recv(rvi(s))
        return (t1 - t0) * 1000, (time.perf_counter() - t1) * 1000, info
    finally:
        s.close()


def clave_rcon():
    try:
        return open(os.path.join(RAIZ, '.rcon-pass'), encoding='utf-8').read().strip()
    except OSError:
        return None


RC = dict(s=None, id=10)
RC_LOCK = threading.Lock()


def _rc_cerrar():
    try:
        RC['s'] and RC['s'].close()
    except OSError:
        pass
    RC['s'] = None


def _rc_paquete(s, i, t, body):
    b = body.encode('utf-8')
    s.sendall(struct.pack('<iii', 10 + len(b), i, t) + b + b'\x00\x00')


def _rc_leer(s):
    def exacto(n):
        d = b''
        while len(d) < n:
            x = s.recv(n - len(d))
            if not x:
                raise ConnectionResetError('RCON cerrado por el servidor')
            d += x
        return d
    n = struct.unpack('<i', exacto(4))[0]
    body = exacto(n)
    return struct.unpack('<i', body[:4])[0], body[8:-2].decode('utf-8', 'replace')


def _rc_conectar(timeout):
    clave = clave_rcon()
    if not clave:
        raise RuntimeError('No hay clave RCON (.rcon-pass): inicia el servidor con iniciar.sh')
    s = socket.create_connection(('127.0.0.1', RCON_PUERTO), timeout)
    try:
        _rc_paquete(s, 1, 3, clave)
        if _rc_leer(s)[0] == -1:
            raise RuntimeError('RCON: clave incorrecta')
    except Exception:
        s.close()
        raise
    RC['s'] = s


def rcon(cmd, timeout=8):
    """Ejecuta un comando en la consola del servidor. Devuelve (texto, ms).
    Usa UNA conexión que se queda abierta (antes era una por comando y cada una dejaba 2 líneas "Thread RCON Client" en el log).
    Tras el comando manda un paquete marcador: su respuesta indica que ya llegaron todas las partes de una respuesta larga."""
    with RC_LOCK:
        for intento in (1, 2):
            nuevo = RC['s'] is None
            try:
                if nuevo:
                    _rc_conectar(timeout)
                s = RC['s']; s.settimeout(timeout)
                RC['id'] = RC['id'] % 1000000 + 2; idc, idm = RC['id'], RC['id'] + 1
                t0 = time.perf_counter()
                _rc_paquete(s, idc, 2, cmd)
                rid, txt = _rc_leer(s)
                ms = (time.perf_counter() - t0) * 1000
                if rid != idc:
                    raise ConnectionResetError('RCON desfasado')
                partes = [txt]
                if len(txt.encode('utf-8')) >= 3000:
                    # respuesta larga en varias partes: el marcador (tipo desconocido) se contesta después de la última.
                    # Se manda hasta aquí porque el servidor lee un solo paquete por lectura y perdería uno pegado al comando.
                    _rc_paquete(s, idm, 0, '')
                    while True:
                        rid, txt = _rc_leer(s)
                        if rid == idm:
                            break
                        partes.append(txt)
                return re.sub('\u00a7.', '', ''.join(partes)), ms
            except RuntimeError:
                _rc_cerrar(); raise
            except (OSError, struct.error):
                _rc_cerrar()
                # conexión vieja que el servidor ya había cerrado (p. ej. tras reiniciar): se reintenta una vez con una nueva
                if nuevo or intento == 2 or cmd.strip().lower().startswith('stop'):
                    raise


# ============ metricas del sistema (sin subprocesos pesados) ============
if WIN:
    import ctypes
    from ctypes import c_ulong, c_ulonglong, c_size_t, c_void_p, byref, sizeof

    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    k32.OpenProcess.restype = c_void_p
    k32.OpenProcess.argtypes = [c_ulong, ctypes.c_int, c_ulong]
    k32.CloseHandle.argtypes = [c_void_p]
    k32.GetProcessTimes.argtypes = [c_void_p] + [ctypes.POINTER(c_ulonglong)] * 4
    k32.GetSystemTimes.argtypes = [ctypes.POINTER(c_ulonglong)] * 3
    psapi.GetProcessMemoryInfo.argtypes = [c_void_p, c_void_p, c_ulong]

    class MEMST(ctypes.Structure):
        _fields_ = [('dwLength', c_ulong), ('dwMemoryLoad', c_ulong), ('ullTotalPhys', c_ulonglong), ('ullAvailPhys', c_ulonglong),
                    ('ullTotalPageFile', c_ulonglong), ('ullAvailPageFile', c_ulonglong), ('ullTotalVirtual', c_ulonglong),
                    ('ullAvailVirtual', c_ulonglong), ('ullExt', c_ulonglong)]

    class PMC(ctypes.Structure):
        _fields_ = [('cb', c_ulong), ('PageFaultCount', c_ulong), ('PeakWorkingSetSize', c_size_t), ('WorkingSetSize', c_size_t),
                    ('QuotaPeakPagedPoolUsage', c_size_t), ('QuotaPagedPoolUsage', c_size_t), ('QuotaPeakNonPagedPoolUsage', c_size_t),
                    ('QuotaNonPagedPoolUsage', c_size_t), ('PagefileUsage', c_size_t), ('PeakPagefileUsage', c_size_t)]


def pid_servidor():
    """PID del proceso que escucha el puerto de Minecraft."""
    try:
        if WIN:
            out = subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True, timeout=15).stdout
            for l in out.splitlines():
                p = l.split()
                if len(p) >= 5 and p[1].endswith(':%d' % PUERTO) and p[3] == 'LISTENING':
                    return int(p[4])
        else:
            out = subprocess.run(['pgrep', '-f', 'fabric-server-launch'], capture_output=True, text=True, timeout=5).stdout.split()
            return int(out[0]) if out else None
    except Exception:
        pass
    return None


class Sistema:
    def __init__(self):
        self.pid = None; self.prev_p = None; self.prev_s = None; self.pid_t = 0

    def muestrear(self):
        d = {}
        try:
            if WIN:
                m = MEMST(); m.dwLength = sizeof(m); k32.GlobalMemoryStatusEx(byref(m))
                d['free'] = round(m.ullAvailPhys / 2**30, 2); d['total'] = round(m.ullTotalPhys / 2**30, 2)
                i, k, u = c_ulonglong(), c_ulonglong(), c_ulonglong()
                k32.GetSystemTimes(byref(i), byref(k), byref(u))
                if self.prev_s:
                    tot = (k.value - self.prev_s[1]) + (u.value - self.prev_s[2])
                    if tot > 0:
                        d['load'] = round(100 * (1 - (i.value - self.prev_s[0]) / tot), 1)
                self.prev_s = (i.value, k.value, u.value)
                if not self.pid and time.time() - self.pid_t > 30:
                    self.pid = pid_servidor(); self.pid_t = time.time()
                if self.pid:
                    h = k32.OpenProcess(0x1000, 0, self.pid)
                    if not h:
                        self.pid = None
                    else:
                        c, e, kk, uu = (c_ulonglong() for _ in range(4))
                        k32.GetProcessTimes(h, byref(c), byref(e), byref(kk), byref(uu))
                        pm = PMC(); pm.cb = sizeof(pm); psapi.GetProcessMemoryInfo(h, byref(pm), pm.cb)
                        k32.CloseHandle(h)
                        cpu = (kk.value + uu.value) / 1e7
                        now = time.time()
                        if self.prev_p and self.prev_p[2] == self.pid:
                            d['cpu_pct'] = round(max(0, (cpu - self.prev_p[0]) / (now - self.prev_p[1]) / (os.cpu_count() or 1) * 100), 1)
                        self.prev_p = (cpu, now, self.pid)
                        d['ws'] = round(pm.WorkingSetSize / 2**20)
            else:
                mi = dict(l.split(':', 1) for l in open('/proc/meminfo'))
                d['free'] = round(int(mi['MemAvailable'].split()[0]) / 2**20, 2); d['total'] = round(int(mi['MemTotal'].split()[0]) / 2**20, 2)
                if not self.pid:
                    self.pid = pid_servidor()
                if self.pid:
                    st = open('/proc/%d/stat' % self.pid).read().rsplit(')', 1)[1].split()
                    cpu = (int(st[11]) + int(st[12])) / os.sysconf('SC_CLK_TCK'); now = time.time()
                    if self.prev_p and self.prev_p[2] == self.pid:
                        d['cpu_pct'] = round(max(0, (cpu - self.prev_p[0]) / (now - self.prev_p[1]) / (os.cpu_count() or 1) * 100), 1)
                    self.prev_p = (cpu, now, self.pid)
                    d['ws'] = round(int(re.search(r'VmRSS:\s+(\d+)', open('/proc/%d/status' % self.pid).read()).group(1)) / 1024)
        except Exception:
            self.pid = None
        return d


SIS = Sistema()


# ============ log ============
def _ts(hora):
    t = time.mktime(time.strptime(time.strftime('%Y-%m-%d ') + hora, '%Y-%m-%d %H:%M:%S'))
    return t - 86400 if t > time.time() + 60 else t


RE_LINEA = re.compile(r'^\[(\d\d:\d\d:\d\d)\] \[([^/\]]+)/(\w+)\]: (.*)')
RE_LAG = re.compile(r"Can't keep up.*Running (\d+)ms or (\d+) ticks behind")
LG = dict(pos=0, listo=False, warn=0, error=0, lag=0, lag_ms=[], eventos=deque(maxlen=60))
lock = threading.Lock()


def leer_log():
    try:
        tam = os.path.getsize(LOG)
    except OSError:
        return
    if tam < LG['pos']:
        LG.update(pos=0, listo=False, warn=0, error=0, lag=0, lag_ms=[])
    with open(LOG, 'r', encoding='utf-8', errors='replace') as f:
        f.seek(LG['pos'])
        for linea in f:
            m = RE_LINEA.match(linea.rstrip('\n'))
            if not m:
                continue
            hora, hilo, nivel, msg = m.groups()
            if 'Done (' in msg and 'For help' in msg:
                LG['listo'] = True
                LG['eventos'].append(dict(t=hora, n='INFO', m='Servidor listo: ' + msg[:90]))
                continue
            if not LG['listo']:
                continue
            if ACT is not None and nivel == 'INFO':
                try:
                    ACT.linea(_ts(hora), msg)
                except Exception as e:
                    print('actividad (log):', e, file=sys.stderr, flush=True)
            ml = RE_LAG.search(msg)
            if ml:
                LG['lag'] += 1; LG['lag_ms'].append((_ts(hora), int(ml.group(1))))
                LG['eventos'].append(dict(t=hora, n='LAG', m="Servidor atrasado %s ms (%s ticks)" % (ml.group(1), ml.group(2))))
            elif nivel == 'ERROR':
                LG['error'] += 1; LG['eventos'].append(dict(t=hora, n='ERROR', m=msg[:160]))
            elif nivel == 'WARN':
                LG['warn'] += 1
            elif 'joined the game' in msg or 'left the game' in msg:
                LG['eventos'].append(dict(t=hora, n='JUGADOR', m=msg[:100]))
        LG['pos'] = f.tell()


RUIDO_LOG = ('Thread RCON Client',)   # conexiones RCON (panel, scripts): llenaban la consola y no dicen nada
FILTROS_LOG = {
    '@chat': re.compile(r'\]: (\[Not Secure\] )?<[^>]+> '),                  # <Jugador> mensaje
    '@comandos': re.compile(r'\]: \[Comando\] |Server thread/INFO\]: \[[A-Za-z0-9_]{3,16}: '),   # otero-registro y comandos de admin
}


def cola_log(n=150, filtro=''):
    """Últimas n líneas del log, sin el ruido de RCON. filtro: texto a buscar, o @chat / @comandos (buscan más atrás)."""
    patron = FILTROS_LOG.get(filtro)
    try:
        with open(LOG, 'rb') as f:
            f.seek(0, 2); tam = f.tell(); f.seek(max(0, tam - (2000000 if patron else 200000)))
            lineas = f.read().decode('utf-8', 'replace').splitlines()
    except OSError:
        return []
    lineas = [l for l in lineas if not any(r in l for r in RUIDO_LOG)]
    if patron:
        lineas = [l for l in lineas if patron.search(l)]
    elif filtro:
        lineas = [l for l in lineas if filtro in l]
    return lineas[-n:]


# ============ bucle de medicion ============
historial = deque(maxlen=1000)
actual = {}


def podar_datos():
    DB.podar()


def muestra(n):
    s = dict(ts=int(time.time()))
    try:
        con, ping, info = estado_mc('127.0.0.1', PUERTO)
        if info.get('version', {}).get('name') == 'Cerrado':
            raise ConnectionError('solo responde el aviso Cerrado')
        s.update(up=1, conexion_ms=round(con, 1), ping_ms=round(ping, 1), jugadores=info['players']['online'],
                 max=info['players']['max'], version=info['version']['name'])
        try:
            txt, ms = rcon('list')
            s['consola_ms'] = round(ms, 1)
            s['nombres'] = [x.strip() for x in (txt.split(':', 1)[1] if ':' in txt else '').split(',') if x.strip()]
        except Exception:
            pass
    except Exception as e:
        s.update(up=0, error=str(e)[:80])
    if args.externo:
        try:
            h, p = args.externo.rsplit(':', 1)
            s['externo_ms'] = round(estado_mc(h, int(p), 8)[1], 1)
        except Exception:
            s['externo_ms'] = None
    s['sys'] = SIS.muestrear()
    leer_log()
    LG['lag_ms'] = [x for x in LG['lag_ms'] if time.time() - x[0] < 600]
    s.update(lag_10min=len(LG['lag_ms']), lag_max_10min=max([x[1] for x in LG['lag_ms']], default=0),
             errores=LG['error'], avisos=LG['warn'], lag_total=LG['lag'])
    with lock:
        historial.append(s)
        actual.clear(); actual.update(s)
    if RESP is not None:
        try:
            RESP.muestra(s.get('jugadores', 0) if s.get('up') else 0, bool(s.get('up')))
        except Exception as e:
            print('respaldos:', e, file=sys.stderr, flush=True)
    if ACT is not None and (not s.get('up') or 'nombres' in s):   # si 'list' falló por RCON, esta medición no cuenta
        try:
            ACT.muestra(s['ts'], s.get('nombres') if s.get('up') else None)
        except Exception as e:
            print('actividad:', e, file=sys.stderr, flush=True)
    if LIM is not None and s.get('up') and s.get('nombres'):
        try:
            LIM.revisar(s['ts'], s['nombres'])
        except Exception as e:
            print('limite:', e, file=sys.stderr, flush=True)
    DB.guardar(s)


UPNP = dict(abierto=None, t=0.0, abajo=0)


def abierto_a_jugadores():
    """Con horario activo, el servidor arranca al empezar el periodo abierto pero los puertos se abren CALENTAR_MIN después
    (p. ej. arranca 18:30, entran desde las 19:00). Encendido a mano fuera de horario: se abre enseguida."""
    try:
        minutos = int(CFG.get('CALENTAR_MIN', '0') or 0)
    except ValueError:
        minutos = 0
    if minutos <= 0 or SUP is None or not SUP.h.get('activo') or SUP._excepcion():
        return True
    m = control.minutos_abierto(dt.datetime.now(), SUP.h)
    return m is None or m >= minutos


def upnp_segun_servidor(up):
    """CONEXION=upnp/ambos con UPNP_SEGUN_SERVIDOR=true: puertos del router abiertos solo con el servidor encendido o arrancando.
    Se cierran tras 2 mediciones seguidas apagado (un reinicio no los cierra) y se reabren cada hora por si el router los olvida."""
    if args.solo_datos or CFG.get('CONEXION') not in ('upnp', 'ambos') or CFG.get('UPNP_SEGUN_SERVIDOR', 'true') != 'true':
        return
    quiere = (bool(up) or java_vivo()) and abierto_a_jugadores()
    UPNP['abajo'] = 0 if quiere else UPNP['abajo'] + 1
    if quiere and UPNP['abierto'] and time.time() - UPNP['t'] < 3600:
        return
    if not quiere and (UPNP['abierto'] is False or (UPNP['abierto'] and UPNP['abajo'] < 2)):
        return
    UPNP['abierto'], UPNP['t'] = quiere, time.time()

    def correr():
        try:
            salida = correr_sh('upnp' if quiere else 'cerrar', timeout=60)
            texto = ('UPnP abierto: servidor encendido' if quiere else 'UPnP cerrado: servidor apagado')
            fallo = quiere and ('FALLO' in salida or 'UPNP_NO' in salida)   # al cerrar, FALLO = ya no estaba abierto
            auditar('conexion', texto + (' (' + salida[-150:] + ')' if fallo else ''))
            DB.evento('AVISO' if fallo else 'INFO', texto + (' con errores' if fallo else ''))
        except Exception as e:
            UPNP['abierto'] = None
            print('upnp:', e, file=sys.stderr, flush=True)
    threading.Thread(target=correr, daemon=True).start()


DDNS = dict(t=0.0, ip=None, error='')


def ddns_revisar():
    """Nombre fijo (Porkbun): cada 5 min revisa la IP pública y, si cambió, actualiza el registro DNS. Sin claves en config.env no hace nada."""
    if time.time() - DDNS['t'] < 300:
        return
    DDNS['t'] = time.time()
    cfg = leer_cfg()   # se relee: las claves se pueden poner con el panel abierto
    if ddns_porkbun.config(cfg) is None:
        return

    def correr():
        try:
            ip, texto = ddns_porkbun.actualizar(cfg, DDNS['ip'])
            if 'actualizado' in texto or (DDNS['ip'] is None and DDNS['error']):
                DB.evento('INFO', 'Nombre fijo: ' + texto)   # la IP cambió, o volvió a funcionar tras un error
            DDNS['ip'], DDNS['error'] = ip, ''
        except Exception as e:
            if str(e) != DDNS['error']:
                DB.evento('AVISO', 'Nombre fijo: no se pudo actualizar (%s)' % str(e)[:150])
            DDNS['error'] = str(e)
    threading.Thread(target=correr, daemon=True).start()


def panel_activo():
    try:
        socket.create_connection(('127.0.0.1', args.puerto), 1).close()
        return True
    except OSError:
        return False


def avisar_discord():
    """Publica en Discord los cambios de abierto/cerrado (si hay DISCORD_WEBHOOK en config.env)."""
    ahora, regreso = dt.datetime.now(), ''
    if SUP.h.get('activo') and not SUP.e.get('retencion'):
        d = control.estado_deseado(ahora, SUP.h)
        if not d['abierto'] and d['hasta']:
            t = d['hasta'] + dt.timedelta(minutes=entero(CFG.get('CALENTAR_MIN', 0), 0, 240, 0))
            regreso = control.texto_regreso(t, ahora).replace('manana', 'mañana')
    DIS.revisar(bool(actual.get('up')) and abierto_a_jugadores(), SUP.fase(), SUP.e['cuenta'], regreso, SUP.caida_inesperada)


def bucle():
    n = 0; ult_lag = 0; apagado = 0
    while True:
        t0 = time.time()
        if args.solo_datos:   # el recolector sin interfaz cede al panel y se va cuando el servidor ya no esta
            if panel_activo():
                print('Panel abierto: el recolector sin interfaz termina (el panel sigue guardando los datos).', flush=True)
                return
            apagado = 0 if (actual.get('up') or java_vivo()) else apagado + 1
            if apagado * args.intervalo >= 300:
                print('Servidor apagado 5 min: el recolector termina.', flush=True)
                return
        try:
            muestra(n)
            upnp_segun_servidor(actual.get('up'))
            ddns_revisar()
            if DIS is not None:
                avisar_discord()
            if ENE is not None:
                ENE.mantener_despierta(actual.get('up') or java_vivo())   # Windows no se duerme con el servidor encendido
                ENE.revisar()
            if LG['lag'] > ult_lag:
                DB.evento('LAG', "%d aviso(s) 'Can't keep up'" % (LG['lag'] - ult_lag))
                ult_lag = LG['lag']
            if n % 5760 == 0:
                podar_datos()
        except Exception as e:
            print('error de medicion:', e, file=sys.stderr, flush=True)
        n += 1
        time.sleep(max(1, args.intervalo - (time.time() - t0)))


# ============ acciones de administracion (plantillas validadas) ============
RE_NOMBRE = re.compile(r'^[A-Za-z0-9_.]{1,32}$')
RE_ITEM = re.compile(r'^[a-z0-9_.-]+:[a-z0-9_./-]+$')
RE_SEL = re.compile(r'^(@a|@r|[A-Za-z0-9_.]{1,32})$')
REGLAS = {'keepInventory', 'mobGriefing', 'doDaylightCycle', 'doWeatherCycle', 'doMobSpawning', 'doFireTick', 'doInsomnia',
          'announceAdvancements', 'showDeathMessages', 'fallDamage', 'fireDamage', 'drowningDamage', 'doImmediateRespawn',
          'playersSleepingPercentage', 'randomTickSpeed'}
MODOS = {'survival', 'creative', 'adventure', 'spectator'}


def limpio(t, maxlen=100):
    return re.sub(r'[\x00-\x1f\x7f]', ' ', str(t or ''))[:maxlen].strip()


def nombre(v):
    v = str(v or '')
    if not RE_NOMBRE.match(v):
        raise ValueError('Nombre de jugador no valido')
    return v


def entero(v, lo, hi, defecto=None):
    try:
        x = int(v)
    except (TypeError, ValueError):
        if defecto is None:
            raise ValueError('Numero no valido')
        return defecto
    if not lo <= x <= hi:
        raise ValueError('Numero fuera de rango %d-%d' % (lo, hi))
    return x


def construir(a, j, v, extra):
    """Devuelve el comando a mandar a la consola segun la accion (o None si es especial)."""
    mot = limpio(extra, 80)
    if a == 'kick':      return 'kick %s %s' % (nombre(j), mot or 'Expulsado por un admin')
    if a == 'ban':       return 'ban %s %s' % (nombre(j), mot or 'Baneado por un admin')
    if a == 'pardon':    return 'pardon %s' % nombre(j)
    if a == 'op':        return 'op %s' % nombre(j)
    if a == 'deop':      return 'deop %s' % nombre(j)
    if a == 'wl_add':    return 'whitelist add %s' % nombre(j)
    if a == 'wl_rem':    return 'whitelist remove %s' % nombre(j)
    if a == 'gamemode':
        if v not in MODOS: raise ValueError('Modo no valido')
        return 'gamemode %s %s' % (v, nombre(j))
    if a == 'heal':      return 'effect give %s minecraft:instant_health 1 10 true' % nombre(j)
    if a == 'feed':      return 'effect give %s minecraft:saturation 5 10 true' % nombre(j)
    if a == 'clear':     return 'clear %s' % nombre(j)
    if a == 'kill':      return 'kill %s' % nombre(j)
    if a == 'tell':      return 'tell %s %s' % (nombre(j), limpio(v, 200))
    if a == 'tp':        return 'tp %s %s' % (nombre(j), nombre(v))
    if a == 'give':
        if not RE_ITEM.match(str(v or '')): raise ValueError('Item no valido (ej. minecraft:diamond)')
        return 'give %s %s %d' % (nombre(j), v, entero(extra, 1, 6400, 1))
    if a == 'say':       return 'say %s' % limpio(v, 200)
    if a == 'guardar':   return 'save-all flush'
    if a == 'dia':       return 'time set day'
    if a == 'noche':     return 'time set night'
    if a == 'despejado': return 'weather clear'
    if a == 'lluvia':    return 'weather rain'
    if a == 'dificultad':
        if v not in ('peaceful', 'easy', 'normal', 'hard'): raise ValueError('Dificultad no valida')
        return 'difficulty %s' % v
    if a == 'gamerule':
        if v not in REGLAS: raise ValueError('Regla no permitida en el panel (usa la consola)')
        val = str(extra).lower()
        if val not in ('true', 'false') and not re.match(r'^\d{1,4}$', val): raise ValueError('Valor no valido')
        return 'gamerule %s %s' % (v, val)
    if a == 'wl_reload': return 'whitelist reload'
    if a == 'wl_on':     return 'whitelist on'
    if a == 'wl_off':    return 'whitelist off'
    return None


def leer_json_lista(archivo):
    try:
        return [x.get('name') for x in json.load(open(os.path.join(RAIZ, archivo), encoding='utf-8-sig')) if x.get('name')]
    except Exception:
        return []


def auditar(origen, texto):
    DB.auditar(origen, texto)


def buscar_java():
    import glob
    for p in sorted(glob.glob(os.path.join(RAIZ, '_java', 'jdk17-*', 'bin', 'java.exe' if WIN else 'java'))):
        return p
    return 'java'


def correr_sh(*a, timeout=40):
    r = subprocess.run([bash_exe(), os.path.join(RAIZ, 'conectar.sh')] + list(a), capture_output=True, text=True,
                       timeout=timeout, cwd=RAIZ, env=dict(os.environ, NO_COLOR='1'))
    return re.sub(r'\x1b\[[0-9;]*m', '', (r.stdout + r.stderr)).strip()


def bash_exe():
    if not WIN:
        return 'bash'
    for p in (r'C:\Program Files\Git\bin\bash.exe', r'C:\Program Files (x86)\Git\bin\bash.exe'):
        if os.path.exists(p):
            return p
    return 'bash'


def conexion_info(red=False):
    d = dict(modo=CFG.get('CONEXION', 'ninguno'), playit_java=CFG.get('PLAYIT_JAVA', ''), playit_voz=CFG.get('PLAYIT_VOZ', ''),
             puerto=PUERTO, puerto_voz=CFG.get('PUERTO_VOZ', '24454'))
    if WIN:
        try:
            out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq playit.exe', '/NH'], capture_output=True, text=True, timeout=10).stdout
            d['playit_activo'] = 'playit.exe' in out
        except Exception:
            d['playit_activo'] = None
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('8.8.8.8', 80)); d['ip_local'] = s.getsockname()[0]; s.close()
    except Exception:
        d['ip_local'] = None
    return d




def equipo_crear():
    """Equipo de vanilla 'otero': sin fuego amigo; las torretas K-Turrets no atacan a los miembros del equipo de su dueno."""
    for c in ('team add otero', 'team modify otero friendlyFire false', 'team modify otero seeFriendlyInvisibles true',
              'team modify otero color aqua'):
        try:
            rcon(c)
        except Exception as e:
            return 'Error: %s' % e
    nombres = sorted(set(leer_json_lista('whitelist.json')) | set(leer_json_lista('ops.json')))
    for n in nombres:
        if RE_NOMBRE.match(n):
            rcon('team join otero %s' % n)
    auditar('accion', 'equipo otero con %d jugadores' % len(nombres))
    return 'Equipo "otero" listo con %d jugador(es): sin fuego amigo y sus torretas no los atacan.' % len(nombres)


def accion(a, j, v, extra):
    if a == 'respaldo':        return RESP.ahora('manual (panel)')
    if a == 'upnp_info':       return correr_sh('info')
    if a == 'upnp_abrir':      return correr_sh('upnp')
    if a == 'upnp_cerrar':     return correr_sh('cerrar')
    if a == 'playit_iniciar':  return correr_sh('playit-bg')
    if a == 'playit_detener':  return correr_sh('playit-stop')
    if a == 'direcciones':     return correr_sh('direcciones', timeout=20)
    if a == 'equipo_crear':    return equipo_crear()
    if a == 'equipo_unir':
        txt, _ = rcon('team join otero %s' % nombre(j))
        return txt
    cmd = construir(a, j, v, extra)
    if cmd is None:
        raise ValueError('Accion desconocida')
    txt, ms = rcon(cmd)
    auditar('accion', cmd)
    if a == 'wl_add':  # que el nuevo amigo quede en el equipo (torretas no lo atacan)
        try:
            rcon('team join otero %s' % nombre(j))
        except Exception:
            pass
    return txt or '(hecho, sin respuesta de la consola)'


# ============ supervisor (energia, horarios, cuenta atras, "Cerrado") ============
_cache_arriba = [0.0, False]


def arriba():
    """True si el servidor de Minecraft responde (cache de 2 s)."""
    if time.time() - _cache_arriba[0] < 2:
        return _cache_arriba[1]
    try:
        info = estado_mc('127.0.0.1', PUERTO, 2)[2]
        ok = info.get('version', {}).get('name') != 'Cerrado'
    except Exception:
        ok = False
    _cache_arriba[0], _cache_arriba[1] = time.time(), ok
    return ok


def java_vivo():
    """iniciar.sh crea logs/.arrancando al lanzar Java y lo borra cuando Java termina (ignora marcadores de mas de 20 min)."""
    try:
        return time.time() - os.path.getmtime(os.path.join(RAIZ, 'logs', '.arrancando')) < 1200
    except OSError:
        return False


def python_exe():
    return sys.executable or 'python'


SUP = None
RESP = None


def iniciar_supervisor():
    global SUP, RESP, ENE
    RESP = respaldos.Respaldos(dict(raiz=RAIZ, mundo=lambda: CFG.get('NOMBRE_MUNDO', 'OteroRealm2026'), rcon=lambda c: rcon(c), arriba=arriba,
                                   auditar=lambda t: auditar('respaldo', t), python=python_exe(),
                                   pc=lambda: (actual.get('consola_ms'), (actual.get('sys') or {}).get('free')), db=DB))
    SUP = control.Supervisor(dict(raiz=RAIZ, puerto=PUERTO, rcon=lambda c: rcon(c), arriba=arriba, java_vivo=java_vivo,
                                  bash=bash_exe, auditar=lambda t: auditar('control', t), python=python_exe(),
                                  respaldo=lambda: RESP.ahora('antes de cerrar', espera=True), db=DB))
    atexit.register(SUP.apagar_todo)
    ENE = energia.Energia(dict(raiz=RAIZ, arriba=arriba, java_vivo=java_vivo, respaldando=lambda: bool(RESP.ocupado or RESP.subiendo),
                               auditar=lambda t: auditar('energia', t), evento=lambda n, t: DB.evento(n, t)))


def forzar_cierre():
    pid = pid_servidor()
    if not pid:
        return 'No encontre el proceso del servidor'
    subprocess.run(['taskkill', '/PID', str(pid), '/F'] if WIN else ['kill', '-9', str(pid)], capture_output=True, timeout=15)
    auditar('control', 'cierre forzado pid %d' % pid)
    return 'Proceso %d terminado a la fuerza' % pid


def poder(d):
    a = d.get('accion')
    seg = entero(d.get('segundos', 0), 0, 30 * 86400, 0)
    motivo = limpio(d.get('motivo'), 80)
    if a == 'iniciar':   return SUP.iniciar('manual')
    if a in ('apagar', 'reiniciar'): return SUP.programar(a, seg, motivo, 'manual')
    if a == 'cerrar_por':
        SUP.cerrar_por(entero(d.get('duracion', 3600), 60, 30 * 86400), motivo, aviso=seg or 60)
        return 'Cierre programado'
    if a == 'cancelar':  return SUP.cancelar()
    if a == 'posponer':  return SUP.posponer(seg or 600)
    if a == 'forzar':    return forzar_cierre()
    raise ValueError('Accion desconocida')


_disp = [0.0, None]


def disponibilidad():
    """96 tramos de 15 min de las ultimas 24 h: 1 = servidor arriba, 0 = abajo, None = sin datos (panel apagado)."""
    if time.time() - _disp[0] < 55 and _disp[1] is not None:
        return _disp[1]
    _disp[0], _disp[1] = time.time(), DB.disponibilidad()
    return _disp[1]


_firma = [0.0, '']


def firma_mods():
    """Igual que firma_mods() de comun.sh: sha256 de las lineas 'nombre tamano' ordenadas (primeros 16 hex)."""
    if time.time() - _firma[0] < 60 and _firma[1]:
        return _firma[1]
    d = os.path.join(RAIZ, 'mods')
    filas = sorted('%s %d' % (f, os.path.getsize(os.path.join(d, f))) for f in os.listdir(d) if f.endswith('.jar'))
    _firma[0], _firma[1] = time.time(), hashlib.sha256(('\n'.join(filas) + '\n').encode()).hexdigest()[:16]
    return _firma[1]


def pregen_estado():
    cfg = leer_cfg()
    d = {}
    try:
        for l in open(os.path.join(MON, 'pregen.txt'), encoding='utf-8'):
            if '=' in l:
                k, v = l.strip().split('=', 1)
                d[k] = v
    except OSError:
        pass
    if not d or d.get('mundo') != cfg.get('NOMBRE_MUNDO', 'OteroRealm2026'):
        est = 'sin'
    else:
        est = 'vigente' if d.get('firma') == firma_mods() else 'desactualizada'
    return dict(estado=est, radio=d.get('radio'), fecha=d.get('fecha'), candado_cerrado=cfg.get('MODPACK_CERRADO', 'false') == 'true')


# ============ servidor web local ============
TIPOS = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
         '.png': 'image/png', '.svg': 'image/svg+xml'}
ESTATICOS = {'/static/app.css', '/static/app.js', '/static/logo.png'}
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _host_ok(self):
        return self.headers.get('Host', '') in ('127.0.0.1:%d' % args.puerto, 'localhost:%d' % args.puerto)

    def _enviar(self, body, ctype, code=200, extra=None):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', CSP)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._enviar(json.dumps(obj, ensure_ascii=False).encode(), 'application/json; charset=utf-8', code)

    def do_GET(self):
        if not self._host_ok():
            return self._json({'error': 'host no permitido'}, 403)
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == '/api':
            res = SUP.resumen()
            with lock:
                ev = sorted(list(LG['eventos'])[-25:] + res['eventos'], key=lambda e: e['t'])[-30:]
                return self._json(dict(actual=actual, historial=list(historial)[-240:], eventos=ev,
                                       intervalo=args.intervalo, externo=args.externo, control=res, pregen=pregen_estado(),
                                       respaldo=dict(ultimo=RESP.est.get('ultimo'), actividad_min=round(RESP.est['actividad_min'], 1), ocupado=RESP.ocupado,
                                                     nube=bool(RESP.cfg.get('nube')), llave_propia=respaldos.llave_propia(RAIZ)),
                                       energia=dict(activo=ENE.leer()['activo'], apagando_en=ENE.apagado_en)))
        if u.path == '/api/respaldos':
            return self._json(RESP.info())
        if u.path == '/api/metricas':
            r = q.get('rango', ['24h'])[0]
            return self._json(DB.serie(datos.RANGOS.get(r, 86400)))
        if u.path == '/api/auditoria':
            return self._json(dict(auditoria=DB.lista('auditoria', entero(q.get('n', ['100'])[0], 1, 500, 100)), eventos=DB.lista('eventos', 50)))
        if u.path == '/api/actividad':
            dia = q.get('dia', [''])[0]
            if not re.match(r'^\d{4}-\d{2}-\d{2}$', dia):
                dia = time.strftime('%Y-%m-%d')
            return self._json(ACT.dia(dia))
        if u.path == '/api/actividad/historial':
            return self._json(ACT.historial(entero(q.get('dias', ['30'])[0], 7, 180, 30)))
        if u.path == '/api/energia':
            return self._json(ENE.resumen())
        if u.path == '/api/disponibilidad':
            return self._json(dict(buckets=disponibilidad()))
        if u.path == '/api/estado':
            return self._json(SUP.resumen())
        if u.path == '/api/horario':
            return self._json(SUP.get_horario())
        if u.path == '/api/jugadores':
            return self._json(dict(online=actual.get('nombres', []), whitelist=leer_json_lista('whitelist.json'),
                                   ops=leer_json_lista('ops.json'), baneados=leer_json_lista('banned-players.json')))
        if u.path == '/api/log':
            return self._json(dict(lineas=cola_log(entero(q.get('n', ['150'])[0], 10, 500, 150), q.get('f', [''])[0][:20])))
        if u.path == '/api/conexion':
            return self._json(conexion_info())
        if u.path in ('/', '/index.html'):
            html = open(os.path.join(PANEL_DIR, 'index.html'), 'r', encoding='utf-8').read().replace('__TOKEN__', TOKEN)
            return self._enviar(html.encode(), TIPOS['.html'], extra={'X-Frame-Options': 'DENY'})
        if u.path in ESTATICOS:
            f = os.path.join(PANEL_DIR, u.path.split('/')[-1])
            if os.path.isfile(f):
                return self._enviar(open(f, 'rb').read(), TIPOS.get(os.path.splitext(f)[1], 'application/octet-stream'))
        self._json({'error': 'no existe'}, 404)

    def do_POST(self):
        if not self._host_ok():
            return self._json({'error': 'host no permitido'}, 403)
        origen = self.headers.get('Origin')
        if origen and origen not in ('http://127.0.0.1:%d' % args.puerto, 'http://localhost:%d' % args.puerto):
            return self._json({'error': 'origen no permitido'}, 403)
        if not hmac.compare_digest(self.headers.get('X-Token', ''), TOKEN) or 'application/json' not in self.headers.get('Content-Type', ''):
            return self._json({'error': 'token invalido'}, 403)
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if n > 20000:
                return self._json({'error': 'peticion muy grande'}, 413)
            d = json.loads(self.rfile.read(n) or b'{}')
            if self.path == '/api/cmd':
                cmd = limpio(d.get('cmd'), 500).lstrip('/')
                if not cmd:
                    raise ValueError('Comando vacio')
                txt, ms = rcon(cmd)
                auditar('consola', cmd)
                return self._json(dict(ok=True, salida=txt or '(sin respuesta)', ms=round(ms, 1)))
            if self.path == '/api/accion':
                return self._json(dict(ok=True, salida=accion(d.get('accion'), d.get('jugador'), d.get('valor'), d.get('extra'))))
            if self.path == '/api/poder':
                auditar('poder', json.dumps(d, ensure_ascii=False)[:200])
                return self._json(dict(ok=True, salida=poder(d)))
            if self.path == '/api/horario':
                return self._json(dict(ok=True, horario=SUP.set_horario(d), salida='Horario guardado'))
            if self.path == '/api/energia':
                if d.get('accion') == 'cancelar':
                    return self._json(dict(ok=True, salida=ENE.cancelar()))
                cfg, sync = ENE.guardar({k: d[k] for k in ('activo', 'accion', 'apagar', 'encender', 'dias') if k in d})
                txt = ('Modo servidor ACTIVADO: la PC se %s desde las %s y vuelve a las %s' % ('suspende' if cfg['accion'] == 'suspender' else 'apaga', cfg['apagar'], cfg['encender'])
                       if cfg['activo'] else 'Modo servidor desactivado: uso personal (la PC no se duerme ni se enciende sola)')
                return self._json(dict(ok=True, energia=ENE.resumen(), salida=txt + '. ' + sync))
            if self.path == '/api/respaldos':
                a = d.get('accion')
                auditar('respaldos', json.dumps(d, ensure_ascii=False)[:200])
                if a == 'ahora':      return self._json(dict(ok=True, salida=RESP.ahora('manual (panel)')))
                if a == 'completo':   return self._json(dict(ok=True, salida=RESP.ahora('completo manual', completo=True)))
                if a == 'nube':       return self._json(dict(ok=True, salida=RESP.subir_nube()))
                if a == 'config':     return self._json(dict(ok=True, cfg=RESP.set_cfg(d.get('cfg', {})), salida='Reglas de respaldo guardadas'))
                if a == 'restaurar':
                    rid = re.sub(r'[^0-9A-Za-z_]', '', str(d.get('id', '')))
                    return self._json(dict(ok=True, salida='Restaurado en: ' + RESP.restaurar(rid) + '\nPara usarlo: apaga el servidor, renombra el mundo actual y copia esa carpeta en su lugar.'))
                raise ValueError('Accion desconocida')
            return self._json({'error': 'no existe'}, 404)
        except ValueError as e:
            return self._json(dict(ok=False, salida=str(e)), 400)
        except Exception as e:
            return self._json(dict(ok=False, salida='Error: %s' % e), 500)


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False      # en Windows SO_REUSEADDR deja abrir el MISMO puerto dos veces (paneles duplicados)
    daemon_threads = True


def solo_datos():
    """Recolector sin interfaz: un candado en el puerto del panel + 1 evita dos recolectores a la vez."""
    global DB, ACT
    if panel_activo():
        print('Ya hay un panel guardando los datos: el recolector no hace falta.', flush=True)
        return
    try:
        candado = socket.socket(); candado.bind(('127.0.0.1', args.puerto + 1)); candado.listen(1)
    except OSError:
        print('Ya hay un recolector en marcha.', flush=True)
        return
    DB = datos.Datos(os.path.join(MON, 'otero.db'))
    ACT = actividad.Actividad(DB, RAIZ, lambda: CFG.get('NOMBRE_MUNDO', 'OteroRealm2026'), rcon,
                              afk_min=entero(CFG.get('AFK_MINUTOS', 5), 1, 120, 5), intervalo=args.intervalo)
    print('Recolector sin interfaz: datos en %s (cada %d s)' % (MON, args.intervalo), flush=True)
    try:
        bucle()
    except KeyboardInterrupt:
        pass
    finally:
        ACT.actualizar_resumen()
        DB.cerrar(); candado.close()


if __name__ == '__main__' and args.solo_datos:
    solo_datos()
    sys.exit(0)

if __name__ == '__main__':
    try:
        web = Servidor(('127.0.0.1', args.puerto), H)   # primero el puerto: si ya hay un panel, este proceso sale sin tocar nada
    except OSError:
        print('Ya hay un panel en el puerto %d: no se inicia otro.' % args.puerto, flush=True)
        sys.exit(0)
    DB = datos.Datos(os.path.join(MON, 'otero.db'))
    migrado = DB.migrar_archivos(MON)
    if any(migrado.values()):
        print('Datos anteriores pasados a otero.db:', {k: v for k, v in migrado.items() if v}, flush=True)
    ACT = actividad.Actividad(DB, RAIZ, lambda: CFG.get('NOMBRE_MUNDO', 'OteroRealm2026'), rcon,
                              afk_min=entero(CFG.get('AFK_MINUTOS', 5), 1, 120, 5), intervalo=args.intervalo)
    LIM = limite.Limite(DB, rcon, lambda t: auditar('limite', t), CFG)
    iniciar_supervisor()
    DIS = avisos_discord.Discord(DB, lambda: leer_cfg().get('DISCORD_WEBHOOK', ''), lambda t: auditar('discord', t))
    threading.Thread(target=bucle, daemon=True).start()
    print('Panel Otero Realm en http://127.0.0.1:%d (datos en %s)' % (args.puerto, MON), flush=True)
    try:
        web.serve_forever()
    except KeyboardInterrupt:
        pass
