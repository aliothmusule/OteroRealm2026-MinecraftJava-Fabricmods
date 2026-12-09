#!/usr/bin/env python3
"""Genera la guia de mods y el plan de 8 semanas de Otero Realm, con estilo Minecraft.
Salida: dist/GUIA-MODS-Y-PLAN.pdf y docs/GUIA-MODS-Y-PLAN.pdf (no lleva datos personales: se puede publicar)."""
import os
import random
import unicodedata
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas as cv
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = letter
MX = 44

# ---- paleta Minecraft ----
DIRT, DIRT2, DIRT3 = HexColor('#8a5a34'), HexColor('#7a4e2c'), HexColor('#96663c')
GRASS, GRASS2, GRASS3 = HexColor('#5da130'), HexColor('#4f8c27'), HexColor('#6bb53a')
STONE, STONE2, STONE3 = HexColor('#8b8b8b'), HexColor('#7a7a7a'), HexColor('#9c9c9c')
DARK, DARK2 = HexColor('#1f1f1f'), HexColor('#2c2c2c')
PANEL, PANEL_HI, PANEL_LO = HexColor('#c6c6c6'), HexColor('#ffffff'), HexColor('#555555')
DIAM, GOLD, RED, LAPIS, EMER, PURP = HexColor('#4aedd9'), HexColor('#fcdb05'), HexColor('#c21a1a'), HexColor('#2a5fd0'), HexColor('#17dd62'), HexColor('#8a3fd1')
INK, MUTE = HexColor('#222222'), HexColor('#555555')
PAPER = HexColor('#f3ead7')

S = {
    'p': ParagraphStyle('p', fontName='Helvetica', fontSize=10, leading=14, textColor=INK, spaceAfter=5),
    'pm': ParagraphStyle('pm', fontName='Helvetica', fontSize=9, leading=12, textColor=MUTE, spaceAfter=4),
    'h2': ParagraphStyle('h2', fontName='Helvetica-Bold', fontSize=12, leading=15, textColor=DARK, spaceBefore=8, spaceAfter=3, keepWithNext=1),
    'cel': ParagraphStyle('cel', fontName='Helvetica', fontSize=8.6, leading=11, textColor=INK),
    'celn': ParagraphStyle('celn', fontName='Helvetica-Bold', fontSize=8.6, leading=11, textColor=DARK),
    'th': ParagraphStyle('th', fontName='Helvetica-Bold', fontSize=8.6, leading=11, textColor=white),
    'li': ParagraphStyle('li', fontName='Helvetica', fontSize=9.4, leading=12.6, textColor=INK, leftIndent=12, bulletIndent=0, spaceAfter=2),
    'lab': ParagraphStyle('lab', fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=white),
}


def P(t, e='p'):
    return Paragraph(t, S[e])


def esc(t):
    return escape(t)


# ------------------------------------------------------------------ fuente de pixeles 5x7 ------------------------------------------------------------------
G = {
    'A': '.###.|#...#|#...#|#####|#...#|#...#|#...#', 'B': '####.|#...#|#...#|####.|#...#|#...#|####.',
    'C': '.####|#....|#....|#....|#....|#....|.####', 'D': '####.|#...#|#...#|#...#|#...#|#...#|####.',
    'E': '#####|#....|#....|####.|#....|#....|#####', 'F': '#####|#....|#....|####.|#....|#....|#....',
    'G': '.####|#....|#....|#.###|#...#|#...#|.###.', 'H': '#...#|#...#|#...#|#####|#...#|#...#|#...#',
    'I': '#####|..#..|..#..|..#..|..#..|..#..|#####', 'J': '..###|...#.|...#.|...#.|...#.|#..#.|.##..',
    'K': '#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#', 'L': '#....|#....|#....|#....|#....|#....|#####',
    'M': '#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#', 'N': '#...#|##..#|#.#.#|#..##|#...#|#...#|#...#',
    'O': '.###.|#...#|#...#|#...#|#...#|#...#|.###.', 'P': '####.|#...#|#...#|####.|#....|#....|#....',
    'Q': '.###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#', 'R': '####.|#...#|#...#|####.|#.#..|#..#.|#...#',
    'S': '.####|#....|#....|.###.|....#|....#|####.', 'T': '#####|..#..|..#..|..#..|..#..|..#..|..#..',
    'U': '#...#|#...#|#...#|#...#|#...#|#...#|.###.', 'V': '#...#|#...#|#...#|#...#|#...#|.#.#.|..#..',
    'W': '#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#', 'X': '#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#',
    'Y': '#...#|#...#|.#.#.|..#..|..#..|..#..|..#..', 'Z': '#####|....#|...#.|..#..|.#...|#....|#####',
    '0': '.###.|#...#|#..##|#.#.#|##..#|#...#|.###.', '1': '..#..|.##..|..#..|..#..|..#..|..#..|.###.',
    '2': '.###.|#...#|....#|...#.|..#..|.#...|#####', '3': '####.|....#|....#|.###.|....#|....#|####.',
    '4': '#...#|#...#|#...#|#####|....#|....#|....#', '5': '#####|#....|####.|....#|....#|#...#|.###.',
    '6': '.###.|#....|#....|####.|#...#|#...#|.###.', '7': '#####|....#|...#.|..#..|.#...|.#...|.#...',
    '8': '.###.|#...#|#...#|.###.|#...#|#...#|.###.', '9': '.###.|#...#|#...#|.####|....#|....#|.###.',
    ' ': '.....|.....|.....|.....|.....|.....|.....', '-': '.....|.....|.....|#####|.....|.....|.....',
    ':': '.....|..#..|..#..|.....|..#..|..#..|.....', '.': '.....|.....|.....|.....|.....|.##..|.##..',
    ',': '.....|.....|.....|.....|.##..|..#..|.#...',
    '!': '..#..|..#..|..#..|..#..|..#..|.....|..#..', '+': '.....|..#..|..#..|#####|..#..|..#..|.....',
}


