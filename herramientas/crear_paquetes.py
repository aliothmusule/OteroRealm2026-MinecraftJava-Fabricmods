#!/usr/bin/env python3
"""Arma los paquetes para compartir en ./dist:
  OteroRealm2026-Amigos.zip    -> cliente: instalador de Windows (INSTALAR-CLIENTE.bat) + configs
  OteroRealm2026-Servidor.zip  -> servidor ligero para la laptop (los mods se bajan con instalar.sh)
  OteroRealm2026.mrpack        -> modpack para Modrinth App / Prism (importar)
Uso: crear_paquetes.py <bmc2.mrpack original> <carpeta con los mods ya descargados del cliente>"""
import sys, os, json, zipfile, hashlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(RAIZ, 'dist'); os.makedirs(DIST, exist_ok=True)
orig, modsdir = sys.argv[1], sys.argv[2]

def zipdir(zf, base, prefijo, excluir=()):
    for r, ds, fs in os.walk(base):
        ds[:] = [d for d in ds if os.path.relpath(os.path.join(r, d), base).replace(os.sep, '/') not in excluir]
        for f in fs:
            p = os.path.join(r, f); rel = os.path.relpath(p, base).replace(os.sep, '/')
            if rel in excluir: continue
            zf.write(p, f'{prefijo}/{rel}')

# --- cliente para amigos ---
with zipfile.ZipFile(os.path.join(DIST, 'OteroRealm2026-Amigos.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
    c = os.path.join(RAIZ, 'cliente')
    zipdir(z, c, 'OteroRealm2026-Amigos', excluir={'minecraft'})
    z.write(os.path.join(RAIZ, 'docs', 'LEEME-AMIGOS.txt'), 'OteroRealm2026-Amigos/LEEME-AMIGOS.txt')
    z.write(os.path.join(RAIZ, 'docs', 'GUIA-CLIENTE.md'), 'OteroRealm2026-Amigos/GUIA-CLIENTE.md')
    z.write(os.path.join(RAIZ, 'iconos', 'oterorealm.ico'), 'OteroRealm2026-Amigos/oterorealm.ico')

# --- servidor (sin mods/java/mundo: se instalan solos) ---
with zipfile.ZipFile(os.path.join(DIST, 'OteroRealm2026-Servidor.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
    s = os.path.join(RAIZ, 'servidor')
    zipdir(z, s, 'OteroRealm2026-Servidor', excluir={'mods', '_java', 'libraries', 'logs', 'world', 'OteroRealm2026',
           'server.jar', 'fabric-server-launch.jar', 'fabric-server-launcher.properties', 'versions', 'cache',
           'crash-reports', '_playit', 'respaldos', 'usercache.json', 'eula.txt', 'server.properties', '.fabric',
           'scripts/cerrado/target', 'monitor', '.rcon-pass', '.reiniciar', 'whitelist.json', 'ops.json', 'banned-players.json', 'banned-ips.json'})
    z.write(os.path.join(RAIZ, 'iconos', 'oterorealm.ico'), 'OteroRealm2026-Servidor/oterorealm.ico')
    z.write(os.path.join(RAIZ, 'docs', 'LEEME-SERVIDOR.txt'), 'OteroRealm2026-Servidor/LEEME-SERVIDOR.txt')
    z.write(os.path.join(RAIZ, 'docs', 'GUIA-SERVIDOR.md'), 'OteroRealm2026-Servidor/GUIA-SERVIDOR.md')

# --- .mrpack (Modrinth App / Prism) ---
zi = zipfile.ZipFile(orig)
idx = json.loads(zi.read('modrinth.index.json'))
DROP = ('certain-questing-additions', 'ftb-quests-freeze-fix', 'modpack-update-checker', 'packanalytics', 'pack-analytics')
idx['files'] = [f for f in idx['files'] if not any(d.replace('-', '') in os.path.basename(f['path']).lower().replace('-', '').replace('_', '') for d in DROP)]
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
            if fn == 'icono-64.png': continue
            p = os.path.join(r, fn); rel = 'overrides/' + os.path.relpath(p, pay).replace(os.sep, '/')
            propios.add(rel); zo.write(p, rel)
    for n in zi.namelist():
        if n.startswith('overrides/') and not n.endswith('/') and n not in propios: zo.writestr(n, zi.read(n))
for f in os.listdir(DIST): print(f, os.path.getsize(os.path.join(DIST, f)) // 1024, 'KB')
