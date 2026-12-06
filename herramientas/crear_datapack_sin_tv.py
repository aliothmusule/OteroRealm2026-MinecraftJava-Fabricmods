#!/usr/bin/env python3
"""Datapack (via Paxi) que quita del crafteo los televisores de WATERFrAMES (TV, Big TV, TV Box) y deja Marco, Proyector y Control remoto.
Usa la condicion de carga de Fabric API que nunca se cumple, asi la receta simplemente no se carga.
Salida: servidor/config/paxi/datapacks/ y cliente/payload/config/paxi/datapacks/  (Otero_sin_televisores.zip)"""
import json, os, zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUNCA = [{'condition': 'fabric:not', 'value': {'condition': 'fabric:all_mods_loaded', 'values': ['minecraft']}}]
RECETAS = ['tv', 'big_tv', 'tv_box']
destinos = [os.path.join(RAIZ, 'servidor', 'config', 'paxi', 'datapacks'), os.path.join(RAIZ, 'cliente', 'payload', 'config', 'paxi', 'datapacks')]
for d in destinos:
    os.makedirs(d, exist_ok=True)
    with zipfile.ZipFile(os.path.join(d, 'Otero_sin_televisores.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('pack.mcmeta', json.dumps({'pack': {'pack_format': 15, 'description': 'Otero Realm: sin televisores de WATERFrAMES'}}))
        for r in RECETAS:
            z.writestr('data/waterframes/recipes/%s.json' % r, json.dumps({
                'fabric:load_conditions': NUNCA, 'type': 'minecraft:crafting_shapeless',
                'ingredients': [{'item': 'minecraft:barrier'}], 'result': {'item': 'waterframes:' + r, 'count': 1}}))
    print('creado en', d)
