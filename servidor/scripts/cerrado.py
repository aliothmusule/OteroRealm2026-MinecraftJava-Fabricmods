#!/usr/bin/env python3
"""Respaldo en Python del mini-servidor 'Cerrado' (si no hay cerrado.exe / cargo). Mismo protocolo y mismo archivo de config.
Uso: cerrado.py <puerto> <config.txt> [icono.png]"""
import base64, json, socket, struct, sys, threading


def varint(n):
    b = b''
    while True:
        t = n & 0x7F
        n >>= 7
        b += bytes([t | (0x80 if n else 0)])
        if not n:
            return b


def leer_varint(s):
    n = sh = 0
    while True:
        c = s.recv(1)
        if not c:
            raise EOFError
        n |= (c[0] & 0x7F) << sh
        sh += 7
        if not c[0] & 0x80:
            return n
        if sh > 28:
            raise ValueError


def paquete(s):
    ln = leer_varint(s)
    if not 0 < ln <= 2048:
        raise ValueError
    d = b''
    while len(d) < ln:
        c = s.recv(ln - len(d))
        if not c:
            raise EOFError
        d += c
    i = 0
    pid = sh = 0
    while True:
        pid |= (d[i] & 0x7F) << sh
        sh += 7
        i += 1
        if not d[i - 1] & 0x80:
            break
    return pid, d[i:]


def enviar(s, pid, cuerpo):
    p = varint(pid) + cuerpo
    s.sendall(varint(len(p)) + p)


def cadena(t):
    b = t.encode()
    return varint(len(b)) + b


def config(ruta):
    c = dict(motd1='§c§lServidor cerrado', motd2='§7Vuelve pronto', kick='§cServidor cerrado.', version='Cerrado')
    try:
        for l in open(ruta, encoding='utf-8'):
            if '=' in l:
                k, v = l.rstrip('\n').split('=', 1)
                if k.strip() in c:
                    c[k.strip()] = v.strip().replace('\\n', '\n')
    except OSError:
        pass
    return c


def atender(s, cfg, icono):
    try:
        s.settimeout(5)
        pid, cuerpo = paquete(s)
        if pid != 0:
            return
        proto = 0
        sh = 0
        for i, b in enumerate(cuerpo):
            proto |= (b & 0x7F) << sh
            sh += 7
            if not b & 0x80:
                break
        estado = cuerpo[-1]
        c = config(cfg)
        if estado == 1:
            paquete(s)
            j = {'version': {'name': c['version'], 'protocol': proto}, 'players': {'max': 0, 'online': 0},
                 'description': {'text': c['motd1'] + '\n' + c['motd2']}}
            try:
                j['favicon'] = 'data:image/png;base64,' + base64.b64encode(open(icono, 'rb').read()).decode()
            except OSError:
                pass
            enviar(s, 0, cadena(json.dumps(j, ensure_ascii=False)))
            pid, ping = paquete(s)
            enviar(s, 1, ping)
        elif estado == 2:
            paquete(s)
            enviar(s, 0, cadena(json.dumps({'text': c['kick']}, ensure_ascii=False)))
    except Exception:
        pass
    finally:
        s.close()


def main():
    puerto, cfg = int(sys.argv[1]), sys.argv[2]
    icono = sys.argv[3] if len(sys.argv) > 3 else ''
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(('0.0.0.0', puerto))
    srv.listen(16)
    print('cerrado.py escuchando en', puerto, flush=True)
    while True:
        s, _ = srv.accept()
        threading.Thread(target=atender, args=(s, cfg, icono), daemon=True).start()


if __name__ == '__main__':
    main()
