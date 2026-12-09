"""Modo servidor: la PC se suspende (o se apaga) sola después del cierre y vuelve a encenderse a la hora de apertura.

El estado vive en monitor/modo-servidor.json (lo leen el panel, iniciar.sh y modo-servidor.ps1):
  {"activo": true, "accion": "suspender", "apagar": "02:45", "encender": "18:40", "dias": [0, 1, 2, 3, 4, 5, 6]}   (dias: 0 = lunes)
- activo: candado. Con false la PC se comporta normal: no se duerme ni se apaga sola, no se cierran apps y no se despierta sola.
- accion: "suspender" (por defecto; la sesión de Windows, la terminal de Claude Code y su Remote Control siguen abiertas y
  despierta un temporizador de Windows) o "apagar" (consume aún menos; lo enciende el BIOS de HP, pero se pierde la sesión).
- apagar: desde esa hora (y durante VENTANA_H horas) el panel duerme/apaga la PC en cuanto se cumplan TODAS las condiciones:
  servidor apagado, sin respaldo en curso, nadie usando la PC y más de RECIEN_ENCENDIDA_MIN minutos encendida.
- encender / dias: los programa modo-servidor.ps1 -Sincronizar (temporizador de Windows y BIOS Power-On); lo dispara la tarea
  "Otero Realm\\Energia", que corre con privilegios altos sin pedir permiso cada vez (la registra MODO-SERVIDOR.bat instalar).
Además, mientras el servidor está encendido, el panel le pide a Windows que no se duerma por inactividad.
"""
import datetime as dt
import json
import os
import re
import subprocess
import threading
import time

TAREA_SYNC = r'\Otero Realm\Energia'
TAREA_PANEL = r'\Otero Realm\Panel'
VENTANA_H = 4            # horas después de 'apagar' en las que todavía se intenta dormir/apagar
AVISO_S = 120            # segundos de aviso antes de dormir/apagar (se puede cancelar)
SESION_OCUPADA_MIN = 20  # una sesión activa con menos minutos de inactividad que esto cuenta como "alguien la usa"
RECIEN_ENCENDIDA_MIN = 30  # si la PC lleva menos que esto encendida (p. ej. la prendió alguien a mano), no se duerme
ACCIONES = ('suspender', 'apagar')
BASE = dict(activo=False, accion='suspender', apagar='02:45', encender='18:20', dias=list(range(7)))
RE_HM = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')
SIN_VENTANA = 0x08000000
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001


def _hm(t):
    h, m = t.split(':')
    return int(h), int(m)


def inicio_ventana(ahora, apagar):
    """Último momento 'apagar' que ya pasó (hoy o ayer)."""
    h, m = _hm(apagar)
    t = ahora.replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t <= ahora else t - dt.timedelta(days=1)


def minutos_inactivo(txt):
    """Columna IDLE TIME de quser: 'none'/'.'/'ninguno' = 0, '5' = min, '1:05' = h:min, '2+03:00' = días+h:min."""
    txt = txt.strip().lower()
    if txt in ('none', '.', 'ninguno', 'ninguna', ''):
        return 0
    d = 0
    if '+' in txt:
        a, txt = txt.split('+', 1)
        d = int(a)
    if ':' in txt:
        h, m = txt.split(':', 1)
        return d * 1440 + int(h) * 60 + int(m)
    return d * 1440 + int(txt)


def minutos_encendida():
    if os.name != 'nt':
        try:
            return float(open('/proc/uptime').read().split()[0]) / 60
        except (OSError, ValueError):
            return 1e9
    import ctypes
    k = ctypes.windll.kernel32
    k.GetTickCount64.restype = ctypes.c_ulonglong
    return k.GetTickCount64() / 60000


