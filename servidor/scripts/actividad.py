"""Registro de actividad de los jugadores (lo usa monitor.py; solo biblioteca estándar). Guarda en monitor/otero.db:

- jugador_muestras: en cada medición (15 s), por jugador conectado, si está activo o inactivo, su posición y dimensión.
  Inactivo = no se movió, no giró la cámara ni escribió en el chat durante AFK_MINUTOS (config.env, 5 por defecto).
  Al pasar a inactivo se corrigen hacia atrás las mediciones desde su último movimiento, así el tiempo inactivo es exacto.
- jugador_eventos: entradas y salidas (con el motivo), muertes, logros y cambios activo/inactivo, leídos del registro.
- jugador_dias: resumen por día y jugador (minutos conectado y activo, sesiones, muertes, logros) más las
  estadísticas acumuladas del mundo (<mundo>/stats/<uuid>.json): horas, km recorridos, bloques minados, mobs...

No se guarda el texto del chat: solo cuenta como señal de actividad."""
import hashlib
import json
import os
import re
import time
import uuid

RE_NOMBRE = re.compile(r'^[A-Za-z0-9_.]{1,32}$')
RE_ENTRA = re.compile(r'^([A-Za-z0-9_.]{1,32}) joined the game$')
RE_SALE = re.compile(r'^([A-Za-z0-9_.]{1,32}) left the game$')
RE_PIERDE = re.compile(r'^([A-Za-z0-9_.]{1,32}) lost connection: (.*)$')
RE_LOGRO = re.compile(r'^([A-Za-z0-9_.]{1,32}) has (?:made the advancement|completed the challenge|reached the goal) \[(.+)\]$')
RE_CHAT = re.compile(r'^(?:\[Not Secure\] )?<([A-Za-z0-9_.]{1,32})> ')
RE_MUERTE = re.compile(
    r'^(was (slain|shot|killed|blown up|fireballed|pummeled|impaled|skewered|squashed|squished|poked|stung|pricked|struck by lightning|frozen|obliterated|roasted|burnt)'
    r'|drowned|died|starved|suffocated|froze|withered away|blew up|burned to death|hit the ground|fell |went up in flames|went off with a bang'
    r'|walked into|tried to swim in lava|experienced kinetic energy|discovered the floor was lava|didn\'t want to live)')
RE_NUM = re.compile(r'-?\d+(?:\.\d+)?(?:[eE]-?\d+)?')


def uuid_offline(nombre):
    """UUID que usa el servidor sin licencia (online-mode=false): UUID v3 de 'OfflinePlayer:<nombre>'."""
    h = bytearray(hashlib.md5(('OfflinePlayer:' + nombre).encode('utf-8')).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))


def inicio_dia(dia):
    """ts de las 00:00 (hora local) del día 'AAAA-MM-DD'."""
    return int(time.mktime(time.strptime(dia, '%Y-%m-%d')))


def fin_dia(dia):
    """ts de las 00:00 del día siguiente (con días de 23 o 25 h si hay cambio de horario)."""
    return inicio_dia(dia_de(inicio_dia(dia) + 93600))


def dia_de(ts):
    return time.strftime('%Y-%m-%d', time.localtime(ts))


