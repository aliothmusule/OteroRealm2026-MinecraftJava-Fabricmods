#!/usr/bin/env python3
"""Genera tres guías para jugadores:
  - docs/GUIA-AVIONES.pdf      (Immersive Aircraft: piezas, vehículos, vuelo, mejoras y armas)
  - docs/GUIA-CORAZONES.pdf    (Heart Crystals: cómo subir la vida máxima y el límite del servidor)
  - docs/GUIA-ACCESORIOS.pdf   (Accessories/Trinkets: ranuras y catálogo de todos los accesorios instalados)
Cada PDF se copia también a cliente/.

Recetas, valores y nombres: leídos de los .jar y de la configuración del servidor, no de memoria.
Texturas: las de los mods salen de sus .jar; las de Minecraft se descargan una vez a herramientas/.cache/texturas.
Carpeta de mods: variable OTERO_MODS o servidor/mods."""
import io
import json
import os
import re
import sys
import urllib.request
import zipfile

from PIL import Image
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crear_guia_mods_pdf import (DARK, DARK2, DIRT, DIRT2, DIRT3, GOLD, GRASS, GRASS2, GRASS3, LAPIS, MUTE, PANEL, PURP, RED, STONE, STONE2,  # noqa: E402
                                 STONE3, S, Banner, Numerado, P, baldosas, ficha, lista, panel_mc, pixel_text, pixel_w)
from crear_guia_proteccion_pdf import Tecla, comando, lado_a_lado, pasos, slot  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = letter
MX = 44
AN = W - 2 * MX
CACHE = os.path.join(RAIZ, 'herramientas', '.cache', 'texturas')
URL_MC = 'https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/1.20.1/assets/minecraft/textures/'
AVIONES_JAR = 'immersive_aircraft-1.5.0+1.20.1-fabric.jar'
NARANJA = HexColor('#c8641e')
CIELO = HexColor('#3a8fd6')


# ------------------------------------------------------------------ fuentes de datos ------------------------------------------------------------------
def _dir_mods():
    for d in (os.environ.get('OTERO_MODS'), os.path.join(RAIZ, 'servidor', 'mods')):
        if d and os.path.isfile(os.path.join(d, AVIONES_JAR)):
            return d
    sys.exit('No se encontró %s. Definir OTERO_MODS con la carpeta de mods del servidor.' % AVIONES_JAR)


MODS = _dir_mods()
CONFIG = os.path.join(os.path.dirname(MODS), 'config')
INDICE = {}  # ruta dentro de un .jar -> nombre del .jar


def indexar():
    for jar in sorted(os.listdir(MODS)):
        if not jar.endswith('.jar'):
            continue
        try:
            with zipfile.ZipFile(os.path.join(MODS, jar)) as z:
                for n in z.namelist():
                    if n.startswith(('assets/', 'data/')):
                        INDICE.setdefault(n, jar)
        except zipfile.BadZipFile:
            pass


def leer(ruta):
    with zipfile.ZipFile(os.path.join(MODS, INDICE[ruta])) as z:
        return z.read(ruta)


def receta(ns, nombre):
    return json.loads(leer('data/%s/recipes/%s.json' % (ns, nombre)))


def config_json(nombre):
    with open(os.path.join(CONFIG, nombre), encoding='utf-8') as f:
        return json.load(f)


# ------------------------------------------------------------------ texturas ------------------------------------------------------------------
def _mc(ruta):
    destino = os.path.join(CACHE, ruta.replace('/', '_'))
    if not os.path.isfile(destino):
        os.makedirs(CACHE, exist_ok=True)
        with urllib.request.urlopen(URL_MC + ruta, timeout=30) as r, open(destino, 'wb') as f:
            f.write(r.read())
    return Image.open(destino).convert('RGBA')


def _cuadrada(img):
    w, h = img.size
    return img.crop((0, 0, w, w)) if h > w else img


def _cofre(base):
    o = Image.new('RGBA', (16, 16))
    o.alpha_composite(base.crop((14, 14, 28, 19)), (1, 2)); o.alpha_composite(base.crop((14, 33, 28, 43)), (1, 7))
    o.alpha_composite(base.crop((1, 1, 3, 5)), (7, 5)); return o


VANILLA = {  # id de Minecraft -> textura (o función)
    'iron_ingot': 'item/iron_ingot.png', 'copper_ingot': 'item/copper_ingot.png', 'gold_ingot': 'item/gold_ingot.png', 'gold_nugget': 'item/gold_nugget.png',
    'netherite_ingot': 'item/netherite_ingot.png', 'string': 'item/string.png', 'slime_ball': 'item/slime_ball.png', 'brick': 'item/brick.png',
    'coal': 'item/coal.png', 'magma_cream': 'item/magma_cream.png', 'blaze_rod': 'item/blaze_rod.png', 'nether_brick': 'item/nether_brick.png',
    'bamboo': 'item/bamboo.png', 'compass': 'item/compass_16.png', 'clock': 'item/clock_00.png', 'comparator': 'item/comparator.png',
    'tripwire_hook': 'item/tripwire_hook.png', 'crossbow': 'item/crossbow_standby.png', 'spyglass': 'item/spyglass.png', 'elytra': 'item/elytra.png',
    'totem_of_undying': 'item/totem_of_undying.png', 'arrow': 'item/arrow.png', 'gunpowder': 'item/gunpowder.png', 'firework_rocket': 'item/firework_rocket.png',
    'lever': 'block/lever.png', 'glass_pane': 'block/glass.png', 'furnace': 'block/furnace_front.png', 'blast_furnace': 'block/blast_furnace_front.png',
    'cobblestone': 'block/cobblestone.png', 'piston': 'block/piston_top.png', 'white_carpet': 'block/white_wool.png', 'bamboo_block': 'block/bamboo_block.png',
    'note_block': 'block/note_block.png', 'redstone_lamp': 'block/redstone_lamp.png', 'dispenser': 'block/dispenser_front.png', 'tnt': 'block/tnt_side.png',
    'oak_log': 'block/oak_log.png', 'red_wool': 'block/red_wool.png', 'shulker_box': 'block/shulker_box.png',
}
ETIQUETAS = {'#minecraft:logs': 'minecraft:oak_log'}
_ICO = {}


def _textura_modelo(ns, ruta, prof=0):
    m = 'assets/%s/models/%s.json' % (ns, ruta)
    if m not in INDICE or prof > 4:
        return None
    d = json.loads(leer(m))
    tex = d.get('textures', {})
    for k in ('layer0', 'all', 'front', 'side', 'texture', 'particle', 'top'):
        t = tex.get(k)
        if t and not t.startswith('#'):
            return tuple(t.split(':', 1)) if ':' in t else ('minecraft', t)
    padre = d.get('parent')
    if padre and 'generated' not in padre and 'handheld' not in padre:
        pns, pr = padre.split(':', 1) if ':' in padre else ('minecraft', padre)
        return _textura_modelo(pns, pr, prof + 1)
    return None


