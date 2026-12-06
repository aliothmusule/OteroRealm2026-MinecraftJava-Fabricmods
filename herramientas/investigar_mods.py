#!/usr/bin/env python3
"""Consulta Modrinth para una lista de candidatos y muestra: disponibilidad Fabric 1.20.1, version, tamano, lado (cliente/servidor), descargas y actualizacion.
Uso: python investigar_mods.py slug1 slug2 ...   (o sin argumentos: la lista interna)"""
import json, sys, urllib.parse, urllib.request

H = {'User-Agent': 'otero-realm/1.0'}
sys.stdout.reconfigure(encoding='utf-8')


def get(p):
    return json.load(urllib.request.urlopen(urllib.request.Request('https://api.modrinth.com/v2' + p, headers=H), timeout=25))


def buscar(q):
    f = urllib.parse.quote(json.dumps([['categories:fabric'], ['versions:1.20.1'], ['project_type:mod']]))
    r = get('/search?query=%s&facets=%s&limit=3' % (urllib.parse.quote(q), f))
    return [h['slug'] for h in r['hits']]


def ver(slug):
    try:
        p = get('/project/' + slug)
    except Exception:
        return None
    q = '?game_versions=%s&loaders=%s' % (urllib.parse.quote('["1.20.1"]'), urllib.parse.quote('["fabric"]'))
    vs = get('/project/%s/version%s' % (slug, q))
    if not vs:
        return dict(slug=slug, titulo=p['title'], fabric=False, desc=p['description'][:80])
    v = vs[0]
    deps = [d['project_id'] for d in v['dependencies'] if d['dependency_type'] == 'required']
    return dict(slug=slug, titulo=p['title'], fabric=True, version=v['version_number'][:22], fecha=v['date_published'][:10], kb=v['files'][0]['size'] // 1000,
                lado='%s/%s' % (p['client_side'][:3], p['server_side'][:3]), dl=p['downloads'], deps=len(deps), desc=p['description'][:90])


cands = sys.argv[1:] or ['easyauth', 'ledger', 'lootr', 'essential-commands', 'luckperms', 'better-combat', 'simply-swords', 'spell-engine', 'wizards', 'puffish-skills',
                         'naturalist', 'sophisticated-backpacks', 'travelers-backpack', 'croptopia', 'immersive-aircraft', 'ad-astra', 'botania', 'bluemap', 'dynmap',
                         'distanthorizons', 'mythic-metals', 'endermanoverhaul', 'goblin-traders', 'fabric-carpet', 'styled-chat', 'inventory-profiles-next',
                         'dragon-mounts-legacy', 'dragonmounts', 'alexs-mobs-fabric', 'artifacts', 'sit', 'cooking-for-blockheads', 'bettercombat']
for c in cands:
    r = ver(c)
    if r is None:
        print('%-26s no existe con ese slug' % c)
    elif not r['fabric']:
        print('%-26s %-28s SIN version Fabric 1.20.1 | %s' % (c, r['titulo'][:28], r['desc']))
    else:
        print('%-26s %-28s %-22s %s %6d KB %s %9d dl deps=%d | %s' % (c, r['titulo'][:28], r['version'], r['fecha'], r['kb'], r['lado'], r['dl'], r['deps'], r['desc']))
