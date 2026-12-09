"""Base de datos única del panel (SQLite, solo biblioteca estándar): monitor/otero.db

Tablas:
  muestras   una fila por medición (CPU y RAM del servidor y de la PC, jugadores, latencia) -> gráficas por rango de tiempo
  eventos    avisos del monitor (lag, caídas…)
  auditoria  todo lo que se hace desde el panel (quién/qué/cuándo)
  ajustes    configuración que administra el panel (horario, estado de energía, respaldos) en JSON
  jugador_muestras  una fila por jugador conectado en cada medición: activo/inactivo, posición y dimensión (actividad.py)
  jugador_eventos   entradas, salidas, muertes, logros y cambios activo/inactivo de cada jugador (se conservan siempre)
  jugador_dias      resumen diario por jugador (minutos, sesiones, estadísticas del mundo); se conserva siempre

Quedan como archivos, a propósito, los que leen otros programas: config.env (bash/.bat, modo consola sin Python),
whitelist.json y ops.json (los lee Minecraft) y cerrado.txt (lo lee el mini-servidor en Rust).
"""
import glob
import json
import os
import sqlite3
import threading
import time

RETENCION_DIAS = 30
RETENCION_JUGADORES_DIAS = 180
RANGOS = {'1h': 3600, '6h': 6 * 3600, '24h': 86400, '7d': 7 * 86400, '30d': 30 * 86400}

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS muestras (
    ts        INTEGER PRIMARY KEY,   -- segundos desde 1970
    up        INTEGER NOT NULL,      -- 1 = el servidor respondía
    jugadores INTEGER,
    ping_ms   REAL,
    consola_ms REAL,
    cpu_srv   REAL,                  -- % de la PC que usa el proceso del servidor
    ram_srv   INTEGER,               -- MB residentes del proceso del servidor
    cpu_pc    REAL,                  -- % de CPU de toda la PC
    ram_libre REAL,                  -- GB libres en la PC
    ram_total REAL,                  -- GB totales de la PC
    lag10     INTEGER                -- avisos "Can't keep up" en los últimos 10 min
);
CREATE TABLE IF NOT EXISTS eventos (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL, nivel TEXT NOT NULL, texto TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL, origen TEXT NOT NULL, texto TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ajustes (
    clave TEXT PRIMARY KEY, valor TEXT NOT NULL, ts INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS jugador_muestras (
    ts      INTEGER NOT NULL,
    jugador TEXT NOT NULL,
    seg     INTEGER NOT NULL,            -- segundos que representa la fila (intervalo de medición)
    activo  INTEGER NOT NULL,            -- 1 = se movió/habló en los últimos AFK_MINUTOS
    x REAL, y REAL, z REAL, dim TEXT,
    PRIMARY KEY (ts, jugador)
);
CREATE INDEX IF NOT EXISTS jm_jugador ON jugador_muestras (jugador, ts);
CREATE TABLE IF NOT EXISTS jugador_eventos (
    ts INTEGER NOT NULL, jugador TEXT NOT NULL, tipo TEXT NOT NULL, detalle TEXT NOT NULL DEFAULT '',
    UNIQUE (ts, jugador, tipo, detalle)
);
CREATE INDEX IF NOT EXISTS je_ts ON jugador_eventos (ts);
CREATE TABLE IF NOT EXISTS jugador_dias (
    dia TEXT NOT NULL, jugador TEXT NOT NULL,   -- dia AAAA-MM-DD (hora local)
    online_min REAL, activo_min REAL, sesiones INTEGER, muertes INTEGER, logros INTEGER,
    primera INTEGER, ultima INTEGER,            -- primera y última medición del día (ts)
    stats TEXT,                                 -- JSON: estadísticas acumuladas del mundo al cierre del día
    PRIMARY KEY (dia, jugador)
);
"""


class Datos:
    def __init__(self, ruta):
        self.ruta = ruta
        self.lock = threading.Lock()
        self.con = sqlite3.connect(ruta, check_same_thread=False, timeout=10)
        self.con.execute('PRAGMA journal_mode=WAL')
        self.con.execute('PRAGMA synchronous=NORMAL')
        self.con.executescript(_ESQUEMA)
        self.con.commit()

    # ---------- escritura ----------
    @staticmethod
    def _fila(s):
        sis = s.get('sys') or {}
        return (int(s['ts']), 1 if s.get('up') else 0, s.get('jugadores'), s.get('ping_ms'), s.get('consola_ms'),
                sis.get('cpu_pct'), sis.get('ws'), sis.get('load'), sis.get('free'), sis.get('total'), s.get('lag_10min'))

    def guardar(self, s):
        with self.lock:
            self.con.execute('INSERT OR REPLACE INTO muestras VALUES (?,?,?,?,?,?,?,?,?,?,?)', self._fila(s))
            self.con.commit()

    def migrar_jsonl(self, carpeta):
        """Importa los datos-AAAAMMDD.jsonl antiguos y los renombra a .migrado. Devuelve cuántas filas entraron."""
        total = 0
        for f in sorted(glob.glob(os.path.join(carpeta, 'datos-*.jsonl'))):
            filas = []
            try:
                with open(f, encoding='utf-8') as fh:
                    for linea in fh:
                        try:
                            s = json.loads(linea)
                            filas.append(self._fila(s))
                        except (ValueError, KeyError, TypeError):
                            continue
            except OSError:
                continue
            with self.lock:
                self.con.executemany('INSERT OR IGNORE INTO muestras VALUES (?,?,?,?,?,?,?,?,?,?,?)', filas)
                self.con.commit()
            total += len(filas)
            try:
                os.replace(f, f + '.migrado')
            except OSError:
                pass
        return total

    # ---------- ajustes, eventos y auditoría ----------
    def ajuste(self, clave, defecto=None):
        with self.lock:
            f = self.con.execute('SELECT valor FROM ajustes WHERE clave = ?', (clave,)).fetchone()
        if not f:
            return defecto
        try:
            return json.loads(f[0])
        except ValueError:
            return defecto

    def guardar_ajuste(self, clave, valor):
        with self.lock:
            self.con.execute('INSERT OR REPLACE INTO ajustes VALUES (?,?,?)', (clave, json.dumps(valor, ensure_ascii=False), int(time.time())))
            self.con.commit()

    def evento(self, nivel, texto, ts=None):
        with self.lock:
            self.con.execute('INSERT INTO eventos (ts, nivel, texto) VALUES (?,?,?)', (int(ts or time.time()), nivel, texto[:500]))
            self.con.commit()

    def auditar(self, origen, texto, ts=None):
        with self.lock:
            self.con.execute('INSERT INTO auditoria (ts, origen, texto) VALUES (?,?,?)', (int(ts or time.time()), origen, texto[:1000]))
            self.con.commit()

    def lista(self, tabla, n=100):
        if tabla not in ('eventos', 'auditoria'):
            raise ValueError(tabla)
        col = 'nivel' if tabla == 'eventos' else 'origen'
        with self.lock:
            filas = self.con.execute('SELECT ts, %s, texto FROM %s ORDER BY id DESC LIMIT ?' % (col, tabla), (int(n),)).fetchall()
        return [dict(ts=f[0], tipo=f[1], texto=f[2]) for f in filas]

    def migrar_archivos(self, mon):
        """Pasa a la base los archivos de versiones anteriores (JSON y .log) y los renombra a .migrado."""
        hecho = {}
        for clave in ('horario', 'estado', 'respaldos'):
            f = os.path.join(mon, clave + '.json')
            if os.path.isfile(f):
                try:
                    if self.ajuste(clave) is None:
                        self.guardar_ajuste(clave, json.load(open(f, encoding='utf-8')))
                    os.replace(f, f + '.migrado'); hecho[clave] = 1
                except (OSError, ValueError):
                    pass
        for nombre, tabla in (('admin.log', 'auditoria'), ('eventos.log', 'eventos')):
            f = os.path.join(mon, nombre)
            if not os.path.isfile(f):
                continue
            filas = []
            for linea in open(f, encoding='utf-8', errors='replace'):
                try:
                    ts = int(time.mktime(time.strptime(linea[:19], '%Y-%m-%d %H:%M:%S')))
                except ValueError:
                    continue
                resto = linea[20:].strip()
                tipo, _, texto = resto.partition(' ') if tabla == 'auditoria' else (resto.split(':', 1)[0], '', resto.split(':', 1)[-1].strip())
                filas.append((ts, tipo or '-', texto))
            with self.lock:
                self.con.executemany('INSERT INTO %s (ts, %s, texto) VALUES (?,?,?)' % (tabla, 'origen' if tabla == 'auditoria' else 'nivel'), filas)
                self.con.commit()
            try:
                os.replace(f, f + '.migrado')
            except OSError:
                pass
            hecho[nombre] = len(filas)
        hecho['muestras'] = self.migrar_jsonl(mon)
        return hecho

    def podar(self, dias=RETENCION_DIAS):
        lim = int(time.time() - dias * 86400)
        with self.lock:
            for t in ('muestras', 'eventos', 'auditoria'):
                self.con.execute('DELETE FROM %s WHERE ts < ?' % t, (lim,))
            # el detalle por medición de cada jugador dura más; jugador_eventos y jugador_dias no se borran nunca
            self.con.execute('DELETE FROM jugador_muestras WHERE ts < ?', (int(time.time() - RETENCION_JUGADORES_DIAS * 86400),))
            self.con.commit()
            self.con.execute('PRAGMA wal_checkpoint(TRUNCATE)')

    # ---------- lectura ----------
    def serie(self, segundos, puntos=240, ahora=None):
        """Series agrupadas en tramos para graficar. Cada tramo trae promedios y máximos del intervalo."""
        ahora = int(ahora or time.time())
        segundos = max(60, int(segundos))
        tramo = max(15, segundos // max(10, puntos))
        ini = ahora - segundos
        with self.lock:
            cur = self.con.execute(
                'SELECT (ts / :t) * :t AS b, MAX(up), AVG(cpu_srv), MAX(cpu_srv), AVG(ram_srv), MAX(ram_srv), AVG(cpu_pc), MAX(cpu_pc), '
                'AVG(ram_libre), MIN(ram_libre), MAX(ram_total), MAX(jugadores), AVG(ping_ms), AVG(consola_ms), MAX(consola_ms), COUNT(*) '
                'FROM muestras WHERE ts >= :i GROUP BY b ORDER BY b', {'t': tramo, 'i': ini})
            filas = cur.fetchall()
        r = lambda v, n=1: None if v is None else round(v, n)
        pts = [dict(t=f[0], up=f[1], cpu_srv=r(f[2]), cpu_srv_max=r(f[3]), ram_srv=r(f[4], 0), ram_srv_max=r(f[5], 0),
                    cpu_pc=r(f[6]), cpu_pc_max=r(f[7]), ram_libre=r(f[8], 2), ram_libre_min=r(f[9], 2), ram_total=r(f[10], 1),
                    jugadores=f[11], ping=r(f[12]), consola=r(f[13]), consola_max=r(f[14]), n=f[15]) for f in filas]

        def estad(campo, modo):
            v = [p[campo] for p in pts if p[campo] is not None]
            if not v:
                return None
            return round(max(v) if modo == 'max' else min(v) if modo == 'min' else sum(v) / len(v), 1)
        resumen = dict(cpu_srv_prom=estad('cpu_srv', 'avg'), cpu_srv_max=estad('cpu_srv_max', 'max'),
                       ram_srv_max=estad('ram_srv_max', 'max'), ram_srv_prom=estad('ram_srv', 'avg'),
                       cpu_pc_max=estad('cpu_pc_max', 'max'), ram_libre_min=estad('ram_libre_min', 'min'),
                       jugadores_max=estad('jugadores', 'max'), muestras=sum(p['n'] for p in pts))
        return dict(desde=ini, hasta=ahora, tramo=tramo, puntos=pts, resumen=resumen)

    def disponibilidad(self, ahora=None):
        """96 tramos de 15 min de las últimas 24 h: 1 = arriba, 0 = abajo, None = sin datos (panel apagado)."""
        ahora = int(ahora or time.time())
        ini = ahora - 86400
        tr = [None] * 96
        with self.lock:
            for b, up in self.con.execute('SELECT (ts - ?) / 900, MAX(up) FROM muestras WHERE ts >= ? GROUP BY 1', (ini, ini)):
                if 0 <= b < 96:
                    tr[b] = 1 if up else 0
        return tr

    def cerrar(self):
        with self.lock:
            self.con.close()