def pixel_text(c, x, y, txt, px, col, sombra=None, gap=1):
    """Dibuja texto con fuente de pixeles; (x, y) = esquina inferior izquierda. Devuelve el ancho."""
    txt = unicodedata.normalize('NFD', txt.upper()).encode('ascii', 'ignore').decode()
    cx = x
    for ch in txt:
        g = G.get(ch, G[' ']).split('|')
        for r, fila in enumerate(g):
            for k, v in enumerate(fila):
                if v == '#':
                    px_x, px_y = cx + k * px, y + (6 - r) * px
                    if sombra:
                        c.setFillColor(sombra); c.rect(px_x + px * .35, px_y - px * .35, px, px, fill=1, stroke=0)
                    c.setFillColor(col); c.rect(px_x, px_y, px, px, fill=1, stroke=0)
        cx += (5 + gap) * px
    return cx - x


def pixel_w(txt, px, gap=1):
    return len(txt) * (5 + gap) * px


# ------------------------------------------------------------------ iconos 8x8 ------------------------------------------------------------------
PAL = {'c': '#1b9aa0', 'C': '#4aedd9', 'w': '#ffffff', 'R': '#d8261e', 'r': '#ff7a70', 'k': '#222222', 's': '#b8b8b8', 'S': '#f0f0f0', 'b': '#7a4e2c',
       'g': '#fcdb05', 'G': '#4fa83a', 'd': '#7a4e2c', 'D': '#96663c', 'L': '#4fa83a', 'l': '#ff8a1c', 'y': '#ffd23c', 'O': '#14101e', 'P': '#a64be0',
       'p': '#6d2fb0', 'e': '#17dd62', 'n': '#c8963e', 'N': '#8a5a1c', 'X': '#c21a1a', 'x': '#7a0f0f'}
ICONOS = {
    'diamante': ['........', '..cCCc..', '.cCwCCc.', 'cCCCCCCc', '.cCCCCc.', '..cCCc..', '...cc...', '........'],
    'corazon': ['.RR..RR.', 'RrRRRRRR', 'RrRRRRRR', 'RRRRRRRR', '.RRRRRR.', '..RRRR..', '...RR...', '........'],
    'espada': ['......sS', '.....sS.', '....sS..', 'g..sS...', '.gsS....', '..gg....', '.b.gg...', 'b.......'],
    'pico': ['..sSSSs.', '.s..b..s', 's...b..s', '....b...', '...b....', '..b.....', '.b......', 'b.......'],
    'hierba': ['GLGGLGGL', 'GGLGGGLG', 'dDddDddD', 'DdddDDdd', 'ddDdddDd', 'dDdddDdD', 'DddDdddd', 'ddDddDdd'],
    'creeper': ['GGGGGGGG', 'GkkGGkkG', 'GkkGGkkG', 'GGGkkGGG', 'GGkkkkGG', 'GGkkkkGG', 'GGkGGkGG', 'GGGGGGGG'],
    'lava': ['lylllyll', 'llyllllL', 'ylllyyll', 'lllylllL', 'llyllylL', 'ylllllll', 'lllyllyl', 'lyllylll'],
    'ender': ['........', '.OOOOOO.', 'OOOePPOO', 'OOePkkPO', 'OOePkkPO', 'OOOePPOO', '.OOOOOO.', '........'],
    'portal': ['OOOOOOOO', 'OPPpPPpO', 'OpPPPPPO', 'OPPpPPpO', 'OpPPPPPO', 'OPPpPPpO', 'OpPPPPPO', 'OOOOOOOO'],
    'cofre': ['NNNNNNNN', 'nnnnnnnn', 'nnnnnnnn', 'NNNggNNN', 'nnnggnnn', 'nnnnnnnn', 'nnnnnnnn', 'NNNNNNNN'],
    'redstone': ['........', '.X..x...', '..XX..X.', 'x..X.X..', '.XX..xX.', '...XX...', '.x..X.x.', '........'],
    'libro': ['.NNNNNN.', 'NnnnnnnN', 'NnPPPPnN', 'NnnnnnnN', 'NnPPPPnN', 'NnnnnnnN', 'NNNNNNNN', '........'],
}


def icono(c, x, y, nombre, px):
    for r, fila in enumerate(ICONOS[nombre]):
        for k, v in enumerate(fila):
            if v != '.':
                c.setFillColor(HexColor(PAL[v])); c.rect(x + k * px, y + (7 - r) * px, px + .3, px + .3, fill=1, stroke=0)


