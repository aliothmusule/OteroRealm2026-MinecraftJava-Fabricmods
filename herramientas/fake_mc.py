#!/usr/bin/env python3
"""Servidor de Minecraft SIMULADO para probar el panel sin gastar RAM: responde al ping de la lista de servidores,
al login (desconecta) y a RCON. Registra cada comando RCON en logs/rcon.log y sale con codigo 0 al recibir 'stop'.
Uso: fake_mc.py <puerto> <puerto_rcon> <clave_rcon> [segundos_de_arranque]"""
import json, os, socket, struct, sys, threading, time

puerto, rport, clave = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
espera = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
os.makedirs('logs', exist_ok=True)


def log(txt, archivo='latest.log'):
    with open(os.path.join('logs', archivo), 'a', encoding='utf-8') as f:
        f.write(txt + '\n')


def varint(n):
    b = b''
    while True:
        t = n & 0x7F
        n >>= 7
        b += bytes([t | (0x80 if n else 0)])
        if not n:
            return b


def rvarint(s):
    n = sh = 0
    while True:
        c = s.recv(1)
        if not c:
            raise EOFError
        n |= (c[0] & 0x7F) << sh
        sh += 7
        if not c[0] & 0x80:
            return n


def paquete(s):
    ln = rvarint(s)
    d = b''
    while len(d) < ln:
        d += s.recv(ln - len(d))
    i = 0
    while d[i] & 0x80:
        i += 1
    return d[0], d[i + 1:]


def enviar(s, pid, body):
    p = varint(pid) + body
    s.sendall(varint(len(p)) + p)


def cadena(t):
    b = t.encode()
    return varint(len(b)) + b


def mc(conn):
    try:
        conn.settimeout(5)
        paquete(conn)
        paquete(conn)
        j = {'version': {'name': '1.20.1', 'protocol': 763}, 'players': {'max': 10, 'online': 0}, 'description': {'text': 'FAKE Otero Realm'}}
        enviar(conn, 0, cadena(json.dumps(j)))
        pid, body = paquete(conn)
        enviar(conn, 1, body)
    except Exception:
        pass
    finally:
        conn.close()


def rcon(conn):
    def env(i, t, body):
        b = body.encode()
        conn.sendall(struct.pack('<iii', 10 + len(b), i, t) + b + b'\x00\x00')
    try:
        while True:
            raw = conn.recv(4)
            if len(raw) < 4:
                return
            n = struct.unpack('<i', raw)[0]
            d = b''
            while len(d) < n:
                d += conn.recv(n - len(d))
            i, t = struct.unpack('<ii', d[:8])
            body = d[8:-2].decode()
            if t == 3:
                env(i if body == clave else -1, 2, '')
            elif t == 2:
                log('%s %s' % (time.strftime('%H:%M:%S'), body), 'rcon.log')
                if body == 'list':
                    env(i, 0, 'There are 0 of a max of 10 players online: ')
                elif body == 'stop':
                    env(i, 0, 'Stopping the server')
                    log('[%s] [Server thread/INFO]: Stopping the server' % time.strftime('%H:%M:%S'))
                    threading.Timer(0.8, lambda: os._exit(0)).start()
                else:
                    env(i, 0, '')
    except Exception:
        pass
    finally:
        conn.close()


def servir(puerto_, fn):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('0.0.0.0', puerto_))
    s.listen(8)
    while True:
        c, _ = s.accept()
        threading.Thread(target=fn, args=(c,), daemon=True).start()


time.sleep(espera)
log('[%s] [Server thread/INFO]: Done (%.1fs)! For help, type "help"' % (time.strftime('%H:%M:%S'), espera))
threading.Thread(target=servir, args=(rport, rcon), daemon=True).start()
servir(puerto, mc)
