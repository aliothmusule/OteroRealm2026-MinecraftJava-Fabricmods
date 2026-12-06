#!/usr/bin/env python3
"""Genera la lista de mods (servidor y cliente) de Better MC [FABRIC] BMC2 + extras
y los descarga verificando hashes. Uso: construir_mods.py <mrpack> <destino_servidor> <destino_cliente_mods>"""
import json, sys, zipfile, hashlib, urllib.request, urllib.parse, os, concurrent.futures as cf

H = {'User-Agent': 'otero-realm/1.0', 'Content-Type': 'application/json'}
API = 'https://api.modrinth.com/v2'
MC, LOADER = '1.20.1', 'fabric'
# mods extra: siempre en servidor Y cliente
EXTRAS = ['simple-voice-chat', 'chunky', 'lockandblock', 'minimotd',
          'security', 'satako', 'k-turrets', 'heart-crystals', 'extragolemsfabric', 'paladins-furniture', 'fossils-and-archeology-revival', 'the-twilight-forest-unofficial', 'appleskin',
          'naturalist', 'immersive-aircraft', 'mythicmetals',
          'essential-commands', 'enderman-overhaul', 'immersive-paintings',
          'waterframes', 'ad-astra', 'true-ending', 'botania']
# mods que SOLO van en el servidor (los jugadores no instalan nada)
# versiones exactas cuando la mas nueva rompe compatibilidad con otro mod
PIN = {'watermedia': '2.1.36'}
SERVER_ONLY = {'essential-commands', 'easyauth', 'ledger'}
# restos del pack original que pide FTB Quests (que el pack no trae): crashearian el cliente
DROP = {'certain-questing-additions', 'ftb-quests-freeze-fix', 'modpack-update-checker', 'pack-analytics', 'vista_tv'}  # restos del pack original: piden FTB Quests, avisan de versiones ajenas, y pack-analytics es telemetria que deja Java colgado al apagar
SERVER_EXCLUDE = {'forge-config-screens'}  # declaran server=required pero dependen de mods solo-cliente

def get(path, data=None):
    r = urllib.request.Request(API + path, json.dumps(data).encode() if data else None, H)
    return json.load(urllib.request.urlopen(r))

def latest(slug_or_id):
    q = urllib.parse.quote(json.dumps([MC])), urllib.parse.quote(json.dumps([LOADER]))
    slug = get(f'/project/{slug_or_id}')['slug']
    vs = get(f'/project/{slug_or_id}/version?game_versions={q[0]}&loaders={q[1]}')
    if slug in PIN:
        vs = [v for v in vs if v['version_number'] == PIN[slug]] or vs
    rel = [v for v in vs if v['version_type'] == 'release'] or vs
    return rel[0]


def main(mrpack, srv, cli):
    z = zipfile.ZipFile(mrpack)
    idx = json.loads(z.read('modrinth.index.json'))
    mods = [f for f in idx['files'] if f['path'].startswith('mods/')]
    vf = get('/version_files', {'hashes': [f['hashes']['sha1'] for f in mods], 'algorithm': 'sha1'})
    pids = sorted({v['project_id'] for v in vf.values()})
    projs = {}
    for i in range(0, len(pids), 100):
        for p in get('/projects?ids=' + urllib.parse.quote(json.dumps(pids[i:i+100]))): projs[p['id']] = p
    entries = []  # dict(name,url,sha512/sha1,server)
    have = set(pids)
    for f in mods:
        v = vf.get(f['hashes']['sha1'])
        server = True
        if v: server = projs[v['project_id']]['server_side'] != 'unsupported' and projs[v['project_id']]['slug'] not in SERVER_EXCLUDE
        entries.append(dict(name=os.path.basename(f['path']), url=f['downloads'][0], algo='sha512',
                            hash=f['hashes']['sha512'], server=server, slug=projs[v['project_id']]['slug'] if v else '?'))
    entries = [e for e in entries if e['slug'] not in DROP]
    queue = list(EXTRAS)
    # dependencias 'required' que el pack no incluye pero sus mods necesitan (ej. Balm, TerraBlender)
    for v in vf.values():
        for d in v['dependencies']:
            if d['dependency_type'] == 'required' and d['project_id'] and d['project_id'] not in have and d['project_id'] not in queue:
                queue.append(d['project_id'])
    while queue:
        s = queue.pop(0)
        v = latest(s)
        if v['project_id'] in have: continue
        have.add(v['project_id'])
        fi = [x for x in v['files'] if x['primary']][0]
        entries.append(dict(name=fi['filename'], url=fi['url'], algo='sha512', hash=fi['hashes']['sha512'], server=True, slug=s, cliente=s not in SERVER_ONLY))
        print('extra:', s, v['version_number'])
        for d in v['dependencies']:
            if d['dependency_type'] == 'required' and d['project_id'] and d['project_id'] not in have:
                queue.append(d['project_id'])
    os.makedirs(srv, exist_ok=True); os.makedirs(cli, exist_ok=True)
    def dl(e):
        outs = ([cli] if e.get('cliente', True) else []) + ([srv] if e['server'] else [])
        for d in outs:
            p = os.path.join(d, e['name'])
            if os.path.exists(p): continue
            data = urllib.request.urlopen(urllib.request.Request(e['url'], headers=H)).read()
            assert hashlib.new(e['algo'], data).hexdigest() == e['hash'], e['name']
            open(p, 'wb').write(data)
    with cf.ThreadPoolExecutor(8) as ex: list(ex.map(dl, entries))
    base = os.path.dirname(os.path.normpath(srv))
    NL = chr(10)
    with open(os.path.join(base, 'mods-manifest.tsv'), 'w', newline=NL) as f:   # solo servidor: nombre|url|sha512
        for e in entries:
            if e['server']: f.write(f"{e['name']}|{e['url']}|{e['hash']}{NL}")
    cbase = os.path.dirname(os.path.normpath(cli))
    with open(os.path.join(cbase, 'manifest.tsv'), 'w', newline=NL) as f:       # cliente: destino|url|sha512
        for e in entries:
            if e.get('cliente', True): f.write(f"mods/{e['name']}|{e['url']}|{e['hash']}{NL}")
        for x in idx['files']:
            if not x['path'].startswith('mods/'): f.write(f"{x['path']}|{x['downloads'][0]}|{x['hashes']['sha512']}{NL}")
    print('total', len(entries), 'servidor', sum(e['server'] for e in entries))

main(*sys.argv[1:4])