def sesiones_activas(salida_quser):
    """[(usuario, minutos_inactivo)] de las sesiones en estado Active/Activo."""
    out = []
    for l in salida_quser.splitlines()[1:]:
        p = l.replace('>', ' ').split()
        idx = next((i for i, x in enumerate(p) if x.lower() in ('active', 'activo')), None)
        if idx is None or idx + 1 >= len(p):
            continue
        try:
            out.append((p[0], minutos_inactivo(p[idx + 1])))
        except ValueError:
            out.append((p[0], 0))       # formato raro: mejor suponer que la están usando
    return out


def suspender_windows():
    """Suspensión (S3) con los temporizadores de activación permitidos. Habilita SeShutdownPrivilege en el proceso
    (el panel puede correr sin sesión, como tarea S4U) y, si no se puede, usa rundll32."""
    import ctypes
    from ctypes import wintypes
    adv, k32, pp = ctypes.windll.advapi32, ctypes.windll.kernel32, ctypes.windll.powrprof

    class LUID(ctypes.Structure):
        _fields_ = [('LowPart', wintypes.DWORD), ('HighPart', wintypes.LONG)]

    class TOKEN_PRIVILEGES(ctypes.Structure):
        _fields_ = [('PrivilegeCount', wintypes.DWORD), ('Luid', LUID), ('Attributes', wintypes.DWORD)]

    token = wintypes.HANDLE()
    if adv.OpenProcessToken(k32.GetCurrentProcess(), 0x0020 | 0x0008, ctypes.byref(token)):   # ADJUST_PRIVILEGES | QUERY
        luid = LUID()
        if adv.LookupPrivilegeValueW(None, 'SeShutdownPrivilege', ctypes.byref(luid)):
            tp = TOKEN_PRIVILEGES(1, luid, 0x00000002)                                         # SE_PRIVILEGE_ENABLED
            adv.AdjustTokenPrivileges(token, False, ctypes.byref(tp), 0, None, None)
        k32.CloseHandle(token)
    # SetSuspendState(hibernar=False, forzar=False, desactivar_despertadores=False)
    if not pp.SetSuspendState(False, False, False):
        subprocess.run(['rundll32.exe', 'powrprof.dll,SetSuspendState', '0,1,0'], timeout=30, creationflags=SIN_VENTANA)