def baldosas(c, x, y, w, h, cols, size=8, seed=1):
    rnd = random.Random(seed)
    ny, nx = int(h // size) + 1, int(w // size) + 1
    c.saveState(); p = c.beginPath(); p.rect(x, y, w, h); c.clipPath(p, stroke=0, fill=0)
    for j in range(ny):
        for i in range(nx):
            c.setFillColor(rnd.choice(cols)); c.rect(x + i * size, y + h - (j + 1) * size, size + .3, size + .3, fill=1, stroke=0)
    c.restoreState()


def panel_mc(c, x, y, w, h, fondo=PANEL, bisel=3):
    c.setFillColor(PANEL_LO); c.rect(x, y, w, h, fill=1, stroke=0)
    c.setFillColor(PANEL_HI); c.rect(x, y + bisel * .6, w - bisel * .6, h - bisel * .6, fill=1, stroke=0)
    c.setFillColor(fondo); c.rect(x + bisel, y + bisel, w - 2 * bisel, h - 2 * bisel, fill=1, stroke=0)


# ------------------------------------------------------------------ flowables ------------------------------------------------------------------
class Banner(Flowable):
    """Titulo de capitulo: bloque de piedra con icono y texto de pixeles."""

    def __init__(self, titulo, sub, ico, color=GRASS2):
        super().__init__(); self.t, self.s, self.i, self.col = titulo, sub, ico, color; self.w = W - 2 * MX; self.h = 66

    def wrap(self, aw, ah):
        self.w = aw; return aw, self.h + 8

    def draw(self):
        c = self.canv
        baldosas(c, 0, 4, self.w, self.h, [STONE, STONE2, STONE3], 6, seed=len(self.t))
        c.setFillColor(self.col); c.rect(0, self.h - 8 + 4, self.w, 8, fill=1, stroke=0)
        c.setStrokeColor(DARK); c.setLineWidth(2); c.rect(1, 5, self.w - 2, self.h - 2, fill=0, stroke=1)
        icono(c, 12, 14, self.i, 4.6)
        tt = unicodedata.normalize('NFD', self.t.upper()).encode('ascii', 'ignore').decode()
        px = min(4.2, (self.w - 80) / (len(tt) * 6))
        pixel_text(c, 62, 34, tt, px, white, DARK)
        c.setFillColor(HexColor('#f4f4f4')); c.setFont('Helvetica-Bold', 9.5); c.drawString(62, 16, self.s)


class Franja(Flowable):
    """Etiqueta de color con texto (para semanas y subtitulos)."""

    def __init__(self, texto, color, h=18):
        super().__init__(); self.t, self.col, self.h = texto, color, h

    def wrap(self, aw, ah):
        self.w = aw; return aw, self.h + 3

    def draw(self):
        c = self.canv; c.setFillColor(DARK); c.rect(0, 0, self.w, self.h, fill=1, stroke=0)
        c.setFillColor(self.col); c.rect(2, 2, self.w - 4, self.h - 4, fill=1, stroke=0)
        c.setFillColor(white); c.setFont('Helvetica-Bold', 10); c.drawString(8, 5.5, self.t)


class SemanaCab(Flowable):
    def __init__(self, n, titulo, ico, color):
        super().__init__(); self.n, self.t, self.i, self.col = n, titulo, ico, color; self.h = 50

    def wrap(self, aw, ah):
        self.w = aw; return aw, self.h + 6

    def draw(self):
        c = self.canv
        baldosas(c, 0, 3, self.w, self.h, [self.col, HexColor('#%02x%02x%02x' % tuple(int(v * 255 * .86) for v in (self.col.red, self.col.green, self.col.blue)))], 6, seed=self.n)
        c.setStrokeColor(DARK); c.setLineWidth(2); c.rect(1, 4, self.w - 2, self.h - 2, fill=0, stroke=1)
        c.setFillColor(DARK); c.rect(8, 9, 40, 40, fill=1, stroke=0); icono(c, 10, 11, self.i, 4.5)
        pixel_text(c, 58, 29, 'SEMANA %d' % self.n, 3, white, DARK)
        c.setFillColor(white); c.setFont('Helvetica-Bold', 12); c.drawString(58, 14, self.t)


def tabla_mods(filas, ancho=W - 2 * MX, color=GRASS2, sem=True):
    datos = [[P('Mod', 'th'), P('Qué hace', 'th')] + ([P('Sem.', 'th')] if sem else [])]
    for n, d, s in filas:
        datos.append([P(esc(n), 'celn'), P(esc(d), 'cel')] + ([P(str(s), 'cel')] if sem else []))
    cw = [118, ancho - 118 - 36, 36] if sem else [118, ancho - 118]
    t = Table(datos, colWidths=cw, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), DARK2), ('ROWBACKGROUNDS', (0, 1), (-1, -1), [HexColor('#ffffff'), HexColor('#ecf3e4')]),
                           ('LINEBELOW', (0, 0), (-1, -1), .4, HexColor('#c9c9c9')), ('BOX', (0, 0), (-1, -1), 1.2, DARK), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                           ('LEFTPADDING', (0, 0), (-1, -1), 5), ('RIGHTPADDING', (0, 0), (-1, -1), 5), ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                           ('LINEBEFORE', (0, 1), (0, -1), 3, color)]))
    return t


def lista(items):
    return [Paragraph(i, S['li'], bulletText='■') for i in items]


def ficha(titulo, color, contenido):
    """Caja con etiqueta de color y contenido (lista de flowables)."""
    t = Table([[Paragraph(titulo, S['lab'])], [contenido]], colWidths=[W - 2 * MX])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), color), ('BACKGROUND', (0, 1), (-1, 1), HexColor('#fbf6ea')), ('BOX', (0, 0), (-1, -1), 1.2, DARK),
                           ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 7), ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
    return t


