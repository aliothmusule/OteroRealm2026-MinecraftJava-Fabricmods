#!/usr/bin/env python3
"""Genera docs/LISTA-DE-MODS.md leyendo el fabric.mod.json de cada jar (cliente = carpeta del juego, servidor = servidor/mods).
Uso: python listar_mods.py <carpeta_mods_cliente>"""
import glob, io, json, os, re, sys, zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cli_dir = sys.argv[1]
srv_dir = os.path.join(RAIZ, 'servidor', 'mods')
EXTRAS = {'voicechat': 'Chat de voz', 'chunky': 'Pre-generador de mundo', 'lockandblock': 'Seguridad', 'minimotd': 'MOTD con color', 'security': 'Seguridad',
          'k_turrets': 'Seguridad (torretas)', 'heart_crystals': 'Vida / corazones', 'golemsfabric': 'Golems', 'paladins_furniture': 'Muebles',
          'fossil': 'Dinosaurios', 'twilightforest': 'Dimensiones y jefes', 'appleskin': 'Calidad de vida'}
CAT = [('Dimensiones y mundo', r'aether|twilight|deeperdarker|eden|bumblezone|betterend|betternether|bygone|biolith|terralith|biome|promenade|oh_the|hybrid|structure|yungs|repurposed|towns|villages|dungeons|ruins|terrablender|lithostitched|explorify|formations|moogs|climate|snowy|winterly|frostiful'),
       ('Combate, jefes y criaturas', r'bosses|adventurez|friendsandfoes|dragon|illager|guard|spawner|voidz|simplyswords|better.?combat|mythic|fossil|golem|k_turrets|turret|naturalist|hearth|heart'),
       ('Seguridad y protección', r'security|lockandblock|openpartiesandclaims|opac|k_turrets|universal_graves|mediumcore'),
       ('Comida y granja', r'delight|farmers|croptopia|cooking|autochefs|rightclick|expanded|candlelight|fabric_seasons|seasons'),
       ('Decoración y construcción', r'furniture|handcrafted|decorative|macaw|twigs|chipped|supplementaries|moonlight|amendments|everycomp|every_compat|stoneworks|diagonal|autoslabs|paladins|another|adorabuild|variant|visualworkbench|immersive_lanterns|snow|gnome'),
       ('Utilidad, mapas e inventario', r'xaero|waystones|jade|rei\b|emi|toms|sophisticated|backpack|trinkets|accessories|curios|elytra|carry|xp|inventory|clientsort|ping|appleskin|better_?stats|enchantment|natures_compass|voidtotem|pick.?up|tool|mining|vein|easy|stats'),
       ('Rendimiento y arreglos', r'sodium|lithium|ferrite|modernfix|krypton|starlight|c2me|entityculling|immediatelyfast|badoptimizations|dynamic|more_culling|iris|indium|moreculling|canvas|memory|fastasync|chunk|smoothchunk|farsight|connectivity|spark|debugify|packet|neruina|fullstack|skeletonai|crashexploit|despawn|lmft|fast|faster'),
       ('Interfaz y cliente', r'fancymenu|drippy|modmenu|controlling|mousetweaks|searchables|continuity|cit|animatica|resource|shader|particle|3dskin|cull|sound_physics|audio|notification|konkrete|melody|cubes|cherished|ijm|talkbubbles|chat|armor|bar|zoom|keybind|language|euphoria|wakes|fallingleaves|better_?advancements|crawl|noreport|no_chat|nochat|transparent|reacharound|mindful|nicer|bettergrass|rei|boat'),
       ('Librerías (no hacen nada solas)', r'api|lib|core|kotlin|owo|lavender|cloth|yacl|architectury|balm|geckolib|cardinal|puzzles|midnight|iceberg|bookshelf|kiwi|patchouli|resourceful|polymer|forgeconfig|fzzy|trinkets|satako|porting|fabric|mixin|thermoo|collective|jamlib|ash|coroutil|corgi|cristel|dawn|epherolib|txni|tcdcommons|tinyconfig|configured|paxi|moonlight|jsonem|ali|geckoloader|nitrogen|supermartijn')]


