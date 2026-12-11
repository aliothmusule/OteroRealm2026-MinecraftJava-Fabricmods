#!/usr/bin/env python3
"""Datapack (via Paxi) que devuelve el cofre normal: 8 tablas en anillo dan minecraft:chest y no el cofre de madera de Charm/BetterEnd/BetterNether/Eden Ring.
 - Cofre decorativo: 9 tablas de esa madera (los 9 cuadros llenos). Crimson y warped existen en Charm (9 tablas) y BetterNether (8: queda vacia la esquina
   inferior derecha). Se hace solo con tablas para que la sierra de Sawmill siga calculando sus atajos (cofres y muebles que llevan cofre).
 - Mochilas de Inmis: aceptan cualquier cofre de madera. (El inmis_recipe_fix.zip del modpack es de 1.21 y no carga en 1.20.1.)
Solo hace falta en el servidor: las recetas se envian a los jugadores al conectarse.
Salida: servidor/config/paxi/datapacks/Otero_cofres.zip"""
import json, os, zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MADERAS = [('charm', 'vanilla_wood_variants/', 'minecraft', 'oak spruce birch jungle acacia dark_oak mangrove cherry bamboo crimson warped'),
           ('charm', 'azalea_wood/', 'charm', 'azalea'),
           ('betterend', '', 'betterend', 'mossy_glowshroom lacugrove end_lotus pythadendron dragon_tree tenanea helix_tree umbrella_tree jellyshroom lucernia'),
           ('betternether', '', 'minecraft', 'crimson warped'),
           ('betternether', '', 'betternether', 'stalagnate willow wart rubeus mushroom_fir nether_mushroom anchor_tree nether_sakura nether_reed'),
           ('edenring', '', 'edenring', 'auritis balloon_mushroom brain_tree pulse_tree')]
# tablas que no estan en la etiqueta minecraft:planks: necesitan su propia receta de cofre normal
SIN_ETIQUETA = ['charm:azalea_planks', 'betternether:nether_reed_planks', 'edenring:auritis_planks', 'edenring:balloon_mushroom_planks',
                'edenring:brain_tree_planks', 'edenring:pulse_tree_planks']

arch, cofres = {}, ['minecraft:chest']
for mod, carpeta, ns, lista in MADERAS:
    for m in lista.split():
        patron = ['###', '###', '## '] if (mod, ns) == ('betternether', 'minecraft') else ['###'] * 3
        cofre = '%s:%s_chest' % (mod, m); cofres.append(cofre)
        arch['data/%s/recipes/%s%s_chest.json' % (mod, carpeta, m)] = {
            'type': 'minecraft:crafting_shaped', 'category': 'misc', 'group': 'cofre_decorativo', 'pattern': patron,
            'key': {'#': {'item': '%s:%s_planks' % (ns, m)}}, 'result': {'item': cofre}}
for t in SIN_ETIQUETA:
    arch['data/oterorealm/recipes/cofre_%s.json' % t.replace(':', '_')] = {
        'type': 'minecraft:crafting_shaped', 'category': 'misc', 'pattern': ['###', '# #', '###'], 'key': {'#': {'item': t}}, 'result': {'item': 'minecraft:chest'}}
for mochila, pat in (('baby', [' # ', '#X#', ' # ']), ('frayed', ['###', '#X#', '###'])):
    arch['data/inmis/recipes/%s_backpack.json' % mochila] = {
        'type': 'minecraft:crafting_shaped', 'pattern': pat, 'key': {'#': {'item': 'minecraft:leather'}, 'X': [{'item': c} for c in cofres]},
        'result': {'item': 'inmis:%s_backpack' % mochila}}

sal = os.path.join(RAIZ, 'servidor', 'config', 'paxi', 'datapacks', 'Otero_cofres.zip')
with zipfile.ZipFile(sal, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('pack.mcmeta', json.dumps({'pack': {'pack_format': 15, 'description': 'Otero Realm: cofre normal y mochilas'}}))
    for n, d in sorted(arch.items()):
        z.writestr(n, json.dumps(d))
print('creado', sal, len(arch), 'recetas')