# ------------------------------------------------------------------ contenido ------------------------------------------------------------------
SEMANAS = [
    (1, 'Base y equipo de diamante', 'pico', LAPIS,
     'Tener casa, comida y territorio protegido, y llegar a la armadura y herramientas de diamante.',
     'Armadura de diamante completa, espada y pico de diamante (con Eficiencia o Protección), escudo y comida abundante.',
     ['<b>Días 1-2:</b> madera, piedra, antorchas y cama. Con <b>Comforts</b> se puede usar un saco de dormir para saltar la noche fuera de casa.',
      '<b>Reclamar el terreno:</b> con <b>Open Parties and Claims</b> (se gestiona desde el mapa de Xaero) se protegen los chunks de la base; con <b>Lock &amp; Block</b> se cierran cofres y puertas.',
      '<b>Comida:</b> <b>Farmer\'s Delight</b> y <b>Right Click Harvest</b>: cultivos con clic derecho, cocina propia y cuchillos.',
      '<b>Minería:</b> hierro primero y diamante en las capas profundas. El encantamiento <b>Vein Mining</b> acelera sacar vetas completas.',
      '<b>Encantar sin dolores de cabeza:</b> <b>Easy Magic</b> (la mesa conserva el objeto) y <b>Easy Anvils</b> (yunque sin penalizaciones absurdas).',
      '<b>Seguridad:</b> <b>Universal Graves</b> guarda tus objetos en una tumba al morir; <b>Void Totem</b> evita morir en el vacío.'],
     'Open Parties and Claims, Lock &amp; Block, Farmer\'s Delight, Right Click Harvest, Comforts, Easy Magic, Easy Anvils, Vein Mining, Universal Graves, Carry On, Jade, Xaero\'s Minimap',
     ['Casa con cama y cofres cerrados', 'Granja funcionando', 'Armadura de diamante completa', 'Herramientas encantadas', 'Terreno reclamado']),
    (2, 'Explorar el mundo', 'hierba', GRASS2,
     'Conocer los biomas nuevos, las aldeas y las estructuras, y mover tus cosas con comodidad.',
     'Equipo de diamante encantado, élitros o barco, comida de viaje y una brújula de biomas.',
     ['Con <b>Nature\'s Compass</b> se localizan biomas concretos: ideal para buscar los de <b>Oh The Biomes We\'ve Gone</b> y <b>Eden Ring</b>.',
      '<b>Fabric Waystones</b> permite crear puntos de viaje: coloca uno en la base y otro en cada hallazgo importante.',
      '<b>Ping Wheel</b> sirve para marcar lugares a tus amigos durante la exploración; el chat de voz funciona con <b>Simple Voice Chat</b>.',
      '<b>Fabric Seasons</b> cambia el clima y los cultivos según la estación; <b>Frostiful</b> exige abrigo en biomas helados.',
      'Fauna nueva con <b>Naturalist</b>; fósiles y dinosaurios con <b>Fossils and Archeology</b>.'],
     'Nature\'s Compass, Fabric Waystones, Ping Wheel, Fabric Seasons, Frostiful, Naturalist, Fossils and Archeology, Explorify, Towns and Towers, YUNG\'s Better Mineshafts',
     ['Visitar 5 biomas distintos', 'Crear 2 waystones', 'Encontrar una aldea nueva', 'Descubrir un fósil', 'Marcar un punto con Ping Wheel']),
    (3, 'Mazmorras, jefes y defensa', 'espada', RED,
     'Entrar en mazmorras, derrotar los primeros jefes y defender la base.',
     'Equipo de diamante con Protección, tótem de la inmortalidad, arco o ballesta y pociones. <b>Mythic Metals</b> aporta metales y equipo extra.',
     ['<b>When Dungeons Arise</b> y <b>YUNG\'s Better Dungeons</b> añaden mazmorras grandes y peligrosas: entra con comida, antorchas y una ruta de retirada.',
      '<b>Bosses of Mass Destruction</b>, <b>AdventureZ</b> y <b>VoidZ</b> traen jefes: no los enfrentes sin armadura completa y pociones.',
      '<b>Heart Crystals</b> sube la vida máxima; <b>Charm of Undying</b> permite llevar el tótem en una ranura sin sostenerlo.',
      '<b>Defensa:</b> <b>K-Turrets</b> (torretas y drones), <b>Extra Golems</b> y <b>Security</b> protegen la base. <b>MCA Reborn</b> da guardias y vida propia a los aldeanos.',
      '<b>Bountiful</b> añade tablones de encargos con recompensas.'],
     'When Dungeons Arise, YUNG\'s Better Dungeons, Bosses of Mass Destruction, AdventureZ, VoidZ, Illager Invasion, Heart Crystals, Charm of Undying, K-Turrets, Extra Golems, Security, Mythic Metals, Bountiful',
     ['Completar una mazmorra', 'Derrotar un jefe', 'Conseguir un Heart Crystal', 'Instalar una torreta o golem', 'Completar un encargo']),
    (4, 'Nether y Deep Dark', 'lava', HexColor('#b3470f'),
     'Pasar al Nether, conseguir netherita y atreverse con las profundidades.',
     'Armadura de netherita, espada y pico de netherita, poción de resistencia al fuego y bloques para puentes.',
     ['<b>Better Nether</b>, <b>Bygone Nether</b> y <b>Hearths</b> cambian los biomas y estructuras del Nether: avanza con cuidado.',
      '<b>YUNG\'s Better Nether Fortresses</b> rehace las fortalezas; llévate comida y una forma de volver al portal.',
      '<b>Advanced Netherite</b> añade niveles superiores a la netherita.',
      '<b>Deeper and Darker</b> amplía la Deep Dark. El Warden es muy peligroso: sin preparación, mejor no despertarlo.',
      '<b>Magnum Torch</b> (antorchas potentes) evita que aparezcan monstruos alrededor de la base.'],
     'Better Nether, Bygone Nether, Hearths, YUNG\'s Better Nether Fortresses, Advanced Netherite, Deeper and Darker, Magnum Torch, Nether Chested',
     ['Entrar al Nether', 'Conseguir netherita', 'Crear armadura de netherita', 'Visitar una fortaleza', 'Explorar la Deep Dark']),
    (5, 'El End y el dragón', 'ender', PURP,
     'Derrotar al dragón y explorar las islas exteriores.',
     'Armadura de netherita encantada, arco, perlas de ender, bloques y agua para los endermans.',
     ['<b>True Ending</b> rehace la pelea del dragón; <b>YUNG\'s Better End Island</b> cambia la isla principal.',
      '<b>Better End</b> y <b>Moog\'s End Structures</b> añaden biomas y estructuras en las islas exteriores.',
      '<b>Enderman Overhaul</b> agrega más de 20 variantes de endermans.',
      '<b>Elytra Slot</b> permite llevar élitros sin quitarte el peto. <b>DragonLoot</b> da botín extra del dragón.',
      'Lleva un <b>Void Totem</b> por si caes al vacío.'],
     'True Ending, YUNG\'s Better End Island, Better End, Moog\'s End Structures, BetterEnd Crashed Ships, Enderman Overhaul, Elytra Slot, DragonLoot, Void Totem',
     ['Encontrar la fortaleza', 'Derrotar al dragón', 'Conseguir élitros', 'Visitar una isla exterior']),
    (6, 'Dimensiones nuevas', 'portal', HexColor('#4a6bd0'),
     'Visitar el Aether, el Bumblezone y el Twilight Forest.',
     'Equipo de netherita o equivalente, comida, pociones y suministros para varios días.',
     ['<b>The Aether:</b> dimensión de islas en las nubes. Su portal se activa con agua; los detalles están en el propio mod (REI muestra las recetas).',
      '<b>The Bumblezone:</b> dimensión de abejas y miel; se vuelve hostil si tomas su miel sin respeto.',
      '<b>The Twilight Forest:</b> versión no oficial para Fabric. Parte de su contenido puede estar incompleto (por ejemplo, el portal en miniatura es solo decorativo). Comprueba qué funciona antes de planificar objetivos con él.',
      'Abre los libros y guías de cada mod; <b>Jade</b> y <b>REI</b> ayudan a identificar bloques y recetas.'],
     'The Aether, The Bumblezone, The Twilight Forest, Jade, Roughly Enough Items',
     ['Entrar al Aether', 'Visitar el Bumblezone', 'Probar el Twilight Forest', 'Traer un tesoro de cada dimensión']),
    (7, 'Magia, tecnología y logística', 'redstone', HexColor('#9b2d2d'),
     'Automatizar y organizar: almacenamiento, magia y transporte.',
     'Lo habitual: equipo de netherita y materiales para las máquinas.',
     ['<b>Botania</b>: magia basada en flores y energía natural. Empieza por el libro Lexica Botania.',
      '<b>Ad Astra</b>: cohetes y exploración espacial; requiere materiales avanzados.',
      '<b>Immersive Aircraft</b>: aviones y dirigibles para viajar y transportar.',
      '<b>Tom\'s Simple Storage</b>: almacenamiento conectado; <b>Inmis</b> añade mochilas; <b>Quartz Elevator</b> sube y baja en vertical.',
      '<b>Polymorph</b> resuelve conflictos entre recetas parecidas; <b>Alloy Forgery</b> funde aleaciones.'],
     'Botania, Ad Astra, Immersive Aircraft, Tom\'s Simple Storage, Tom\'s Trading Network, Inmis, Quartz Elevator, Polymorph, Alloy Forgery, Botarium',
     ['Obtener el primer libro de Botania', 'Construir un sistema de almacenamiento', 'Volar en una aeronave', 'Preparar el primer cohete']),
    (8, 'Construir, decorar y vivir', 'cofre', HexColor('#6b4a2b'),
     'Convertir la base en un hogar con estilo y compartirlo.',
     'Sin presión de combate: materiales de construcción en cantidad y herramientas con Eficiencia.',
     ['Muebles: <b>Handcrafted</b>, <b>Another Furniture</b>, <b>Paladin\'s Furniture</b>.',
      'Bloques y detalles: <b>Supplementaries</b>, <b>Chipped</b>, <b>Twigs</b>, <b>Stoneworks</b>, <b>Decorative Blocks</b>, <b>Amendments</b>.',
      'Cuadros propios con <b>Immersive Paintings</b>; pantallas con vídeo con <b>WaterFrames</b>.',
      '<b>Visual Workbench</b> y <b>Variant Crafting Tables</b> dan estilo a las mesas de trabajo; <b>Universal Sawmill</b> corta madera de todos los tipos.',
      'Invita a los amigos a ver la base y organiza un recorrido.'],
     'Handcrafted, Another Furniture, Paladin\'s Furniture, Supplementaries, Chipped, Twigs, Stoneworks, Decorative Blocks, Immersive Paintings, WaterFrames',
     ['Decorar toda la casa', 'Colgar un cuadro propio', 'Construir un proyecto grande', 'Hacer un recorrido con amigos']),
]

