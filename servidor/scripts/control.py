#!/usr/bin/env python3
"""Control de energia, horarios y avisos de Otero Realm (solo biblioteca estandar).

- estado_deseado(): funcion PURA que decide si el servidor debe estar abierto segun el horario semanal y los cierres puntuales.
- Supervisor: enciende/apaga/reinicia el servidor, cuenta atras con avisos dentro del juego, horario automatico,
  reinicio diario y el mini-servidor "Cerrado" (scripts/cerrado.exe) mientras el servidor esta apagado.
Lo usa scripts/monitor.py (panel web). No abre puertos por si mismo salvo el mini-servidor Cerrado."""
import datetime as dt
import json
import os
import re
import socket
import subprocess
import threading
import time
import uuid

DIAS = ['lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado', 'domingo']
DIAS_CORTO = ['lun', 'mar', 'mie', 'jue', 'vie', 'sab', 'dom']
HORARIO_BASE = {
    'activo': False,                      # el horario solo manda si esto es True
    'semanal_activo': True,
    'semanal': {str(i): [['00:00', '24:00']] for i in range(7)},
    'cierres': [],                        # {id, desde, hasta, motivo}  (ISO local: 2026-12-10T22:00)
    'reinicio_diario': {'activo': False, 'hora': '05:00'},
    'avisos': [600, 300, 60, 30, 10, 5, 4, 3, 2, 1],
    'respaldo_antes': False,
}


# ======================= horario (puro, sin efectos) =======================
def _hm(txt):
    h, m = txt.split(':')
    return int(h) * 60 + int(m)


def _iso(txt):
    return dt.datetime.fromisoformat(txt)


def _restar(base, cortes):
    """base y cortes: listas de (ini, fin). Devuelve base - cortes."""
    res = []
    for a, b in base:
        trozos = [(a, b)]
        for c, d in cortes:
            nuevos = []
            for x, y in trozos:
                if d <= x or c >= y:
                    nuevos.append((x, y))
                else:
                    if c > x:
                        nuevos.append((x, c))
                    if d < y:
                        nuevos.append((d, y))
            trozos = nuevos
        res += trozos
    return sorted(res)


def _unir(ivs):
    out = []
    for a, b in sorted(ivs):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def intervalos_abiertos(ahora, h, dias_atras=2, dias_adelante=35):
    """Intervalos (ini, fin) en los que el servidor debe estar abierto, en la ventana alrededor de 'ahora'."""
    ini = (ahora - dt.timedelta(days=dias_atras)).replace(hour=0, minute=0, second=0, microsecond=0)
    fin = ini + dt.timedelta(days=dias_atras + dias_adelante)
    if h.get('semanal_activo', True):
        base = []
        dia = ini
        while dia < fin:
            for r in h.get('semanal', {}).get(str(dia.weekday()), []):
                a, b = _hm(r[0]), _hm(r[1])
                if b > a:
                    base.append((dia + dt.timedelta(minutes=a), dia + dt.timedelta(minutes=b)))
            dia += dt.timedelta(days=1)
        base = _unir(base)
    else:
        base = [(ini, fin)]
    cortes = []
    for c in h.get('cierres', []):
        try:
            cortes.append((_iso(c['desde']), _iso(c['hasta'])))
        except (KeyError, ValueError):
            pass
    return _restar(base, _unir(cortes)), (ini, fin)


def minutos_abierto(ahora, h):
    """Minutos que lleva abierto el periodo actual del horario (None si ahora está cerrado). Busca hacia atrás de 15 en 15 min
    y luego de minuto en minuto; un periodo que cruza la medianoche (p. ej. 18:30-02:00) cuenta como uno solo (hasta 7 días)."""
    if not estado_deseado(ahora, h)['abierto']:
        return None
    ini = ahora
    for _ in range(7 * 96):
        prev = ini - dt.timedelta(minutes=15)
        if not estado_deseado(prev, h)['abierto']:
            break
        ini = prev
    for _ in range(15):
        prev = ini - dt.timedelta(minutes=1)
        if not estado_deseado(prev, h)['abierto']:
            break
        ini = prev
    return (ahora - ini).total_seconds() / 60


