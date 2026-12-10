"""Avisos en un canal de Discord cuando el servidor abre, está por cerrar o cierra (lo usa monitor.py; solo biblioteca estándar).

config.env: DISCORD_WEBHOOK = URL del webhook del canal (vacío = sin avisos). Se lee en cada envío: se puede poner o quitar sin
reiniciar el panel. La URL es secreta (quien la tenga puede publicar en el canal): nunca se escribe en registros ni en errores."""
import json
import re
import threading
import time
import urllib.error
import urllib.request

RE_URL = re.compile(r'^https://(?:(?:ptb|canary)\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+$')
VERDE, ROJO, NARANJA, AMARILLO = 0x43B581, 0xE74C3C, 0xE67E22, 0xF1C40F
AVISO_CIERRE = 600     # segundos antes del cierre en que se publica el aviso previo
MEDICIONES = 2         # mediciones seguidas sin respuesta antes de dar por cerrado el servidor


def enviar(url, titulo, texto, color, intentos=3):
    """Publica un mensaje. Devuelve '' si salió bien o el motivo del fallo (sin la URL)."""
    if not RE_URL.match(url):
        return 'DISCORD_WEBHOOK no parece la URL de un webhook de Discord'
    datos = json.dumps(dict(embeds=[dict(title=titulo, description=texto, color=color)], allowed_mentions=dict(parse=[]))).encode('utf-8')
    error = ''
    for i in range(intentos):
        pet = urllib.request.Request(url, data=datos, method='POST',
                                     headers={'Content-Type': 'application/json', 'User-Agent': 'PanelMinecraft/1.0'})
        try:
            with urllib.request.urlopen(pet, timeout=15):
                return ''
        except urllib.error.HTTPError as e:
            error = 'Discord respondió %d' % e.code
            if e.code not in (429, 500, 502, 503, 504):
                return error
        except Exception as e:
            error = 'sin conexión con Discord (%s)' % type(e).__name__
        if i + 1 < intentos:
            time.sleep(5 * (i + 1))
    return error


class Discord:
    """db: datos.Datos; url() -> webhook configurado; auditar(texto); publicar se puede cambiar en las pruebas."""

    def __init__(self, db, url, auditar, publicar=enviar):
        self.db, self.url, self.auditar, self.publicar = db, url, auditar, publicar
        e = db.ajuste('discord') or {}
        self.abierto = bool(e.get('abierto'))        # último estado anunciado; persiste para no repetirlo al reiniciar el panel
        self.cuenta = e.get('cuenta')                # fin de la cuenta atrás ya anunciada
        self.conectado = bool(e.get('conectado'))    # ya se publicó algo con el webhook
        self.abajo = 0

    def _guardar(self):
        self.db.guardar_ajuste('discord', dict(abierto=self.abierto, cuenta=self.cuenta, conectado=self.conectado))

    def _mandar(self, titulo, texto, color):
        url = (self.url() or '').strip()
        self.conectado = bool(url)
        self._guardar()
        if not url:
            return

        def tarea():
            error = self.publicar(url, titulo, texto, color)
            self.auditar('%s: %s' % (titulo, error or 'publicado'))
        threading.Thread(target=tarea, daemon=True).start()

    def revisar(self, abierto, fase, cuenta, regreso, caida, ahora=None):
        """abierto: los jugadores ya pueden entrar; fase y cuenta: las del supervisor (cuenta atrás o None);
        regreso: texto de cuándo vuelve a abrir ('' si no se sabe); caida: dejó de responder sin que nadie lo apagara."""
        ahora = ahora or time.time()
        if abierto:
            self.abajo = 0
            # también al pegar el webhook con el servidor ya abierto: sirve de confirmación de que quedó conectado
            if not self.abierto or (not self.conectado and RE_URL.match((self.url() or '').strip())):
                self.abierto = True
                self._mandar('🟢 Servidor abierto', 'Ya pueden entrar a Otero Realm.', VERDE)
            elif cuenta and 0 < cuenta['fin'] - ahora <= AVISO_CIERRE and self.cuenta != cuenta['fin']:
                self.cuenta = cuenta['fin']
                minutos = max(1, round((cuenta['fin'] - ahora) / 60))
                cuando = '%d minuto%s' % (minutos, '' if minutos == 1 else 's')
                if cuenta['tipo'] == 'reiniciar':
                    self._mandar('🟡 El servidor se reinicia en %s' % cuando, 'Vuelve a abrir unos minutos después.', AMARILLO)
                else:
                    self._mandar('🟡 El servidor cierra en %s' % cuando, 'Busquen un lugar seguro y guarden sus cosas.', AMARILLO)
            return
        if not self.abierto or fase == 'apagando':    # todavía no se sabe si se queda cerrado o vuelve a encender
            return
        self.abajo += 1
        if self.abajo < MEDICIONES:
            return
        self.abierto = False
        if caida:
            self._mandar('🟠 El servidor se cayó', 'Se avisará por este medio cuando vuelva a abrir.', NARANJA)
        elif fase == 'arrancando':
            self._mandar('🟠 Servidor reiniciando', 'Se avisará por este medio cuando abra.', NARANJA)
        else:
            self._mandar('🔴 Servidor cerrado', 'Abre %s.' % regreso if regreso else 'Se avisará por este medio cuando abra.', ROJO)