def icono(item):
    """Imagen 16x16 de un objeto, o None si no se encuentra."""
    item = ETIQUETAS.get(item, item)
    if item in _ICO:
        return _ICO[item]
    ns, p = item.split(':', 1)
    img = None
    try:
        if ns == 'minecraft':
            img = _cofre(_mc('entity/chest/normal.png')) if p == 'chest' else (
                _cofre(_mc('entity/chest/ender.png')) if p == 'ender_chest' else _mc(VANILLA.get(p, 'item/%s.png' % p)))
        else:
            t = _textura_modelo(ns, 'item/' + p)
            if t:
                ruta = 'assets/%s/textures/%s.png' % t
                if t[0] == 'minecraft':
                    img = _mc(t[1] + '.png')
                elif ruta in INDICE:
                    img = Image.open(io.BytesIO(leer(ruta))).convert('RGBA')
    except Exception:  # textura faltante o sin red: se dibuja la ranura vacía
        img = None
    _ICO[item] = _cuadrada(img) if img else None
    return _ICO[item]


def dibujar(c, img, x, y, lado):
    if img is not None:
        c.drawImage(ImageReader(img.resize((64, 64), Image.NEAREST)), x, y, lado, lado, mask='auto')


# ------------------------------------------------------------------ figuras ------------------------------------------------------------------
def _id(v):
    if isinstance(v, list):
        v = v[0]
    return v.get('item') or ('#' + v['tag'])


class Receta(Flowable):
    """Mesa de trabajo 3x3 con flecha y resultado, a partir de una receta del .jar."""
    S = 28

    def __init__(self, r):
        super().__init__()
        self.celdas = [[None] * 3 for _ in range(3)]
        self.forma = r['type'].endswith('shaped')
        if self.forma:
            for i, fila in enumerate(r['pattern']):
                for j, ch in enumerate(fila):
                    if ch != ' ':
                        self.celdas[i][j] = _id(r['key'][ch])
        else:
            for k, ing in enumerate(r['ingredients']):
                self.celdas[k // 3][k % 3] = _id(ing)
        res = r['result']
        self.res = res['item'] if isinstance(res, dict) else res
        self.n = res.get('count', 1) if isinstance(res, dict) else 1
        self.w, self.h = 3 * self.S + 100 + 12, 3 * self.S + 16

    def wrap(self, aw, ah):
        return self.w, self.h

    def draw(self):
        c, s = self.canv, self.S
        panel_mc(c, 0, 0, self.w, self.h, PANEL)
        x0, y0 = 8, 8
        for i in range(3):
            for j in range(3):
                x, y = x0 + j * s, y0 + (2 - i) * s
                slot(c, x, y, s)
                if self.celdas[i][j]:
                    dibujar(c, icono(self.celdas[i][j]), x + 4, y + 4, s - 8)
        ax, ay = x0 + 3 * s + 10, y0 + 1.5 * s
        c.setFillColor(HexColor('#8b8b8b')); c.rect(ax, ay - 4, 22, 8, fill=1, stroke=0)
        p = c.beginPath(); p.moveTo(ax + 20, ay - 11); p.lineTo(ax + 34, ay); p.lineTo(ax + 20, ay + 11); p.close(); c.drawPath(p, fill=1, stroke=0)
        rx, ry, rs = ax + 42, ay - 21, 42
        slot(c, rx, ry, rs); dibujar(c, icono(self.res), rx + 6, ry + 6, rs - 12)
        if self.n > 1:
            c.setFillColor(DARK); c.setFont('Helvetica-Bold', 12); c.drawRightString(rx + rs - 2, ry + 3, str(self.n))
            c.setFillColor(white); c.drawRightString(rx + rs - 3, ry + 4, str(self.n))
        if not self.forma:
            c.setFillColor(DARK); c.setFont('Helvetica-Oblique', 7.5)
            c.drawCentredString(ax + 17, ay + 24, 'en cualquier'); c.drawCentredString(ax + 17, ay + 16, 'orden')


class Ico(Flowable):
    """Icono de un objeto dentro de una ranura."""

    def __init__(self, item, lado=18):
        super().__init__(); self.item, self.lado = item, lado

    def wrap(self, aw, ah):
        return self.lado + 6, self.lado + 6

    def draw(self):
        slot(self.canv, 0, 0, self.lado + 6)
        if self.item:
            dibujar(self.canv, icono(self.item), 3, 3, self.lado)


class Corazones(Flowable):
    """Barra de corazones: llenos (rojos) y por ganar (gris)."""

    def __init__(self, llenos, total, lado=11, por_fila=20):
        super().__init__(); self.l, self.t, self.s, self.pf = llenos, total, lado, por_fila
        self.filas = (total + por_fila - 1) // por_fila

    def wrap(self, aw, ah):
        return self.pf * (self.s + 2), self.filas * (self.s + 3)

    def draw(self):
        c = self.canv
        forma = ['.RR..RR.', 'RrRRRRRR', 'RrRRRRRR', 'RRRRRRRR', '.RRRRRR.', '..RRRR..', '...RR...']
        for k in range(self.t):
            fila, col = divmod(k, self.pf)
            x, y = col * (self.s + 2), (self.filas - 1 - fila) * (self.s + 3)
            px = self.s / 8
            lleno = k < self.l
            for r, f in enumerate(forma):
                for q, v in enumerate(f):
                    if v == '.':
                        continue
                    if lleno:
                        c.setFillColor(HexColor('#ff8a80' if v == 'r' else '#d8261e'))
                    else:
                        c.setFillColor(HexColor('#c9c9c9' if v == 'r' else '#6b6b6b'))
                    c.rect(x + q * px, y + (6 - r) * px, px + .2, px + .2, fill=1, stroke=0)


def tarjeta(titulo, nombre_juego, rec, notas):
    cab = Paragraph('<b>%s</b>  <font color="#555555" size="8.5">· en el juego: <i>%s</i></font>' % (titulo, nombre_juego), S['p'])
    der = [Paragraph(n, S['li'], bulletText='■') for n in notas]
    return KeepTogether([cab, Spacer(1, 2), lado_a_lado(rec, der, rec.w + 4), Spacer(1, 9)])


def tabla(filas, anchos, color=DARK2, cab=True, zebra=HexColor('#f4efe2')):
    t = Table(filas, colWidths=anchos, repeatRows=1 if cab else 0)
    est = [('BOX', (0, 0), (-1, -1), 1.2, DARK), ('LINEBELOW', (0, 0), (-1, -1), .4, HexColor('#c9c9c9')), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
           ('TOPPADDING', (0, 0), (-1, -1), 3.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5), ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4)]
    if cab:
        est += [('BACKGROUND', (0, 0), (-1, 0), color), ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, zebra])]
    else:
        est += [('ROWBACKGROUNDS', (0, 0), (-1, -1), [white, zebra])]
    t.setStyle(TableStyle(est)); return t


def teclas(filas):
    """Lista de (tecla, ancho, explicación)."""
    t = Table([[Tecla(k, w), P(txt, 'cel')] for k, w, txt in filas], colWidths=[70, None])
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                           ('TOPPADDING', (0, 0), (-1, -1), 3), ('LINEBELOW', (0, 0), (-1, -2), .4, HexColor('#d8d0bd'))]))
    return t


