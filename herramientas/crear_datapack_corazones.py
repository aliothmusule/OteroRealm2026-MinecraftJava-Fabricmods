#!/usr/bin/env python3
"""Datapack (via Paxi) que cambia las recetas de Heart Crystals de 9 a 4 piezas (cuadro de 2x2, como los bloques lisos):
4 polvos -> 1 fragmento y 4 fragmentos -> 1 cristal. Reemplaza las recetas del mod con el mismo nombre.
Solo hace falta en el servidor: las recetas se envian a los jugadores al conectarse.
Salida: servidor/config/paxi/datapacks/Otero_corazones.zip"""
import json, os, zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECETAS = {'dust_to_shard': ('heart_crystals:heart_crystal_dust', 'heart_crystals:heart_crystal_shard'),
           'shard_to_crystal': ('heart_crystals:heart_crystal_shard', 'heart_crystals:heart_crystal')}

sal = os.path.join(RAIZ, 'servidor', 'config', 'paxi', 'datapacks', 'Otero_corazones.zip')
with zipfile.ZipFile(sal, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('pack.mcmeta', json.dumps({'pack': {'pack_format': 15, 'description': 'Otero Realm: cristales de corazon con 4 piezas'}}))
    for nombre, (pieza, resultado) in RECETAS.items():
        z.writestr('data/heart_crystals/recipes/%s.json' % nombre, json.dumps({
            'type': 'minecraft:crafting_shaped', 'category': 'misc', 'pattern': ['SS', 'SS'],
            'key': {'S': {'item': pieza}}, 'result': {'item': resultado, 'count': 1}}))
print('creado', sal)
