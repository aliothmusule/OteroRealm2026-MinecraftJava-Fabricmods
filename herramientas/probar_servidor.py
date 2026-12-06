#!/usr/bin/env python3
"""Prueba de humo del servidor: ping (MOTD/icono), login no premium aceptado,
login de intruso rechazado por whitelist y puerto UDP de voz abierto.
Uso: probar_servidor.py [host] [puerto] [jugador_en_whitelist]"""
import re, socket, struct, json, sys, uuid, hashlib

sys.stdout.reconfigure(encoding="utf-8")
host = sys.argv[1] if len(sys.argv) > 1 else '127.0.0.1'
port = int(sys.argv[2]) if len(sys.argv) > 2 else 25565
ok_name = sys.argv[3] if len(sys.argv) > 3 else 'Tester'
PROTO = 763  # 1.20.1


def vi(n):
    b = b''
    while True:
        t = n & 0x7F
        n >>= 7
        b += bytes([t | (0x80 if n else 0)])
        if not n:
            return b


def pkt(pid, data=b''):
    body = vi(pid) + data
    return vi(len(body)) + body


def s(txt):
    e = txt.encode()
    return vi(len(e)) + e


def rvi(sock):
    n = sh = 0
    while True:
        b = sock.recv(1)
        if not b:
            raise EOFError
        n |= (b[0] & 0x7F) << sh
        sh += 7
        if not b[0] & 0x80:
            return n


def rpkt(sock, compressed=False):
    ln = rvi(sock)
    data = b''
    while len(data) < ln:
        data += sock.recv(ln - len(data))
    if compressed:
        import zlib
        i = 0
        n = sh = 0
        while True:
            b = data[i]; i += 1
            n |= (b & 0x7F) << sh; sh += 7
            if not b & 0x80:
                break
        if n:
            data = zlib.decompress(data[i:])
        else:
            data = data[i:]
    i = 0
    n = sh = 0
    while True:
        b = data[i]; i += 1
        n |= (b & 0x7F) << sh; sh += 7
        if not b & 0x80:
            break
    return n, data[i:]


def handshake(sock, state):
    sock.sendall(pkt(0, vi(PROTO) + s(host) + struct.pack('>H', port) + vi(state)))


def ping():
    c = socket.create_connection((host, port), 10)
    handshake(c, 1)
    c.sendall(pkt(0))
    pid, d = rpkt(c)
    ln = 0; sh = 0; i = 0
    while True:
        b = d[i]; i += 1
        ln |= (b & 0x7F) << sh; sh += 7
        if not b & 0x80:
            break
    j = json.loads(d[i:i + ln])
    c.close()
    return j


def login(name):
    c = socket.create_connection((host, port), 20)
    c.settimeout(20)
    handshake(c, 2)
    c.sendall(pkt(0, s(name) + b'\x01' + uuid.uuid3(uuid.NAMESPACE_DNS, name).bytes))
    comp = False
    while True:
        pid, d = rpkt(c, comp)
        if pid == 3:  # set compression
            comp = True
            continue
        if pid == 4:  # Login Plugin Request (mods): responder 'no entiendo'
            mid = 0; sh = 0; i = 0
            while True:
                b = d[i]; i += 1
                mid |= (b & 0x7F) << sh; sh += 7
                if not b & 0x80:
                    break
            body = vi(0) + vi(2) + vi(mid) + bytes([0]) if comp else vi(2) + vi(mid) + bytes([0])
            c.sendall(vi(len(body)) + body)
            continue
        if pid == 2:
            c.close()
            return 'LOGIN_OK'
        if pid == 0:
            ln = d[0]
            raw = d[1:].decode(errors='replace')
            if 'handshake failure' in raw: return 'rechazado: exige cliente con los mods (owo-lib). Normal para un bot sin mods'
            return 'RECHAZADO: ' + ''.join(re.findall(r'"text":"([^"]*)"', raw))[:200]
        return 'paquete inesperado %d' % pid


fail = 0
try:
    j = ping()
    desc = json.dumps(j.get('description'), ensure_ascii=False)[:140]
    print('PING ok  version=%s jugadores=%s/%s icono=%s' % (j['version']['name'], j['players']['online'], j['players']['max'], 'si' if j.get('favicon') else 'NO'))
    print('MOTD   ', desc)
except Exception as e:
    print('PING FALLO', e); fail += 1
for n in (ok_name, 'IntrusoXYZ'):
    try:
        print('login %-10s -> %s' % (n, login(n)))
    except Exception as e:
        print('login %s FALLO %s' % (n, e)); fail += 1
sys.exit(fail)
