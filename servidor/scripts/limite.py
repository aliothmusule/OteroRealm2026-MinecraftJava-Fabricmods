"""Avisos de horas de juego y límite diario opcional, por jugador (lo usa monitor.py; solo biblioteca estándar).

Cuenta el tiempo conectado (también el inactivo) a partir de jugador_muestras, así que sobrevive a reinicios del panel y
del servidor. La jornada empieza a las LIMITE_REINICIO (06:00 por defecto) y no a medianoche: quien juega de 19:00 a 02:00
no estrena horas a las 00:00.

Avisos (AVISO_HORAS=1,3,5): solo los ve y los oye ese jugador. El primero es un mensaje discreto, los de en medio salen
en pantalla y el último es una alerta más grande. Los sonidos son del propio Minecraft: no hay que descargar nada.

Límite (LIMITE_HORAS, 0 = sin límite): avisa 10 y 1 minuto antes y, al llegar, expulsa al jugador hasta la siguiente jornada.

config.env: AVISO_HORAS (vacío = sin avisos), LIMITE_HORAS, LIMITE_REINICIO (HH:MM) y LIMITE_EXENTOS (nombres separados
por comas; solo los libra del límite, no de los avisos)."""
import json
import re
import time

RE_NOMBRE = re.compile(r'^[A-Za-z0-9_.]{1,32}$')
FINALES = (600, 60)      # avisos de cuenta atrás (segundos que faltan)
SUAVE, MEDIO, FUERTE = 'suave', 'medio', 'fuerte'
# sonidos de Minecraft de cada aviso: (sonido, volumen, tono)
SONIDOS = {SUAVE: (('block.note_block.chime', 1, 1.2),),
           MEDIO: (('block.bell.use', 1, 1), ('entity.player.levelup', 0.6, 0.8)),
           FUERTE: (('block.bell.resonate', 1, 0.8), ('block.beacon.deactivate', 1, 0.6), ('entity.evoker.prepare_summon', 0.7, 0.7))}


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


def leer_avisos(cfg):
    """{segundos: estilo} a partir de AVISO_HORAS: el primero suave, el último fuerte y los de en medio, medianos."""
    hs = set()
    for x in cfg.get('AVISO_HORAS', '').split(','):
        try:
            v = float(x)
        except ValueError:
            continue
        if 0 < v <= 24:
            hs.add(int(v * 3600))
    hs = sorted(hs)
    return {h: SUAVE if k == 0 else FUERTE if k == len(hs) - 1 else MEDIO for k, h in enumerate(hs)}


class Limite:
    """db: datos.Datos; rcon(cmd) -> (texto, ms); auditar(texto)."""

    def __init__(self, db, rcon, auditar, cfg):
        self.db, self.rcon, self.auditar = db, rcon, auditar
        self.h, self.reinicio, self.exentos = leer_config(cfg)
        self.tope = int(self.h * 3600)
        self.avisos = leer_avisos(cfg)
        self.jornada = None
        self.visto = {}        # jugador -> segundos jugados en la medición anterior de esta jornada

    def jugado(self, desde):
        with self.db.lock:
            return dict(self.db.con.execute('SELECT jugador, SUM(seg) FROM jugador_muestras WHERE ts >= ? GROUP BY jugador', (int(desde),)))

    def revisar(self, ts, nombres):
        if not nombres or (self.tope <= 0 and not self.avisos):
            return
        ini = inicio_jornada(ts, self.reinicio)
        if ini != self.jornada:
            self.jornada, self.visto = ini, {}
        jugado = self.jugado(ini)
        for n in nombres:
            if not RE_NOMBRE.match(n):
                continue
            con_tope = self.tope > 0 and n.lower() not in self.exentos
            seg = jugado.get(n, 0)
            antes = self.visto.get(n, seg)      # primera vez que se le ve: no repetir avisos ya dados
            self.visto[n] = seg
            if con_tope and seg >= self.tope:
                self.expulsar(n)
                continue
            for x in [x for x in sorted(self.avisos) if antes < x <= seg][-1:]:
                self.avisar(n, x, self.avisos[x])
            if con_tope:
                for f in [f for f in FINALES if antes < self.tope - f <= seg][-1:]:
                    self.cuenta_atras(n, f)

    def _cmd(self, c):
        try:
            self.rcon(c)
            return True
        except Exception:
            return False

    def _chat(self, n, texto, color):
        self._cmd('tellraw %s ["",%s,%s]' % (n, json.dumps({'text': '[Otero Realm] ', 'color': 'gold', 'bold': True}),
                                            json.dumps({'text': texto, 'color': color}, ensure_ascii=False)))

    def _titulo(self, n, titulo, sub, ticks=70):
        self._cmd('title %s times 10 %d 20' % (n, ticks))
        self._cmd('title %s subtitle %s' % (n, json.dumps(sub, ensure_ascii=False)))
        self._cmd('title %s title %s' % (n, json.dumps(titulo, ensure_ascii=False)))

    def _sonar(self, n, estilo):
        for s, vol, tono in SONIDOS[estilo]:
            self._cmd('execute at %s run playsound minecraft:%s master %s ~ ~ ~ %g %g' % (n, s, n, vol, tono))

    def avisar(self, n, seg, estilo):
        """Aviso de horas jugadas, solo para el jugador n."""
        h = horas(round(seg / 3600, 1))
        if estilo == SUAVE:
            self._chat(n, 'Llevas %s de juego hoy. Buen momento para tomar agua y estirarte.' % h, 'yellow')
        elif estilo == MEDIO:
            self._titulo(n, {'text': ''}, {'text': 'Llevas %s jugando' % h, 'color': 'gold'})
            self._chat(n, 'Llevas %s de juego hoy. Descansa la vista un momento y estira las piernas.' % h, 'gold')
        else:
            self._titulo(n, {'text': 'Llevas %s' % h, 'color': 'red', 'bold': True},
                         {'text': 'Párate un rato de la silla', 'color': 'yellow'}, 120)
            self._chat(n, 'Ya llevas %s de juego hoy. Párate un rato de la silla, camina, come algo y descansa la vista.' % h, 'red')
        self._sonar(n, estilo)

    def cuenta_atras(self, n, f):
        falta = restante(f)
        titulo = '%s %s' % ('Te queda' if falta.startswith('1 ') else 'Te quedan', falta)
        self._titulo(n, {'text': titulo, 'color': 'yellow'}, {'text': 'Máximo %s por día' % horas(self.h), 'color': 'white'})
        self._chat(n, '%s de juego por hoy. Guarda tus cosas y ponte a salvo.' % titulo, 'yellow')
        self._sonar(n, MEDIO)

    def expulsar(self, n):
        motivo = ('Ya completaste tus %s de juego de hoy (máximo por día), por tu bienestar. '
                  'Descansa y vuelve mañana. ¡Gracias por jugar en Otero Realm!' % horas(self.h))
        if self._cmd('kick %s %s' % (n, motivo)):
            self.auditar('%s: llegó al límite de %s' % (n, horas(self.h)))