# ------------------------------------------------------------------ documento base ------------------------------------------------------------------
def documento(ruta, titulo, pie_txt, portada):
    class Pie(Numerado):
        def pie(self, total):
            n = self._pageNumber
            if n == 1:
                return
            baldosas(self, 0, 0, W, 26, [STONE, STONE2, STONE3], 7, seed=3)
            self.setFillColor(DARK); self.rect(0, 26, W, 2, fill=1, stroke=0)
            self.setFillColor(white); self.setFont('Helvetica-Bold', 8.5)
            self.drawString(MX, 9, 'OTERO REALM  ·  ' + pie_txt)
            self.drawRightString(W - MX, 9, 'Página %d de %d' % (n, total))
            baldosas(self, 0, H - 12, W, 12, [GRASS, GRASS2, GRASS3], 6, seed=n)
            self.setFillColor(DARK); self.rect(0, H - 14, W, 2, fill=1, stroke=0)

    doc = BaseDocTemplate(ruta, pagesize=letter, leftMargin=MX, rightMargin=MX, topMargin=40, bottomMargin=44,
                          title='Otero Realm - ' + titulo, author='Otero Realm', subject=titulo)
    fr_c = Frame(0, 0, W, H, id='c0', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    fr = Frame(MX, 44, AN, H - 40 - 44, id='f', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id='portada', frames=[fr_c], onPage=portada, autoNextPageTemplate='cuerpo'), PageTemplate(id='cuerpo', frames=[fr])])
    return doc, Pie


def portada_comun(c, lineas, cielo, subtitulo, sub2, tarjetas):
    baldosas(c, 0, 0, W, H, [DIRT, DIRT2, DIRT3], 14, seed=11)
    baldosas(c, 0, H - 110, W, 110, cielo, 14, seed=12)
    c.setFillColor(DARK); c.rect(0, H - 114, W, 4, fill=1, stroke=0)
    y = H - 250
    for txt, col in lineas:
        px = min(10, 10 * (W - 90) / pixel_w(txt, 10))
        pixel_text(c, (W - pixel_w(txt, px)) / 2, y, txt, px, col, DARK); y -= 85
    panel_mc(c, 70, H - 430, W - 140, 56, PANEL)
    c.setFillColor(DARK); c.setFont('Helvetica-Bold', 15); c.drawCentredString(W / 2, H - 402, subtitulo)
    c.setFont('Helvetica', 10); c.setFillColor(MUTE); c.drawCentredString(W / 2, H - 418, sub2)
    ancho, sep = 112, 14; x = (W - (len(tarjetas) * ancho + (len(tarjetas) - 1) * sep)) / 2; y = 150
    for item, tit, sub in tarjetas:
        panel_mc(c, x, y, ancho, 96, PANEL); dibujar(c, icono(item), x + ancho / 2 - 18, y + 46, 36)
        c.setFillColor(DARK); c.setFont('Helvetica-Bold', 11.5); c.drawCentredString(x + ancho / 2, y + 28, tit)
        c.setFont('Helvetica', 8.5); c.setFillColor(MUTE); c.drawCentredString(x + ancho / 2, y + 14, sub)
        x += ancho + sep
    baldosas(c, 0, 0, W, 26, [STONE, STONE2, STONE3], 7, seed=5)
    c.setFillColor(white); c.setFont('Helvetica', 8); c.drawCentredString(W / 2, 9, 'Documento de uso privado entre amigos. Sin datos personales.')


def leer_recetas():
    return ficha('CÓMO LEER LAS RECETAS', DARK2, lista([
        'Abrir la <b>mesa de trabajo</b> y colocar los objetos como en el dibujo.',
        'Los objetos de los mods pueden aparecer <b>en inglés</b>. Junto a cada receta va su nombre tal como se ve en el juego.',
        'Para ver cualquier receta dentro del juego: abrir el inventario con <b>E</b>, buscar el objeto en la lista de la derecha y hacer clic sobre él.']))