EQUIPO = [('1', 'Diamante', 'Espada y pico de diamante', 'Escudo, comida, tumba (Universal Graves)'),
          ('2', 'Diamante encantado', 'Arco, caña de pescar', 'Brújula de biomas, waystones'),
          ('3', 'Diamante + extras', 'Armas encantadas, ballesta', 'Tótem, pociones, torretas en la base'),
          ('4', 'Netherita', 'Espada y pico de netherita', 'Poción de resistencia al fuego'),
          ('5', 'Netherita encantada', 'Arco potenciado', 'Élitros, perlas de ender'),
          ('6', 'Netherita', 'Lo que pida cada dimensión', 'Suministros para varios días'),
          ('7', 'Netherita', 'Herramientas con Eficiencia', 'Mochila, almacenamiento'),
          ('8', 'Lo que quieras', 'Herramientas de construcción', 'Materiales y paciencia')]

CATALOGO = [
    ('MUNDO Y DIMENSIONES', 'Dimensiones, biomas y estructuras', 'hierba', GRASS2, [
        ('The Aether', 'Dimensión de islas flotantes en las nubes, con mazmorras y equipo propio.', 6),
        ('The Bumblezone', 'Dimensión de abejas y miel; se vuelve hostil si tomas su miel.', 6),
        ('The Twilight Forest', 'Dimensión de bosque oscuro (versión no oficial para Fabric: parte del contenido puede estar incompleto).', 6),
        ('Better Nether / Bygone Nether', 'Rehacen biomas, estructuras y criaturas del Nether.', 4),
        ('Better End / Moog\'s End Structures', 'Nuevos biomas y estructuras en las islas del End.', 5),
        ('Deeper and Darker', 'Más bloques, armaduras y secretos en la Deep Dark.', 4),
        ('Oh The Biomes We\'ve Gone', 'Más de 50 biomas nuevos, desde mágicos hasta extraños.', 2),
        ('Eden Ring Reforked', 'Biomas y estructuras extra inspirados en Eden Ring.', 2),
        ('Geophilic / Climate Rivers', 'Renuevan biomas del Overworld y mejoran los ríos.', 2),
        ('Hybrid Aquatic', 'Mejora océanos, ríos y pantanos con vida y bloques nuevos.', 2),
        ('Promenade', 'Biomas y estructuras sencillos y vistosos (incluye capibaras).', 2),
        ('Frostiful', 'Frío extremo: necesitas abrigo en biomas helados.', 2),
        ('Winterly / Snowy Spirit', 'Contenido invernal y trineos.', 2),
        ('YUNG\'s Better (Dungeons, Mineshafts, Strongholds, Desert and Jungle Temples, Witch Huts, Ocean Monuments, Nether Fortresses, End Island)', 'Rediseñan esas estructuras para que sean más grandes y peligrosas.', 3),
        ('When Dungeons Arise', 'Mazmorras y estructuras enormes con peligro.', 3),
        ('Structory / Structory: Towers', 'Estructuras atmosféricas y torres temáticas por bioma.', 2),
        ('Explorify / Explorations / Formations', 'Estructuras nuevas con estilo vanilla en Overworld y Nether.', 2),
        ('AdoraBuild / Repurposed Structures', 'Más de 100 estructuras y variantes de las ya existentes.', 2),
        ('Towns and Towers / Villages & Pillages', 'Aldeas, avanzadillas y barcos nuevos.', 2),
        ('Moog\'s (Voyager, Nether, Missing Villages)', 'Más estructuras y aldeas por el mundo.', 2),
        ('Universal Ores', 'Variantes de menas en andesita, diorita, granito y toba.', 1),
        ('Improved Village Placement', 'Fuerza a que las aldeas aparezcan en terreno plano.', 2)]),
    ('COMBATE Y CRIATURAS', 'Jefes, criaturas, equipo y defensa', 'espada', RED, [
        ('Bosses of Mass Destruction', 'Jefes de alta amenaza para quien busca retos.', 3),
        ('True Ending', 'Rehace la pelea del dragón del End.', 5),
        ('AdventureZ / VoidZ', 'Criaturas nuevas y jefes extra.', 3),
        ('Illager Invasion', 'Nuevos tipos de illagers para combatir.', 3),
        ('Friends & Foes', 'Criaturas olvidadas de las votaciones de Minecraft Live.', 2),
        ('MCA Reborn', 'Aldeanos con personalidad: se enamoran, se casan y tienen hijos. Incluye guardias y reputación con el pueblo.', 2),
        ('Extra Golems', 'Decenas de golems con habilidades distintas.', 3),
        ('K-Turrets', 'Seis torretas y drones de protección y apoyo.', 3),
        ('Fossils and Archeology', 'Fósiles, ADN y dinosaurios que se pueden revivir.', 2),
        ('Naturalist', '47 animales nuevos con comportamientos y botín.', 2),
        ('Heart Crystals', 'Cristales que aumentan la vida máxima.', 3),
        ('Mythic Metals', 'Gran variedad de menas, armas, herramientas y armaduras.', 3),
        ('Advanced Netherite', 'Más niveles de netherita.', 4),
        ('Mythic Charms / Charm of Undying', 'Amuletos útiles y tótem utilizable desde una ranura.', 3),
        ('Enderman Overhaul', 'Más de 20 variantes de endermans.', 5),
        ('Better Tridents / Blossom Blade / DragonLoot', 'Mejoras de tridente, una espada especial y botín del dragón.', 3)]),
    ('PROTECCIÓN', 'Cuidar la base y los objetos', 'cofre', HexColor('#6b4a2b'), [
        ('Open Parties and Claims', 'Reclama chunks y crea grupos; se integra con el mapa de Xaero.', 1),
        ('Lock & Block', 'Cierra puertas y cofres con llaves y candados.', 1),
        ('Security', 'Dispositivos de seguridad para proteger edificios, objetos y jugadores.', 3),
        ('Universal Graves', 'Al morir, tus objetos quedan en una tumba.', 1),
        ('Void Totem', 'Evita que mueras en el vacío.', 1)]),
    ('COMIDA Y GRANJA', 'Cultivos, cocina y estaciones', 'hierba', GRASS2, [
        ('Farmer\'s Delight', 'Cocina propia, cultivos y comida más elaborada.', 1),
        ('Expanded / Ocean\'s / My Nether\'s / Ender\'s / Chef\'s / Cultural Delights', 'Extensiones con más cultivos y recetas de cada zona.', 2),
        ('Autochef\'s Delight', 'Cocina varias recetas apiladas a la vez.', 7),
        ('Farmer\'s Knives', 'Cuchillos de cocina para varios materiales.', 1),
        ('Fabric Seasons (+ Delight Compat, Extras)', 'Estaciones que cambian el clima, los biomas y los cultivos.', 2),
        ('Right Click Harvest', 'Cosechar cultivos con clic derecho, replantando.', 1),
        ('Animal Feeding Trough', 'Comederos para que los animales se alimenten solos.', 2)]),
    ('CONSTRUCCIÓN Y DECORACIÓN', 'Muebles, bloques y detalles', 'cofre', HexColor('#6b4a2b'), [
        ('Handcrafted', 'Muebles y decoración para convertir la casa en hogar.', 8),
        ('Another Furniture / Paladin\'s Furniture', 'Muebles de estilo vanilla; los de Paladin son funcionales.', 8),
        ('Supplementaries / Squared', 'Tarros, carteles, veletas, faroles y más detalles útiles.', 8),
        ('Chipped / Reintegrated Chipped', 'Cientos de variantes de bloques de construcción.', 8),
        ('Twigs / Stoneworks / Decorative Blocks', 'Bloques decorativos y variantes de piedra y madera.', 8),
        ('Amendments / Every Compat', 'Mejoras a bloques vanilla y compatibilidades entre mods.', 8),
        ('AutoSlabs / Diagonal Fences', 'Losas verticales automáticas y vallas diagonales.', 8),
        ('Visual Workbench / Variant Crafting Tables', 'Mesas de trabajo vistosas y de todos los tipos de madera.', 8),
        ('Snow Under Trees / Snow! Real Magic!', 'Mejoran la nieve y su apariencia bajo los árboles.', 2),
        ('Immersive Paintings / WaterFrames', 'Cuadros propios y pantallas con vídeo.', 8)]),
    ('UTILIDAD, MAPAS E INVENTARIO', 'Herramientas para jugar mejor', 'libro', LAPIS, [
        ('Jade', 'Muestra qué bloque o criatura estás mirando.', 1),
        ('Xaero\'s Minimap', 'Minimapa con waypoints y mapa del mundo.', 1),
        ('Roughly Enough Items', 'Visor de recetas y objetos.', 1),
        ('Nature\'s Compass', 'Localiza biomas en cualquier parte del mundo.', 2),
        ('Explorer\'s Compass', 'Brújula que localiza estructuras: aldeas, mazmorras, templos y más.', 2),
        ('Fabric Waystones', 'Puntos de viaje entre lugares.', 2),
        ('Ping Wheel', 'Marca lugares y entidades para tus amigos.', 2),
        ('Carry On', 'Permite cargar bloques con inventario y criaturas.', 1),
        ('Easy Magic / Easy Anvils / Easy Disenchanting', 'Encantar, reparar y quitar encantamientos con menos fricción.', 1),
        ('Vein Mining', 'Encantamiento para minar vetas completas.', 1),
        ('Comforts', 'Sacos de dormir y hamacas.', 1),
        ('Polymorph', 'Elegir el resultado cuando varias recetas coinciden.', 7),
        ('Tom\'s Simple Storage / Tom\'s Trading Network', 'Almacenamiento conectado y comercio entre jugadores.', 7),
        ('Inmis / Nether Chested', 'Mochila y un cofre con 8 veces más capacidad.', 7),
        ('Accessories / Accessorify / Elytra Slot', 'Ranuras de accesorios y élitros sin quitar el peto.', 5),
        ('Magnum Torch / Quartz Elevator', 'Antorchas que evitan monstruos y ascensores de cuarzo.', 4),
        ('XP Storage / Trading Post', 'Almacenar experiencia y comerciar con todos los aldeanos a la vez.', 7),
        ('Bountiful', 'Tablones de encargos con recompensas.', 3),
        ('Early Bedtime / Pick Up Notifier', 'Ajustes de sueño y aviso de lo recogido.', 1),
        ('Abridged / Underlay', 'Puentes naturales y colocar bloques dentro de otros.', 8),
        ('Universal Sawmill', 'Una sierra que corta todos los tipos de madera.', 8)]),
    ('MAGIA, TECNOLOGÍA Y TRANSPORTE', 'Para ir más allá', 'redstone', HexColor('#9b2d2d'), [
        ('Botania', 'Magia basada en flores y energía natural.', 7),
        ('Ad Astra', 'Cohetes y exploración espacial.', 7),
        ('Immersive Aircraft', 'Aviones, dirigibles y otros vehículos.', 7),
        ('Alloy Forgery', 'Hornos para fundir aleaciones.', 7),
        ('Botarium', 'Biblioteca que usan otros mods para energía y fluidos.', 7)]),
    ('SERVIDOR, VOZ Y AVISOS', 'Lo que hace que el servidor funcione', 'portal', HexColor('#4a6bd0'), [
        ('Simple Voice Chat', 'Chat de voz por proximidad dentro del juego.', 1),
        ('Otero Altavoz ★', 'Mod propio: los administradores hablan a todo el servidor sin importar la distancia (botón en el menú de la V, solo OP).', 1),
        ('Chunky', 'Pregenera el mundo para reducir tirones al explorar.', 1),
        ('spark', 'Mide el rendimiento del servidor (por ejemplo, TPS).', 1),
        ('SkinRestorer', 'Muestra las skins aunque el servidor no use cuentas oficiales (solo servidor).', 1),
        ('MiniMOTD', 'Mensaje que se ve en la lista de servidores.', 1),
        ('NetherPortalFix', 'Corrige el destino de los portales del Nether en multijugador.', 1)]),
]