def estado_deseado(ahora, h):
    """-> dict(abierto, hasta, motivo). 'hasta' = cuando cambia el estado (None si no hay cambio en ~5 semanas)."""
    ivs, (ini, fin) = intervalos_abiertos(ahora, h)
    for a, b in ivs:
        if a <= ahora < b:
            return dict(abierto=True, hasta=None if b >= fin else b, motivo='')
    futuros = [a for a, _ in ivs if a > ahora]
    sig = futuros[0] if futuros else None
    motivo = 'Fuera de horario'
    for c in h.get('cierres', []):
        try:
            if _iso(c['desde']) <= ahora < _iso(c['hasta']):
                motivo = c.get('motivo') or 'Cerrado temporalmente'
                break
        except (KeyError, ValueError):
            pass
    return dict(abierto=False, hasta=sig, motivo=motivo)


def texto_regreso(t, ahora=None):
    """'hoy 16:00', 'manana 16:00' o 'sab 12 dic 16:00'."""
    if t is None:
        return 'pronto'
    ahora = ahora or dt.datetime.now()
    d = (t.date() - ahora.date()).days
    hm = t.strftime('%H:%M')
    if d == 0:
        return 'hoy a las ' + hm
    if d == 1:
        return 'manana a las ' + hm
    return '%s %d a las %s' % (DIAS_CORTO[t.weekday()], t.day, hm)