class Actividad:
    def __init__(self, db, raiz, mundo, rcon, afk_min=5, intervalo=15):
        self.db, self.raiz, self.mundo, self.rcon = db, raiz, mundo, rcon
        self.afk = max(1, afk_min) * 60
        self.intervalo = intervalo
        self.inicio = time.time()
        self.estado = {}          # nombre -> dict(pos, rot, ult_mov, activo)
        self.motivos = {}         # nombre -> motivo de desconexión pendiente (llega antes de "left the game")
        self.ult_ts = None
        self._resumen_t = 0
        self._uuids = {}
        self._pendientes_dias = set()
        self.actualizar_resumen(todos=True)

    # ---------- registro del servidor ----------
    def linea(self, ts, msg):
        """Una línea del registro (ya sin la cabecera '[hora] [hilo/NIVEL]: ')."""
        if ts < self.inicio - 600:     # al reiniciar el panel se relee el log entero: lo viejo ya quedó guardado
            return
        m = RE_CHAT.match(msg)
        if m:
            st = self.estado.get(m.group(1))
            if st:
                st['ult_mov'] = max(st['ult_mov'], ts)
            return
        m = RE_ENTRA.match(msg)
        if m:
            return self._evento(ts, m.group(1), 'entra')
        m = RE_PIERDE.match(msg)
        if m:
            self.motivos[m.group(1)] = m.group(2)[:120]
            return
        m = RE_SALE.match(msg)
        if m:
            return self._evento(ts, m.group(1), 'sale', self.motivos.pop(m.group(1), ''))
        m = RE_LOGRO.match(msg)
        if m:
            return self._evento(ts, m.group(1), 'logro', m.group(2)[:120])
        nombre, _, resto = msg.partition(' ')
        if nombre in self.estado and RE_MUERTE.match(resto):
            self._evento(ts, nombre, 'muerte', resto[:160])

    def _evento(self, ts, jugador, tipo, detalle=''):
        with self.db.lock:
            self.db.con.execute('INSERT OR IGNORE INTO jugador_eventos VALUES (?,?,?,?)', (int(ts), jugador, tipo, detalle))
            self.db.con.commit()
        self._pendientes_dias.add(dia_de(ts))

    # ---------- medición periódica ----------
    def _datos_entidad(self, nombre, ruta):
        try:
            txt, _ = self.rcon('data get entity %s %s' % (nombre, ruta))
        except Exception:
            return None
        if 'following entity data' not in txt:
            return None
        return txt.split(':', 1)[1].strip()

    def _posicion(self, nombre):
        pos = rot = dim = None
        t = self._datos_entidad(nombre, 'Pos')
        if t:
            v = [float(x) for x in RE_NUM.findall(t)[:3]]
            pos = v if len(v) == 3 else None
        t = self._datos_entidad(nombre, 'Rotation')
        if t:
            v = [float(x) for x in RE_NUM.findall(t)[:2]]
            rot = v if len(v) == 2 else None
        t = self._datos_entidad(nombre, 'Dimension')
        if t:
            dim = t.strip().strip('"')[:60]
        return pos, rot, dim

    def muestra(self, ts, nombres):
        """nombres: lista de conectados (de 'list'), o None si el servidor no respondió."""
        if not nombres:
            self.estado.clear()
            self.ult_ts = ts if nombres is not None else None
            self._quiza_resumen(ts)
            return
        seg = self.intervalo if self.ult_ts is None else max(1, min(int(ts - self.ult_ts), 2 * self.intervalo))
        self.ult_ts = ts
        filas, retro = [], []
        for n in nombres:
            if not RE_NOMBRE.match(n):
                continue
            pos, rot, dim = self._posicion(n)
            st = self.estado.get(n)
            if st is None:
                st = self.estado[n] = dict(pos=None, rot=None, ult_mov=ts, activo=True)
            movio = False
            if pos and st['pos']:
                movio = sum((a - b) ** 2 for a, b in zip(pos, st['pos'])) > 0.25
            if rot and st['rot']:
                movio = movio or abs(rot[0] - st['rot'][0]) > 1 or abs(rot[1] - st['rot'][1]) > 1
            if movio:
                st['ult_mov'] = ts
            st['pos'], st['rot'] = pos or st['pos'], rot or st['rot']
            activo = ts - st['ult_mov'] < self.afk
            if activo != st['activo']:
                if activo:
                    self._evento(ts, n, 'activo')
                else:
                    self._evento(st['ult_mov'], n, 'inactivo')
                    retro.append((n, st['ult_mov']))
            st['activo'] = activo
            x, y, z = (pos or (None, None, None))
            filas.append((int(ts), n, seg, 1 if activo else 0, x, y, z, dim))
        for n in list(self.estado):
            if n not in nombres:
                del self.estado[n]
        with self.db.lock:
            self.db.con.executemany('INSERT OR REPLACE INTO jugador_muestras VALUES (?,?,?,?,?,?,?,?)', filas)
            for n, desde in retro:      # estuvo quieto desde 'desde': esas mediciones también fueron inactivas
                self.db.con.execute('UPDATE jugador_muestras SET activo = 0 WHERE jugador = ? AND ts > ?', (n, int(desde)))
            self.db.con.commit()
        self._pendientes_dias.add(dia_de(ts))
        self._quiza_resumen(ts)

    def ahora(self):
        return {n: dict(activo=st['activo'], quieto_s=int(time.time() - st['ult_mov'])) for n, st in list(self.estado.items())}

    # ---------- estadísticas del mundo ----------
    def _uuid(self, nombre):
        if nombre in self._uuids:
            return self._uuids[nombre]
        try:
            for e in json.load(open(os.path.join(self.raiz, 'usercache.json'), encoding='utf-8-sig')):
                if e.get('name') == nombre:
                    self._uuids[nombre] = e['uuid']
                    return e['uuid']
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return uuid_offline(nombre)

    def stats(self, nombre):
        f = os.path.join(self.raiz, self.mundo(), 'stats', self._uuid(nombre) + '.json')
        try:
            s = json.load(open(f, encoding='utf-8')).get('stats', {})
        except (OSError, ValueError):
            return None
        c = s.get('minecraft:custom', {})
        tot = lambda k: sum(s.get(k, {}).values())
        return dict(horas=round(c.get('minecraft:play_time', c.get('minecraft:play_one_minute', 0)) / 72000, 2),
                    km=round(sum(v for k, v in c.items() if k.endswith('_one_cm')) / 100000, 2),
                    minados=tot('minecraft:mined'), crafteados=tot('minecraft:crafted'), usados=tot('minecraft:used'),
                    recogidos=tot('minecraft:picked_up'), mobs=c.get('minecraft:mob_kills', 0), jugadores=c.get('minecraft:player_kills', 0),
                    muertes=c.get('minecraft:deaths', 0), saltos=c.get('minecraft:jump', 0),
                    danio=round(c.get('minecraft:damage_dealt', 0) / 20, 1))   # en corazones

    # ---------- resumen diario ----------
    def _quiza_resumen(self, ts):
        if ts - self._resumen_t >= 300:
            self.actualizar_resumen()

    def actualizar_resumen(self, todos=False, dias=None):
        """Recalcula jugador_dias para los días con datos nuevos (o todos los que tengan mediciones)."""
        self._resumen_t = time.time()
        hoy = dia_de(time.time())
        if todos:
            with self.db.lock:
                dias = {r[0] for r in self.db.con.execute(
                    "SELECT DISTINCT date(ts, 'unixepoch', 'localtime') FROM jugador_muestras "
                    "UNION SELECT DISTINCT date(ts, 'unixepoch', 'localtime') FROM jugador_eventos")}
        dias = set(dias or ()) | self._pendientes_dias | {hoy}
        self._pendientes_dias = set()
        for dia in sorted(dias):
            self._resumir_dia(dia, hoy)

    def _resumir_dia(self, dia, hoy):
        ini, fin = inicio_dia(dia), fin_dia(dia)
        with self.db.lock:
            m = self.db.con.execute('SELECT jugador, ts, seg, activo FROM jugador_muestras WHERE ts >= ? AND ts < ? ORDER BY jugador, ts',
                                    (ini, fin)).fetchall()
            ev = self.db.con.execute('SELECT jugador, tipo, COUNT(*) FROM jugador_eventos WHERE ts >= ? AND ts < ? GROUP BY jugador, tipo',
                                     (ini, fin)).fetchall()
        r = {}
        for j, ts, seg, act in m:
            d = r.setdefault(j, dict(online=0, activo=0, sesiones=0, primera=ts, ultima=ts, prev=None))
            if d['prev'] is None or ts - seg - d['prev'] > max(2 * seg, 45):
                d['sesiones'] += 1
            d['online'] += seg; d['activo'] += seg * act; d['ultima'] = ts; d['prev'] = ts
        cuenta = {}
        for j, tipo, n in ev:
            cuenta.setdefault(j, {})[tipo] = n
            r.setdefault(j, dict(online=0, activo=0, sesiones=0, primera=None, ultima=None, prev=None))
        filas = []
        for j, d in r.items():
            c = cuenta.get(j, {})
            st = json.dumps(self.stats(j), ensure_ascii=False) if dia == hoy and RE_NOMBRE.match(j) else None
            filas.append((dia, j, round(d['online'] / 60, 1), round(d['activo'] / 60, 1), max(d['sesiones'], c.get('entra', 0)),
                          c.get('muerte', 0), c.get('logro', 0), d['primera'], d['ultima'], None if st == 'null' else st))
        with self.db.lock:
            self.db.con.executemany(
                'INSERT INTO jugador_dias VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT (dia, jugador) DO UPDATE SET '
                'online_min = excluded.online_min, activo_min = excluded.activo_min, sesiones = excluded.sesiones, '
                'muertes = excluded.muertes, logros = excluded.logros, primera = excluded.primera, ultima = excluded.ultima, '
                'stats = COALESCE(excluded.stats, jugador_dias.stats)', filas)
            self.db.con.commit()

    # ---------- consultas para el panel ----------
    def dia(self, dia):
        """Línea del tiempo de un día: tramos activo/inactivo por jugador y sus eventos."""
        ini, fin = inicio_dia(dia), fin_dia(dia)
        with self.db.lock:
            m = self.db.con.execute('SELECT jugador, ts, seg, activo, x, y, z, dim FROM jugador_muestras WHERE ts > ? AND ts <= ? ORDER BY jugador, ts',
                                    (ini, fin + 60)).fetchall()
            ev = self.db.con.execute('SELECT ts, jugador, tipo, detalle FROM jugador_eventos WHERE ts >= ? AND ts < ? ORDER BY ts',
                                     (ini, fin)).fetchall()
        jug = {}
        for j, ts, seg, act, x, y, z, dim in m:
            d = jug.setdefault(j, dict(nombre=j, tramos=[], online_min=0, activo_min=0, sesiones=0, eventos=[], ultima=None))
            a, b = max(ini, ts - seg), min(fin, ts)
            if b <= a:
                continue
            t = d['tramos'][-1] if d['tramos'] else None
            pegado = t is not None and a - t[1] <= max(seg, 15) * 1.5
            if not pegado:
                d['sesiones'] += 1
            if pegado and t[2] == act:
                t[1] = b
            else:
                d['tramos'].append([t[1] if pegado else a, b, act])
            d['online_min'] += (b - a) / 60
            d['activo_min'] += (b - a) / 60 * act
            d['ultima'] = dict(ts=ts, x=x, y=y, z=z, dim=dim)
        for ts, j, tipo, det in ev:
            jug.setdefault(j, dict(nombre=j, tramos=[], online_min=0, activo_min=0, sesiones=0, eventos=[], ultima=None))['eventos'].append(
                dict(ts=ts, tipo=tipo, detalle=det))
        for d in jug.values():
            d['online_min'] = round(d['online_min'], 1); d['activo_min'] = round(d['activo_min'], 1)
        lista = sorted(jug.values(), key=lambda d: (-d['online_min'], d['nombre'].lower()))
        return dict(dia=dia, desde=ini, hasta=fin, afk_min=self.afk // 60, jugadores=lista, ahora=self.ahora(),
                    eventos=[dict(ts=ts, jugador=j, tipo=t, detalle=det) for ts, j, t, det in ev])

    def historial(self, dias=30):
        """Resumen por día de los últimos 'dias' días, totales por jugador y sus estadísticas del mundo."""
        if time.time() - self._resumen_t > 60:
            self.actualizar_resumen(dias={dia_de(time.time())})
        hoy = dia_de(time.time())
        lista_dias = [dia_de(inicio_dia(hoy) - i * 86400 + 43200) for i in range(dias - 1, -1, -1)]
        with self.db.lock:
            filas = self.db.con.execute('SELECT dia, jugador, online_min, activo_min, sesiones, muertes, logros, primera, ultima, stats '
                                        'FROM jugador_dias ORDER BY dia').fetchall()
        jug = {}
        for dia, j, on, act, ses, mu, lo, pri, ult, st in filas:
            d = jug.setdefault(j, dict(nombre=j, por_dia={}, total_min=0, activo_min=0, dias_jugados=0, sesiones=0, muertes=0, logros=0,
                                       primera_vez=None, ultima_vez=None, stats=None, stats_inicio=None))
            if on:
                d['dias_jugados'] += 1
            d['total_min'] += on or 0; d['activo_min'] += act or 0; d['sesiones'] += ses or 0; d['muertes'] += mu or 0; d['logros'] += lo or 0
            if pri and (d['primera_vez'] is None or pri < d['primera_vez']):
                d['primera_vez'] = pri
            if ult and (d['ultima_vez'] is None or ult > d['ultima_vez']):
                d['ultima_vez'] = ult
            if st:
                s = json.loads(st)
                if dia < lista_dias[0]:
                    d['stats_inicio'] = s           # último valor antes del rango: base para lo ganado en el rango
                d['stats'] = s
            if dia >= lista_dias[0]:
                d['por_dia'][dia] = dict(min=on, activo=act, sesiones=ses, muertes=mu, logros=lo)
        for d in jug.values():
            d['total_min'] = round(d['total_min'], 1); d['activo_min'] = round(d['activo_min'], 1)
        orden = sorted(jug.values(), key=lambda d: -(d['ultima_vez'] or 0))
        return dict(dias=lista_dias, jugadores=orden, ahora=self.ahora())
