"""Modo servidor: la PC se apaga sola después del cierre y el BIOS (HP BIOS Power-On) la vuelve a encender.

El estado vive en monitor/modo-servidor.json (lo leen el panel, iniciar.sh y modo-servidor.ps1):
  {"activo": true, "apagar": "02:45", "encender": "18:40", "dias": [0, 1, 2, 3, 4, 5, 6]}   (dias: 0 = lunes)
- activo: candado. Con false la PC se comporta normal: no se apaga sola, no se cierran apps y el BIOS no la enciende.
- apagar: desde esa hora (y durante VENTANA_H horas) el panel apaga la PC en cuanto se cumplan TODAS las condiciones:
  servidor apagado, sin respaldo en curso y nadie usando la PC (sesión activa con actividad reciente).
- encender / dias: los programa modo-servidor.ps1 -Sincronizar en el BIOS; lo dispara la tarea "Otero Realm\\Energia",
  que corre con privilegios altos sin pedir permiso cada vez (la registra MODO-SERVIDOR.bat instalar).
"""
import datetime as dt
import json
import os
import re
import subprocess
import time

TAREA_SYNC = r'\Otero Realm\Energia'
TAREA_PANEL = r'\Otero Realm\Panel'
VENTANA_H = 4            # horas después de 'apagar' en las que todavía se intenta apagar
AVISO_S = 120            # segundos de aviso de Windows antes de apagar (se puede cancelar)
SESION_OCUPADA_MIN = 20  # una sesión activa con menos minutos de inactividad que esto cuenta como "alguien la usa"
RECIEN_ENCENDIDA_MIN = 30  # si la PC lleva menos que esto encendida (p. ej. la prendió alguien a mano), no se apaga
BASE = dict(activo=False, apagar='02:45', encender='18:40', dias=list(range(7)))
RE_HM = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')
SIN_VENTANA = 0x08000000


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


class Energia:
    """ctx: raiz, arriba(), java_vivo(), respaldando(), auditar(txt), evento(nivel, txt) y opcionalmente
    quser(), apagar(segundos, mensaje), cancelar(), correr_tarea(nombre) para las pruebas."""

    def __init__(self, ctx):
        self.c = ctx
        self.ruta = os.path.join(ctx['raiz'], 'monitor', 'modo-servidor.json')
        self.ruta_sync = os.path.join(ctx['raiz'], 'monitor', 'modo-servidor-bios.txt')
        self.emitido = None          # inicio de la ventana para la que ya se mandó apagar
        self.espera = ''
        self.apagado_en = None

    # ---------- estado ----------
    def leer(self):
        d = dict(BASE)
        try:
            d.update(json.load(open(self.ruta, encoding='utf-8-sig')))
        except (OSError, ValueError):
            pass
        return d

    def guardar(self, nuevo):
        d = self.leer()
        if 'activo' in nuevo:
            d['activo'] = bool(nuevo['activo'])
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
        self.c['auditar']('modo servidor %s · apagar %s · encender %s · dias %s' % (
            'ACTIVADO' if d['activo'] else 'desactivado', d['apagar'], d['encender'], ','.join(map(str, d['dias'])) or 'ninguno'))
        return d, self.sincronizar()

    def sincronizar(self):
        """Pide a la tarea con privilegios altos que lleve encender/dias al BIOS (y las horas activas de Windows Update)."""
        if 'correr_tarea' in self.c:
            return self.c['correr_tarea'](TAREA_SYNC)
        try:
            r = subprocess.run(['schtasks', '/run', '/tn', TAREA_SYNC], capture_output=True, text=True, timeout=20,
                               creationflags=SIN_VENTANA if os.name == 'nt' else 0)
        except (OSError, subprocess.TimeoutExpired) as e:
            return 'No se pudo pedir la sincronizacion del BIOS: %s' % e
        if r.returncode:
            return 'Falta instalar el modo servidor (MODO-SERVIDOR.bat instalar): el BIOS no se actualizo.'
        return 'BIOS en sincronizacion'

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

    # ---------- apagado ----------
    def _quser(self):
        if 'quser' in self.c:
            return self.c['quser']()
        try:
            return subprocess.run(['quser'], capture_output=True, text=True, timeout=10, creationflags=SIN_VENTANA).stdout
        except (OSError, subprocess.TimeoutExpired):
            return ''

    def alguien_la_usa(self):
        ocupadas = [u for u, m in sesiones_activas(self._quser()) if m < SESION_OCUPADA_MIN]
        return ocupadas

    def revisar(self, ahora=None):
        """Lo llama el bucle del panel en cada medición. Devuelve True si mandó apagar."""
        ahora = ahora or dt.datetime.now()
        d = self.leer()
        if not d['activo']:
            self.espera = ''
            return False
        ini = inicio_ventana(ahora, d['apagar'])
        if ahora - ini >= dt.timedelta(hours=VENTANA_H):
            self.espera = 'Fuera de la ventana de apagado (desde las %s, %d h)' % (d['apagar'], VENTANA_H)
            return False
        if self.emitido == ini:
            return False
        encendida = self.c['uptime_min']() if 'uptime_min' in self.c else minutos_encendida()
        if encendida < RECIEN_ENCENDIDA_MIN:
            self.espera = 'Esperando: la PC se encendió hace %d min (mínimo %d)' % (encendida, RECIEN_ENCENDIDA_MIN)
            return False
        if self.c['arriba']() or self.c['java_vivo']():
            self.espera = 'Esperando: el servidor sigue encendido'
            return False
        if self.c['respaldando']():
            self.espera = 'Esperando: hay un respaldo en curso'
            return False
        usan = self.alguien_la_usa()
        if usan:
            self.espera = 'Esperando: la PC se está usando (%s)' % ', '.join(usan)
            return False
        self.emitido = ini
        self.espera = ''
        self.apagado_en = (ahora + dt.timedelta(seconds=AVISO_S)).isoformat(timespec='seconds')
        msg = 'Otero Realm (modo servidor): la PC se apaga en %d s. Se enciende sola a las %s. Para cancelar: panel o "shutdown /a".' % (AVISO_S, d['encender'])
        self._apagar(AVISO_S, msg)
        self.c['auditar']('modo servidor: apagado de la PC en %d s (vuelve a las %s)' % (AVISO_S, d['encender']))
        self.c['evento']('INFO', 'Apagado programado de la PC en %d s' % AVISO_S)
        return True

    def _apagar(self, seg, msg):
        if 'apagar' in self.c:
            return self.c['apagar'](seg, msg)
        subprocess.run(['shutdown', '/s', '/t', str(seg), '/c', msg[:500]], capture_output=True, timeout=15,
                       creationflags=SIN_VENTANA if os.name == 'nt' else 0)

    def cancelar(self):
        """Cancela un apagado en curso y no lo reintenta en esta ventana."""
        if 'cancelar' in self.c:
            r = self.c['cancelar']()
        else:
            r = subprocess.run(['shutdown', '/a'], capture_output=True, text=True, timeout=15,
                               creationflags=SIN_VENTANA if os.name == 'nt' else 0).returncode == 0
        self.apagado_en = None
        self.c['auditar']('modo servidor: apagado cancelado')
        return 'Apagado cancelado' if r else 'No habia un apagado en curso'
