#!/usr/bin/env python3
"""Genera tres guías para jugadores con el formato de instructivo de Otero Realm (el mismo de la guía de instalación OR-GU-001):
  - docs/GUIA-AVIONES.pdf      OR-GU-002  Immersive Aircraft: piezas, vehículos, vuelo, mejoras y armas
  - docs/GUIA-CORAZONES.pdf    OR-GU-003  Heart Crystals: vida máxima, límite del servidor y obtención
  - docs/GUIA-ACCESORIOS.pdf   OR-GU-004  Accessories/Trinkets: equipar, ranuras y catálogo de todos los accesorios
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
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as cv
from reportlab.platypus import (CondPageBreak, Flowable, Frame, KeepTogether, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crear_guia_pdf import BLUE, BOT, INK, LINE, LOGO, MUTE, MX, NAVY, SOFT, TEAL, TOP, S, Doc, P, aviso, pasos, tabla  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = letter
AN = W - 2 * MX
FECHA_INICIAL = '15 de diciembre de 2026'
FECHA, VERSION = FECHA_INICIAL, '1.0'
CAMBIO_CORAZONES = ('1.1', '16 de diciembre de 2026', 'Recetas de 4 piezas (2×2) en lugar de 9.')
CACHE = os.path.join(RAIZ, 'herramientas', '.cache', 'texturas')
URL_MC = 'https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/1.20.1/assets/minecraft/textures/'
AVIONES_JAR = 'immersive_aircraft-1.5.0+1.20.1-fabric.jar'
S['li'] = ParagraphStyle('li', parent=S['tab'], leftIndent=10, bulletIndent=0, spaceAfter=3)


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
    """Receta vigente: la de un datapack global de Paxi si la reemplaza, si no la del .jar."""
    ruta = 'data/%s/recipes/%s.json' % (ns, nombre)
    paxi = os.path.join(CONFIG, 'paxi', 'datapacks')
    if os.path.isdir(paxi):
        for zp in sorted(os.listdir(paxi)):
            if zp.endswith('.zip'):
                with zipfile.ZipFile(os.path.join(paxi, zp)) as z:
                    if ruta in z.namelist():
                        return json.loads(z.read(ruta))
    return json.loads(leer(ruta))


def piezas(r):
    """Número de objetos que pide una receta."""
    if 'pattern' in r:
        return sum(len(f.replace(' ', '')) for f in r['pattern'])
    return len(r['ingredients'])


def config_txt(nombre):
    with open(os.path.join(CONFIG, nombre), encoding='utf-8') as f:
        return f.read()


# ------------------------------------------------------------------ texturas ------------------------------------------------------------------
def _mc(ruta):
    destino = os.path.join(CACHE, ruta.replace('/', '_'))
    if not os.path.isfile(destino):
        os.makedirs(CACHE, exist_ok=True)
        with urllib.request.urlopen(URL_MC + ruta, timeout=30) as r, open(destino, 'wb') as f:
            f.write(r.read())
    return Image.open(destino).convert('RGBA')


def _cofre(base):
    o = Image.new('RGBA', (16, 16))
    o.alpha_composite(base.crop((14, 14, 28, 19)), (1, 2)); o.alpha_composite(base.crop((14, 33, 28, 43)), (1, 7))
    o.alpha_composite(base.crop((1, 1, 3, 5)), (7, 5)); return o


VANILLA = {  # id de Minecraft -> textura
    'compass': 'item/compass_16.png', 'clock': 'item/clock_00.png', 'crossbow': 'item/crossbow_standby.png',
    'lever': 'block/lever.png', 'glass_pane': 'block/glass.png', 'furnace': 'block/furnace_front.png', 'blast_furnace': 'block/blast_furnace_front.png',
    'cobblestone': 'block/cobblestone.png', 'piston': 'block/piston_top.png', 'white_carpet': 'block/white_wool.png', 'bamboo_block': 'block/bamboo_block.png',
    'note_block': 'block/note_block.png', 'redstone_lamp': 'block/redstone_lamp.png', 'dispenser': 'block/dispenser_front.png', 'tnt': 'block/tnt_side.png',
    'oak_log': 'block/oak_log.png', 'shulker_box': 'block/shulker_box.png',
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
    if not item:
        return None
    item = ETIQUETAS.get(item, item)
    if item in _ICO:
        return _ICO[item]
    ns, p = item.split(':', 1)
    img = None
    try:
        if ns == 'minecraft':
            if p in ('chest', 'ender_chest'):
                img = _cofre(_mc('entity/chest/%s.png' % ('normal' if p == 'chest' else 'ender')))
            else:
                img = _mc(VANILLA.get(p, 'item/%s.png' % p))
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
    if img is not None and img.size[1] > img.size[0]:
        img = img.crop((0, 0, img.size[0], img.size[0]))
    _ICO[item] = img
    return img


def dibujar(c, img, x, y, lado):
    if img is not None:
        c.drawImage(ImageReader(img.resize((64, 64), Image.NEAREST)), x, y, lado, lado, mask='auto')


# ------------------------------------------------------------------ figuras ------------------------------------------------------------------
def ranura(c, x, y, s):
    c.setFillColor(HexColor('#373737')); c.rect(x, y, s, s, fill=1, stroke=0)
    c.setFillColor(white); c.rect(x + 1.4, y, s - 1.4, s - 1.4, fill=1, stroke=0)
    c.setFillColor(HexColor('#8b8b8b')); c.rect(x + 1.4, y + 1.4, s - 2.8, s - 2.8, fill=1, stroke=0)


def _id(v):
    if isinstance(v, list):
        v = v[0]
    return v.get('item') or ('#' + v['tag'])


class Receta(Flowable):
    """Cuadrícula 3x3 de la mesa de trabajo, flecha y resultado, a partir de una receta del .jar."""
    S = 26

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
        self.w, self.h = 3 * self.S + 96 + 12, 3 * self.S + 14

    def wrap(self, aw, ah):
        return self.w, self.h

    def draw(self):
        c, s = self.canv, self.S
        c.setFillColor(SOFT); c.setStrokeColor(LINE); c.roundRect(0, 0, self.w, self.h, 4, fill=1, stroke=1)
        x0, y0 = 7, 7
        for i in range(3):
            for j in range(3):
                x, y = x0 + j * s, y0 + (2 - i) * s
                ranura(c, x, y, s)
                if self.celdas[i][j]:
                    dibujar(c, icono(self.celdas[i][j]), x + 4, y + 4, s - 8)
        ax, ay = x0 + 3 * s + 10, y0 + 1.5 * s
        c.setFillColor(MUTE); c.rect(ax, ay - 3, 20, 6, fill=1, stroke=0)
        p = c.beginPath(); p.moveTo(ax + 18, ay - 9); p.lineTo(ax + 30, ay); p.lineTo(ax + 18, ay + 9); p.close(); c.drawPath(p, fill=1, stroke=0)
        rx, ry, rs = ax + 40, ay - 20, 40
        ranura(c, rx, ry, rs); dibujar(c, icono(self.res), rx + 6, ry + 6, rs - 12)
        if self.n > 1:
            c.setFillColor(INK); c.setFont('Helvetica-Bold', 11); c.drawRightString(rx + rs - 2, ry + 3, str(self.n))
        if not self.forma:
            c.setFillColor(MUTE); c.setFont('Helvetica-Oblique', 7)
            c.drawCentredString(ax + 15, ay + 20, 'en cualquier'); c.drawCentredString(ax + 15, ay + 13, 'orden')


class Ico(Flowable):
    def __init__(self, item, lado=16):
        super().__init__(); self.item, self.lado = item, lado

    def wrap(self, aw, ah):
        return self.lado + 6, self.lado + 6

    def draw(self):
        ranura(self.canv, 0, 0, self.lado + 6)
        dibujar(self.canv, icono(self.item), 3, 3, self.lado)


class Corazones(Flowable):
    """Barra de corazones: rojos = vida inicial; grises = vida que se puede ganar."""

    def __init__(self, llenos, total, lado=11, por_fila=20):
        super().__init__(); self.l, self.t, self.s, self.pf = llenos, total, lado, por_fila
        self.filas = (total + por_fila - 1) // por_fila

    def wrap(self, aw, ah):
        return self.pf * (self.s + 2), self.filas * (self.s + 3)

    def draw(self):
        c = self.canv
        forma = ['.RR..RR.', 'RrRRRRRR', 'RrRRRRRR', 'RRRRRRRR', '.RRRRRR.', '..RRRR..', '...RR...']
        px = self.s / 8
        for k in range(self.t):
            fila, col = divmod(k, self.pf)
            x, y = col * (self.s + 2), (self.filas - 1 - fila) * (self.s + 3)
            for r, f in enumerate(forma):
                for q, v in enumerate(f):
                    if v != '.':
                        claro, oscuro = ('#ff8a80', '#d8261e') if k < self.l else ('#d3d8e0', '#7d8799')
                        c.setFillColor(HexColor(claro if v == 'r' else oscuro))
                        c.rect(x + q * px, y + (6 - r) * px, px + .2, px + .2, fill=1, stroke=0)


class Teclas(Flowable):
    """Fila de teclas dibujadas con su función."""

    def __init__(self, items):
        super().__init__(); self.items = items; self.h = 64

    def wrap(self, aw, ah):
        self.w = aw; return aw, self.h

    def draw(self):
        c = self.canv; ancho = self.w / len(self.items)
        for i, (k, txt) in enumerate(self.items):
            x = i * ancho + (ancho - 54) / 2
            c.setFillColor(HexColor('#9aa6ba')); c.roundRect(x, 20, 54, 40, 6, fill=1, stroke=0)
            c.setFillColor(white); c.setStrokeColor(LINE); c.roundRect(x + 2, 25, 50, 33, 5, fill=1, stroke=1)
            c.setFillColor(INK); c.setFont('Helvetica-Bold', 16 if len(k) < 3 else 9); c.drawCentredString(x + 27, 36 if len(k) < 3 else 38, k)
            c.setFillColor(MUTE); c.setFont('Helvetica', 7.8); c.drawCentredString(i * ancho + ancho / 2, 6, txt)


# ------------------------------------------------------------------ bloques ------------------------------------------------------------------
NFIG = [0]


def pie_figura(texto):
    NFIG[0] += 1
    return P('Figura %d. %s' % (NFIG[0], texto), 'cap')


def ficha_receta(titulo, nombre_juego, rec, notas):
    """Subapartado con la receta a la izquierda y las indicaciones a la derecha."""
    der = [Paragraph(n, S['li'], bulletText='•') for n in notas]
    t = Table([[rec, der]], colWidths=[rec.w + 14, AN - rec.w - 14])
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0)]))
    return KeepTogether([P(titulo, 'h2'), P('Nombre en el juego: <b>%s</b>' % nombre_juego, 'tab'), Spacer(1, 4), t, Spacer(1, 2),
                         pie_figura('Receta: %s.' % re.sub(r'^[\d.]+\s*', '', titulo).lower())])


def tabla_iconos(cab, filas, anchos):
    """Como tabla() de la guía de instalación, con una primera columna de iconos."""
    d = [[Paragraph(x, S['tabh']) for x in cab]] + [[Ico(f[0])] + [Paragraph(x, S['tab']) for x in f[1:]] for f in filas]
    t = Table(d, colWidths=anchos, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), NAVY), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('GRID', (0, 0), (-1, -1), .5, LINE),
                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, SOFT]), ('LEFTPADDING', (0, 0), (-1, -1), 5), ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                           ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
    return [t, Spacer(1, 10)]


def versiones(desc, *cambios):
    """cambios: (versión, fecha, descripción) posteriores a la edición inicial; la última fija la versión del documento."""
    filas = [['1.0', FECHA_INICIAL, desc]] + [list(c) for c in cambios]
    return [P('Anexo. Control de versiones', 'h2')] + tabla(['Versión', 'Fecha', 'Descripción'], filas, [AN * .15, AN * .30, AN * .55])


def leer_recetas():
    return aviso('NOTA', 'Las recetas se arman en la <b>mesa de trabajo</b>, colocando los objetos como en la figura. Los objetos de los mods pueden aparecer '
                         '<b>en inglés</b>; por eso se indica su nombre en el juego. Para consultar cualquier receta dentro del juego, abra el inventario con '
                         '<b>E</b>, busque el objeto en la lista de la derecha (REI) y haga clic sobre él.')


# ------------------------------------------------------------------ documento ------------------------------------------------------------------
def construir(ruta, codigo, titulo, subtitulo, datos, cuerpo):
    NFIG[0] = 0

    class Numerado(cv.Canvas):
        def __init__(self, *a, **k):
            super().__init__(*a, **k); self._pags = []

        def showPage(self):
            self._pags.append(dict(self.__dict__)); self._startPage()

        def save(self):
            total = len(self._pags)
            for est in self._pags:
                self.__dict__.update(est); self._pie(total); super().showPage()
            super().save()

        def _pie(self, total):
            n = self._pageNumber
            if n == 1:
                return
            self.setStrokeColor(LINE); self.setLineWidth(.6); self.line(MX, BOT - 12, W - MX, BOT - 12)
            self.setFillColor(MUTE); self.setFont('Helvetica', 8)
            self.drawString(MX, BOT - 26, 'Otero Realm Java Edition 2026 · ' + titulo)
            self.drawRightString(W - MX, BOT - 26, 'Página %d de %d' % (n, total))
            self.line(MX, H - TOP + 14, W - MX, H - TOP + 14)
            self.drawString(MX, H - TOP + 20, 'Documento %s · Versión %s' % (codigo, VERSION)); self.drawRightString(W - MX, H - TOP + 20, FECHA)

    def portada(c, d):
        c.saveState()
        c.setFillColor(NAVY); c.rect(0, 0, W, H, fill=1, stroke=0)
        c.setFillColor(TEAL); c.rect(0, 0, W / 2, 8, fill=1, stroke=0); c.setFillColor(BLUE); c.rect(W / 2, 0, W / 2, 8, fill=1, stroke=0)
        if os.path.exists(LOGO):
            c.drawImage(ImageReader(LOGO), 70, H - 270, width=W - 140, height=(W - 140) * 822 / 2500, mask='auto')
        c.setFillColor(white); c.setFont('Helvetica-Bold', 26); c.drawCentredString(W / 2, H - 340, titulo)
        c.setFillColor(HexColor('#9fb0cc')); c.setFont('Helvetica', 13); c.drawCentredString(W / 2, H - 364, subtitulo)
        c.setStrokeColor(HexColor('#2a3345')); c.line(120, H - 392, W - 120, H - 392)
        c.setFont('Helvetica', 10.5)
        for i, (k, v) in enumerate([('Documento', codigo), ('Versión', VERSION), ('Fecha de emisión', FECHA)] + datos):
            c.setFillColor(HexColor('#9fb0cc')); c.drawRightString(W / 2 - 8, H - 420 - i * 20, k + ':'); c.setFillColor(white); c.drawString(W / 2 + 4, H - 420 - i * 20, v)
        c.setFillColor(HexColor('#7d8aa3')); c.setFont('Helvetica', 8.5)
        c.drawCentredString(W / 2, 60, 'Uso privado. Servidor no comercial, sin relación con Mojang ni Microsoft.')
        c.restoreState()

    d = Doc(ruta, pagesize=letter, title='%s - Otero Realm Java Edition 2026' % titulo, author='Otero Realm', subject=subtitulo)
    marco = Frame(MX, BOT, AN, H - TOP - BOT + 4, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    d.addPageTemplates([PageTemplate('portada', [Frame(0, 0, 1, 1)], onPage=portada), PageTemplate('cuerpo', [marco])])
    toc = TableOfContents(); toc.dotsMinLevel = 0
    toc.levelStyles = [ParagraphStyle('t1', parent=S['toc1'], leading=15.5), ParagraphStyle('t2', parent=S['toc2'], leading=12.5)]
    f = []
    for x in cuerpo():  # un título de capítulo nunca queda solo al pie de la página
        if isinstance(x, Paragraph) and x.style.name == 'h1' and f:
            f.append(CondPageBreak(190))
        f.append(x)
    f = [NextPageTemplate('cuerpo'), PageBreak(), Paragraph('Contenido', ParagraphStyle('tit', parent=S['h1'])), toc, PageBreak()] + f
    d.multiBuild(f, canvasmaker=Numerado)


# ================================================================== OR-GU-002 · AVIONES ==================================================================
def aviones(ruta):
    ns = 'immersive_aircraft'
    R = lambda n: Receta(receta(ns, n))  # noqa: E731
    with zipfile.ZipFile(os.path.join(MODS, AVIONES_JAR)) as z:
        mejoras = {n.split('/')[-1][:-5]: json.loads(z.read(n)) for n in z.namelist() if n.startswith('data/%s/aircraft_upgrades/' % ns) and n.endswith('.json')}

    def cuerpo():
        f = [P('1. Introducción', 'h1'),
             P('1.1 Objetivo', 'h2'),
             P('Este documento describe cómo fabricar, equipar y pilotar los vehículos aéreos del mod <b>Immersive Aircraft</b> en el servidor '
               '<b>Otero Realm Java Edition 2026</b>, partiendo de cero.'),
             P('1.2 Funcionamiento general', 'h2'),
             P('Todos los vehículos se arman con <b>cinco piezas</b>: casco, hélice, vela, caldera y motor. Primero se fabrican las piezas y después el vehículo, '
               'siempre en la mesa de trabajo normal. Los vehículos con motor necesitan <b>combustible</b> (carbón, madera o cualquier material que sirva en un horno).'),
             P('1.3 Procedimiento resumido', 'h2'),
             pasos(['Reúna los materiales del apartado 2.', 'Fabrique las piezas (apartado 3).', 'Fabrique el vehículo (apartado 4). Para empezar se recomienda el '
                    '<b>cuadricóptero</b> (fácil de manejar) o el <b>biplano</b> (rápido).', 'Colóquelo, cárguele combustible y vuele (apartado 5).']),
             Spacer(1, 6), leer_recetas(),

             P('2. Materiales necesarios', 'h1'),
             P('La tabla indica lo necesario para fabricar el primer <b>biplano</b> desde cero, incluidas las piezas intermedias.')]
        f += tabla(['Material', 'Cantidad', 'Uso'], [
            ['Lingotes de hierro', '21', '3 cascos (9), hélice (5), alto horno (5), 2 pistones (2)'],
            ['Lingotes de cobre', '7', 'Caldera'],
            ['Troncos (cualquier madera)', '20', '3 cascos (18) y tablones para los pistones (2)'],
            ['Piedra labrada (cobblestone)', '27', '2 hornos (16), 2 pistones (8), motor (3)'],
            ['Piedra lisa', '3', 'Alto horno (piedra fundida dos veces en el horno)'],
            ['Redstone', '2', '2 pistones']], [AN * .34, AN * .14, AN * .52])

        f += [P('3. Piezas', 'h1'),
              ficha_receta('3.1 Casco', 'Hull', R('hull'), ['6 troncos arriba y abajo y 3 lingotes de hierro en la fila central.', 'Se usa en casi todos los vehículos.']),
              ficha_receta('3.2 Hélice', 'Propeller', R('propeller'), ['5 lingotes de hierro en forma de S.', 'Cuadricóptero, biplano y girodino.']),
              ficha_receta('3.3 Vela', 'Sail', R('sail'), ['6 alfombras blancas y 3 cuerdas.', 'Dirigibles y girodino.']),
              ficha_receta('3.4 Caldera', 'Boiler', R('boiler'), ['7 lingotes de cobre alrededor y un <b>horno</b> en el centro inferior.', 'Solo sirve para fabricar el motor.']),
              ficha_receta('3.5 Motor', 'Engine', R('engine'), ['Fila inferior: piedra, <b>caldera</b>, piedra. Fila central: pistón, <b>alto horno</b>, pistón. Fila superior: piedra.',
                                                                '<b>Alto horno:</b> 5 hierro, 1 horno y 3 piedra lisa.', '<b>Pistón:</b> 3 tablones, 4 piedra labrada, 1 hierro y 1 redstone.'])]

        f += [P('4. Vehículos', 'h1'),
              P('Los vehículos se presentan de menor a mayor dificultad de fabricación.')]
        for n, (t, nj, rid, notas) in enumerate([
                ('Cuadricóptero', 'Quadrocopter', 'quadrocopter', ['4 hélices, 4 bambú y 1 motor.', 'Sube y baja en el sitio: no necesita pista.', 'Lento y de bajo consumo; adecuado para construir.']),
                ('Girodino', 'Gyrodyne', 'gyrodyne', ['2 velas, 2 cascos y 1 hélice.', '<b>No lleva motor ni combustible</b>: avanza a pedal (pulse <b>W</b> de forma repetida).', 'Útil al principio, cuando aún no se dispone de cobre.']),
                ('Biplano', 'Biplane', 'biplane', ['3 cascos, 1 motor y 1 hélice.', 'El más rápido. Despega en carrera, por lo que requiere una <b>pista larga y plana</b>.', '4 ranuras de mejora y 1 de arma.']),
                ('Dirigible', 'Airship', 'airship', ['6 velas, 2 cascos y 1 motor.', 'Lento, muy estable y fácil de manejar. Sube y baja en el sitio.']),
                ('Dirigible de carga', 'Cargo Airship', 'cargo_airship', ['Dirigible, 4 cofres y 1 casco.', 'Transporta un almacén completo. Lento y de alto consumo.']),
                ('Bamboo Hopper', 'Bamboo Hopper', 'bamboo_hopper', ['2 biplanos, 1 casco, 1 motor y 5 bloques de bambú.', '<b>Tres asientos</b> y flotadores para aterrizar en el agua.', '2 ranuras de arma y 4 de mejora.']),
                ('Buque de guerra', 'Warship', 'warship', ['Dirigible de carga, 2 velas, 3 cascos, 2 motores y engranajes industriales.', 'Tres veces más resistente, 2 armas y 6 mejoras. Muy lento.'])], 1):
            f.append(ficha_receta('4.%d %s' % (n, t), nj, R(rid), notas))

        f += [P('5. Puesta en marcha y vuelo', 'h1'),
              P('5.1 Colocar el vehículo y cargar combustible', 'h2'),
              pasos(['Con el vehículo en la mano, haga <b>clic derecho sobre el suelo</b>. Se necesita espacio libre alrededor.',
                     'Haga <b>clic derecho</b> sobre el vehículo para subir.',
                     'Ya sentado, pulse <b>E</b> para abrir el inventario del vehículo.',
                     'Coloque <b>combustible</b> en la ranura de la caldera: carbón, carbón vegetal, madera o cualquier material que sirva en un horno.',
                     'En el mismo inventario se colocan las <b>mejoras</b>, las <b>armas</b>, los <b>cohetes</b> de impulso y el estandarte o tinte decorativo.']),
              Spacer(1, 4),
              aviso('AVISO', 'Si aparece <i>¡No hay espacio suficiente!</i> o <i>¡Hay que montarlo en el suelo!</i>, busque un lugar abierto y plano y vuelva a colocarlo.'),
              P('5.2 Controles', 'h2'),
              KeepTogether([Teclas([('W', 'Adelante'), ('S', 'Atrás'), ('A  D', 'Girar'), ('Espacio', 'Subir / más motor'), ('Shift', 'Bajar / menos motor'),
                                    ('B', 'Impulso'), ('R', 'Bajarse')]), Spacer(1, 3), pie_figura('Teclas de los vehículos (configuración inicial).')])]
        f += tabla(['Tecla', 'Función'], [
            ['<b>W</b> / <b>S</b>', 'Adelante y atrás. En los aviones inclinan la nariz hacia abajo (W) o hacia arriba (S). En el girodino, W es el pedal.'],
            ['<b>A</b> / <b>D</b>', 'Girar a la izquierda o a la derecha.'],
            ['<b>Espacio</b> / <b>Shift</b>', 'Subir y bajar. En los aviones aumentan o reducen la potencia del motor.'],
            ['<b>Clic derecho</b>', 'Disparar el arma montada.'],
            ['<b>B</b>', 'Impulso con cohetes de fuegos artificiales, si hay cohetes en su ranura.'],
            ['<b>R</b>', 'Bajarse del vehículo.']], [AN * .25, AN * .75])
        f += [aviso('NOTA', 'Las teclas se consultan y modifican en <b>Opciones &gt; Controles &gt; Immersive Aircraft</b>.'),
              P('5.3 Despegue y aterrizaje', 'h2'),
              pasos(['<b>Biplano:</b> aumente la potencia con Espacio, avance en línea recta por la pista y levante la nariz con S hasta despegar.',
                     '<b>Dirigible y cuadricóptero:</b> suba con Espacio y avance con W.',
                     '<b>Aterrizaje:</b> reduzca la potencia con Shift y descienda despacio. Un impacto fuerte daña el vehículo.']),
              Spacer(1, 4),
              aviso('PRECAUCIÓN', 'Sin combustible el motor se apaga y el avión desciende planeando. Ante el aviso <i>¡Tienes poco combustible!</i>, recargue desde el '
                                  'inventario del vehículo. Se recomienda llevar combustible de reserva.')]

        textos = {'engineSpeed': 'potencia del motor', 'fuel': 'consumo de combustible', 'friction': 'rozamiento del aire', 'acceleration': 'velocidad de despegue',
                  'durability': 'resistencia', 'wind': 'efecto del viento', 'stabilizer': 'estabilidad'}
        filas = []
        for k, nombre, mat, extra in [
                ('sturdy_pipes', 'Tuberías resistentes<br/><font size="7.5" color="#586274">Sturdy Pipes</font>', '3 cobre y 2 hierro', ''),
                ('steel_boiler', 'Caldera de acero<br/><font size="7.5" color="#586274">Steel Boiler</font>', 'Caldera, 7 hierro y alto horno', ''),
                ('nether_engine', 'Motor de Nether<br/><font size="7.5" color="#586274">Nether Engine</font>', 'Motor, 1 netherita, 2 crema de magma, 2 varas de blaze y 3 ladrillos del Nether', ''),
                ('eco_engine', 'Motor ecológico<br/><font size="7.5" color="#586274">Eco Engine</font>', 'Motor, 2 bolas de slime, 2 oro y 3 ladrillos', ''),
                ('industrial_gears', 'Engranajes industriales<br/><font size="7.5" color="#586274">Industrial Gears</font>', '3 hierro, 3 cobre y palanca', ''),
                ('enhanced_propeller', 'Hélice mejorada<br/><font size="7.5" color="#586274">Enhanced Propeller</font>', 'Hélice y 4 cobre', ''),
                ('improved_landing_gear', 'Tren de aterrizaje mejorado<br/><font size="7.5" color="#586274">Improved Landing Gear</font>', '3 hierro y 4 carbón', ''),
                ('hull_reinforcement', 'Refuerzo del casco<br/><font size="7.5" color="#586274">Hull Reinforcement</font>', '3 cascos y 6 hierro', ''),
                ('gyroscope', 'Giroscopio<br/><font size="7.5" color="#586274">Gyroscope</font>', 'Brújula y 2 comparadores', ''),
                ('gyroscope_dials', 'Giroscopio avanzado<br/><font size="7.5" color="#586274">Gyroscope Dials</font>', 'Giroscopio, 3 relojes, bloque musical y palanca', ' Añade un tablero mecánico.'),
                ('gyroscope_hud', 'Giroscopio electrónico<br/><font size="7.5" color="#586274">Gyroscope HUD</font>', 'Giroscopio, oro, pepitas de oro, lámpara de redstone, panel de vidrio, bloque musical y palanca', ' Añade un tablero electrónico.')]:
            ef = ['%s%d %% %s' % ('+' if v > 0 else '−', round(abs(v) * 100), textos[a]) for a, v in mejoras[k].items() if a in textos]
            filas.append(['%s:%s' % (ns, k), '<b>%s</b>' % nombre, ', '.join(ef).capitalize() + '.' + extra, mat])
        f += [P('6. Mejoras', 'h1'), P('Las mejoras se colocan en las ranuras de mejora del inventario del vehículo. Sus efectos se suman.')]
        f += tabla_iconos(['', 'Mejora', 'Efecto', 'Materiales'], filas, [28, AN * .27, AN * .33, AN * .40 - 28])
        f += [aviso('NOTA', 'Las mejoras de motor aumentan la velocidad a cambio de más consumo; el <b>motor ecológico</b> hace lo contrario. '
                            'El <b>giroscopio</b> anula por completo el efecto del viento.'),
              P('7. Armas', 'h1'), P('Las armas se colocan en las ranuras de arma y se disparan con clic derecho.'),
              ficha_receta('7.1 Cañón giratorio', 'Rotary Cannon', R('rotary_cannon'), ['Dispensador, engranajes industriales y cobre.', 'Disparo rápido. Usa <b>pólvora</b>.']),
              ficha_receta('7.2 Bahía de bombas', 'Bomb Bay', R('bomb_bay'), ['1 TNT y 4 hierro.', 'Suelta TNT: causa mucho daño pero <b>no rompe bloques</b>.']),
              ficha_receta('7.3 Ballesta pesada', 'Heavy Crossbow', R('heavy_crossbow'), ['Ballesta, gancho de cuerda y un tronco.', 'Disparo potente. Usa <b>flechas</b>.']),
              ficha_receta('7.4 Telescopio', 'Telescope', R('telescope'), ['Catalejo y cobre.', 'Catalejo de mayor alcance para usar desde el vehículo.']),
              P('8. Solución de problemas', 'h1')]
        f += tabla(['Síntoma', 'Causa probable', 'Acción correctiva'], [
            ['El biplano no despega', 'Pista corta o potencia baja.', 'Aumente la potencia con Espacio y use una pista más larga y plana.'],
            ['El motor no arranca', 'No hay combustible en la caldera.', 'Pulse E sentado en el vehículo y coloque carbón o madera.'],
            ['<i>¡No hay espacio suficiente!</i>', 'Hay bloques alrededor.', 'Colóquelo en un lugar abierto.'],
            ['El viento desvía el vehículo', 'Efecto del viento.', 'Instale un <b>giroscopio</b>.'],
            ['El vehículo se rompe al aterrizar', 'Descenso demasiado rápido.', 'Reduzca la potencia y descienda despacio; instale un refuerzo del casco.']],
            [AN * .30, AN * .30, AN * .40])
        f += [P('Recetas y valores tomados del mod instalado en el servidor (Immersive Aircraft 1.5.0). Las texturas pertenecen a Mojang y a los autores del mod.', 'cap')]
        f += versiones('Edición inicial.')
        return f

    construir(ruta, 'OR-GU-002', 'Guía de aviones', 'Fabricación y pilotaje de vehículos aéreos (Immersive Aircraft)',
              [('Minecraft', 'Java Edition 1.20.1 con Fabric'), ('Mod', 'Immersive Aircraft 1.5.0')], cuerpo)


# ================================================================== OR-GU-003 · CORAZONES ==================================================================
def corazones(ruta):
    cfg = json.loads(config_txt('heart_crystals.json'))
    inicio, maximo, paso = cfg['starterLife'], cfg['maxLife'], cfg['lifeIncrement']
    n_cristales = (maximo - inicio) // paso
    ns = 'heart_crystals'
    r_frag, r_crist = receta(ns, 'dust_to_shard'), receta(ns, 'shard_to_crystal')
    n_polvo, n_frag = piezas(r_frag), piezas(r_crist)
    chica = all(len(r.get('pattern', [])) <= 2 and all(len(x) <= 2 for x in r.get('pattern', [])) for r in (r_frag, r_crist))
    sin_mesa = ['Cabe en la cuadrícula 2×2 del inventario: no hace falta mesa de trabajo.'] if chica else []
    por_cristal = 'medio corazón (1 punto de vida)' if paso == 1 else ('%g corazones' % (paso / 2) if paso != 2 else '1 corazón')

    def cuerpo():
        f = [P('1. Introducción', 'h1'),
             P('1.1 Objetivo', 'h2'),
             P('Este documento explica cómo aumentar la <b>vida máxima</b> del jugador con los cristales de corazón del mod <b>Heart Crystals</b>, '
               'cuál es el límite configurado en el servidor y dónde se obtienen.'),
             P('1.2 Funcionamiento', 'h2'),
             P('Cada <b>cristal de corazón</b> que se usa (clic derecho con el cristal en la mano) aumenta la vida máxima de forma <b>permanente</b>. '
               'La vida ganada <b>no se pierde al morir</b>.'),
             P('2. Valores del servidor', 'h1')]
        f += tabla(['Concepto', 'Valor'], [
            ['Vida inicial', '%d corazones' % (inicio // 2)],
            ['Aumento por cristal', por_cristal],
            ['Vida máxima', '<b>%d corazones</b>' % (maximo // 2)],
            ['Cristales necesarios para el máximo', '%d cristales (%d fragmentos)' % (n_cristales, n_cristales * n_frag)],
            ['Al morir', 'Se conserva toda la vida ganada.' if not cfg['resetOnDeath'] and not cfg['lifeLostOnDeath'] else 'Se pierde parte de la vida ganada.'],
            ['Al alcanzar el límite', 'El juego muestra <i>Heart limit reached</i>.']], [AN * .42, AN * .58])
        f += [KeepTogether([Corazones(inicio // 2, maximo // 2), Spacer(1, 4),
                            pie_figura('Vida inicial (rojo) y vida que se puede ganar con cristales (gris).')]),
              aviso('AVISO', 'Llegar al máximo requiere %d cristales. Es una meta de largo plazo: cada cristal se nota desde el primer uso.' % n_cristales),
              P('3. Obtención', 'h1'),
              P('3.1 Dónde aparecen los fragmentos', 'h2'),
              P('Los <b>fragmentos de cristal de corazón</b> aparecen en los cofres de las siguientes estructuras, de <b>0 a 4</b> por cofre.')]
        f += tabla(['Estructura', 'Ubicación'], [
            ['Mazmorras (cofres junto a un generador de monstruos)', 'Mundo normal, bajo tierra'],
            ['Minas abandonadas (vagonetas con cofre)', 'Mundo normal, bajo tierra'],
            ['Pirámides del desierto', 'Desiertos'], ['Templos de la jungla', 'Junglas'],
            ['Mansiones del bosque', 'Bosque oscuro, a gran distancia'], ['Tesoros enterrados', 'Playas, con mapa del tesoro'],
            ['Bastiones (tres tipos de cofre)', 'Nether'], ['Ciudades del End', 'End']], [AN * .55, AN * .45])
        f += [P('3.2 Recetas', 'h2'), leer_recetas(),
              ficha_receta('3.3 Fragmentos a partir de polvo', 'Heart Crystal Shard', Receta(r_frag),
                           ['%d polvos de cristal dan 1 fragmento.' % n_polvo, 'El polvo es poco común: casi siempre se obtiene directamente el fragmento.'] + sin_mesa),
              ficha_receta('3.4 Cristal a partir de fragmentos', 'Heart Crystal', Receta(r_crist),
                           ['%d fragmentos dan 1 cristal.' % n_frag, 'Para usarlo, haga clic derecho con el cristal en la mano.'] + sin_mesa),
              P('4. Recomendaciones', 'h1'),
              pasos(['Revise <b>todos</b> los cofres de minas abandonadas y mazmorras: son la fuente más frecuente.',
                     'En el Nether, los <b>bastiones</b> reúnen varios cofres en un mismo lugar.',
                     'Los fragmentos se pueden reunir entre varios jugadores: %d forman un cristal para quien lo vaya a usar.' % n_frag]),
              Spacer(1, 6),
              P('Valores tomados de la configuración del servidor y del mod Heart Crystals 1.0.0. Las texturas pertenecen a Mojang y al autor del mod.', 'cap')]
        f += versiones('Edición inicial.', CAMBIO_CORAZONES)
        return f

    global FECHA, VERSION
    VERSION, FECHA = CAMBIO_CORAZONES[0], CAMBIO_CORAZONES[1]
    try:
        construir(ruta, 'OR-GU-003', 'Guía de corazones de cristal', 'Aumento permanente de la vida máxima (Heart Crystals)',
                  [('Minecraft', 'Java Edition 1.20.1 con Fabric'), ('Mod', 'Heart Crystals 1.0.0'), ('Vida máxima', '%d corazones' % (maximo // 2))], cuerpo)
    finally:
        VERSION, FECHA = '1.0', FECHA_INICIAL


# ================================================================== OR-GU-004 · ACCESORIOS ==================================================================
# (id para el icono o None, nombre en el juego, efecto, obtención). Ids comprobados contra las etiquetas de ranura de los mods instalados.
CATALOGO = [
    ('Minecraft', 'Objetos normales que se pueden llevar puestos (Accessorify y Elytra Slot).', [
        ('minecraft:elytra', 'Élitros', 'Planear. En la ranura de capa dejan libre el peto.', 'Barcos de las ciudades del End.'),
        ('minecraft:totem_of_undying', 'Tótem de la inmortalidad', 'Evita la muerte una vez. Funciona desde la ranura de amuleto.', 'Evocadores (mansiones e invasiones).'),
        ('minecraft:clock', 'Reloj', 'Muestra la hora, el clima, la fase lunar y la estación.', 'Mesa: 4 oro y 1 redstone.'),
        ('minecraft:spyglass', 'Catalejo', 'Se usa con una tecla sin tenerlo en la mano.', 'Mesa: 2 cobre y 1 fragmento de amatista.'),
        ('minecraft:ender_chest', 'Cofre de ender', 'Se abre con una tecla desde cualquier lugar.', 'Mesa: 8 obsidiana y 1 ojo de ender.'),
        ('minecraft:shulker_box', 'Caja de shulker', 'Se lleva puesta y su contenido se usa con una tecla.', 'Mesa: 2 caparazones de shulker y 1 cofre.'),
        ('minecraft:arrow', 'Flechas', 'Ranura propia; el tipo de flecha se elige con una tecla.', 'Mesa o esqueletos.'),
    ]),
    ('Twilight Forest', 'Bosque Crepuscular.', [
        ('twilightforest:charm_of_life_1', 'Charm of Life I', 'Evita la muerte y deja algo de vida. Se consume.', 'Cofres del Bosque Crepuscular.'),
        ('twilightforest:charm_of_life_2', 'Charm of Life II', 'Evita la muerte y restaura toda la vida. Se consume.', 'Mesa: 4 Charm of Life I.'),
        ('twilightforest:charm_of_keeping_1', 'Charm of Keeping I', 'Al morir se conserva la armadura. Se consume.', 'Cofres del Bosque Crepuscular.'),
        ('twilightforest:charm_of_keeping_2', 'Charm of Keeping II', 'Al morir se conservan la armadura y la barra rápida.', 'Mesa: 4 Charm of Keeping I.'),
        ('twilightforest:charm_of_keeping_3', 'Charm of Keeping III', 'Al morir se conserva todo el inventario.', 'Mesa: 4 Charm of Keeping II.'),
        (None, 'Trofeos', 'Decorativos, en la cabeza: Naga, Lich, Minoshroom, Hydra, Knight Phantom, Ur-Ghast, Alpha Yeti, Snow Queen y Quest Ram.', 'Jefes del Bosque Crepuscular; el del Quest Ram, al completar su misión.'),
        (None, 'Firefly, Cicada y Moonworm', 'Decorativos, en la cabeza.', 'Se atrapan en el Bosque Crepuscular.'),
        (None, 'Calaveras con vela', 'Decorativas, en la cabeza (zombi, esqueleto, wither, creeper, piglin y jugador).', 'Colocar velas sobre una calavera.'),
    ]),
    ('Aether', 'Tienen ranuras propias en la pantalla de accesorios del Aether.', [
        ('aether:iron_gloves', 'Guantes de cuero, cota de malla, hierro, oro, diamante y netherita', 'Completan el conjunto de armadura del mismo material.', 'Mesa: 2 lingotes o 2 cuero. Netherita: mesa de herrería. Cota de malla: botín poco común.'),
        ('aether:zanite_gloves', 'Guantes de zanita y de gravitita', 'Completan su conjunto. Gravitita: saltos más altos con el conjunto completo.', 'Mesa con gemas de zanita o placas de gravitita.'),
        ('aether:neptune_gloves', 'Guantes Neptuno', 'Conjunto Neptuno: caminar bajo el agua.', 'Mazmorras de plata.'),
        ('aether:valkyrie_gloves', 'Guantes de Valquiria', 'Conjunto Valquiria: vuelo temporal.', 'Mazmorras de plata.'),
        ('aether:phoenix_gloves', 'Guantes de Fénix', 'Conjunto Fénix. Tras mucho tiempo en el agua se convierten en guantes de obsidiana.', 'Mazmorras doradas.'),
        ('aether:zanite_ring', 'Anillo y colgante de zanita', 'Minar más rápido. Se desgastan.', 'Mesa: 4 gemas de zanita.'),
        ('aether:ice_ring', 'Anillo y colgante de hielo', 'Congelan el agua y la lava al caminar sobre ellas.', 'Congelar un anillo o colgante en el congelador del Aether.'),
        ('aether:iron_ring', 'Anillos y colgantes de hierro y oro', 'Decorativos.', 'Mesa: 4 lingotes (anillo); cuerda y 1 lingote (colgante).'),
        ('aether:red_cape', 'Capas roja, azul, amarilla y blanca', 'Decorativas.', 'Mesa: 6 lanas del color.'),
        ('aether:agility_cape', 'Capa de agilidad', 'Subir bloques sin saltar.', 'Mazmorras de bronce y de plata.'),
        ('aether:swet_cape', 'Capa de Swet', 'Los Swets se vuelven amistosos y se pueden montar.', 'Mazmorras de bronce.'),
        ('aether:valkyrie_cape', 'Capa de Valquiria', 'Caída lenta.', 'Mazmorras de plata.'),
        ('aether:invisibility_cloak', 'Capa de invisibilidad', 'Invisibilidad total: los monstruos no ven al jugador.', 'Botín de mazmorras del Aether.'),
        ('aether:golden_feather', 'Pluma dorada', 'Caída lenta.', 'Mazmorras de plata.'),
        ('aether:iron_bubble', 'Burbuja de hierro', 'Respirar bajo el agua sin límite.', 'Botín común de mazmorras.'),
        ('aether:regeneration_stone', 'Piedra de regeneración', 'Regenera vida. Varias se suman.', 'Mazmorras de plata.'),
        ('aether:shield_of_repulsion', 'Escudo de repulsión', 'Devuelve los proyectiles a quien los lanzó, con el jugador quieto. Se desgasta.', 'Botín de mazmorras del Aether.'),
    ]),
    ('Botania', 'Magia de flores. La mayoría usa maná de Botania.', [
        ('botania:travel_belt', 'Cinto de transeúnte y Cinto del trotamundos', 'Más velocidad y subir bloques sin saltar; el segundo, en mayor medida.', 'Mesa con runas de Botania.'),
        ('botania:speed_up_belt', "Planestrider's Sash", 'La velocidad aumenta mientras se corre.', 'Mesa con runas de Botania.'),
        ('botania:knockback_belt', 'Faja tectónica', 'Anula el retroceso de los golpes.', 'Mesa con runas de Botania.'),
        ('botania:cloud_pendant', 'Cirrus Amulet y Nimbus Amulet', 'Doble salto en el aire; el Nimbus, triple.', 'Mesa con runas de Botania.'),
        ('botania:lava_pendant', 'Colgante piroclástico y colgante carmesí', 'Inmunidad al fuego; el carmesí, también a la lava.', 'Mesa con runas de Botania.'),
        ('botania:ice_pendant', 'Colgante de copo de nieve', 'Congela el agua al caminar sobre ella.', 'Mesa con runas de Botania.'),
        ('botania:blood_pendant', 'Colgante de sangre corrupta', 'Aplica sin interrupción el efecto de una poción de Botania, con maná.', 'Mesa con runas de Botania.'),
        ('botania:third_eye', 'Third Eye', 'Resalta a los monstruos cercanos, incluso a través de paredes.', 'Mesa con runas de Botania.'),
        ('botania:diva_charm', 'Amuleto de la diva', 'Al golpear, a veces los monstruos se atacan entre sí.', 'Mesa con materiales de Botania.'),
        ('botania:goddess_charm', "Benevolent Goddess' Charm", 'Las explosiones cercanas no destruyen bloques. Usa maná.', 'Mesa con materiales de Botania.'),
        ('botania:magnet_ring', 'Anillo de magnetización y gran anillo', 'Atrae los objetos del suelo.', 'Mesa con materiales de Botania.'),
        ('botania:mining_ring', 'Anillo del manto', 'Minar más rápido, con maná.', 'Mesa con materiales de Botania.'),
        ('botania:reach_ring', 'Anillo de alcance lejano', 'Mayor alcance para colocar y romper bloques.', 'Mesa con materiales de Botania.'),
        ('botania:water_ring', 'Anillo de cordado', 'Respirar, ver y nadar mejor bajo el agua.', 'Mesa con materiales de Botania.'),
        ('botania:swap_ring', 'Anillo de corrección', 'Cambia automáticamente a la herramienta adecuada.', 'Mesa con materiales de Botania.'),
        ('botania:dodge_ring', 'Ring of Dexterous Motion', 'Esquivar con doble pulsación lateral.', 'Mesa con materiales de Botania.'),
        ('botania:aura_ring', 'Sortija de aura y sortija superior', 'Genera maná de forma gradual.', 'Mesa con materiales de Botania.'),
        ('botania:mana_ring', 'Sortija de maná y sortija superior', 'Almacena maná para las herramientas.', 'Mesa con materiales de Botania.'),
        ('botania:pixie_ring', 'Anillo de la Gran Hada', 'Con armadura de elementium aparecen más hadas que atacan.', 'Mesa con materiales de Botania.'),
        ('botania:holy_cloak', 'Manto de la Virtud, Manto del Pecado y Cloak of Balance', 'A veces anulan un golpe; además curan, dañan o queman a los enemigos.', 'Mesa con materiales de Botania.'),
        ('botania:invisibility_cloak', 'Invisibility Cloak', 'Invisibilidad, con maná.', 'Mesa con materiales de Botania.'),
        ('botania:flight_tiara', 'Tiara de los Flügel', 'Vuelo como en modo creativo, con maná.', 'Mesa con materiales avanzados de Botania.'),
        ('botania:monocle', 'Monóculo de manavidente', 'Muestra el maná de los bloques de Botania.', 'Mesa con materiales de Botania.'),
        ('botania:itemfinder', 'El Espectador', 'Resalta los bloques y objetos iguales al que se tiene en la mano.', 'Mesa con materiales de Botania.'),
        ('botania:tiny_planet', 'Planeta diminuto', 'Hace orbitar las ráfagas de maná alrededor del jugador.', 'Mesa con materiales de Botania.'),
        ('botania:odin_ring', 'Anillos de Odín, Thor y Loki', 'Odín: vida extra y protección contra fuego y ahogamiento. Thor y Loki: potencian herramientas de Botania.', 'Recompensa del Guardián de Gaia.'),
        ('botania:cosmetic_cat_ears', '33 accesorios cosméticos', 'Orejas de gato, gafas, máscaras, cuernos y otros. Solo decorativos.', 'Mesa con pétalos de Botania.'),
    ]),
    ('Otros mods', 'Accesorios útiles para cualquier jugador.', [
        ('supplementaries:quiver', 'Carcaj', 'Guarda varias pilas de flechas en la ranura de cinturón.', 'Lo llevan algunos esqueletos; cofres de mazmorras y mansiones.'),
        ('supplementaries:key', 'Llave y Heavy Key', 'Abren cajas fuertes y puertas cerradas con llave.', 'Mesa: 1 oro y 2 pepitas. Heavy Key: llave y chatarra de netherita.'),
        ('xp_storage_trinkets:xp_saver', 'XP Saver', 'Al morir guarda la mitad de la experiencia en un libro de experiencia del inventario. Se consume.', 'Mesa: 3 cuerdas y lapislázuli cristalizado.'),
        ('xp_storage_trinkets:xp_conduit', 'XP Conduit', 'Envía la experiencia recogida a un libro de experiencia del inventario.', 'Mesa: 3 cobre y lapislázuli cristalizado.'),
        ('voidtotem:totem_of_void_undying', 'Totem of Void Undying', 'Evita la muerte por caída al vacío.', 'Mesa: tótem, 2 ojos de ender, 2 frutas coral y 2 lapislázuli.'),
        ('fwaystones:void_totem', 'Void Totem', 'Al morir, lleva al waystone vinculado.', 'Mesa: tótem y Local Void.'),
        ('friendsandfoes:totem_of_freezing', 'Tótem de Congelación', 'Al evitar la muerte, congela a los enemigos cercanos.', 'Lo suelta el Iceologer.'),
        ('friendsandfoes:totem_of_illusion', 'Tótem de Ilusión', 'Al evitar la muerte, crea copias del jugador que confunden a los enemigos.', 'Lo suelta el Ilusionista.'),
        ('frostiful:frostology_cloak', 'Cloak of Frostology', 'Inmunidad al frío del invierno.', 'Lo suelta el Frostologer.'),
        ('the_bumblezone:flower_headwear', 'Tocado de Flores', 'Las abejas lo confunden con una flor; evita la ira en los laberintos de abejas.', 'Mesa: casco de cuero y 8 flores.'),
        ('toms_storage:ts.adv_wireless_terminal', 'Advanced Wireless Terminal', "Abre el almacén de Tom's Storage a distancia con una tecla.", 'Mesa de herrería: terminal inalámbrica y netherita.'),
        ('betterend:elytra_armored', 'Elytra Blindada y Elytra de Cristalite', 'Élitros con protección.', 'BetterEnd: mesa de herrería con aeternium; infusión.'),
        ('winterly:red_scarf', 'Bufandas y gorros de Santa', 'Decorativos (5 bufandas y 2 gorros).', 'Mesa: lana de colores.'),
        ('hybrid-aquatic:eel_scarf', 'Accesorios acuáticos', 'Eel Scarf, Manglerfish Fin y Lure, Moon Jellyfish Hat y peluches de tiburón. Decorativos.', 'Los sueltan criaturas marinas.'),
    ]),
]


def accesorios(ruta):
    mythic = config_txt('mythic-charms-config.json5')
    simples = re.findall(r'"Charm(?!Combination)\w+Enabled":\s*(true|false)', mythic)  # los combos dependen de los simples
    charms_apagados = bool(simples) and 'true' not in simples
    total = sum(len(x[2]) for x in CATALOGO)

    def cuerpo():
        f = [P('1. Introducción', 'h1'),
             P('1.1 Objetivo', 'h2'),
             P('Este documento explica cómo equipar los <b>accesorios</b> en el servidor <b>Otero Realm Java Edition 2026</b> y reúne en un catálogo '
               'todos los accesorios instalados, con su efecto y su forma de obtención.'),
             P('1.2 Qué es un accesorio', 'h2'),
             P('Es un objeto que se lleva puesto en una ranura adicional a la armadura: anillos, collares, capas, cinturones, amuletos y adornos. '
               'Su efecto se mantiene mientras está equipado, sin ocupar la armadura ni la mano.'),
             P('2. Cómo equipar un accesorio', 'h1'),
             P('2.1 Forma rápida', 'h2'),
             pasos(['Tome el accesorio en la mano.', 'Haga <b>clic derecho sin agacharse</b>. El accesorio se coloca solo en su ranura.']),
             P('2.2 Forma manual', 'h2'),
             pasos(['Abra el inventario con <b>E</b>.', 'Pulse el <b>botón pequeño junto al personaje</b>. Se abre la pantalla de accesorios.',
                    'Arrastre el accesorio a su ranura. Para quitarlo, sáquelo de la misma ranura.']),
             Spacer(1, 4),
             aviso('PRECAUCIÓN', 'Los accesorios <b>se pierden al morir</b> como el resto del inventario, salvo que se lleve un <b>Charm of Keeping III</b> (apartado 4.2).'),
             P('3. Ranuras', 'h1'),
             P('Cada accesorio solo entra en la ranura que le corresponde.')]
        f += tabla(['Ranura', 'Accesorios que admite'], [
            ['Cabeza', 'Sombreros y adornos de cara: cosméticos, trofeos, monóculo, tiara.'],
            ['Cuello', 'Collares y colgantes.'],
            ['Espalda', 'Capas y élitros.'],
            ['Manos', 'Dos anillos.'],
            ['Cintura', 'Cinturón, llave y carcaj.'],
            ['Amuleto', 'Tótems.'],
            ['Aether', 'Ranuras propias: guantes, dos anillos, colgante, capa, escudo y dos de uso variado.'],
            ['Objetos normales', 'Reloj, catalejo, cofre de ender, caja de shulker y flechas tienen ranura propia.']], [AN * .25, AN * .75])
        if charms_apagados:
            f.append(aviso('AVISO', 'Los <b>42 amuletos de Mythic Charms</b> (Fragile Charm, Unbreakable Charm y Anillo de Resonancia) están <b>desactivados en el servidor</b>: '
                                    'se pueden equipar, pero no producen ningún efecto.'))
        f += [P('4. Catálogo', 'h1'),
              P('El catálogo reúne los %d grupos de accesorios instalados, ordenados por mod. Cuando varios objetos tienen el mismo efecto, comparten fila. '
                'Los nombres son los que aparecen en el juego.' % total)]
        for n, (mod, desc, filas) in enumerate(CATALOGO, 1):
            f += [P('4.%d %s' % (n, mod), 'h2'), P(desc, 'tab'), Spacer(1, 4)]
            f += tabla_iconos(['', 'Accesorio', 'Efecto', 'Obtención'], [list(x) for x in filas], [28, AN * .29, AN * .37, AN * .34 - 28])
        f += [P('5. Solución de problemas', 'h1')]
        f += tabla(['Síntoma', 'Causa probable', 'Acción correctiva'], [
            ['El accesorio no se coloca con clic derecho', 'El jugador está agachado, o la ranura está ocupada.', 'Use la forma manual (apartado 2.2).'],
            ['No se encuentra la ranura', 'Es una ranura del Aether o de un objeto normal.', 'Revise la tabla del apartado 3.'],
            ['Un amuleto de Mythic Charms no hace nada', 'Están desactivados en el servidor.', 'Ninguna; es el comportamiento esperado.'],
            ['Se perdieron los accesorios al morir', 'Se sueltan como el resto del inventario.', 'Recójalos en el lugar de la muerte o use un Charm of Keeping III.']],
            [AN * .32, AN * .32, AN * .36])
        f += [P('Lista tomada de las ranuras de accesorio de los mods instalados en el servidor (Accessories, Trinkets, Accessorify y cada mod). '
                'Las texturas pertenecen a Mojang y a los autores de cada mod.', 'cap')]
        f += versiones('Edición inicial.')
        return f

    construir(ruta, 'OR-GU-004', 'Guía de accesorios', 'Equipamiento y catálogo de accesorios del servidor',
              [('Minecraft', 'Java Edition 1.20.1 con Fabric'), ('Sistemas', 'Accessories, Trinkets y Accessorify')], cuerpo)


if __name__ == '__main__':
    indexar()
    for nombre, fn in (('GUIA-AVIONES.pdf', aviones), ('GUIA-CORAZONES.pdf', corazones), ('GUIA-ACCESORIOS.pdf', accesorios)):
        for carpeta in ('docs', 'cliente'):
            destino = os.path.join(RAIZ, carpeta, nombre)
            fn(destino); print('ok', destino)