NOMBRES = [
    ('Librerías (no hacen nada solas)', ['architectury', 'bclib', 'bookshelf', 'corgilib', 'coroutil', 'cristel lib', 'cupboard', 'epherolib', 'fabric api', 'geckolib', 'iceberg',
                                         'immersive messages api', 'jamlib', 'lavender', 'patchouli', 'paxi', 'platform', 'polymer', 'satako', 'thermoo', 'terrablender', 'trinkets',
                                         'balm', 'owo', 'cloth config', 'yacl', 'kotlin', 'midnightlib', 'puzzles', 'resourceful', 'cardinal', 'ash api', 'porting', 'forge config api']),
    ('Dimensiones y mundo', ['structory', 'yung', 'geophilic', 'improved village', 'oh the trees', 'universal ores', 'twilight', 'aether', 'deeper', 'eden ring', 'bumblezone', 'betterend', 'betternether', 'better end', 'better nether']),
    ('Combate, jefes y criaturas', ['vanillabackport', 'blossom blade', 'charm of undying', 'advanced netherite', 'better tridents', 'fossils', 'golem', 'k-turrets', 'heart crystals']),
    ('Seguridad y protección', ['universal graves', 'security', 'lock & block', 'open parties', 'k-turrets', 'mediumcore']),
    ('Interfaz y cliente', ['3d-skin', 'better mount hud', 'bhmenu', 'colorwheel', 'entity model', 'entity texture', 'notenoughanimations', 'simple discord', 'stylish effects',
                            'subtle effects', 'vanillin', 'forge config screens', 'luna', 'roughly enough', 'cerulean', 'highlighter', 'appleskin', 'immersive tips', 'world play time']),
    ('Rendimiento y arreglos', ['alternate current', 'does it tick', 'clumps', 'map distance', 'loading protection', 'redirected', 'mixintrace', 'foolproof', 'faux-custom',
                                'nether portal fix', 'passengers portal', 'underwater swim', 'leaves be gone', 'log begone', 'spawn', 'bettercompatibilitychecker', 'misctweaks', 'stfu', 'cut through']),
    ('Utilidad, mapas e inventario', ['abridged', 'accessorify', 'advancedlootinfo', 'almanac', 'animal feeding', 'bountiful', 'charm forked', 'comforts', 'delete worlds', 'early bedtime',
                                      'immersive lanterns', 'immersive messages', 'loot integration', 'lootintegration', 'magnum torch', 'mineblock', 'morehitboxes', 'nature', 'nether chested',
                                      'quartz elevator', 'quest kill', 'recipeessentials', 'trading post', 'underlay', 'universal sawmill', 'what are they', 'polymorph', 'clientcrafting']),
]


MARCA = r'voicechat|chunky|lockandblock|minimotd|^security|k-turrets|heart_crystals|extragolems|paladin|^fossil|twilightforest|appleskin|satako|naturalist|immersive_aircraft|mythicmetals|alloy-forgery|essential_commands|endermanoverhaul|immersive_paintings|^vista'


def leer(jar):
    try:
        z = zipfile.ZipFile(jar)
        d = json.loads(z.read('fabric.mod.json').decode('utf-8-sig'), strict=False)
        return d
    except Exception:
        return None


def info(jar):
    d = leer(jar)
    if not d:
        return None
    n = d.get('name') or d['id']
    if isinstance(n, dict):
        n = d['id']
    cm = (d.get('custom') or {}).get('modmenu') or {}
    return dict(id=d['id'], nombre=str(n), version=str(d.get('version', '?')), env=d.get('environment', '*'), libreria='library' in (cm.get('badges') or []), jar=os.path.basename(jar))


cliente = {m['id']: m for m in map(info, glob.glob(os.path.join(cli_dir, '*.jar'))) if m}
srv_info = {m['id']: m for m in map(info, glob.glob(os.path.join(srv_dir, '*.jar'))) if m}
servidor = set(srv_info)


def categoria(m):
    if m['libreria']:
        return 'Librerías (no hacen nada solas)'
    t = (m['id'] + ' ' + m['nombre']).lower()
    for nombre, subs in NOMBRES:
        if any(x in m['nombre'].lower() or x in m['id'].lower() for x in subs):
            return nombre
    for nombre, rx in CAT:
        if nombre.startswith('Librer'):
            continue
        if re.search(rx, t):
            return nombre
    return 'Otros'


grupos = {}
for m in cliente.values():
    grupos.setdefault(categoria(m), []).append(m)
orden = ['Dimensiones y mundo', 'Combate, jefes y criaturas', 'Seguridad y protección', 'Comida y granja', 'Decoración y construcción', 'Utilidad, mapas e inventario', 'Interfaz y cliente', 'Rendimiento y arreglos', 'Otros', 'Librerías (no hacen nada solas)']
total, en_srv = len(cliente), sum(1 for k in cliente if k in servidor)
sol_cli = total - en_srv
out = ['# Lista de mods de Otero Realm', '', 'Generada automáticamente de los jars (`python herramientas/listar_mods.py <carpeta_mods>`).',
       '', '**%d mods en el cliente · %d también en el servidor · %d solo cliente** (visuales: Sodium, Iris, minimapa, menús…). Base: Better MC [FABRIC] BMC2 v40 + agregados nuestros (marcados con ★).' % (total, en_srv, sol_cli), '']
for g in orden:
    if g not in grupos:
        continue
    ms = sorted(grupos[g], key=lambda m: m['nombre'].lower())
    out += ['## %s (%d)' % (g, len(ms)), '', '| Mod | Versión | Dónde |', '|---|---|---|']
    for m in ms:
        donde = 'servidor + cliente' if m['id'] in servidor else 'solo cliente'
        estrella = ' ★' if re.search(MARCA, m['jar'], re.I) else ''
        out.append('| %s%s | %s | %s |' % (m['nombre'].replace('|', '/'), estrella, m['version'][:28].replace('|', '/'), donde))
    out.append('')
out += ['## Agregados por nosotros ★', '', ', '.join(sorted(m['nombre'] for m in cliente.values() if re.search(MARCA, m['jar'], re.I))), '']
solo_srv = sorted(srv_info[k]['nombre'] for k in srv_info if k not in cliente)
if solo_srv:
    out += ['## Solo en el servidor (los jugadores no los instalan)', '', ', '.join(solo_srv), '']
os.makedirs(os.path.join(RAIZ, 'docs'), exist_ok=True)
open(os.path.join(RAIZ, 'docs', 'LISTA-DE-MODS.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print('mods:', total, '| en servidor:', en_srv, '| solo cliente:', sol_cli)
for g in orden:
    if g in grupos:
        print('  %-36s %d' % (g, len(grupos[g])))
