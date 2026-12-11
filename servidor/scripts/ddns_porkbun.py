#!/usr/bin/env python3
"""Nombre fijo para el servidor (DNS dinámico con Porkbun).

Mantiene un registro A (p. ej. mc.tudominio.com) apuntando a la IP pública de la casa, para que los jugadores no tengan que
cambiar la dirección cuando el módem cambia de IP. Lo llama el panel (monitor.py) cada 5 minutos; también se puede probar a mano:
    python scripts/ddns_porkbun.py

Necesita en config.env: DDNS_DOMINIO, DDNS_SUBDOMINIO, PORKBUN_API_KEY y PORKBUN_SECRET_KEY (las claves se crean en
porkbun.com/account/api y el dominio debe tener "API Access" activado). Nunca imprime ni registra las claves.
Solo biblioteca estándar. La IP se pide siempre por IPv4 (si la petición saliera por IPv6, Porkbun vería la dirección IPv6).
"""
import json, os, re, socket, sys, threading, urllib.error, urllib.request

API = 'https://api.porkbun.com/api/json/v3'
HOST = 'api.porkbun.com'
TTL = 600   # mínimo habitual de Porkbun
_original = socket.getaddrinfo
_lock = threading.Lock()


def _solo_ipv4(host, *a, **k):
    r = _original(host, *a, **k)
    return [x for x in r if x[0] == socket.AF_INET] or r if host == HOST else r


socket.getaddrinfo = _solo_ipv4   # solo afecta a api.porkbun.com


class ErrorDDNS(Exception):
    pass


def _post(ruta, claves, datos=None):
    cuerpo = dict(apikey=claves[0], secretapikey=claves[1], **(datos or {}))
    req = urllib.request.Request(API + ruta, data=json.dumps(cuerpo).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            res = json.loads(r.read().decode('utf-8', 'replace'))
    except urllib.error.HTTPError as e:
        try:
            res = json.loads(e.read().decode('utf-8', 'replace'))
        except ValueError:
            raise ErrorDDNS('HTTP %d' % e.code)
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ErrorDDNS('sin respuesta de Porkbun (%s)' % type(e).__name__)
    if res.get('status') != 'SUCCESS':
        raise ErrorDDNS(('%s %s' % (res.get('code', ''), res.get('message', ''))).strip())
    return res


def config(cfg):
    """(dominio, subdominio, (clave, secreta)) o None si falta algo."""
    dom = (cfg.get('DDNS_DOMINIO') or '').strip().lower()
    sub = (cfg.get('DDNS_SUBDOMINIO') or '').strip().lower()
    k, s = (cfg.get('PORKBUN_API_KEY') or '').strip(), (cfg.get('PORKBUN_SECRET_KEY') or '').strip()
    if not (dom and k and s) or not re.fullmatch(r'[a-z0-9.-]+\.[a-z]{2,}', dom) or not re.fullmatch(r'[a-z0-9-]*', sub):
        return None
    return dom, sub, (k, s)


def actualizar(cfg, ultima=None):
    """Pone el registro A con la IP pública actual. Devuelve (ip, texto). Si la IP es igual a 'ultima', no toca nada."""
    c = config(cfg)
    if c is None:
        raise ErrorDDNS('faltan DDNS_DOMINIO / PORKBUN_API_KEY / PORKBUN_SECRET_KEY en config.env')
    dom, sub, claves = c
    with _lock:
        ip = _post('/ping', claves).get('yourIp', '')
        if not re.fullmatch(r'\d{1,3}(\.\d{1,3}){3}', ip):
            raise ErrorDDNS('Porkbun no devolvió una IPv4')
        nombre = (sub + '.' if sub else '') + dom
        if ip == ultima:
            return ip, '%s sin cambios' % nombre
        regs = _post('/dns/retrieveByNameType/%s/A/%s' % (dom, sub), claves).get('records') or []
        if regs and all(r.get('content') == ip for r in regs):
            return ip, '%s ya apuntaba a la IP actual' % nombre
        if regs:
            res = _post('/dns/editByNameType/%s/A/%s' % (dom, sub), claves, dict(content=ip, ttl=TTL))
        else:
            res = _post('/dns/create/%s' % dom, claves, dict(name=sub, type='A', content=ip, ttl=TTL))
        aviso = ' (aviso de Porkbun: %s)' % '; '.join(map(str, res['warnings'])) if res.get('warnings') else ''
        return ip, '%s actualizado a la IP nueva%s' % (nombre, aviso)


if __name__ == '__main__':
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = {}
    for l in open(os.path.join(raiz, 'config.env'), encoding='utf-8'):
        l = l.strip()
        if l and not l.startswith('#') and '=' in l:
            k, v = l.split('=', 1)
            cfg[k] = re.split(r'\s+#', v)[0].strip()
    try:
        print(actualizar(cfg)[1])
    except ErrorDDNS as e:
        print('ERROR:', e)
        sys.exit(1)
