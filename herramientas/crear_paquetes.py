#!/usr/bin/env python3
"""Arma los paquetes para compartir en ./dist:
  OteroRealm2026-Amigos.zip    -> cliente: instalador de Windows (INSTALAR-CLIENTE.bat) + configs
  OteroRealm2026-Servidor.zip  -> servidor ligero para la laptop (los mods se bajan con instalar.sh)
  OteroRealm2026.mrpack        -> modpack para Modrinth App / Prism (importar)
Uso: crear_paquetes.py <bmc2.mrpack original> <carpeta con los mods ya descargados del cliente> [--publico]
     crear_paquetes.py --sin-mrpack [--publico]   solo los dos .zip (no necesita el .mrpack original)

Sin --publico (dist/): paquetes PRIVADOS para tus amigos y tu laptop. Llevan config-cliente.env / config.env reales
(tu dirección de playit y tus nombres): no los publiques.
Con --publico (dist/publico/): los mismos paquetes SIN datos personales (config.env.example, sin direcciones de túneles, sin
caches de nombres de jugador): esos sí pueden subirse a un Release de GitHub."""
import sys, os, json, zipfile, hashlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLICO = '--publico' in sys.argv
SIN_MRPACK = '--sin-mrpack' in sys.argv
_args = [a for a in sys.argv[1:] if not a.startswith('--')]
DIST = os.path.join(RAIZ, 'dist', 'publico') if PUBLICO else os.path.join(RAIZ, 'dist'); os.makedirs(DIST, exist_ok=True)
orig, modsdir = (None, None) if SIN_MRPACK else (_args[0], _args[1])
NUNCA = {'__pycache__', 'usernamecache.json', 'usercache.json'}   # nunca van en ningun paquete (bytecode con rutas, nombres de jugadores)


def leer(ruta):
    return open(ruta, 'rb').read()


def zipdir(zf, base, prefijo, excluir=(), reemplazos=None):
    reemplazos = reemplazos or {}
    for r, ds, fs in os.walk(base):
        ds[:] = [d for d in ds if d not in NUNCA and os.path.relpath(os.path.join(r, d), base).replace(os.sep, '/') not in excluir]
        for f in fs:
            p = os.path.join(r, f); rel = os.path.relpath(p, base).replace(os.sep, '/')
            if rel in excluir or f in NUNCA or f.endswith('.pyc'): continue
            if rel in reemplazos: zf.writestr(f'{prefijo}/{rel}', reemplazos[rel]); continue
            zf.write(p, f'{prefijo}/{rel}')

