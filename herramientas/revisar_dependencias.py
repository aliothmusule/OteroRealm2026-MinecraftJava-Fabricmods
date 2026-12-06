#!/usr/bin/env python3
"""Revisa estaticamente que cada mod Fabric de una carpeta tenga sus dependencias 'depends' presentes
(incluye mods anidados JiJ y 'provides'). Uso: revisar_dependencias.py <carpeta_mods>"""
import sys, zipfile, glob, json, io, os

def leer(z):
    try: return json.loads(z.read('fabric.mod.json').decode('utf-8-sig'), strict=False)
    except Exception: return None

def recoger(z, provistos, req, origen, nivel=0):
    d = leer(z)
    if d:
        provistos.add(d['id'])
        for p in d.get('provides', []): provistos.add(p if isinstance(p, str) else p.get('id'))
        if nivel == 0:
            req.append((origen, d['id'], d.get('depends', {})))
    for n in z.namelist():
        if n.startswith('META-INF/jars/') and n.endswith('.jar'):
            try: recoger(zipfile.ZipFile(io.BytesIO(z.read(n))), provistos, req, origen, nivel + 1)
            except Exception: pass

prov, req = {'minecraft', 'java', 'fabricloader'}, []
for j in sorted(glob.glob(os.path.join(sys.argv[1], '*.jar'))):
    try: recoger(zipfile.ZipFile(j), prov, req, os.path.basename(j))
    except Exception as e: print('jar ilegible', j, e)
malos = 0
for origen, mid, deps in req:
    for dep in deps:
        if dep not in prov:
            print(f'FALTA {dep}  (lo pide {mid} / {origen})'); malos += 1
print('mods revisados:', len(req), '| dependencias faltantes:', malos)
sys.exit(1 if malos else 0)
