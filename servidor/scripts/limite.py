"""Límite de horas de juego por jugador y por día (lo usa monitor.py; solo biblioteca estándar).

Cuenta el tiempo conectado (también el inactivo) a partir de jugador_muestras, así que sobrevive a reinicios del panel y
del servidor. La jornada empieza a las LIMITE_REINICIO (06:00 por defecto) y no a medianoche: quien juega de 19:00 a 02:00
no estrena horas a las 00:00. Al cumplir cada hora se avisa al jugador; también 10 y 1 minuto antes del límite. Al llegar al
límite se le expulsa con el motivo y, si vuelve a entrar en la misma jornada, se le expulsa de nuevo en la siguiente medición.

config.env: LIMITE_HORAS (0 = sin límite), LIMITE_REINICIO (HH:MM) y LIMITE_EXENTOS (nombres separados por comas)."""
import json
import re
import time

RE_NOMBRE = re.compile(r'^[A-Za-z0-9_.]{1,32}$')
FINALES = (600, 60)      # avisos de cuenta atrás (segundos que faltan)
CONSEJOS = ('Estira las piernas y toma agua.', 'Descansa la vista un momento.', 'Aprovecha para tomar un descanso.')


def inicio_jornada(ts, reinicio='06:00'):
    h, m = (int(x) for x in reinicio.split(':'))
    t = time.localtime(ts)
    ini = int(time.mktime((t.tm_year, t.tm_mon, t.tm_mday, h, m, 0, 0, 0, -1)))
    if ini > ts:
        ini = int(time.mktime((t.tm_year, t.tm_mon, t.tm_mday - 1, h, m, 0, 0, 0, -1)))
    return ini


def horas(n):
    return '%g hora%s' % (n, '' if n == 1 else 's')


def restante(seg):
    if seg <= 90:
        return '1 minuto'
    if seg < 3600:
        return '%d minutos' % round(seg / 60)
    return horas(round(seg / 3600, 1))


def leer_config(cfg):
    """(horas, reinicio, exentos) a partir de config.env; un valor no válido desactiva el límite o usa el de fábrica."""
    try:
        h = float(cfg.get('LIMITE_HORAS', '0') or 0)
    except ValueError:
        h = 0
    r = cfg.get('LIMITE_REINICIO', '') or '06:00'
    if not re.match(r'^([01]\d|2[0-3]):[0-5]\d$', r):
        r = '06:00'
    ex = {x.strip().lower() for x in cfg.get('LIMITE_EXENTOS', '').split(',') if x.strip()}
    return max(0, h), r, ex


class Limite:
    """db: datos.Datos; rcon(cmd) -> (texto, ms); auditar(texto)."""

    def __init__(self, db, rcon, auditar, cfg):
        self.db, self.rcon, self.auditar = db, rcon, auditar
        self.h, self.reinicio, self.exentos = leer_config(cfg)
        self.tope = int(self.h * 3600)
        self.jornada = None
        self.visto = {}        # jugador -> segundos jugados en la medición anterior de esta jornada

    def jugado(self, desde):
        with self.db.lock:
            return dict(self.db.con.execute('SELECT jugador, SUM(seg) FROM jugador_muestras WHERE ts >= ? GROUP BY jugador', (int(desde),)))

    def hitos(self):
        """Segundos jugados en los que toca avisar: cada hora completa y la cuenta atrás."""
        h = {n * 3600 for n in range(1, int(self.h) + 1)} | {self.tope - f for f in FINALES}
        return sorted(x for x in h if 0 < x < self.tope)

    def revisar(self, ts, nombres):
        if self.tope <= 0 or not nombres:
            return
        ini = inicio_jornada(ts, self.reinicio)
        if ini != self.jornada:
            self.jornada, self.visto = ini, {}
        jugado = self.jugado(ini)
        for n in nombres:
            if not RE_NOMBRE.match(n) or n.lower() in self.exentos:
                continue
            seg = jugado.get(n, 0)
            antes = self.visto.get(n, seg)      # primera vez que se le ve: no repetir avisos ya dados
            self.visto[n] = seg
            if seg >= self.tope:
                self.expulsar(n)
                continue
            cruzados = [x for x in self.hitos() if antes < x <= seg]
            if cruzados:
                self.avisar(n, cruzados[-1])

    def _cmd(self, c):
        try:
            self.rcon(c)
            return True
        except Exception:
            return False

    def avisar(self, n, hito):
        falta = restante(self.tope - hito)
        queda = 'Te queda' if falta.startswith('1 ') else 'Te quedan'
        if hito % 3600 == 0:
            titulo = 'Llevas %s de juego' % horas(hito // 3600)
            texto = 'Llevas %s de juego hoy. %s %s. %s' % (horas(hito // 3600), queda, falta, CONSEJOS[(hito // 3600 - 1) % len(CONSEJOS)])
        else:
            titulo = '%s %s' % (queda, falta)
            texto = '%s de juego por hoy. Guarda tus cosas y ponte a salvo.' % titulo
        j = lambda t, c: json.dumps({'text': t, 'color': c}, ensure_ascii=False)
        self._cmd('title %s subtitle %s' % (n, j('Máximo %s por día' % horas(self.h), 'white')))
        self._cmd('title %s title %s' % (n, j(titulo, 'yellow')))
        self._cmd('tellraw %s ["",%s,%s]' % (n, json.dumps({'text': '[Otero Realm] ', 'color': 'gold', 'bold': True}), j(texto, 'yellow')))
        self._cmd('execute at %s run playsound minecraft:block.note_block.bell master %s' % (n, n))

    def expulsar(self, n):
        motivo = ('Ya completaste tus %s de juego de hoy (máximo por día), por tu bienestar. '
                  'Descansa y vuelve mañana. ¡Gracias por jugar en Otero Realm!' % horas(self.h))
        if self._cmd('kick %s %s' % (n, motivo)):
            self.auditar('%s: llegó al límite de %s' % (n, horas(self.h)))