OPTIMIZ = ('Rendimiento y arreglos',
           'Unos 60 mods mejoran el rendimiento y corrigen errores sin que tengas que hacer nada. Los más conocidos: <b>Lithium</b>, <b>FerriteCore</b>, <b>ModernFix</b> y <b>Krypton</b> (servidor y cliente); '
           '<b>Sodium</b> e <b>Iris</b> (solo cliente: más cuadros por segundo y compatibilidad con shaders).')
LIBS = ('Librerías',
        'Unos 53 mods son librerías que otros mods necesitan para funcionar (por ejemplo <b>Fabric API</b>, <b>Architectury</b>, <b>Cloth Config</b> y <b>GeckoLib</b>). No hacen nada por sí solos y no se configuran.')


# ------------------------------------------------------------------ documento ------------------------------------------------------------------
class Numerado(cv.Canvas):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self._guardadas = []

    def showPage(self):
        self._guardadas.append(dict(self.__dict__)); self._startPage()

    def save(self):
        total = len(self._guardadas)
        for est in self._guardadas:
            self.__dict__.update(est); self.pie(total); super().showPage()
        super().save()

    def pie(self, total):
        n = self._pageNumber
        if n == 1:
            return
        baldosas(self, 0, 0, W, 26, [STONE, STONE2, STONE3], 7, seed=3)
        self.setFillColor(DARK); self.rect(0, 26, W, 2, fill=1, stroke=0)
        self.setFillColor(white); self.setFont('Helvetica-Bold', 8.5)
        self.drawString(MX, 9, 'OTERO REALM  ·  Guía de mods y plan de 8 semanas')
        self.drawRightString(W - MX, 9, 'Página %d de %d' % (n, total))
        baldosas(self, 0, H - 12, W, 12, [GRASS, GRASS2, GRASS3], 6, seed=n)
        self.setFillColor(DARK); self.rect(0, H - 14, W, 2, fill=1, stroke=0)