def texto_duracion(seg):
    seg = int(seg)
    if seg >= 3600 and seg % 3600 == 0:
        n = seg // 3600
        return '%d hora%s' % (n, '' if n == 1 else 's')
    if seg >= 120 and seg % 60 == 0:
        return '%d minutos' % (seg // 60)
    if seg == 60:
        return '1 minuto'
    return '%d segundo%s' % (seg, '' if seg == 1 else 's')


# ======================= supervisor =======================
class Supervisor:
    """ctx: dict con raiz, puerto, cfg(), rcon(cmd), arriba(), java_vivo(), bash(), auditar(txt), respaldo()."""

    def __init__(self, ctx):
        self.c = ctx
        self.raiz = ctx['raiz']
        self.mon = os.path.join(self.raiz, 'monitor')
        os.makedirs(self.mon, exist_ok=True)
        self.lock = threading.RLock()
        self.cancel = threading.Event()
        self.db = ctx.get('db')     # SQLite del panel; sin ella (pruebas sueltas) se usan archivos JSON
        self.h = self._leer('horario', HORARIO_BASE)
        self.e = self._leer('estado',
                            dict(retencion=False, excepcion_hasta=None, ultimo_reinicio_diario='', cuenta=None))
        self.e['cuenta'] = None  # una cuenta atras no sobrevive a reiniciar el panel
        self.proc_servidor = None
        self.proc_cerrado = None
        self.arrancando_desde = 0.0
        self.apagando = False
        self.estuvo_arriba = False
        self.caida_inesperada = None
        self.apagado_nuestro = 0.0
        self.eventos = []
        threading.Thread(target=self._bucle, daemon=True).start()

    # ---------- persistencia ----------
    def _leer(self, clave, base):
        try:
            if self.db:
                d = self.db.ajuste(clave)
                if d is None:
                    raise ValueError(clave)
            else:
                d = json.load(open(os.path.join(self.mon, clave + '.json'), encoding='utf-8'))
            out = json.loads(json.dumps(base))
            out.update(d)
            return out
        except (OSError, ValueError):
            return json.loads(json.dumps(base))

    def _guardar(self):
        e = dict(self.e); e['cuenta'] = None
        try:
            if self.db:
                self.db.guardar_ajuste('horario', self.h)
                self.db.guardar_ajuste('estado', e)
            else:
                json.dump(self.h, open(os.path.join(self.mon, 'horario.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                json.dump(e, open(os.path.join(self.mon, 'estado.json'), 'w', encoding='utf-8'), indent=1)
        except OSError:
            pass

    def evento(self, nivel, texto):
        self.eventos.append(dict(t=time.strftime('%H:%M:%S'), n=nivel, m=texto))
        self.eventos = self.eventos[-40:]
        self.c['auditar']('control %s' % texto)

    # ---------- consultas ----------
    def fase(self):
        with self.lock:
            arriba = self.c['arriba']()
            if arriba and self.apagando:
                return 'apagando'
            if self.e['cuenta'] and arriba:
                return 'cuenta_atras'
            if arriba:
                return 'encendido'
            if self.apagando:
                return 'apagando'
            # iniciar.sh tarda casi un minuto en lanzar Java (cierra programas, revisa mods): mientras siga vivo, esta arrancando
            lanzador = getattr(self, 'proc_servidor', None)
            if self.c['java_vivo']() or time.time() - self.arrancando_desde < 25 or (lanzador is not None and lanzador.poll() is None):
                return 'arrancando'
            if self.h['activo'] and not estado_deseado(dt.datetime.now(), self.h)['abierto'] and not self._excepcion():
                return 'cerrado'
            return 'apagado'

    def _excepcion(self):
        t = self.e.get('excepcion_hasta')
        if not t:
            return False
        try:
            return dt.datetime.now() < _iso(t)
        except ValueError:
            return False

    def resumen(self):
        ahora = dt.datetime.now()
        d = estado_deseado(ahora, self.h)
        cu = self.e['cuenta']
        out = dict(fase=self.fase(), horario_activo=self.h['activo'], retencion=self.e['retencion'],
                   excepcion=self._excepcion(), deseado_abierto=d['abierto'],
                   proximo_cambio=d['hasta'].isoformat() if d['hasta'] else None,
                   motivo_cierre=d['motivo'], caida_inesperada=self.caida_inesperada,
                   cerrado_activo=self.cerrado_vivo(), eventos=self.eventos[-12:])
        if cu:
            out['cuenta'] = dict(tipo=cu['tipo'], restante=max(0, int(cu['fin'] - time.time())), motivo=cu['motivo'],
                                 origen=cu['origen'], regreso=cu.get('regreso'))
        return out

    # ---------- horario ----------
    def get_horario(self):
        return self.h

    def set_horario(self, nuevo):
        with self.lock:
            h = json.loads(json.dumps(HORARIO_BASE))
            act = self.h
            h['activo'] = bool(nuevo.get('activo', act.get('activo')))
            h['semanal_activo'] = bool(nuevo.get('semanal_activo', act.get('semanal_activo', True)))
            sem = {}
            for i in range(7):
                rs = []
                for r in nuevo.get('semanal', act['semanal']).get(str(i), []):
                    if re.match(r'^\d\d:\d\d$', str(r[0])) and re.match(r'^(\d\d:\d\d)$', str(r[1])) and _hm(r[1]) > _hm(r[0]) and _hm(r[1]) <= 1440:
                        rs.append([r[0], r[1]])
                sem[str(i)] = rs
            h['semanal'] = sem
            cierres = []
            for c in nuevo.get('cierres', act['cierres'])[:50]:
                try:
                    a, b = _iso(c['desde']), _iso(c['hasta'])
                    if b > a:
                        cierres.append(dict(id=str(c.get('id') or uuid.uuid4().hex[:8]), desde=a.isoformat(timespec='minutes'),
                                            hasta=b.isoformat(timespec='minutes'), motivo=str(c.get('motivo', ''))[:80]))
                except (KeyError, ValueError):
                    pass
            h['cierres'] = cierres
            rd = nuevo.get('reinicio_diario', act['reinicio_diario'])
            h['reinicio_diario'] = dict(activo=bool(rd.get('activo')), hora=rd.get('hora') if re.match(r'^\d\d:\d\d$', str(rd.get('hora', ''))) else '05:00')
            av = [int(x) for x in nuevo.get('avisos', act['avisos']) if 0 < int(x) <= 86400]
            h['avisos'] = sorted(set(av), reverse=True) or HORARIO_BASE['avisos']
            h['respaldo_antes'] = bool(nuevo.get('respaldo_antes', act.get('respaldo_antes')))
            self.h = h
            self._guardar()
            self.evento('INFO', 'Horario %s' % ('ACTIVADO' if h['activo'] else 'guardado (desactivado)'))
        return self.h

    def cerrar_por(self, segundos, motivo='', aviso=60):
        """Cierre puntual de N segundos que empieza en 'aviso' segundos (da tiempo a la cuenta atras)."""
        with self.lock:
            ini = dt.datetime.now() + dt.timedelta(seconds=int(aviso))
            ini = ini.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
            self.h['cierres'].append(dict(id=uuid.uuid4().hex[:8], desde=ini.isoformat(timespec='minutes'),
                                          hasta=(ini + dt.timedelta(seconds=int(segundos))).isoformat(timespec='minutes'),
                                          motivo=(motivo or 'Cierre temporal')[:80]))
            self.h['activo'] = True
            self.e['retencion'] = False
            self.e['excepcion_hasta'] = None
            self._guardar()
            self.evento('INFO', 'Cierre por %s desde las %s' % (texto_duracion(segundos), ini.strftime('%H:%M')))

    # ---------- mini-servidor Cerrado ----------
    def cerrado_vivo(self):
        return self.proc_cerrado is not None and self.proc_cerrado.poll() is None

    def _puerto_libre(self):
        s = socket.socket()
        try:
            s.bind(('0.0.0.0', self.c['puerto']))
            return True
        except OSError:
            return False
        finally:
            s.close()

    def _escribir_cerrado(self, linea1, linea2, kick):
        txt = 'motd1=%s\nmotd2=%s\nkick=%s\nversion=Cerrado\n' % (linea1, linea2, kick.replace('\n', '\\n'))
        open(os.path.join(self.mon, 'cerrado.txt'), 'w', encoding='utf-8').write(txt)

    def mensaje_cerrado(self):
        ahora = dt.datetime.now()
        if self.h['activo'] and not self._excepcion():
            d = estado_deseado(ahora, self.h)
            if not d['abierto']:
                reg = texto_regreso(d['hasta'], ahora)
                return ('\u00a7c\u00a7lServidor cerrado', '\u00a77%s \u00b7 abre %s' % (d['motivo'], reg),
                        '\u00a7cServidor cerrado\n\u00a77%s\n\u00a7aAbre %s' % (d['motivo'], reg))
        return ('\u00a7e\u00a7lServidor apagado', '\u00a77El administrador lo encendera pronto',
                '\u00a7eEl servidor esta apagado.\n\u00a77Vuelve a intentarlo en un rato.')

    def iniciar_cerrado(self):
        with self.lock:
            m1, m2, k = self.mensaje_cerrado()
            self._escribir_cerrado(m1, m2, k)
            if self.cerrado_vivo():
                return
            if self.c['arriba']() or not self._puerto_libre():
                return
            exe = os.path.join(self.raiz, 'scripts', 'cerrado.exe' if os.name == 'nt' else 'cerrado')
            icono = os.path.join(self.raiz, 'server-icon.png')
            cfg = os.path.join(self.mon, 'cerrado.txt')
            if os.path.exists(exe):
                cmd = [exe, str(self.c['puerto']), cfg, icono]
            else:
                cmd = [self.c['python'], os.path.join(self.raiz, 'scripts', 'cerrado.py'), str(self.c['puerto']), cfg, icono]
            kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.name == 'nt':
                kw['creationflags'] = 0x08000000  # CREATE_NO_WINDOW
            self.proc_cerrado = subprocess.Popen(cmd, **kw)

    def detener_cerrado(self):
        with self.lock:
            if self.cerrado_vivo():
                self.proc_cerrado.terminate()
                try:
                    self.proc_cerrado.wait(5)
                except subprocess.TimeoutExpired:
                    self.proc_cerrado.kill()
            self.proc_cerrado = None
        for _ in range(30):  # esperar a que el puerto se libere
            if self._puerto_libre():
                return True
            time.sleep(0.5)
        return False

    # ---------- encender ----------
    def iniciar(self, origen='manual'):
        with self.lock:
            if self.c['arriba']() or self.fase() == 'arrancando':
                raise ValueError('El servidor ya esta encendido o arrancando')
            if origen == 'manual':
                self.e['retencion'] = False
                if self.h['activo']:
                    d = estado_deseado(dt.datetime.now(), self.h)
                    if not d['abierto']:  # excepcion: no lo vuelvas a apagar por horario hasta el proximo cambio
                        self.e['excepcion_hasta'] = (d['hasta'] or dt.datetime.now() + dt.timedelta(hours=12)).isoformat(timespec='seconds')
                self._guardar()
            self.detener_cerrado()
            if not self._puerto_libre():
                raise ValueError('El puerto %d esta ocupado por otro programa' % self.c['puerto'])
            log = open(os.path.join(self.raiz, 'logs', 'servidor.out'), 'ab')
            env = dict(os.environ, NO_BANER='1')
            kw = dict(cwd=self.raiz, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            if os.name == 'nt':
                kw['creationflags'] = 0x08000000 | 0x00000008 | 0x00000200  # sin ventana, desacoplado, grupo propio
            else:
                kw['start_new_session'] = True
            self.proc_servidor = subprocess.Popen([self.c['bash'](), os.path.join(self.raiz, 'iniciar.sh')], **kw)
            self.arrancando_desde = time.time()
            self.apagando = False
            self.caida_inesperada = None
            self.evento('INFO', 'Encendiendo el servidor (%s)' % origen)
        return 'Encendiendo el servidor…'

    # ---------- apagar / reiniciar con cuenta atras ----------
    def programar(self, tipo, en_segundos=0, motivo='', origen='manual', fin_ts=None):
        """tipo: apagar | reiniciar | cerrar (cerrar = por horario)."""
        with self.lock:
            if not self.c['arriba']():
                raise ValueError('El servidor no esta encendido')
            if self.e['cuenta']:
                raise ValueError('Ya hay una cuenta atras en curso (cancelala primero)')
            fin = fin_ts if fin_ts else time.time() + max(0, int(en_segundos))
            motivo = re.sub(r'[\x00-\x1f"\\]', ' ', motivo or '')[:80].strip()
            regreso = None
            if tipo == 'cerrar':
                d = estado_deseado(dt.datetime.fromtimestamp(fin) + dt.timedelta(seconds=2), self.h)
                regreso = texto_regreso(d['hasta'], dt.datetime.fromtimestamp(fin)) if d['hasta'] else None
                motivo = motivo or d['motivo']
            self.e['cuenta'] = dict(tipo=tipo, fin=fin, motivo=motivo, origen=origen, regreso=regreso, avisados=[])
            self.cancel.clear()
            threading.Thread(target=self._cuenta, daemon=True).start()
            self.evento('AVISO', '%s programado en %s%s' % (tipo.capitalize(), texto_duracion(max(1, int(fin - time.time()))), (' (' + motivo + ')') if motivo else ''))
        return 'Cuenta atras iniciada'

    def cancelar(self):
        with self.lock:
            if not self.e['cuenta']:
                raise ValueError('No hay cuenta atras que cancelar')
            self.cancel.set()
            self.e['cuenta'] = None
        self._decir('\u00a7aSe cancelo el apagado. \u00a77Puedes seguir jugando.', 'green', 'Apagado cancelado')
        self.evento('INFO', 'Cuenta atras cancelada')
        return 'Cuenta atras cancelada'

    def posponer(self, segundos=600):
        with self.lock:
            cu = self.e['cuenta']
            if not cu:
                raise ValueError('No hay cuenta atras que posponer')
            cu['fin'] += int(segundos)
            cu['avisados'] = []
        self._decir('', 'yellow', 'Apagado pospuesto %s' % texto_duracion(segundos))
        self.evento('INFO', 'Apagado pospuesto %s' % texto_duracion(segundos))
        return 'Pospuesto'

    def _tellraw(self, texto, color='gold'):
        texto = texto.replace('"', "'")
        try:
            self.c['rcon']('tellraw @a {"text":"[Otero Realm] %s","color":"%s"}' % (texto, color))
        except Exception:
            pass

    def _decir(self, _legacy, color, texto):
        self._tellraw(texto, color)

    def _aviso(self, restante, cu):
        accion = {'apagar': 'se apagara', 'reiniciar': 'se reiniciara', 'cerrar': 'se cerrara'}[cu['tipo']]
        extra = (' - ' + cu['motivo']) if cu['motivo'] else ''
        if cu.get('regreso'):
            extra += ' (vuelve %s)' % cu['regreso']
        color = 'red' if restante <= 60 else 'gold'
        self._tellraw('El servidor %s en %s%s' % (accion, texto_duracion(restante), extra), color)
        try:
            if restante <= 10:
                self.c['rcon']('title @a title {"text":"%d","color":"red","bold":true}' % restante)
                self.c['rcon']('title @a subtitle {"text":"El servidor %s","color":"gray"}' % accion)
                self.c['rcon']('playsound minecraft:block.note_block.pling master @a ~ ~ ~ 1 %s' % ('2' if restante <= 3 else '1'))
            else:
                self.c['rcon']('title @a actionbar {"text":"El servidor %s en %s","color":"%s"}' % (accion, texto_duracion(restante), color))
                self.c['rcon']('playsound minecraft:block.note_block.bell master @a ~ ~ ~ 1 1')
        except Exception:
            pass

    def _cuenta(self):
        try:
            while True:
                with self.lock:
                    cu = self.e['cuenta']
                    if not cu or self.cancel.is_set():
                        return
                    restante = int(round(cu['fin'] - time.time()))
                    avisos = sorted(self.h['avisos'], reverse=True)
                    if cu['origen'] == 'diario':
                        avisos = [a for a in avisos if a <= 300]
                    # avisar el umbral mas grande que ya se cruzo y no se aviso
                    pend = [a for a in avisos if restante <= a and a not in cu['avisados']]
                    if pend:
                        umbral = max(pend)
                        cu['avisados'] += pend
                        if restante > 0:
                            self._aviso(max(1, restante if restante < umbral - 2 else umbral), cu)
                    if restante <= 0:
                        break
                time.sleep(0.5)
            self._ejecutar(cu)
        except Exception as e:  # nunca matar el hilo sin dejar rastro
            self.evento('ERROR', 'Fallo la cuenta atras: %s' % e)
            with self.lock:
                self.e['cuenta'] = None

    def _ejecutar(self, cu):
        tipo = cu['tipo']
        motivo = cu['motivo'] or 'Mantenimiento'
        self.apagando = True
        if self.h.get('respaldo_antes'):
            try:
                self.c['respaldo']()
                time.sleep(2)
            except Exception:
                pass
        try:
            self.c['rcon']('save-all flush')
            if tipo == 'reiniciar':
                kick = 'Reiniciando el servidor, vuelve en 1-2 minutos'
            else:
                kick = 'Servidor cerrado: %s' % motivo + ((' - vuelve %s' % cu['regreso']) if cu.get('regreso') else '')
            self.c['rcon']('kick @a "%s"' % kick.replace('"', "'"))
            if tipo == 'reiniciar':
                open(os.path.join(self.raiz, '.reiniciar'), 'w').close()
            else:
                open(os.path.join(self.raiz, '.apagar'), 'w').close()
            self.c['rcon']('stop')
        except Exception as e:
            self.evento('ERROR', 'No pude mandar stop: %s' % e)
        with self.lock:
            self.e['cuenta'] = None
            if tipo == 'apagar' and cu['origen'] == 'manual':
                self.e['retencion'] = True
            self._guardar()
        # esperar a que el servidor realmente cierre (hasta 3 min)
        for _ in range(180):
            if not self.c['arriba']():
                break
            time.sleep(1)
        for _ in range(60):          # el marcador lo borra iniciar.sh cuando Java termina
            if not self.c['java_vivo']():
                break
            time.sleep(1)
        else:
            self._matar_java_colgado()
            time.sleep(3)
        if tipo == 'reiniciar':
            self.apagando = False
            self.arrancando_desde = time.time()
            self.evento('INFO', 'Reiniciando (lo vuelve a levantar iniciar.sh)')
            return
        time.sleep(4)
        self.apagando = False
        self.arrancando_desde = 0.0
        self.estuvo_arriba = False
        self.apagado_nuestro = time.time()
        self.evento('INFO', 'Servidor apagado (%s)' % tipo)
        self.iniciar_cerrado()

    def _intentar(self, fn, *a, **k):
        try:
            return fn(*a, **k)
        except ValueError as e:
            self.evento('INFO', 'Horario: %s' % e)

    def _matar_java_colgado(self):
        """Si tras 'stop' el proceso de Java sigue vivo (hilo de algun mod sin cerrar), se termina: el mundo ya se guardo."""
        try:
            if os.name == 'nt':
                ps = ("Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | Where-Object { $_.CommandLine -like '*fabric-server-launch*' -and "
                      "$_.CommandLine -like '*%s*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force; $_.ProcessId }" % os.path.basename(os.path.normpath(self.raiz)))
                out = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True, timeout=40).stdout.split()
            else:
                out = subprocess.run(['pkill', '-f', 'fabric-server-launch'], capture_output=True, text=True, timeout=10).stdout.split() or ['?']
            if out:
                self.evento('AVISO', 'Java no salio solo despues de apagar; se termino el proceso (%s). El mundo ya estaba guardado.' % ', '.join(out))
        except Exception as e:
            self.evento('ERROR', 'No pude terminar Java: %s' % e)

    # ---------- bucle del horario ----------
    def _bucle(self):
        time.sleep(3)
        while True:
            try:
                self._tick()
            except Exception as e:
                self.evento('ERROR', 'tick: %s' % e)
            time.sleep(20)

    def _tick(self):
        arriba = self.c['arriba']()
        ahora = dt.datetime.now()
        with self.lock:
            # deteccion de caida inesperada
            if self.estuvo_arriba and not arriba and not self.e['cuenta'] and not self.apagando and self.arrancando_desde < time.time() - 60 and time.time() - self.apagado_nuestro > 180:
                self.caida_inesperada = time.strftime('%H:%M:%S')
                self.evento('ERROR', 'El servidor dejo de responder (caida inesperada)')
            if arriba:
                self.caida_inesperada = None
            self.estuvo_arriba = arriba
            if self._excepcion() is False and self.e.get('excepcion_hasta'):
                self.e['excepcion_hasta'] = None
            fase = self.fase()
            # mini-servidor Cerrado siempre que este apagado de verdad (no arrancando)
            if not arriba and fase in ('apagado', 'cerrado') and not self.apagando:
                self.iniciar_cerrado()
            elif (arriba or fase == 'arrancando') and self.cerrado_vivo():   # si no, le quita el puerto a Java
                self.detener_cerrado()
            if not self.h['activo']:
                return
            d = estado_deseado(ahora, self.h)
            exc = self._excepcion()
            if arriba and not self.e['cuenta'] and not exc and not self.apagando:
                if not d['abierto']:
                    self._intentar(self.programar, 'cerrar', 60, d['motivo'], 'horario')   # se cerro y sigue arriba: aviso corto
                    return
                if d['hasta'] is not None:
                    falta = (d['hasta'] - ahora).total_seconds()
                    mayor = max(self.h['avisos']) if self.h['avisos'] else 600
                    if 0 < falta <= mayor + 20:
                        self._intentar(self.programar, 'cerrar', 0, '', 'horario', fin_ts=d['hasta'].timestamp())
                        return
            if not arriba and fase in ('apagado', 'cerrado') and d['abierto'] and not self.e['retencion'] and not self.e['cuenta']:
                self._intentar(self.iniciar, 'horario')
                return
            rd = self.h['reinicio_diario']
            if rd['activo'] and arriba and not self.e['cuenta']:
                hoy = ahora.strftime('%Y-%m-%d')
                if self.e.get('ultimo_reinicio_diario') != hoy and ahora.strftime('%H:%M') >= rd['hora'] and ahora.strftime('%H:%M') <= '%02d:%02d' % divmod(_hm(rd['hora']) + 10, 60):
                    self.e['ultimo_reinicio_diario'] = hoy
                    self._guardar()
                    self._intentar(self.programar, 'reiniciar', min(300, max(self.h['avisos'])), 'Reinicio diario', 'diario')

    def apagar_todo(self):
        """Al cerrar el panel: apaga el mini-servidor Cerrado."""
        try:
            self.detener_cerrado()
        except Exception:
            pass