# ================================================================== GUÍA DE AVIONES ==================================================================
def aviones(ruta):
    ns = 'immersive_aircraft'
    R = lambda n: Receta(receta(ns, n))  # noqa: E731
    with zipfile.ZipFile(os.path.join(MODS, AVIONES_JAR)) as z:
        mejoras = {n.split('/')[-1][:-5]: json.loads(z.read(n)) for n in z.namelist() if n.startswith('data/%s/aircraft_upgrades/' % ns) and n.endswith('.json')}
        props = {n.split('/')[-1][:-5]: json.loads(z.read(n))['properties'] for n in z.namelist() if n.startswith('data/%s/aircraft/' % ns) and n.endswith('.json')}

    def portada(c, doc):
        portada_comun(c, [('AVIONES', GOLD), ('DESDE CERO', white)], [CIELO, HexColor('#4a9fe6'), HexColor('#6bb5f0')],
                      'Piezas, vehículos, vuelo y mejoras', 'Otero Realm  ·  Minecraft Java 1.20.1  ·  Mod Immersive Aircraft',
                      [('immersive_aircraft:quadrocopter', 'Cuadricóptero', 'el más fácil'), ('immersive_aircraft:biplane', 'Biplano', 'el más rápido'),
                       ('immersive_aircraft:airship', 'Dirigible', 'el más estable'), ('immersive_aircraft:warship', 'Buque de guerra', 'el más fuerte')])

    doc, Pie = documento(ruta, 'Guía de aviones', 'Guía de aviones', portada)
    st = [Spacer(1, 1), PageBreak()]

    # ---- ruta ----
    st += [Banner('EL CAMINO', 'De cero a volar, en orden', 'libro', LAPIS), Spacer(1, 8)]
    st.append(P('Todos los vehículos se arman con <b>cinco piezas</b>: casco, hélice, vela, caldera y motor. '
                'Primero se fabrican las piezas y después el vehículo. Todo se hace en la mesa de trabajo normal.'))
    st.append(pasos([
        'Conseguir <b>hierro</b>, <b>cobre</b>, <b>troncos</b>, <b>piedra</b> y un poco de <b>redstone</b>.',
        'Fabricar las piezas (página siguiente): <b>casco</b>, <b>hélice</b> y <b>motor</b>. El motor lleva dentro una <b>caldera</b>.',
        'Fabricar el vehículo. Para empezar se recomienda el <b>cuadricóptero</b> (fácil de manejar) o el <b>biplano</b> (rápido).',
        'Colocarlo en el suelo con <b>clic derecho</b>, subirse con <b>clic derecho</b> y ponerle <b>combustible</b> (carbón o madera).',
        'Volar (controles en la página de vuelo).']))
    st.append(Spacer(1, 8))
    filas = [[P('Material', 'th'), P('Cantidad', 'th'), P('Para qué', 'th')],
             [P('<b>Lingotes de hierro</b>', 'celn'), P('21', 'cel'), P('3 cascos (9), hélice (5), alto horno (5), 2 pistones (2)', 'cel')],
             [P('<b>Lingotes de cobre</b>', 'celn'), P('7', 'cel'), P('caldera', 'cel')],
             [P('<b>Troncos</b> (cualquier madera)', 'celn'), P('20', 'cel'), P('3 cascos (18) y tablones para los pistones (2)', 'cel')],
             [P('<b>Piedra labrada</b> (cobblestone)', 'celn'), P('27', 'cel'), P('2 hornos (16), 2 pistones (8), motor (3)', 'cel')],
             [P('<b>Piedra lisa</b>', 'celn'), P('3', 'cel'), P('alto horno (fundir piedra 2 veces en el horno)', 'cel')],
             [P('<b>Redstone</b>', 'celn'), P('2', 'cel'), P('2 pistones', 'cel')]]
    st += [P('<b>Todo lo que pide el primer biplano, desde cero:</b>'), tabla(filas, [150, 60, AN - 210], GRASS2), Spacer(1, 8)]
    st.append(leer_recetas())
    st.append(PageBreak())

    # ---- piezas ----
    st += [Banner('LAS PIEZAS', 'Casco, hélice, vela, caldera y motor', 'pico', STONE2), Spacer(1, 6)]
    st.append(tarjeta('Casco', 'Hull', R('hull'), ['6 troncos (cualquier madera) arriba y abajo, 3 lingotes de hierro en medio.',
                                                    'Va en casi todos los vehículos.']))
    st.append(tarjeta('Hélice', 'Propeller', R('propeller'), ['5 lingotes de hierro en forma de S.', 'Cuadricóptero, biplano y girodino.']))
    st.append(tarjeta('Vela', 'Sail', R('sail'), ['6 alfombras blancas y 3 cuerdas.', 'Dirigibles y girodino.']))
    st.append(tarjeta('Caldera', 'Boiler', R('boiler'), ['7 lingotes de cobre alrededor y un <b>horno</b> abajo al centro.', 'Solo sirve para hacer el motor.']))
    st.append(tarjeta('Motor', 'Engine', R('engine'), ['Abajo: piedra, <b>caldera</b>, piedra. En medio: pistón, <b>alto horno</b>, pistón. Arriba: piedra.',
                                                      '<b>Alto horno:</b> 5 hierro, 1 horno y 3 piedra lisa.',
                                                      '<b>Pistón:</b> 3 tablones, 4 piedra labrada, 1 hierro y 1 redstone.']))
    st.append(PageBreak())

    # ---- vehículos ----
    st += [Banner('LOS VEHICULOS', 'Siete modelos, de fácil a difícil', 'espada', CIELO), Spacer(1, 6)]
    vehs = [
        ('Cuadricóptero', 'Quadrocopter', 'quadrocopter', ['4 hélices, 4 bambú y 1 motor.', 'Sube y baja en el lugar: no necesita pista. Lento, ideal para construir.',
                                                           'Gasta muy poco combustible.']),
        ('Girodino', 'Gyrodyne', 'gyrodyne', ['2 velas, 2 cascos y 1 hélice.', '<b>No lleva motor ni combustible</b>: se mueve a pedal (pulsar <b>W</b> seguido).',
                                              'Bueno para el principio, cuando aún no hay cobre.']),
        ('Biplano', 'Biplane', 'biplane', ['3 cascos, 1 motor y 1 hélice.', 'El más rápido. Despega corriendo, así que necesita <b>pista larga</b> y plana.',
                                           '4 ranuras de mejora y 1 de arma.']),
        ('Dirigible', 'Airship', 'airship', ['6 velas, 2 cascos y 1 motor.', 'Lento pero muy estable y fácil de manejar. Sube y baja en el lugar.']),
        ('Dirigible de carga', 'Cargo Airship', 'cargo_airship', ['Dirigible + 4 cofres + 1 casco.', 'Lleva un almacén entero. Lento y gasta mucho combustible.']),
        ('Bamboo Hopper', 'Bamboo Hopper', 'bamboo_hopper', ['2 biplanos, 1 casco, 1 motor y 5 bloques de bambú.', '<b>Tres asientos</b> y flotadores: aterriza en el agua.',
                                                            '2 ranuras de arma y 4 de mejora.']),
        ('Buque de guerra', 'Warship', 'warship', ['Dirigible de carga + 2 velas, 3 cascos, 2 motores y engranajes industriales.',
                                                   'Fortaleza voladora: 3 veces más resistente, 2 armas y 6 mejoras. Muy lento.']),
    ]
    for t, nj, rid, notas in vehs:
        st.append(tarjeta(t, nj, R(rid), notas))
    st.append(PageBreak())

    # ---- volar ----
    st += [Banner('COMO VOLAR', 'Colocar, cargar combustible y manejar', 'hierba', GRASS2), Spacer(1, 6)]
    st.append(pasos([
        'Con el vehículo en la mano, <b>clic derecho al suelo</b> para colocarlo. Necesita espacio libre alrededor.',
        '<b>Clic derecho</b> sobre el vehículo para subirse.',
        'Ya sentado, pulsar <b>E</b> para abrir su inventario y poner <b>combustible</b> en la ranura de la caldera: carbón, carbón vegetal, madera o cualquier cosa que sirva en un horno.',
        'En el mismo inventario se ponen las <b>mejoras</b>, las <b>armas</b>, los <b>cohetes</b> (impulso) y el estandarte o tinte para decorarlo.']))
    st.append(Spacer(1, 6))
    st.append(P('<b>Teclas</b> (se ven y se cambian en <i>Opciones → Controles → Immersive Aircraft</i>):'))
    st.append(teclas([('W', 34, '<b>Adelante.</b> En aviones baja la nariz; en el girodino también es el pedal.'),
                      ('S', 34, '<b>Atrás.</b> En aviones sube la nariz.'),
                      ('A  D', 46, 'Girar a la izquierda o a la derecha.'),
                      ('Espacio', 64, '<b>Subir.</b> En aviones sube la potencia del motor.'),
                      ('Shift', 52, '<b>Bajar.</b> En aviones baja la potencia del motor.'),
                      ('Clic der.', 64, 'Disparar el arma montada.'),
                      ('B', 34, 'Impulso con cohetes (si hay cohetes de fuegos artificiales en su ranura).'),
                      ('R', 34, 'Bajarse del vehículo.')]))
    st.append(Spacer(1, 8))
    st.append(ficha('CONSEJOS', GRASS2, lista([
        '<b>Biplano:</b> subir la potencia con Espacio, acelerar en línea recta por la pista y tirar de la nariz con S hasta despegar.',
        '<b>Aterrizar:</b> bajar la potencia con Shift y descender despacio; un choque fuerte daña el vehículo.',
        'Avisos en pantalla: <i>¡Tienes poco combustible!</i> y <i>¡Te has quedado sin combustible!</i>. Sin combustible el motor se apaga y el avión planea hacia abajo.',
        'Llevar combustible de sobra en el inventario propio para recargar en el aire.'])))
    st.append(PageBreak())

    # ---- mejoras ----
    st += [Banner('MEJORAS', 'Van en las ranuras de mejora', 'redstone', RED), Spacer(1, 6)]
    nombres = {'eco_engine': ('Motor ecológico', 'Eco Engine'), 'enhanced_propeller': ('Hélice mejorada', 'Enhanced Propeller'),
               'gyroscope': ('Giroscopio', 'Gyroscope'), 'gyroscope_dials': ('Giroscopio avanzado', 'Gyroscope Dials'),
               'gyroscope_hud': ('Giroscopio electrónico', 'Gyroscope HUD'), 'hull_reinforcement': ('Refuerzo del casco', 'Hull Reinforcement'),
               'improved_landing_gear': ('Tren de aterrizaje mejorado', 'Improved Landing Gear'), 'industrial_gears': ('Engranajes industriales', 'Industrial Gears'),
               'nether_engine': ('Motor de Nether', 'Nether Engine'), 'steel_boiler': ('Caldera de acero', 'Steel Boiler'),
               'sturdy_pipes': ('Tuberías resistentes', 'Sturdy Pipes')}
    textos = {'engineSpeed': 'potencia del motor', 'fuel': 'gasto de combustible', 'friction': 'rozamiento del aire', 'acceleration': 'velocidad de despegue',
              'durability': 'resistencia', 'wind': 'efecto del viento', 'stabilizer': 'estabilidad'}
    materiales = {'eco_engine': 'motor, 2 bolas de slime, 2 oro, 3 ladrillos', 'enhanced_propeller': 'hélice y 4 cobre',
                  'gyroscope': 'brújula y 2 comparadores', 'gyroscope_dials': 'giroscopio, 3 relojes, bloque musical y palanca',
                  'gyroscope_hud': 'giroscopio, oro, pepitas de oro, lámpara de redstone, panel de vidrio, bloque musical y palanca',
                  'hull_reinforcement': '3 cascos y 6 hierro', 'improved_landing_gear': '3 hierro y 4 carbón', 'industrial_gears': '3 hierro, 3 cobre y palanca',
                  'nether_engine': 'motor, 1 netherita, 2 crema de magma, 2 varas de blaze, 3 ladrillos del Nether', 'steel_boiler': 'caldera, 7 hierro y alto horno',
                  'sturdy_pipes': '3 cobre y 2 hierro'}
    extra = {'gyroscope_dials': ' Muestra un tablero mecánico.', 'gyroscope_hud': ' Muestra un tablero electrónico.'}
    filas = [[P('', 'th'), P('Mejora', 'th'), P('Qué hace', 'th'), P('Se fabrica con', 'th')]]
    orden = ['sturdy_pipes', 'steel_boiler', 'nether_engine', 'eco_engine', 'industrial_gears', 'enhanced_propeller', 'improved_landing_gear',
             'hull_reinforcement', 'gyroscope', 'gyroscope_dials', 'gyroscope_hud']
    for k in orden:
        efectos = []
        for a, v in mejoras[k].items():
            if a in textos:
                efectos.append('%s%d %% %s' % ('+' if v > 0 else '−', round(abs(v) * 100), textos[a]))
        filas.append([Ico('%s:%s' % (ns, k)), P('<b>%s</b><br/><font size="7.5" color="#555555">%s</font>' % nombres[k], 'cel'),
                      P(', '.join(efectos) + '.' + extra.get(k, ''), 'cel'), P(materiales[k], 'cel')])
    st += [tabla(filas, [30, 120, 175, AN - 325], RED), Spacer(1, 6)]
    st.append(P('El <b>giroscopio</b> quita por completo el efecto del viento. Las mejoras de motor suben la velocidad a cambio de gastar más combustible; '
                'el <b>motor ecológico</b> hace lo contrario. Las recetas exactas se ven dentro del juego.', 'pm'))
    st.append(Spacer(1, 6))

    # ---- armas ----
    st.append(CondPageBreak(250))
    st += [Banner('ARMAS', 'Van en las ranuras de arma', 'espada', DARK2), Spacer(1, 6)]
    st.append(tarjeta('Cañón giratorio', 'Rotary Cannon', R('rotary_cannon'), ['Dispensador, engranajes industriales y cobre.', 'Dispara rápido. Usa <b>pólvora</b>.']))
    st.append(tarjeta('Bahía de bombas', 'Bomb Bay', R('bomb_bay'), ['1 TNT y 4 hierro.', 'Suelta TNT: hace mucho daño pero <b>no rompe bloques</b>.']))
    st.append(tarjeta('Ballesta pesada', 'Heavy Crossbow', R('heavy_crossbow'), ['Ballesta, gancho de cuerda y un tronco.', 'Golpe fuerte. Usa <b>flechas</b>.']))
    st.append(tarjeta('Telescopio', 'Telescope', R('telescope'), ['Catalejo y cobre.', 'Un catalejo más grande para ver lejos desde el avión.']))
    st += [Spacer(1, 4), P('Recetas y valores tomados del mod instalado en el servidor (Immersive Aircraft 1.5.0). '
                           'Las texturas pertenecen a Mojang y a los autores del mod.', 'pm')]
    del props
    doc.build(st, canvasmaker=Pie)