def portada(c, doc):
    baldosas(c, 0, 0, W, H, [DIRT, DIRT2, DIRT3], 14, seed=7)
    baldosas(c, 0, H - 110, W, 110, [GRASS, GRASS2, GRASS3], 14, seed=9)
    c.setFillColor(DARK); c.rect(0, H - 114, W, 4, fill=1, stroke=0)
    # titulo
    px = 11
    x0 = (W - pixel_w('OTERO', px)) / 2
    pixel_text(c, x0, H - 260, 'OTERO', px, GOLD, DARK, gap=1)
    x1 = (W - pixel_w('REALM', px)) / 2
    pixel_text(c, x1, H - 350, 'REALM', px, white, DARK, gap=1)
    # subtitulo en panel
    panel_mc(c, 70, H - 440, W - 140, 56, PANEL)
    c.setFillColor(DARK); c.setFont('Helvetica-Bold', 15); c.drawCentredString(W / 2, H - 412, 'Guía de mods y plan de 8 semanas')
    c.setFont('Helvetica', 10); c.setFillColor(MUTE); c.drawCentredString(W / 2, H - 428, 'Minecraft Java 1.20.1  ·  Fabric  ·  Servidor privado')
    # inventario
    datos = [('diamante', '360', 'mods en el cliente'), ('cofre', '282', 'mods en el servidor'), ('espada', '8', 'semanas de plan'), ('creeper', '1', 'mundo para todos')]
    ancho = 112; sep = 14; tot = 4 * ancho + 3 * sep; x = (W - tot) / 2; y = 150
    for ico, num, txt in datos:
        panel_mc(c, x, y, ancho, 92, PANEL)
        icono(c, x + ancho / 2 - 16, y + 52, ico, 4)
        c.setFillColor(DARK); c.setFont('Helvetica-Bold', 17); c.drawCentredString(x + ancho / 2, y + 32, num)
        c.setFont('Helvetica', 8.5); c.setFillColor(MUTE); c.drawCentredString(x + ancho / 2, y + 16, txt)
        x += ancho + sep
    c.setFillColor(white); c.setFont('Helvetica-Bold', 10); c.drawCentredString(W / 2, 70, 'Qué hace cada mod  ·  Qué conviene hacer cada semana')
    baldosas(c, 0, 0, W, 26, [STONE, STONE2, STONE3], 7, seed=5)
    c.setFillColor(white); c.setFont('Helvetica', 8); c.drawCentredString(W / 2, 9, 'Documento de uso privado entre amigos. Sin datos personales.')