# --- cliente para amigos ---
with zipfile.ZipFile(os.path.join(DIST, 'OteroRealm2026-Amigos.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
    c = os.path.join(RAIZ, 'cliente')
    zipdir(z, c, 'OteroRealm2026-Amigos', excluir={'minecraft'} | ({'config-cliente.env.example'} if PUBLICO else set()),
           reemplazos={'config-cliente.env': leer(os.path.join(c, 'config-cliente.env.example'))} if PUBLICO else None)
    z.write(os.path.join(RAIZ, 'docs', 'LEEME-AMIGOS.txt'), 'OteroRealm2026-Amigos/LEEME-AMIGOS.txt')
    z.write(os.path.join(RAIZ, 'docs', 'GUIA-CLIENTE.md'), 'OteroRealm2026-Amigos/GUIA-CLIENTE.md')
    z.write(os.path.join(RAIZ, 'iconos', 'oterorealm.ico'), 'OteroRealm2026-Amigos/oterorealm.ico')

# --- servidor (sin mods/java/mundo: se instalan solos) ---
with zipfile.ZipFile(os.path.join(DIST, 'OteroRealm2026-Servidor.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
    s = os.path.join(RAIZ, 'servidor')
    zipdir(z, s, 'OteroRealm2026-Servidor', excluir={'mods', '_java', 'libraries', 'logs', 'world', 'OteroRealm2026',
           'server.jar', 'fabric-server-launch.jar', 'fabric-server-launcher.properties', 'versions', 'cache',
           'crash-reports', '_playit', '_rclone', 'mods-retirados', 'logs-pregen-etapa1.txt', 'respaldos', 'usercache.json', 'eula.txt', 'server.properties', '.fabric',
           'scripts/cerrado/target', 'monitor', '.rcon-pass', '.reiniciar', 'whitelist.json', 'ops.json', 'banned-players.json', 'banned-ips.json'}
           | ({'config/voicechat/voicechat-server.properties', 'config.env.example'} if PUBLICO else set()),
           reemplazos={'config.env': leer(os.path.join(s, 'config.env.example'))} if PUBLICO else None)
    z.write(os.path.join(RAIZ, 'iconos', 'oterorealm.ico'), 'OteroRealm2026-Servidor/oterorealm.ico')
    z.write(os.path.join(RAIZ, 'docs', 'LEEME-SERVIDOR.txt'), 'OteroRealm2026-Servidor/LEEME-SERVIDOR.txt')
    z.write(os.path.join(RAIZ, 'docs', 'GUIA-SERVIDOR.md'), 'OteroRealm2026-Servidor/GUIA-SERVIDOR.md')

# --- .mrpack (Modrinth App / Prism) ---
if SIN_MRPACK:
    for f in os.listdir(DIST): print(f, os.path.getsize(os.path.join(DIST, f)) // 1024, 'KB')
    sys.exit(0)
zi = zipfile.ZipFile(orig)
idx = json.loads(zi.read('modrinth.index.json'))
DROP = ('certain-questing-additions', 'ftb-quests-freeze-fix', 'modpack-update-checker', 'packanalytics', 'pack-analytics')
idx['files'] = [f for f in idx['files'] if not any(d.replace('-', '') in os.path.basename(f['path']).lower().replace('-', '').replace('_', '') for d in DROP)]
# Mods que ya no estan en el modpack (reemplazados por MCA Reborn, etc.): el indice original del pack aun los lista.
RETIRADOS = ('villagernames', 'guardvillagers', 'villagersplus_', 'smarterfarmers')
def _retirado(ruta):
    b = os.path.basename(ruta).lower()
    return any(b.startswith(r) for r in RETIRADOS) and b.endswith('.jar')
def _config_retirada(n):
    return n.startswith(('overrides/config/', 'overrides/defaultconfigs/')) and any(k in n.lower() for k in ('villagernames', 'guardvillagers', 'smarterfarmers', 'villagersplus/', 'villagersplus-'))
idx['files'] = [f for f in idx['files'] if not _retirado(f['path'])]
urls = {f['downloads'][0] for f in idx['files']}
for linea in open(os.path.join(RAIZ, 'cliente', 'manifest.tsv'), encoding='utf-8'):
    dest, url, sha512 = linea.rstrip('\n').split('|')
    if url in urls: continue
    p = os.path.join(modsdir, os.path.basename(dest))
    data = open(p, 'rb').read()
    idx['files'].append({'path': dest, 'hashes': {'sha1': hashlib.sha1(data).hexdigest(), 'sha512': sha512},
                         'env': {'client': 'required', 'server': 'required'}, 'downloads': [url], 'fileSize': len(data)})
idx['name'] = 'Otero Realm Java Edition 2026'; idx['versionId'] = '1.0.0'
idx['summary'] = 'Better MC [FABRIC] BMC2 (1.20.1) + Simple Voice Chat + Chunky + Lock & Block + MiniMOTD'
with zipfile.ZipFile(os.path.join(DIST, 'OteroRealm2026.mrpack'), 'w', zipfile.ZIP_DEFLATED) as zo:
    zo.writestr('modrinth.index.json', json.dumps(idx, indent=1))
    pay = os.path.join(RAIZ, 'cliente', 'payload')
    propios = set()
    for r, _, fs in os.walk(pay):           # nuestra marca/configs pisan los del pack original
        for fn in fs:
            if fn == 'icono-64.png' or fn in NUNCA: continue
            p = os.path.join(r, fn); rel = 'overrides/' + os.path.relpath(p, pay).replace(os.sep, '/')
            propios.add(rel); zo.write(p, rel)
    for n in zi.namelist():
        # los .jar sueltos del pack original que no estan en nuestro payload ya no son parte del modpack (p. ej. missingmodschecker)
        if n.startswith('overrides/mods/') and n not in propios: continue
        if n.startswith('overrides/') and not n.endswith('/') and n not in propios and os.path.basename(n) not in NUNCA and not _config_retirada(n): zo.writestr(n, zi.read(n))
for f in os.listdir(DIST): print(f, os.path.getsize(os.path.join(DIST, f)) // 1024, 'KB')
