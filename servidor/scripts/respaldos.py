#!/usr/bin/env python3
"""Respaldos inteligentes de Otero Realm (solo biblioteca estandar).

Idea: respaldar cuando HAY algo que proteger, gastando lo minimo.
  * Actividad: acumula "jugador-minutos" desde el ultimo respaldo; solo respalda si el mundo realmente cambio.
  * Disparadores: umbral de actividad, "se quedo vacio despues de jugar", y un maximo de horas si hubo cambios.
  * Cuidado con la PC: no respalda con lag alto o poca RAM libre (hasta cierto limite de espera).
  * Ligero: el trabajo corre en un proceso aparte con prioridad baja; los .mca (ya comprimidos) se guardan sin recomprimir.
  * Incremental: un respaldo COMPLETO cada N dias y entre medias solo los archivos que cambiaron (cadenas).
  * Retencion por cadenas (nunca rompe un punto de restauracion) y tope de espacio.
  * Restaurar siempre a una CARPETA NUEVA (nunca pisa el mundo vivo).
Uso interno:  python respaldos.py --worker <raiz> <mundo> <motivo> [--completo]
              python respaldos.py --restaurar <raiz> <id> <carpeta_destino>
              python respaldos.py --listar <raiz>"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import zipfile

CONFIG_BASE = {
    'auto': True,
    'min_minutos': 30,            # nunca dos respaldos mas juntos que esto
    'max_horas': 6,               # si hubo cambios, respaldar al menos cada tanto
    'umbral_jugador_min': 20,     # jugador-minutos de actividad para disparar
    'al_vaciarse': True,          # respaldar cuando se va el ultimo jugador (si hubo actividad)
    'completo_cada_dias': 3,
    'max_cadena': 12,             # incrementales maximos por cadena
    'conservar_dias': 14,
    'max_gb': 10.0,
    'espera_max_min': 120,        # cuanto esperar a que baje el lag antes de forzar
    'avisar': True,               # avisar en el chat del juego al empezar y al terminar un respaldo
    'nube': False,                # copia en Google Drive con rclone (servidor/_rclone)
    'nube_dias': 30,              # días que se conservan en la nube (cadenas enteras)
    'nube_max_gb': 200.0,         # tope de espacio en la nube
}


# ======================= decision pura (testeable) =======================
def decidir(est, cfg, ahora, jugadores, hay_cambios, lag_ms, ram_libre_gb):
    """-> (hacer: bool, razon: str).  est: ultimo (ts), actividad_min, se_vacio (ts|None), pospuesto_desde (ts|None)."""
    if not cfg.get('auto'):
        return False, 'automatico apagado'
    desde = (ahora - est['ultimo']) / 60 if est.get('ultimo') else 1e9
    if desde < cfg['min_minutos']:
        return False, 'muy pronto (min %d min)' % cfg['min_minutos']
    if not hay_cambios:
        return False, 'sin cambios en el mundo'
    razon = None
    if est['actividad_min'] >= cfg['umbral_jugador_min']:
        razon = 'actividad (%d jugador-min)' % est['actividad_min']
    elif cfg.get('al_vaciarse') and est.get('se_vacio') and ahora - est['se_vacio'] >= 120 and jugadores == 0 and est['actividad_min'] >= 1:
        razon = 'el servidor se quedo vacio despues de jugar'
    elif desde >= cfg['max_horas'] * 60:
        razon = 'han pasado %d h con cambios' % cfg['max_horas']
    if not razon:
        return False, 'esperando actividad'
    # no cargar una PC que ya va justa (salvo que lleve mucho esperando)
    ocupada = (lag_ms is not None and lag_ms > 300) or (ram_libre_gb is not None and ram_libre_gb < 0.8)
    if ocupada:
        desde_p = est.get('pospuesto_desde') or ahora
        if ahora - desde_p < cfg['espera_max_min'] * 60:
            return False, 'pospuesto: PC ocupada (lag/RAM)'
    return True, razon


# ======================= trabajo de respaldo (proceso aparte) =======================
def _mundo_archivos(base):
    """{ruta_relativa: (mtime_ns, tamano)} ignorando bloqueos."""
    out = {}
    for r, _, fs in os.walk(base):
        for f in fs:
            if f == 'session.lock':
                continue
            p = os.path.join(r, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            out[os.path.relpath(p, base).replace(os.sep, '/')] = [st.st_mtime_ns, st.st_size]
    return out


def _leer(p, base):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return base


def _guardar(p, d):
    tmp = p + '.tmp'
    json.dump(d, open(tmp, 'w', encoding='utf-8'), indent=1)
    os.replace(tmp, p)


def _estado_guardado(raiz, db=None):
    """Config y estado de los respaldos: de la base SQLite (otero.db) o, si no existe, del respaldos.json antiguo."""
    try:
        if db is None:
            import datos
            ruta = os.path.join(raiz, 'monitor', 'otero.db')
            db = datos.Datos(ruta) if os.path.isfile(ruta) else None
        if db is not None:
            d = db.ajuste('respaldos')
            if d is not None:
                return d
    except Exception:
        pass
    return _leer(os.path.join(raiz, 'monitor', 'respaldos.json'), {})


def hay_cambios(raiz, mundo, desde_ts):
    """True si algun archivo del mundo cambio despues de desde_ts (sale al primero que encuentre)."""
    base = os.path.join(raiz, mundo)
    lim = (desde_ts or 0) * 1e9
    for r, _, fs in os.walk(base):
        for f in fs:
            if f == 'session.lock':
                continue
            try:
                if os.stat(os.path.join(r, f)).st_mtime_ns > lim:
                    return True
            except OSError:
                pass
    return False


def trabajo(raiz, mundo, motivo, forzar_completo=False):
    """Crea un respaldo (completo o incremental). Devuelve el registro del indice."""
    dest = os.path.join(raiz, 'respaldos')
    os.makedirs(dest, exist_ok=True)
    base = os.path.join(raiz, mundo)
    idx_path, snap_path = os.path.join(dest, 'indice.json'), os.path.join(dest, 'snapshot.json')
    idx = _leer(idx_path, [])
    snap = _leer(snap_path, {})
    cfg = dict(CONFIG_BASE, **_estado_guardado(raiz).get('cfg', {}))
    ahora = time.time()
    actual = _mundo_archivos(base)

    ult_completo = next((r for r in reversed(idx) if r['tipo'] == 'completo'), None)
    cadena = [r for r in idx if ult_completo and r.get('base') == ult_completo['id']]
    completo = (forzar_completo or not ult_completo or not snap or len(cadena) >= cfg['max_cadena']
                or ahora - ult_completo['ts'] > cfg['completo_cada_dias'] * 86400)
    if completo:
        incluir = list(actual)
        borrados = []
    else:
        incluir = [k for k, v in actual.items() if snap.get(k) != v]
        borrados = [k for k in snap if k not in actual]
    stamp = time.strftime('%Y%m%d_%H%M%S', time.localtime(ahora))
    rid = '%s_%s' % (stamp, 'completo' if completo else 'inc')
    ruta = os.path.join(dest, '%s_%s.zip' % (mundo, rid))
    with zipfile.ZipFile(ruta + '.tmp', 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for k in incluir:
            p = os.path.join(base, k)
            try:
                z.write(p, mundo + '/' + k, compress_type=zipfile.ZIP_STORED if k.endswith('.mca') else zipfile.ZIP_DEFLATED)
            except (OSError, ValueError):
                pass   # archivo en uso/borrado a media copia: el siguiente respaldo lo recoge
        z.writestr('_otero.json', json.dumps(dict(id=rid, tipo='completo' if completo else 'incremental', ts=ahora, borrados=borrados, mundo=mundo, motivo=motivo)))
    os.replace(ruta + '.tmp', ruta)
    reg = dict(id=rid, archivo=os.path.basename(ruta), tipo='completo' if completo else 'incremental', ts=ahora, motivo=motivo,
               archivos=len(incluir), borrados=len(borrados), bytes=os.path.getsize(ruta),
               base=rid if completo else ult_completo['id'])
    idx.append(reg)
    _guardar(idx_path, idx)
    _guardar(snap_path, actual)
    podar(raiz, cfg)
    return reg


def podar(raiz, cfg):
    """Conserva cadenas enteras: recientes (conservar_dias) y dentro del tope de espacio. Nunca borra la ultima cadena."""
    dest = os.path.join(raiz, 'respaldos')
    idx_path = os.path.join(dest, 'indice.json')
    idx = _leer(idx_path, [])
    cadenas = {}
    for r in idx:
        cadenas.setdefault(r['base'], []).append(r)
    orden = sorted(cadenas.values(), key=lambda c: c[0]['ts'])
    lim = time.time() - cfg['conservar_dias'] * 86400
    tope = cfg['max_gb'] * 1024 ** 3

    def tam(c):
        return sum(r['bytes'] for r in c)
    borrar = []
    for c in orden[:-1]:
        if c[-1]['ts'] < lim:
            borrar.append(c)
    resto = [c for c in orden if c not in borrar]
    while len(resto) > 1 and sum(tam(c) for c in resto) > tope:
        borrar.append(resto.pop(0))
    for c in borrar:
        for r in c:
            try:
                os.remove(os.path.join(dest, r['archivo']))
            except OSError:
                pass
    if borrar:
        ids = {r['id'] for c in borrar for r in c}
        _guardar(idx_path, [r for r in idx if r['id'] not in ids])


def listar(raiz):
    return _leer(os.path.join(raiz, 'respaldos', 'indice.json'), [])


# ======================= copia en la nube (rclone -> Google Drive) =======================
# rclone vive en servidor/_rclone/ (rclone.exe + rclone.conf con el permiso de Drive; ignorado por git). Se sube cada respaldo nuevo a
# REMOTO, se lleva la cuenta en respaldos/nube.json y en la nube se conservan cadenas enteras (nube_dias y nube_max_gb).
REMOTO = 'gdrive:OteroRealm2026/respaldos'
# Solo se sube con el servidor vacío (o apagado) desde hace NUBE_VACIO segundos: una subida llena la conexión y da lag a quien juega.
# Si alguien entra a media subida, se corta y ese archivo se vuelve a subir después.
NUBE_VACIO = 300
NUBE_REINTENTO = 900        # espera tras un fallo (sin internet)
_rclone_activo = None       # proceso de rclone en curso, para poder cortarlo


def _rclone(raiz):
    exe = os.path.join(raiz, '_rclone', 'rclone.exe' if os.name == 'nt' else 'rclone')
    conf = os.path.join(raiz, '_rclone', 'rclone.conf')
    return (exe, conf) if os.path.isfile(exe) and os.path.isfile(conf) and '[gdrive]' in open(conf, encoding='utf-8', errors='replace').read() else None


def _correr_rclone(raiz, args, timeout=6 * 3600):
    exe, conf = _rclone(raiz)
    kw = dict(text=True, encoding='utf-8', errors='replace')
    if os.name == 'nt':
        kw['creationflags'] = 0x08000000 | 0x00004000          # sin ventana + prioridad "por debajo de lo normal"
    global _rclone_activo
    p = subprocess.Popen([exe, '--config', conf, '--retries', '3', '--low-level-retries', '10'] + args,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
    _rclone_activo = p
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        raise
    finally:
        _rclone_activo = None
    return subprocess.CompletedProcess(p.args, p.returncode, out, err)


def cortar_subida():
    p = _rclone_activo
    if p is not None:
        try:
            p.kill()
        except OSError:
            pass


def llave_propia(raiz):
    """True si [gdrive] usa un client_id propio. La llave compartida de rclone para Google Drive se retira en 2026
    (guía en docs/GUIA-SERVIDOR.md, sección 6)."""
    try:
        txt = open(os.path.join(raiz, '_rclone', 'rclone.conf'), encoding='utf-8', errors='replace').read()
    except OSError:
        return False
    sec = txt.split('[gdrive]', 1)[-1].split('\n[', 1)[0]
    return any(l.split('=', 1)[0].strip() == 'client_id' and l.split('=', 1)[1].strip() for l in sec.splitlines() if '=' in l)


def por_subir(raiz, cfg):
    """Respaldos que faltan en la nube, del más viejo al más nuevo."""
    dest = os.path.join(raiz, 'respaldos')
    subidos = _leer(os.path.join(dest, 'nube.json'), {})
    idx = sorted(listar(raiz), key=lambda r: r['ts'])
    lim = time.time() - cfg['nube_dias'] * 86400
    fin_cadena = {}
    for r in idx:
        fin_cadena[r['base']] = max(fin_cadena.get(r['base'], 0), r['ts'])
    ultima = idx[-1]['base'] if idx else None
    return [r for r in idx if r['archivo'] not in subidos and os.path.isfile(os.path.join(dest, r['archivo']))
            and (fin_cadena[r['base']] >= lim or r['base'] == ultima)]   # una cadena más vieja que nube_dias se borraría enseguida


def sincronizar_nube(raiz, cfg, cancelar=None):
    """Sube los respaldos que falten y poda la nube. Devuelve un texto con el resultado. cancelar() -> True: hay que dejarlo."""
    dest = os.path.join(raiz, 'respaldos')
    nube_path = os.path.join(dest, 'nube.json')
    subidos = _leer(nube_path, {})
    nuevos = errores = 0
    cancelar = cancelar or (lambda: False)
    for r in por_subir(raiz, cfg):
        if cancelar():
            break
        p = _correr_rclone(raiz, ['copyto', os.path.join(dest, r['archivo']), '%s/%s' % (REMOTO, r['archivo']),
                                  '--transfers', '1', '--drive-chunk-size', '64M'])
        if p.returncode != 0:
            errores += 1
            break                                                  # sin internet o sin permiso: se reintenta la próxima vez
        subidos[r['archivo']] = dict(ts=r['ts'], base=r['base'], bytes=r['bytes'], tipo=r['tipo'], subido=int(time.time()))
        _guardar(nube_path, subidos)
        nuevos += 1
    if cancelar():
        return '%d subido(s); en pausa: hay jugadores en el servidor' % nuevos, subidos
    if not errores:
        _correr_rclone(raiz, ['copyto', os.path.join(dest, 'indice.json'), REMOTO + '/indice.json'], timeout=300)
    # poda: cadenas enteras más viejas que nube_dias y, si se pasa del tope, las más antiguas. Nunca la última cadena.
    cadenas = {}
    for nombre, m in subidos.items():
        cadenas.setdefault(m['base'], []).append((nombre, m))
    orden = sorted(cadenas.values(), key=lambda c: min(m['ts'] for _, m in c))
    lim = time.time() - cfg['nube_dias'] * 86400
    borrar = [c for c in orden[:-1] if max(m['ts'] for _, m in c) < lim]
    resto = [c for c in orden if c not in borrar]
    tam = lambda c: sum(m['bytes'] for _, m in c)
    while len(resto) > 1 and sum(tam(c) for c in resto) > cfg['nube_max_gb'] * 1024 ** 3:
        borrar.append(resto.pop(0))
    podados = 0
    for c in borrar:
        for nombre, _ in c:
            if _correr_rclone(raiz, ['deletefile', '%s/%s' % (REMOTO, nombre)], timeout=300).returncode == 0:
                subidos.pop(nombre, None)
                podados += 1
    _guardar(nube_path, subidos)
    total = sum(m['bytes'] for m in subidos.values())
    txt = '%d subido(s)%s, %d archivo(s) en Drive (%.1f GB)%s' % (
        nuevos, ', ERROR al subir (se reintenta en el siguiente respaldo)' if errores else '', len(subidos), total / 1024 ** 3,
        ', %d borrado(s) por antigüedad' % podados if podados else '')
    return txt, subidos


def restaurar(raiz, rid, destino):
    """Reconstruye el mundo tal como estaba en el punto rid dentro de una carpeta NUEVA."""
    dest = os.path.join(raiz, 'respaldos')
    idx = listar(raiz)
    punto = next((r for r in idx if r['id'] == rid), None)
    if not punto:
        raise ValueError('No existe el respaldo %s' % rid)
    if os.path.exists(destino) and os.listdir(destino):
        raise ValueError('La carpeta destino ya existe y no esta vacia')
    cadena = sorted([r for r in idx if r['base'] == punto['base'] and r['ts'] <= punto['ts']], key=lambda r: r['ts'])
    os.makedirs(destino, exist_ok=True)
    for r in cadena:
        with zipfile.ZipFile(os.path.join(dest, r['archivo'])) as z:
            meta = json.loads(z.read('_otero.json'))
            for b in meta.get('borrados', []):
                try:
                    os.remove(os.path.join(destino, meta['mundo'], b))
                except OSError:
                    pass
            for n in z.namelist():
                if n != '_otero.json':
                    z.extract(n, destino)
    return os.path.join(destino, cadena[0] and json.loads(zipfile.ZipFile(os.path.join(dest, cadena[0]['archivo'])).read('_otero.json'))['mundo'])


# ======================= gestor dentro del panel =======================
class Respaldos:
    """ctx: raiz, mundo(), rcon(cmd), arriba(), auditar(txt), pc() -> (lag_ms, ram_libre_gb), python."""

    def __init__(self, ctx):
        self.c = ctx
        self.raiz = ctx['raiz']
        self.mon = os.path.join(self.raiz, 'monitor')
        os.makedirs(self.mon, exist_ok=True)
        self.lock = threading.RLock()
        self.db = ctx.get('db')
        st = _estado_guardado(self.raiz, self.db) if self.db else _leer(os.path.join(self.mon, 'respaldos.json'), {})
        self.cfg = dict(CONFIG_BASE, **st.get('cfg', {}))
        self.est = dict(ultimo=st.get('ultimo'), actividad_min=st.get('actividad_min', 0.0), se_vacio=None, pospuesto_desde=None)
        self.ocupado = False
        self.ult_resultado = ''
        self.subiendo = False         # copia a la nube en curso (el modo servidor no duerme la PC mientras tanto)
        self.nube_resultado = ''
        self.nube_ultimo = None
        self.nube_error = 0.0         # cuándo falló la última subida
        self.nube_cancelar = False
        self.nube_pendiente = bool(self.cfg.get('nube'))   # al abrir el panel se revisa si quedó algo por subir
        self.vacio_desde = None       # desde cuándo no hay jugadores
        self.prev_jug = 0
        self.prev_t = None
        self.cache_cambios = (0.0, False)
        if not self.est['ultimo']:
            idx = listar(self.raiz)
            if idx:
                self.est['ultimo'] = idx[-1]['ts']

    # ---------- persistencia ----------
    def _guardar(self):
        d = dict(cfg=self.cfg, ultimo=self.est['ultimo'], actividad_min=self.est['actividad_min'])
        if self.db:
            self.db.guardar_ajuste('respaldos', d)
        else:
            _guardar(os.path.join(self.mon, 'respaldos.json'), d)

    def set_cfg(self, nuevo):
        with self.lock:
            lim = dict(min_minutos=(5, 1440), max_horas=(1, 168), umbral_jugador_min=(1, 1000), completo_cada_dias=(1, 30), max_cadena=(1, 48),
                       conservar_dias=(1, 365), max_gb=(0.5, 500), espera_max_min=(5, 1440))
            for k, (a, b) in lim.items():
                if k in nuevo:
                    self.cfg[k] = max(a, min(b, type(CONFIG_BASE[k])(float(nuevo[k]))))
            for k, (a, b) in dict(nube_dias=(1, 3650), nube_max_gb=(1, 100000)).items():
                if k in nuevo:
                    self.cfg[k] = max(a, min(b, float(nuevo[k]) if k == 'nube_max_gb' else int(float(nuevo[k]))))
            for k in ('auto', 'al_vaciarse', 'nube', 'avisar'):
                if k in nuevo:
                    self.cfg[k] = bool(nuevo[k])
            self._guardar()
        return self.cfg

    # ---------- alimentado por el panel cada ~15 s ----------
    def muestra(self, jugadores, arriba):
        ahora = time.time()
        with self.lock:
            if self.prev_t is not None and arriba:
                dt_min = min(2.0, (ahora - self.prev_t) / 60)
                self.est['actividad_min'] += self.prev_jug * dt_min
            if arriba and self.prev_jug > 0 and jugadores == 0:
                self.est['se_vacio'] = ahora
            if jugadores > 0:
                self.est['se_vacio'] = None
            self.prev_jug, self.prev_t = jugadores if arriba else 0, ahora
        self._nube_segun_jugadores(jugadores, ahora)
        if arriba and not self.ocupado and int(ahora) % 60 < 16:   # evaluar ~ una vez por minuto
            self._evaluar(jugadores)

    def _nube_segun_jugadores(self, jugadores, ahora):
        """Corta la subida a Drive si entra alguien y lanza la pendiente cuando el servidor lleva NUBE_VACIO segundos vacío."""
        if jugadores > 0:
            self.vacio_desde = None
            if self.subiendo:
                self.nube_cancelar = True
                cortar_subida()
            return
        self.vacio_desde = self.vacio_desde or ahora
        if (self.nube_pendiente and self.cfg.get('nube') and not self.subiendo and not self.ocupado
                and ahora - self.vacio_desde >= NUBE_VACIO and ahora - self.nube_error >= NUBE_REINTENTO):
            if por_subir(self.raiz, self.cfg):
                self.subir_nube()
            else:
                self.nube_pendiente = False

    def _cambios(self):
        t, v = self.cache_cambios
        if time.time() - t < 240:
            return v
        v = hay_cambios(self.raiz, self.c['mundo'](), self.est['ultimo'])
        self.cache_cambios = (time.time(), v)
        return v

    def _evaluar(self, jugadores):
        lag, ram = self.c['pc']()
        hacer, razon = decidir(self.est, self.cfg, time.time(), jugadores, self._cambios(), lag, ram)
        if 'pospuesto' in razon:
            self.est['pospuesto_desde'] = self.est.get('pospuesto_desde') or time.time()
        self.est['razon'] = razon
        if hacer:
            self.ahora('auto: ' + razon, espera=False)

    # ---------- ejecutar ----------
    def ahora(self, motivo='manual', espera=False, completo=False):
        with self.lock:
            if self.ocupado:
                raise ValueError('Ya hay un respaldo en curso')
            self.ocupado = True
        h = threading.Thread(target=self._hacer, args=(motivo, completo), daemon=True)
        h.start()
        if espera:
            h.join(900)
            return self.ult_resultado
        return 'Respaldo iniciado (%s). Corre con prioridad baja; el resultado sale en esta pagina.' % motivo

    def _chat(self, texto):
        """Aviso corto en el chat del juego: '[Respaldo] texto'. Nunca interrumpe el respaldo si falla."""
        texto = texto.replace('"', "'")
        try:
            self.c['rcon']('tellraw @a ["",{"text":"[Respaldo] ","color":"aqua","bold":true},{"text":"%s","color":"gray"}]' % texto)
        except Exception:
            pass

    def _hacer(self, motivo, completo):
        guardado = False
        avisar = False
        try:
            arriba = self.c['arriba']()
            avisar = arriba and self.cfg.get('avisar', True)
            if avisar:
                self._chat('Guardando una copia del mundo… puede haber un tirón breve.')
            if arriba:
                try:
                    self.c['rcon']('save-off')
                    self.c['rcon']('save-all flush')
                    guardado = True
                    time.sleep(3)
                except Exception as e:
                    self.c['auditar']('respaldo: no pude pausar el guardado (%s)' % e)
            cmd = [self.c['python'], os.path.abspath(__file__), '--worker', self.raiz, self.c['mundo'](), motivo] + (['--completo'] if completo else [])
            kw = dict(capture_output=True, text=True, encoding='utf-8', timeout=3600)
            if os.name == 'nt':
                kw['creationflags'] = 0x08000000 | 0x00004000   # sin ventana + prioridad "por debajo de lo normal"
            else:
                cmd = ['nice', '-n', '15'] + cmd
            r = subprocess.run(cmd, **kw)
            if r.returncode != 0:
                raise RuntimeError((r.stderr or r.stdout or 'fallo').strip()[-300:])
            reg = json.loads(r.stdout.strip().splitlines()[-1])
            with self.lock:
                self.est.update(ultimo=reg['ts'], actividad_min=0.0, se_vacio=None, pospuesto_desde=None)
                self.cache_cambios = (0.0, False)
                self._guardar()
            self.ult_resultado = 'OK %s: %d archivos, %.1f MB (%s)' % (reg['tipo'], reg['archivos'], reg['bytes'] / 1048576, motivo)
            self.c['auditar']('respaldo ' + self.ult_resultado)
            if avisar:
                self._chat('Copia del mundo lista.')
            if self.cfg.get('nube'):
                self.nube_pendiente = True       # se sube cuando no haya jugadores
                if self.prev_jug > 0:
                    self.nube_resultado = 'en espera: se sube cuando no haya jugadores'
        except Exception as e:
            self.ult_resultado = 'ERROR: %s' % e
            self.c['auditar']('respaldo ' + self.ult_resultado)
        finally:
            if guardado:
                try:
                    self.c['rcon']('save-on')
                except Exception:
                    pass
            self.ocupado = False

    def subir_nube(self):
        """Sube a Google Drive lo que falte, en segundo plano. Devuelve un texto para el panel."""
        if not _rclone(self.raiz):
            return 'Falta configurar rclone con Google Drive (servidor/_rclone).'
        with self.lock:
            if self.subiendo:
                return 'Ya hay una subida en curso'
            if self.prev_jug > 0:
                self.nube_pendiente = True
                return 'Hay jugadores en el servidor: se sube cuando se desocupe.'
            self.subiendo, self.nube_cancelar = True, False

        def trabajo_nube():
            try:
                self.nube_resultado, _ = sincronizar_nube(self.raiz, self.cfg, lambda: self.nube_cancelar)
                self.nube_pendiente = self.nube_cancelar or 'ERROR' in self.nube_resultado
                self.nube_error = time.time() if 'ERROR' in self.nube_resultado else 0.0
                self.nube_ultimo = time.time()
                self.c['auditar']('nube: ' + self.nube_resultado)
            except Exception as e:
                self.nube_resultado = 'ERROR: %s' % e
                self.nube_error = time.time()
                self.c['auditar']('nube: ' + self.nube_resultado)
            finally:
                self.subiendo = False
        threading.Thread(target=trabajo_nube, daemon=True).start()
        return 'Subiendo a Google Drive en segundo plano (prioridad baja).'

    def nube_info(self):
        subidos = _leer(os.path.join(self.raiz, 'respaldos', 'nube.json'), {})
        return dict(activa=bool(self.cfg.get('nube')), disponible=bool(_rclone(self.raiz)), llave_propia=llave_propia(self.raiz),
                    subiendo=self.subiendo, resultado=self.nube_resultado,
                    ultimo=self.nube_ultimo, archivos=len(subidos), bytes=sum(m['bytes'] for m in subidos.values()), destino=REMOTO.replace('gdrive:', 'Google Drive: '))

    def restaurar(self, rid):
        destino = os.path.join(self.raiz, 'respaldos', 'restaurado_' + rid)
        carpeta = restaurar(self.raiz, rid, destino)
        self.c['auditar']('respaldo restaurado a ' + carpeta)
        return carpeta

    # ---------- para el panel ----------
    def info(self):
        idx = listar(self.raiz)
        tam = sum(r['bytes'] for r in idx)
        with self.lock:
            est = dict(self.est)
        try:
            libre = shutil.disk_usage(self.raiz).free / 1024 ** 3
        except OSError:
            libre = None
        return dict(cfg=self.cfg, nube=self.nube_info(), ultimo=est.get('ultimo'), actividad_min=round(est['actividad_min'], 1), razon=est.get('razon', ''),
                    ocupado=self.ocupado, resultado=self.ult_resultado, bytes=tam, libre_gb=round(libre, 1) if libre is not None else None,
                    puntos=[dict(r, ts_iso=dt.datetime.fromtimestamp(r['ts']).isoformat(timespec='seconds')) for r in reversed(idx)][:60])


if __name__ == '__main__':
    a = sys.argv[1:]
    try:
        if a and a[0] == '--worker':
            print(json.dumps(trabajo(a[1], a[2], a[3], '--completo' in a)))
        elif a and a[0] == '--restaurar':
            print(restaurar(a[1], a[2], a[3]))
        elif a and a[0] == '--listar':
            for r in listar(a[1]):
                print(r['id'], r['tipo'], '%.1f MB' % (r['bytes'] / 1048576), time.strftime('%Y-%m-%d %H:%M', time.localtime(r['ts'])), r['motivo'])
        else:
            print(__doc__)
    except Exception as e:
        print('ERROR: %s' % e, file=sys.stderr)
        sys.exit(1)