def construir(ruta):
    doc = BaseDocTemplate(ruta, pagesize=letter, leftMargin=MX, rightMargin=MX, topMargin=40, bottomMargin=44,
                          title='Otero Realm - Guía de mods y plan de 8 semanas', author='Otero Realm', subject='Guía de mods de Minecraft Java 1.20.1 Fabric')
    fr_c = Frame(0, 0, W, H, id='c0', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    fr = Frame(MX, 44, W - 2 * MX, H - 40 - 44, id='f', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id='portada', frames=[fr_c], onPage=portada, autoNextPageTemplate='cuerpo'), PageTemplate(id='cuerpo', frames=[fr])])
    st = [Spacer(1, 1), PageBreak()]

    st.append(Banner('COMO USAR ESTA GUIA', 'Qué contiene y cómo se organiza', 'libro', LAPIS)); st.append(Spacer(1, 8))
    st += [P('Esta guía reúne en un solo documento lo que hace cada mod importante del servidor y propone un orden razonable para jugarlos a lo largo de <b>8 semanas</b>. '
             'La primera semana se dedica a tener base y equipo de diamante; a partir de ahí, cada semana abre una parte distinta del modpack.'),
           P('El modpack parte de <b>Better MC [FABRIC] BMC2</b> y suma mods propios. En total hay 360 mods en el cliente y 282 en el servidor. '
             'La mayoría son librerías o mejoras de rendimiento que no requieren atención; aquí se explican los que sí cambian la forma de jugar.')]
    st.append(ficha('LEYENDA', DARK2, lista(['<b>Sem.</b> en las tablas: la semana del plan en la que conviene empezar a usar ese mod.',
                                             'Los nombres siguen el que muestra el juego; si un mod no aparece en un menú, búscalo con <b>Roughly Enough Items</b> (REI).',
                                             'Algunos mods son versiones no oficiales para Fabric y pueden tener funciones incompletas (por ejemplo, <b>The Twilight Forest</b>).',
                                             'Teclas y comandos: se consultan en <b>Opciones → Controles</b> y en el libro o guía propia de cada mod.'])))
    st.append(Spacer(1, 8))
    st.append(ficha('ÍNDICE', GRASS2, lista(['<b>Plan de 8 semanas</b>: objetivos, equipo y mods por semana, con retos para marcar.',
                                             '<b>Equipo recomendado por semana</b>: tabla resumen.',
                                             '<b>Catálogo de mods</b>: qué hace cada mod, por categoría.',
                                             '<b>Mods que no se ven</b>: rendimiento y librerías.'])))
    st.append(PageBreak())

    st.append(Banner('PLAN DE 8 SEMANAS', 'De la primera casa al hogar completo', 'diamante', GRASS2)); st.append(Spacer(1, 8))
    st.append(P('Cada semana tiene un objetivo, el equipo con el que conviene llegar, los pasos principales, los mods que se estrenan y una lista de retos. '
                'Es una propuesta: se puede ir más rápido o más despacio, pero el orden evita sufrir con contenido para el que aún no hay equipo.'))
    for n, tit, ico, col, obj, eq, pasos, mods, retos in SEMANAS:
        bloque = [SemanaCab(n, tit, ico, col), Spacer(1, 4),
                  P('<b>Objetivo.</b> ' + obj), P('<b>Equipo.</b> ' + eq)]
        bloque += lista(pasos)
        bloque.append(Spacer(1, 3))
        bloque.append(ficha('MODS PARA ESTRENAR', col, [P(mods, 'cel')]))
        bloque.append(Spacer(1, 3))
        bloque.append(ficha('RETOS', DARK2, [Paragraph('□  ' + r, S['li']) for r in retos]))
        bloque.append(Spacer(1, 10))
        st.append(KeepTogether(bloque))

    st.append(PageBreak())
    st.append(Banner('EQUIPO POR SEMANA', 'Resumen para llevar a la mano', 'espada', RED)); st.append(Spacer(1, 8))
    filas = [[P('Sem.', 'th'), P('Armadura', 'th'), P('Armas y herramientas', 'th'), P('Extras', 'th')]]
    for a, b, d, e in EQUIPO:
        filas.append([P(a, 'celn'), P(b, 'cel'), P(d, 'cel'), P(e, 'cel')])
    t = Table(filas, colWidths=[34, 120, 170, W - 2 * MX - 324], repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), DARK2), ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, HexColor('#ecf3e4')]), ('BOX', (0, 0), (-1, -1), 1.2, DARK),
                           ('LINEBELOW', (0, 0), (-1, -1), .4, HexColor('#c9c9c9')), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
    st.append(t)
    st.append(Spacer(1, 8))
    st.append(P('Consejo: las cantidades de comida, bloques y pociones dependen de cada jugador. Lo importante es no adelantarse: un jefe o una dimensión nueva sin el equipo de su semana suele terminar en perder objetos.', 'pm'))
    st.append(PageBreak())

    for i, (tit, sub, ico, col, filas_m) in enumerate(CATALOGO):
        st.append(KeepTogether([Banner(tit, sub, ico, col), Spacer(1, 6)]))
        st.append(tabla_mods(filas_m, color=col))
        st.append(Spacer(1, 12))
    st.append(KeepTogether([Banner('MODS QUE NO SE VEN', 'Rendimiento y librerías', 'creeper', STONE2), Spacer(1, 6),
                            ficha(OPTIMIZ[0].upper(), GRASS2, [P(OPTIMIZ[1], 'cel')]), Spacer(1, 6), ficha(LIBS[0].upper(), LAPIS, [P(LIBS[1], 'cel')]), Spacer(1, 10),
                            P('Para la lista completa y las versiones exactas, consulta <b>docs/LISTA-DE-MODS.md</b> en el repositorio. Los mods pertenecen a sus autores y se rigen por sus propias licencias (ver AVISO-TERCEROS.md).', 'pm')]))
    doc.build(st, canvasmaker=Numerado)


if __name__ == '__main__':
    for destino in (os.path.join(RAIZ, 'dist', 'GUIA-MODS-Y-PLAN.pdf'), os.path.join(RAIZ, 'docs', 'GUIA-MODS-Y-PLAN.pdf')):
        os.makedirs(os.path.dirname(destino), exist_ok=True); construir(destino); print('ok', destino)