class Energia:
    """ctx: raiz, arriba(), java_vivo(), respaldando(), auditar(txt), evento(nivel, txt) y opcionalmente para las pruebas:
    quser(), uptime_min(), apagar(segundos, mensaje), suspender(), avisar(mensaje), cancelar(), correr_tarea(nombre),
    temporizador(segundos, funcion) y despierta(bool)."""

    def __init__(self, ctx):
        self.c = ctx
        self.ruta = os.path.join(ctx['raiz'], 'monitor', 'modo-servidor.json')
        self.ruta_sync = os.path.join(ctx['raiz'], 'monitor', 'modo-servidor-bios.txt')
        self.emitido = None          # inicio de la ventana para la que ya se mandó dormir/apagar
        self.espera = ''
        self.apagado_en = None
        self.timer = None            # suspensión pendiente (cancelable)
        self._despierta = None

    # ---------- estado ----------
    def leer(self):
        d = dict(BASE)
        try:
            d.update(json.load(open(self.ruta, encoding='utf-8-sig')))
        except (OSError, ValueError):
            pass
        if d.get('accion') not in ACCIONES:
            d['accion'] = 'suspender'
        return d

    def guardar(self, nuevo):
        d = self.leer()
        if 'activo' in nuevo:
            d['activo'] = bool(nuevo['activo'])
        if 'accion' in nuevo:
            if nuevo['accion'] not in ACCIONES:
                raise ValueError('Accion no valida: %s' % nuevo['accion'])
            d['accion'] = nuevo['accion']
        for k in ('apagar', 'encender'):
            if k in nuevo:
                if not RE_HM.match(str(nuevo[k])):
                    raise ValueError('Hora no valida: %s' % nuevo[k])
                d[k] = str(nuevo[k])
        if 'dias' in nuevo:
            dias = sorted({int(x) for x in nuevo['dias'] if 0 <= int(x) <= 6})
            d['dias'] = dias
        os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
        tmp = self.ruta + '.tmp'
        json.dump(d, open(tmp, 'w', encoding='utf-8'), indent=1)
        os.replace(tmp, self.ruta)
        self.c['auditar']('modo servidor %s · %s desde %s · encender %s · dias %s' % (
            'ACTIVADO' if d['activo'] else 'desactivado', d['accion'], d['apagar'], d['encender'], ','.join(map(str, d['dias'])) or 'ninguno'))
        return d, self.sincronizar()

    def sincronizar(self):
        """Pide a la tarea con privilegios altos que programe el despertar (Windows + BIOS) y las horas activas de Windows Update."""
        if 'correr_tarea' in self.c:
            return self.c['correr_tarea'](TAREA_SYNC)
        try:
            r = subprocess.run(['schtasks', '/run', '/tn', TAREA_SYNC], capture_output=True, text=True, timeout=20,
                               creationflags=SIN_VENTANA if os.name == 'nt' else 0)
        except (OSError, subprocess.TimeoutExpired) as e:
            return 'No se pudo pedir la sincronizacion: %s' % e
        if r.returncode:
            return 'Falta instalar el modo servidor (MODO-SERVIDOR.bat instalar): no se programo el encendido.'
        return 'Encendido en sincronizacion'

    def instalado(self):
        if os.name != 'nt':
            return False
        try:
            r = subprocess.run(['schtasks', '/query', '/tn', TAREA_SYNC], capture_output=True, timeout=10, creationflags=SIN_VENTANA)
            return r.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    def ultimo_sync(self):
        try:
            return open(self.ruta_sync, encoding='utf-8-sig').read().strip()[:400]
        except OSError:
            return ''

    def resumen(self, ahora=None):
        ahora = ahora or dt.datetime.now()
        d = self.leer()
        ini = inicio_ventana(ahora, d['apagar'])
        prox = ini if ahora - ini < dt.timedelta(hours=VENTANA_H) and self.emitido != ini else ini + dt.timedelta(days=1)
        return dict(d, instalado=self.instalado(), bios=self.ultimo_sync(), espera=self.espera if d['activo'] else '',
                    proximo_apagado=prox.isoformat(timespec='minutes') if d['activo'] else None,
                    apagando_en=self.apagado_en)

    # ---------- que Windows no se duerma con el servidor encendido ----------
    def mantener_despierta(self, servidor_encendido):
        """Llamar siempre desde el mismo hilo (el bucle del panel): el estado de ejecución de Windows es por hilo."""
        quiere = bool(servidor_encendido)
        if quiere == self._despierta:
            return
        self._despierta = quiere
        if 'despierta' in self.c:
            return self.c['despierta'](quiere)
        if os.name == 'nt':
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if quiere else 0))

    # ---------- dormir / apagar ----------
    def _quser(self):
        if 'quser' in self.c:
            return self.c['quser']()
        try:
            return subprocess.run(['quser'], capture_output=True, text=True, timeout=10, creationflags=SIN_VENTANA).stdout
        except (OSError, subprocess.TimeoutExpired):
            return ''

    def alguien_la_usa(self):
        return [u for u, m in sesiones_activas(self._quser()) if m < SESION_OCUPADA_MIN]

    def _motivo_espera(self, comprobar_encendida=True):
        """Texto de por qué todavía no se puede dormir/apagar, o '' si se puede."""
        if comprobar_encendida:
            encendida = self.c['uptime_min']() if 'uptime_min' in self.c else minutos_encendida()
            if encendida < RECIEN_ENCENDIDA_MIN:
                return 'Esperando: la PC se encendió hace %d min (mínimo %d)' % (encendida, RECIEN_ENCENDIDA_MIN)
        if self.c['arriba']() or self.c['java_vivo']():
            return 'Esperando: el servidor sigue encendido'
        if self.c['respaldando']():
            return 'Esperando: hay un respaldo en curso'
        usan = self.alguien_la_usa()
        if usan:
            return 'Esperando: la PC se está usando (%s)' % ', '.join(usan)
        return ''

    def revisar(self, ahora=None):
        """Lo llama el bucle del panel en cada medición. Devuelve True si programó dormir/apagar."""
        ahora = ahora or dt.datetime.now()
        d = self.leer()
        if not d['activo']:
            self.espera = ''
            return False
        ini = inicio_ventana(ahora, d['apagar'])
        if ahora - ini >= dt.timedelta(hours=VENTANA_H):
            self.espera = 'Fuera de la ventana (desde las %s, %d h)' % (d['apagar'], VENTANA_H)
            return False
        if self.emitido == ini:
            return False
        self.espera = self._motivo_espera()
        if self.espera:
            return False
        self.emitido = ini
        self.apagado_en = (ahora + dt.timedelta(seconds=AVISO_S)).isoformat(timespec='seconds')
        verbo = 'se suspende' if d['accion'] == 'suspender' else 'se apaga'
        msg = 'Otero Realm (modo servidor): la PC %s en %d s y vuelve a las %s. Para cancelar: panel%s.' % (
            verbo, AVISO_S, d['encender'], '' if d['accion'] == 'suspender' else ' o "shutdown /a"')
        if d['accion'] == 'apagar':
            self._apagar(AVISO_S, msg)
        else:
            self._avisar(msg)
            fn = self._suspender_si_sigue
            self.timer = self.c['temporizador'](AVISO_S, fn) if 'temporizador' in self.c else threading.Timer(AVISO_S, fn)
            if hasattr(self.timer, 'start'):
                self.timer.daemon = True
                self.timer.start()
        self.c['auditar']('modo servidor: la PC %s en %d s (vuelve a las %s)' % (verbo, AVISO_S, d['encender']))
        self.c['evento']('INFO', 'La PC %s en %d s' % (verbo, AVISO_S))
        return True

    def _suspender_si_sigue(self):
        """Al terminar el aviso se vuelve a comprobar todo: si alguien encendió el servidor o empezó a usar la PC, no se duerme."""
        self.timer = None
        motivo = self._motivo_espera(comprobar_encendida=False)
        if motivo or not self.leer()['activo']:
            self.apagado_en = None
            self.c['auditar']('modo servidor: suspensión anulada (%s)' % (motivo or 'candado desactivado'))
            return False
        self.apagado_en = None
        self.c['auditar']('modo servidor: suspendiendo la PC')
        if 'suspender' in self.c:
            self.c['suspender']()
        else:
            suspender_windows()
        return True

    def _avisar(self, msg):
        if 'avisar' in self.c:
            return self.c['avisar'](msg)
        try:   # mensaje emergente en las sesiones abiertas (Windows Pro); si no existe msg.exe, no pasa nada
            subprocess.run(['msg', '*', '/time:%d' % (AVISO_S - 5), msg[:250]], capture_output=True, timeout=10, creationflags=SIN_VENTANA)
        except (OSError, subprocess.TimeoutExpired):
            pass

    def _apagar(self, seg, msg):
        if 'apagar' in self.c:
            return self.c['apagar'](seg, msg)
        subprocess.run(['shutdown', '/s', '/t', str(seg), '/c', msg[:500]], capture_output=True, timeout=15,
                       creationflags=SIN_VENTANA if os.name == 'nt' else 0)

    def cancelar(self):
        """Cancela una suspensión o un apagado en curso y no lo reintenta en esta ventana."""
        if self.timer is not None:
            self.timer.cancel()
            self.timer = None
            r = True
        elif 'cancelar' in self.c:
            r = self.c['cancelar']()
        else:
            r = subprocess.run(['shutdown', '/a'], capture_output=True, text=True, timeout=15,
                               creationflags=SIN_VENTANA if os.name == 'nt' else 0).returncode == 0
        self.apagado_en = None
        self.c['auditar']('modo servidor: suspensión/apagado cancelado')
        return 'Cancelado: la PC sigue encendida' if r else 'No habia nada en curso'