# ================================================================== GUÍA DE CORAZONES ==================================================================
def corazones(ruta):
    cfg = config_json('heart_crystals.json')
    inicio, maximo, paso = cfg['starterLife'], cfg['maxLife'], cfg['lifeIncrement']
    n_cristales = (maximo - inicio) // paso
    ns = 'heart_crystals'

    def portada(c, doc):
        portada_comun(c, [('CORAZONES', HexColor('#ff5a5a')), ('DE CRISTAL', white)], [HexColor('#b0263a'), HexColor('#c8344a'), HexColor('#a01e30')],
                      'Más vida máxima, para siempre', 'Otero Realm  ·  Minecraft Java 1.20.1  ·  Mod Heart Crystals',
                      [('heart_crystals:heart_crystal_dust', 'Polvo', '9 = 1 fragmento'), ('heart_crystals:heart_crystal_shard', 'Fragmento', '9 = 1 cristal'),
                       ('heart_crystals:heart_crystal', 'Cristal', '+ medio corazón'), ('minecraft:chest', 'Cofres', 'donde se encuentran')])

    doc, Pie = documento(ruta, 'Guía de corazones de cristal', 'Guía de corazones de cristal', portada)
    st = [Spacer(1, 1), PageBreak()]
    st += [Banner('COMO FUNCIONA', 'Comer cristales sube la vida máxima', 'corazon', RED), Spacer(1, 8)]
    st.append(P('Cada <b>cristal de corazón</b> que se usa (clic derecho con él en la mano) sube la vida máxima de forma <b>permanente</b>. '
                'La vida ganada <b>no se pierde al morir</b>.'))
    filas = [[P('Dato', 'th'), P('Valor en el servidor', 'th')],
             [P('<b>Vida al empezar</b>', 'celn'), P('%d corazones' % (inicio // 2), 'cel')],
             [P('<b>Cada cristal da</b>', 'celn'), P('medio corazón (1 punto de vida)' if paso == 1 else '%g corazones' % (paso / 2), 'cel')],
             [P('<b>Máximo posible</b>', 'celn'), P('<b>%d corazones</b> (dos filas completas y más)' % (maximo // 2) if maximo // 2 > 20 else '%d corazones' % (maximo // 2), 'cel')],
             [P('<b>Cristales para llegar al máximo</b>', 'celn'), P('%d cristales' % n_cristales, 'cel')],
             [P('<b>Al morir</b>', 'celn'), P('Se conserva toda la vida ganada.' if not cfg['resetOnDeath'] and not cfg['lifeLostOnDeath'] else 'Se pierde vida.', 'cel')],
             [P('<b>Al llegar al tope</b>', 'celn'), P('El juego avisa <i>Heart limit reached</i> y el cristal no se gasta.', 'cel')]]
    st += [tabla(filas, [190, AN - 190], RED), Spacer(1, 10)]
    st.append(P('<b>Vida al empezar</b> (rojo) y <b>lo que se puede ganar</b> (gris):'))
    st += [Corazones(inicio // 2, maximo // 2), Spacer(1, 12)]
    st.append(ficha('CUÁNTO CUESTA', DARK2, lista([
        '1 cristal = <b>9 fragmentos</b>. 1 fragmento = 9 polvos.',
        'Llegar al máximo: %d cristales = <b>%d fragmentos</b>. Es una meta de largo plazo.' % (n_cristales, n_cristales * 9),
        'Conviene repartir: cada cristal se nota, aunque sea medio corazón.'])))
    st.append(PageBreak())

    st += [Banner('DONDE SE CONSIGUEN', 'Fragmentos en cofres de estructuras', 'cofre', GOLD), Spacer(1, 8)]
    st.append(P('Los <b>fragmentos de cristal de corazón</b> aparecen en los cofres de estas estructuras: de <b>0 a 4</b> fragmentos por cofre.'))
    lugares = [('Mazmorras (cofres con generador de monstruos)', 'Mundo normal, bajo tierra'), ('Minas abandonadas (vagonetas con cofre)', 'Mundo normal, bajo tierra'),
               ('Pirámides del desierto', 'Desiertos'), ('Templos de la jungla', 'Junglas'), ('Mansiones del bosque', 'Bosque oscuro, muy lejos'),
               ('Tesoros enterrados', 'Playas, con mapa del tesoro'), ('Bastiones (3 tipos de cofre)', 'Nether'), ('Ciudades del End', 'End')]
    filas = [[P('Estructura', 'th'), P('Dónde', 'th')]] + [[P('<b>%s</b>' % a, 'celn'), P(b, 'cel')] for a, b in lugares]
    st += [tabla(filas, [280, AN - 280], GOLD), Spacer(1, 10)]
    st.append(P('<b>Recetas</b> (se juntan en la mesa de trabajo):'))
    st.append(tarjeta('Polvo → fragmento', 'Heart Crystal Shard', Receta(receta(ns, 'dust_to_shard')), ['9 polvos dan 1 fragmento.',
                                                                                                    'El polvo es raro: casi todo se consigue ya como fragmento.']))
    st.append(tarjeta('Fragmentos → cristal', 'Heart Crystal', Receta(receta(ns, 'shard_to_crystal')), ['9 fragmentos dan 1 cristal.',
                                                                                                    'Clic derecho con el cristal en la mano para usarlo.']))
    st.append(ficha('CONSEJOS', GRASS2, lista([
        'Revisar <b>todos</b> los cofres de minas y mazmorras: es la fuente más común.',
        'Los <b>bastiones</b> tienen varios cofres juntos: buena apuesta en el Nether.',
        'Los fragmentos se pueden juntar entre amigos: 9 hacen un cristal para quien lo vaya a usar.'])))
    st += [Spacer(1, 6), P('Valores tomados de la configuración del servidor y del mod Heart Crystals 1.0.0. Las texturas pertenecen a Mojang y al autor del mod.', 'pm')]
    doc.build(st, canvasmaker=Pie)


# ================================================================== GUÍA DE ACCESORIOS ==================================================================
# (id, nombre en el juego, qué hace, cómo se consigue). Ids comprobados contra las etiquetas de ranura de los mods instalados.
CATALOGO = [
    ('MINECRAFT', 'Objetos normales que ahora se pueden llevar puestos', GRASS2, [
        ('minecraft:elytra', 'Élitros', 'Planear. En la ranura de capa dejan libre el peto para la armadura.', 'Barcos de las ciudades del End.'),
        ('minecraft:totem_of_undying', 'Tótem de la inmortalidad', 'Salva de morir una vez. Funciona desde la ranura de amuleto.', 'Evocadores (mansiones e invasiones).'),
        ('minecraft:clock', 'Reloj', 'Muestra en pantalla la hora, el clima, la fase de la luna y la estación.', 'Mesa: 4 oro y 1 redstone.'),
        ('minecraft:spyglass', 'Catalejo', 'Se usa con una tecla sin tenerlo en la mano.', 'Mesa: 2 cobre y 1 amatista.'),
        ('minecraft:ender_chest', 'Cofre de ender', 'Se abre con una tecla, desde cualquier lugar.', 'Mesa: 8 obsidiana y 1 ojo de ender.'),
        ('minecraft:shulker_box', 'Caja de shulker', 'Llevarla puesta y sacar cosas con una tecla.', 'Mesa: 2 caparazones de shulker y 1 cofre.'),
        ('minecraft:arrow', 'Flechas', 'Ranura propia para flechas; se elige el tipo con una tecla.', 'Mesa o esqueletos.'),
    ]),
    ('TWILIGHT FOREST', 'Bosque Crepuscular', HexColor('#2e6b3a'), [
        ('twilightforest:charm_of_life_1', 'Charm of Life I', 'Si se va a morir, salva con algo de vida. Se gasta.', 'Cofres del Bosque Crepuscular.'),
        ('twilightforest:charm_of_life_2', 'Charm of Life II', 'Salva de morir con la vida completa. Se gasta.', 'Mesa: 4 Charm of Life I.'),
        ('twilightforest:charm_of_keeping_1', 'Charm of Keeping I', 'Al morir se conserva la armadura. Se gasta.', 'Cofres del Bosque Crepuscular.'),
        ('twilightforest:charm_of_keeping_2', 'Charm of Keeping II', 'Al morir se conserva la armadura y la barra rápida.', 'Mesa: 4 Charm of Keeping I.'),
        ('twilightforest:charm_of_keeping_3', 'Charm of Keeping III', 'Al morir se conserva todo el inventario.', 'Mesa: 4 Charm of Keeping II.'),
        (None, 'Trofeos de jefes', 'Solo de adorno en la cabeza: Naga, Lich, Minoshroom, Hydra, Knight Phantom, Ur-Ghast, Alpha Yeti, Snow Queen y Quest Ram.', 'Los sueltan los jefes; el del Quest Ram, al completar su misión.'),
        (None, 'Firefly, Cicada, Moonworm', 'De adorno en la cabeza.', 'Se atrapan en el Bosque Crepuscular.'),
        (None, 'Calaveras con vela', 'De adorno en la cabeza (zombi, esqueleto, wither, creeper, piglin y jugador).', 'Poner velas sobre una calavera.'),
    ]),
    ('AETHER', 'Tienen ranuras propias en la pantalla del Aether', HexColor('#4a8fc8'), [
        ('aether:iron_gloves', 'Guantes (cuero, cota de malla, hierro, oro, diamante, netherita)', 'Completan el conjunto de armadura del mismo material.', 'Mesa: 2 lingotes o cuero. Netherita: mesa de herrería. Cota de malla: botín raro.'),
        ('aether:zanite_gloves', 'Guantes de zanita y de gravitita', 'Completan su conjunto del Aether. Gravitita: saltos más altos con el conjunto.', 'Mesa con gemas de zanita o gravitita.'),
        ('aether:neptune_gloves', 'Guantes Neptuno', 'Conjunto Neptuno: caminar bajo el agua.', 'Mazmorras de plata.'),
        ('aether:valkyrie_gloves', 'Guantes de Valquiria', 'Conjunto Valquiria: volar un rato.', 'Mazmorras de plata.'),
        ('aether:phoenix_gloves', 'Guantes de Fénix', 'Conjunto Fénix. Mojados mucho tiempo se vuelven guantes de obsidiana.', 'Mazmorras doradas.'),
        ('aether:zanite_ring', 'Anillo y colgante de zanita', 'Minar más rápido. Se gastan.', 'Mesa: 4 gemas de zanita.'),
        ('aether:ice_ring', 'Anillo y colgante de hielo', 'Congelan el agua y la lava al caminar.', 'Congelar un anillo o colgante en el congelador del Aether.'),
        ('aether:iron_ring', 'Anillos y colgantes de hierro y oro', 'De adorno.', 'Mesa: 4 lingotes (anillo); cuerda y 1 lingote (colgante).'),
        ('aether:red_cape', 'Capas de colores', 'De adorno (roja, azul, amarilla, blanca).', 'Mesa: 6 lanas del color.'),
        ('aether:agility_cape', 'Capa de agilidad', 'Subir bloques sin saltar.', 'Mazmorras de bronce y de plata.'),
        ('aether:swet_cape', 'Capa de Swet', 'Los Swets se vuelven amigos y se pueden montar.', 'Mazmorras de bronce.'),
        ('aether:valkyrie_cape', 'Capa de Valquiria', 'Caída lenta.', 'Mazmorras de plata.'),
        ('aether:invisibility_cloak', 'Capa de invisibilidad', 'Invisibilidad total: los monstruos no ven al jugador.', 'Botín de mazmorras del Aether.'),
        ('aether:golden_feather', 'Pluma dorada', 'Caída lenta.', 'Mazmorras de plata.'),
        ('aether:iron_bubble', 'Burbuja de hierro', 'Respirar bajo el agua sin límite.', 'Botín común de mazmorras.'),
        ('aether:regeneration_stone', 'Piedra de regeneración', 'Regenera vida. Varias se suman.', 'Mazmorras de plata.'),
        ('aether:shield_of_repulsion', 'Escudo de repulsión', 'Devuelve los proyectiles a quien los lanzó (estando quieto). Se desgasta.', 'Botín de mazmorras del Aether.'),
    ]),
    ('BOTANIA', 'Magia de flores; casi todos usan maná', HexColor('#3f9a4a'), [
        ('botania:travel_belt', 'Cinto de transeúnte / Cinto del trotamundos', 'Correr más rápido y subir bloques sin saltar; el segundo, más.', 'Mesa con runas de Botania.'),
        ('botania:speed_up_belt', "Planestrider's Sash", 'La velocidad sube mientras se corre.', 'Mesa con runas de Botania.'),
        ('botania:knockback_belt', 'Faja tectónica', 'Los golpes ya no empujan.', 'Mesa con runas de Botania.'),
        ('botania:cloud_pendant', 'Cirrus Amulet / Nimbus Amulet', 'Doble salto en el aire; el Nimbus, triple.', 'Mesa con runas de Botania.'),
        ('botania:lava_pendant', 'Colgante piroclástico / carmesí', 'Inmunidad al fuego; el carmesí, también a la lava.', 'Mesa con runas de Botania.'),
        ('botania:ice_pendant', 'Colgante de copo de nieve', 'Congela el agua al caminar sobre ella.', 'Mesa con runas de Botania.'),
        ('botania:blood_pendant', 'Colgante de sangre corrupta', 'Lleva una poción de Botania y da su efecto sin parar, gastando maná.', 'Mesa con runas de Botania.'),
        ('botania:third_eye', 'Third Eye', 'Hace brillar a los monstruos cercanos, incluso detrás de paredes.', 'Mesa con runas de Botania.'),
        ('botania:diva_charm', 'Amuleto de la diva', 'Al golpear, a veces los monstruos se pelean entre ellos.', 'Mesa con materiales de Botania.'),
        ('botania:goddess_charm', "Benevolent Goddess' Charm", 'Las explosiones cercanas no rompen bloques. Gasta maná.', 'Mesa con materiales de Botania.'),
        ('botania:magnet_ring', 'Anillo de magnetización (y el gran anillo)', 'Atrae los objetos del suelo.', 'Mesa con materiales de Botania.'),
        ('botania:mining_ring', 'Anillo del manto', 'Minar más rápido, gastando maná.', 'Mesa con materiales de Botania.'),
        ('botania:reach_ring', 'Anillo de alcance lejano', 'Alcanzar bloques más lejos.', 'Mesa con materiales de Botania.'),
        ('botania:water_ring', 'Anillo de cordado', 'Respirar, ver y nadar mejor bajo el agua.', 'Mesa con materiales de Botania.'),
        ('botania:swap_ring', 'Anillo de corrección', 'Cambia sola a la herramienta correcta.', 'Mesa con materiales de Botania.'),
        ('botania:dodge_ring', 'Ring of Dexterous Motion', 'Esquivar con doble toque a un lado.', 'Mesa con materiales de Botania.'),
        ('botania:aura_ring', 'Sortija de aura (y superior)', 'Genera maná poco a poco.', 'Mesa con materiales de Botania.'),
        ('botania:mana_ring', 'Sortija de maná (y superior)', 'Guarda maná para las herramientas.', 'Mesa con materiales de Botania.'),
        ('botania:pixie_ring', 'Anillo de la Gran Hada', 'Con armadura de elementium salen más hadas que atacan.', 'Mesa con materiales de Botania.'),
        ('botania:holy_cloak', 'Manto de la Virtud / del Pecado / Cloak of Balance', 'A veces anulan un golpe: curan, dañan o queman a los enemigos.', 'Mesa con materiales de Botania.'),
        ('botania:invisibility_cloak', 'Invisibility Cloak', 'Invisibilidad, gastando maná.', 'Mesa con materiales de Botania.'),
        ('botania:flight_tiara', 'Tiara de los Flügel', 'Volar como en creativo, gastando maná.', 'Mesa con materiales avanzados de Botania.'),
        ('botania:monocle', 'Monóculo de manavidente', 'Muestra el maná de los bloques de Botania.', 'Mesa con materiales de Botania.'),
        ('botania:itemfinder', 'El Espectador', 'Resalta en el mundo los bloques u objetos iguales al que se tiene en la mano.', 'Mesa con materiales de Botania.'),
        ('botania:tiny_planet', 'Planeta diminuto', 'Hace girar las ráfagas de maná alrededor del jugador.', 'Mesa con materiales de Botania.'),
        ('botania:odin_ring', 'Anillos de Odín, Thor y Loki', 'Odín: vida extra y protección contra fuego y ahogo. Thor y Loki: mejoran herramientas de Botania.', 'Los suelta el Guardián de Gaia.'),
        ('botania:cosmetic_cat_ears', '33 adornos cosméticos', 'Orejas de gato, gafas, máscaras, cuernos y más. Solo de adorno.', 'Mesa con pétalos de Botania.'),
    ]),
    ('OTROS MODS', 'Útiles para cualquier jugador', DARK2, [
        ('supplementaries:quiver', 'Carcaj', 'Guarda varias pilas de flechas en la ranura de cinturón.', 'Algunos esqueletos lo traen; cofres de mazmorras y mansiones.'),
        ('supplementaries:key', 'Llave / Heavy Key', 'Abre cajas fuertes y puertas cerradas con llave.', 'Mesa: 1 oro y 2 pepitas. Heavy Key: llave + chatarra de netherita.'),
        ('xp_storage_trinkets:xp_saver', 'XP Saver', 'Al morir guarda la mitad de la experiencia en un libro de experiencia del inventario. Se rompe al usarse.', 'Mesa: 3 cuerdas y lapislázuli cristalizado.'),
        ('xp_storage_trinkets:xp_conduit', 'XP Conduit', 'Manda la experiencia que se recoge a un libro de experiencia del inventario.', 'Mesa: 3 cobre y lapislázuli cristalizado.'),
        ('voidtotem:totem_of_void_undying', 'Totem of Void Undying', 'Salva de morir al caer al vacío.', 'Mesa: tótem, 2 ojos de ender, 2 frutas coral, 2 lapislázuli.'),
        ('fwaystones:void_totem', 'Void Totem', 'Si se muere, lleva al waystone vinculado.', 'Mesa: tótem + Local Void.'),
        ('friendsandfoes:totem_of_freezing', 'Tótem de Congelación', 'Al salvar de morir, congela a los enemigos cercanos.', 'Lo suelta el Iceologer.'),
        ('friendsandfoes:totem_of_illusion', 'Tótem de Ilusión', 'Al salvar de morir, crea copias del jugador que confunden a los enemigos.', 'Lo suelta el Ilusionista.'),
        ('frostiful:frostology_cloak', 'Cloak of Frostology', 'Inmunidad al frío del invierno.', 'Lo suelta el Frostologer.'),
        ('the_bumblezone:flower_headwear', 'Tocado de Flores', 'Las abejas creen que es una flor; evita la ira en los laberintos de abejas.', 'Mesa: casco de cuero y 8 flores.'),
        ('toms_storage:ts.adv_wireless_terminal', 'Advanced Wireless Terminal', 'Abre el almacén de Tom\'s Storage desde lejos con una tecla.', 'Mesa de herrería: terminal inalámbrica + netherita.'),
        ('betterend:elytra_armored', 'Elytra Blindada / de Cristalite', 'Élitros con protección.', 'BetterEnd: mesa de herrería con aeternium; infusión.'),
        ('winterly:red_scarf', 'Bufandas y gorros de Santa', 'De adorno (5 bufandas y 2 gorros).', 'Mesa: lana de colores.'),
        ('hybrid-aquatic:eel_scarf', 'Adornos acuáticos', 'Eel Scarf, Manglerfish Fin y Lure, Moon Jellyfish Hat y peluches de tiburón. Solo de adorno.', 'Los sueltan criaturas marinas.'),
    ]),
]


def accesorios(ruta):
    mythic = config_json_txt('mythic-charms-config.json5')
    simples = re.findall(r'"Charm(?!Combination)\w+Enabled":\s*(true|false)', mythic)  # los combos dependen de los simples
    charms_apagados = bool(simples) and 'true' not in simples

    def portada(c, doc):
        portada_comun(c, [('ACCESORIOS', GOLD), ('TODOS', white)], [HexColor('#8a3fd1'), HexColor('#9b55e0'), HexColor('#7a30c0')],
                      'Ranuras, cómo equiparlos y catálogo completo', 'Otero Realm  ·  Minecraft Java 1.20.1  ·  Accessories y Trinkets',
                      [('botania:cloud_pendant', 'Collares', 'saltos y defensa'), ('botania:magnet_ring', 'Anillos', 'imán, alcance, minar'),
                       ('aether:agility_cape', 'Capas', 'planear y más'), ('twilightforest:charm_of_life_1', 'Amuletos', 'salvan de morir')])

    doc, Pie = documento(ruta, 'Guía de accesorios', 'Guía de accesorios', portada)
    st = [Spacer(1, 1), PageBreak()]
    st += [Banner('COMO SE USAN', 'Ranuras extra además de la armadura', 'libro', PURP), Spacer(1, 8)]
    st.append(P('Los <b>accesorios</b> son objetos que se llevan puestos en ranuras extra: anillos, collares, capas, cinturones, amuletos y adornos. '
                'Dan su efecto mientras están puestos, sin ocupar la armadura ni la mano.'))
    st.append(pasos([
        '<b>Forma rápida:</b> con el accesorio en la mano, hacer <b>clic derecho sin agacharse</b>. Se pone solo en su ranura.',
        '<b>Forma manual:</b> abrir el inventario con <b>E</b> y pulsar el <b>botón pequeño junto al personaje</b>. Se abre la pantalla de accesorios; arrastrar el objeto a su ranura.',
        'Para quitarlo: abrir la misma pantalla y sacarlo de su ranura.']))
    st.append(Spacer(1, 8))
    ranuras = [('Cabeza', 'Sombrero y cara: adornos, trofeos, monóculo, tiara.'), ('Cuello', 'Collares y colgantes: saltos, fuego, ojo.'),
               ('Espalda', 'Capas y élitros.'), ('Manos', 'Dos anillos.'), ('Cintura', 'Cinturón, llave y carcaj.'),
               ('Amuleto', 'Tótems: salvan de morir.'), ('Aether', 'Ranuras propias: guantes, 2 anillos, colgante, capa, escudo y 2 más.'),
               ('Vanilla', 'Reloj, catalejo, cofre de ender, caja de shulker y flechas tienen ranura propia.')]
    filas = [[P('Ranura', 'th'), P('Qué va ahí', 'th')]] + [[P('<b>%s</b>' % a, 'celn'), P(b, 'cel')] for a, b in ranuras]
    st += [tabla(filas, [90, AN - 90], PURP), Spacer(1, 8)]
    st.append(ficha('IMPORTANTE', RED, lista([
        'Solo se puede poner un objeto en la ranura que le toca: un anillo no entra en la ranura de capa.',
        'Si un accesorio no se pone con clic derecho, probar la forma manual.',
        'Los accesorios <b>se caen al morir</b> como el resto del inventario, salvo con un Charm of Keeping III.'] +
        (['Los <b>42 amuletos de Mythic Charms</b> (Fragile/Unbreakable Charm y Anillo de Resonancia) <b>están apagados en el servidor</b>: se pueden poner pero no hacen nada.']
         if charms_apagados else []))))
    st.append(PageBreak())

    st += [Banner('CATALOGO', 'Todos los accesorios del servidor', 'cofre', GOLD), Spacer(1, 4)]
    st.append(P('Agrupados por mod. Cuando varios objetos hacen lo mismo, van en una sola fila. Los nombres son los que se ven en el juego.', 'pm'))
    for titulo, sub, color, filas_cat in CATALOGO:
        cab = [[P('', 'th'), P('<b>%s</b> · <font size="7.5">%s</font>' % (titulo, sub), 'th'), P('Qué hace', 'th'), P('Cómo se consigue', 'th')]]
        cuerpo = [[Ico(i), P('<b>%s</b>' % n, 'celn'), P(e, 'cel'), P(o, 'cel')] for i, n, e, o in filas_cat]
        st += [CondPageBreak(120), tabla(cab + cuerpo, [28, 150, 175, AN - 353], color), Spacer(1, 10)]
    st += [Spacer(1, 4), P('Lista tomada de las ranuras de accesorio de los mods instalados en el servidor (Accessories, Trinkets, Accessorify y cada mod). '
                           'Las texturas pertenecen a Mojang y a los autores de cada mod.', 'pm')]
    doc.build(st, canvasmaker=Pie)


def config_json_txt(nombre):
    with open(os.path.join(CONFIG, nombre), encoding='utf-8') as f:
        return f.read()


if __name__ == '__main__':
    indexar()
    for nombre, fn in (('GUIA-AVIONES.pdf', aviones), ('GUIA-CORAZONES.pdf', corazones), ('GUIA-ACCESORIOS.pdf', accesorios)):
        for carpeta in ('docs', 'cliente'):
            destino = os.path.join(RAIZ, carpeta, nombre)
            fn(destino); print('ok', destino)
