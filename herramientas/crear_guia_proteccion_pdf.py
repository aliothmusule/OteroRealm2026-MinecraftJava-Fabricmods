#!/usr/bin/env python3
"""Genera la guia ilustrada de proteccion (terreno, grupo, cofres y puertas) para jugadores nuevos.
Salida: docs/GUIA-PROTECCION.pdf y cliente/GUIA-PROTECCION.pdf.

Recetas: tomadas de los .jar instalados (Security 0.1.7, Open Parties and Claims 0.25.8), no de memoria.
Texturas: las de los mods salen de sus .jar; las de Minecraft se descargan una vez a herramientas/.cache/texturas
(no se versionan). Carpeta de mods: variable OTERO_MODS o servidor/mods."""
import io
import json
import os
import sys
import urllib.request
import zipfile

from PIL import Image
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crear_guia_mods_pdf import (DARK, DARK2, DIRT, DIRT2, DIRT3, GOLD, GRASS, GRASS2, GRASS3, INK, LAPIS, MUTE, PANEL, RED, STONE, STONE2, STONE3,  # noqa: E402
                                 S, Banner, Numerado, P, baldosas, ficha, icono, lista, panel_mc, pixel_text, pixel_w)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = letter
MX = 44
CACHE = os.path.join(RAIZ, 'herramientas', '.cache', 'texturas')
URL_MC = 'https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/1.20.1/assets/minecraft/textures/'
SECURITY = 'security-1.20.1-0.1.7.jar'
SLOT, SLOT_HI, SLOT_LO = HexColor('#8b8b8b'), HexColor('#ffffff'), HexColor('#373737')
VERDE_OK = HexColor('#2f7d1f')


# ------------------------------------------------------------------ texturas ------------------------------------------------------------------
def _dir_mods():
    for d in (os.environ.get('OTERO_MODS'), os.path.join(RAIZ, 'servidor', 'mods'),
              os.path.join(os.path.dirname(RAIZ), 'OteroRealm2026-MinecraftJava-Fabricmods', 'servidor', 'mods')):
        if d and os.path.isfile(os.path.join(d, SECURITY)):
            return d
    sys.exit('No se encontró %s. Definir OTERO_MODS con la carpeta de mods del servidor.' % SECURITY)


MODS = _dir_mods()


def _mc(ruta):
    destino = os.path.join(CACHE, ruta.replace('/', '_'))
    if not os.path.isfile(destino):
        os.makedirs(CACHE, exist_ok=True)
        with urllib.request.urlopen(URL_MC + ruta, timeout=30) as r, open(destino, 'wb') as f:
            f.write(r.read())
    return Image.open(destino).convert('RGBA')


def _jar(jar, ruta):
    with zipfile.ZipFile(os.path.join(MODS, jar)) as z:
        return Image.open(io.BytesIO(z.read(ruta))).convert('RGBA')


def receta_jar(nombre):
    with zipfile.ZipFile(os.path.join(MODS, SECURITY)) as z:
        return json.loads(z.read('data/security/recipes/%s.json' % nombre))


def _lienzo(img, ox, oy):
    o = Image.new('RGBA', (16, 16)); o.alpha_composite(img, (ox, oy)); return o


def _con_borde(img, ox, oy):
    """Pieza pequena (boton, placa) con contorno oscuro para que se distinga sobre la ranura gris."""
    o = Image.new('RGBA', (16, 16)); w, h = img.size
    o.paste((40, 40, 40, 255), (ox - 1, oy - 1, ox + w + 1, oy + h + 1)); o.alpha_composite(img, (ox, oy)); return o


def _cofre(base):
    """Cara frontal de un cofre a partir de la textura de entidad (64x64)."""
    o = Image.new('RGBA', (16, 16))
    o.alpha_composite(base.crop((14, 14, 28, 19)), (1, 2)); o.alpha_composite(base.crop((14, 33, 28, 43)), (1, 7))
    o.alpha_composite(base.crop((1, 1, 3, 5)), (7, 5)); return o


def _sec(n):
    return _jar(SECURITY, 'assets/security/textures/%s.png' % n)


def cargar_iconos():
    piedra, hierro = _mc('block/stone.png'), _mc('block/iron_block.png')
    boton = _con_borde(piedra.crop((4, 5, 12, 11)), 4, 5)
    placa = _con_borde(hierro.crop((1, 6, 15, 10)), 1, 10)
    retinal = _sec('block/reinforced_retinal_chest')
    cofre_ret = retinal.crop((0, 0, 16, 16)).copy(); cofre_ret.alpha_composite(retinal.crop((0, 16, 6, 21)), (5, 5))
    escaner = piedra.copy(); escaner.alpha_composite(retinal.crop((0, 16, 6, 21)), (5, 5))
    return {
        'escaner': escaner,
        'hierro': _mc('item/iron_ingot.png'), 'oro': _mc('item/gold_ingot.png'), 'redstone': _mc('item/redstone.png'),
        'puerta_hierro': _mc('item/iron_door.png'), 'tijeras': _mc('item/shears.png'), 'ojo_ender': _mc('item/ender_eye.png'),
        'mapa': _mc('item/filled_map.png'), 'mesa': _mc('block/crafting_table_front.png'), 'piedra': piedra,
        'boton': boton, 'placa': placa, 'cofre': _cofre(_mc('entity/chest/normal.png')),
        'panel': _sec('block/key_panel'), 'teclado': _sec('block/keypad').crop((32, 0, 48, 16)),
        'marco': _sec('block/keypad').crop((0, 0, 16, 16)), 'cofre_teclado': _sec('block/reinforced_keypad_chest').crop((0, 0, 16, 16)),
        'cofre_reforzado': _sec('block/reinforced_chest').crop((16, 0, 32, 16)), 'cofre_retinal': cofre_ret,
        'puerta_ref': _sec('item/reinforced_door'), 'removedor': _sec('item/block_remover'),
    }


ICO = {}
ITEM = {  # id de Minecraft/mod -> icono
    'minecraft:iron_ingot': 'hierro', 'minecraft:gold_ingot': 'oro', 'minecraft:redstone': 'redstone', 'minecraft:iron_door': 'puerta_hierro',
    'minecraft:shears': 'tijeras', 'minecraft:chest': 'cofre', 'minecraft:stone_button': 'boton', 'minecraft:heavy_weighted_pressure_plate': 'placa',
    'minecraft:stone': 'piedra', 'security:key_panel': 'panel', 'security:keypad_frame': 'marco', 'security:keypad': 'teclado',
    'security:reinforced_keypad_chest': 'cofre_teclado', 'security:reinforced_chest': 'cofre_reforzado', 'security:reinforced_door': 'puerta_ref',
    'security:block_remover': 'removedor', 'security:reinforced_retinal_chest': 'cofre_retinal', 'security:retinal_scanner': 'escaner',
}


def dibujar_ico(c, nombre, x, y, lado):
    img = ICO[nombre].resize((64, 64), Image.NEAREST)
    c.drawImage(ImageReader(img), x, y, lado, lado, mask='auto')


# ------------------------------------------------------------------ figuras ------------------------------------------------------------------
def slot(c, x, y, s):
    c.setFillColor(SLOT_LO); c.rect(x, y, s, s, fill=1, stroke=0)
    c.setFillColor(SLOT_HI); c.rect(x + 1.6, y, s - 1.6, s - 1.6, fill=1, stroke=0)
    c.setFillColor(SLOT); c.rect(x + 1.6, y + 1.6, s - 3.2, s - 3.2, fill=1, stroke=0)


class Receta(Flowable):
    """Mesa de trabajo: cuadricula 3x3, flecha y resultado. Lee la receta del .jar de Security o recibe una a mano."""
    S = 30

    def __init__(self, nombre=None, manual=None):
        super().__init__()
        r = manual or receta_jar(nombre)
        self.celdas = [[None] * 3 for _ in range(3)]
        if r['type'].endswith('shaped'):
            for i, fila in enumerate(r['pattern']):
                for j, ch in enumerate(fila):
                    if ch != ' ':
                        self.celdas[i][j] = ITEM[r['key'][ch]['item']]
            self.forma = True
        else:
            for k, ing in enumerate(r['ingredients']):
                self.celdas[k // 3][k % 3] = ITEM[ing['item']]
            self.forma = False
        self.res = ITEM[r['result']['item']]; self.n = r['result'].get('count', 1)
        self.w, self.h = 3 * self.S + 104 + 12, 3 * self.S + 16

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
                    dibujar_ico(c, self.celdas[i][j], x + 4, y + 4, s - 8)
        ax = x0 + 3 * s + 12; ay = y0 + 1.5 * s
        c.setFillColor(HexColor('#8b8b8b'))
        c.rect(ax, ay - 4, 22, 8, fill=1, stroke=0)
        p = c.beginPath(); p.moveTo(ax + 20, ay - 11); p.lineTo(ax + 34, ay); p.lineTo(ax + 20, ay + 11); p.close(); c.drawPath(p, fill=1, stroke=0)
        rx, ry, rs = ax + 44, ay - 22, 44
        slot(c, rx, ry, rs); dibujar_ico(c, self.res, rx + 6, ry + 6, rs - 12)
        if self.n > 1:
            c.setFillColor(DARK); c.setFont('Helvetica-Bold', 12); c.drawRightString(rx + rs - 2, ry + 3, str(self.n))
            c.setFillColor(white); c.drawRightString(rx + rs - 3, ry + 4, str(self.n))
        if not self.forma:
            c.setFillColor(DARK); c.setFont('Helvetica-Oblique', 7.5); c.drawCentredString(ax + 17, ay + 24, 'en cualquier'); c.drawCentredString(ax + 17, ay + 16, 'orden')


class Tecla(Flowable):
    """Tecla de teclado con su texto."""

    def __init__(self, txt, ancho=34):
        super().__init__(); self.t, self.w, self.h = txt, ancho, 34

    def wrap(self, aw, ah):
        return self.w, self.h

    def draw(self):
        c = self.canv
        c.setFillColor(HexColor('#555555')); c.roundRect(0, 0, self.w, self.h, 5, fill=1, stroke=0)
        c.setFillColor(HexColor('#f2f2f2')); c.roundRect(2, 5, self.w - 4, self.h - 7, 4, fill=1, stroke=0)
        c.setFillColor(DARK); c.setFont('Helvetica-Bold', 15 if len(self.t) < 3 else 9); c.drawCentredString(self.w / 2, 13, self.t)


class Ico(Flowable):
    def __init__(self, nombre, lado=40):
        super().__init__(); self.n, self.lado = nombre, lado

    def wrap(self, aw, ah):
        return self.lado + 8, self.lado + 8

    def draw(self):
        panel_mc(self.canv, 0, 0, self.lado + 8, self.lado + 8, PANEL); dibujar_ico(self.canv, self.n, 4, 4, self.lado)


class Chunks(Flowable):
    """Vista de mapa: cuadricula de chunks, base reclamada y jugador."""

    def __init__(self, w=190, h=150):
        super().__init__(); self.w, self.h = w, h

    def wrap(self, aw, ah):
        return self.w, self.h

    def draw(self):
        c = self.canv; n = 16; cols, filas = int(self.w // n), int(self.h // n)
        baldosas(c, 0, 0, cols * n, filas * n, [GRASS, GRASS2, GRASS3], 8, seed=4)
        c.setFillColor(HexColor('#2a5fd0')); c.setFillAlpha(.45)
        for i, j in ((4, 3), (5, 3), (6, 3), (4, 4), (5, 4), (6, 4), (5, 5)):
            c.rect(i * n, j * n, n, n, fill=1, stroke=0)
        c.setFillAlpha(1); c.setStrokeColor(HexColor('#123a8a')); c.setLineWidth(1.6)
        c.rect(4 * n, 3 * n, 3 * n, 2 * n, fill=0, stroke=1); c.rect(5 * n, 5 * n, n, n, fill=0, stroke=1)
        c.setStrokeColor(HexColor('#000000')); c.setStrokeAlpha(.25); c.setLineWidth(.5)
        for i in range(cols + 1):
            c.line(i * n, 0, i * n, filas * n)
        for j in range(filas + 1):
            c.line(0, j * n, cols * n, j * n)
        c.setStrokeAlpha(1)
        c.setFillColor(white); p = c.beginPath(); cx, cy = 5.5 * n, 4.5 * n
        p.moveTo(cx, cy + 6); p.lineTo(cx - 4.5, cy - 5); p.lineTo(cx, cy - 2); p.lineTo(cx + 4.5, cy - 5); p.close(); c.drawPath(p, fill=1, stroke=0)
        c.setStrokeColor(DARK); c.setLineWidth(2); c.rect(0, 0, cols * n, filas * n, fill=0, stroke=1)
        c.setFillColor(DARK); c.rect(2, 2, 92, 13, fill=1, stroke=0)
        c.setFillColor(white); c.setFont('Helvetica-Bold', 7.5); c.drawString(6, 5.5, '1 cuadro = 1 chunk (16×16)')


# ------------------------------------------------------------------ bloques de texto ------------------------------------------------------------------
def pasos(items):
    filas = [[Paragraph('<b>%d</b>' % (i + 1), S['th']), Paragraph(t, S['p'])] for i, t in enumerate(items)]
    t = Table(filas, colWidths=[20, None])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (0, -1), GRASS2), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                           ('LINEBELOW', (0, 0), (-1, -2), .4, HexColor('#d8d0bd')), ('BOX', (0, 0), (-1, -1), 1.2, DARK),
                           ('BACKGROUND', (1, 0), (1, -1), HexColor('#fbf6ea')), ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
    return t


def lado_a_lado(izq, der, ancho_izq):
    t = Table([[izq, der]], colWidths=[ancho_izq, W - 2 * MX - ancho_izq])
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (0, -1), 12)]))
    return t


def tarjeta_receta(titulo, nombre_juego, receta, notas):
    """Titulo + nombre en el juego + receta + notas (lista)."""
    cab = Paragraph('<b>%s</b>  <font color="#555555" size="8.5">· en el juego: <i>%s</i></font>' % (titulo, nombre_juego), S['p'])
    der = [Paragraph(n, S['li'], bulletText='■') for n in notas]
    return KeepTogether([cab, Spacer(1, 2), lado_a_lado(receta, der, receta.w + 4), Spacer(1, 10)])


def comando(txt):
    t = Table([[Paragraph('<font face="Courier-Bold" color="#0b5d44">%s</font>' % txt, S['p'])]], colWidths=[W - 2 * MX])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), HexColor('#eef3ea')), ('BOX', (0, 0), (-1, -1), .8, HexColor('#9fb79a')),
                           ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))
    return t


# ------------------------------------------------------------------ documento ------------------------------------------------------------------
class Pie(Numerado):
    def pie(self, total):
        n = self._pageNumber
        if n == 1:
            return
        baldosas(self, 0, 0, W, 26, [STONE, STONE2, STONE3], 7, seed=3)
        self.setFillColor(DARK); self.rect(0, 26, W, 2, fill=1, stroke=0)
        self.setFillColor(white); self.setFont('Helvetica-Bold', 8.5)
        self.drawString(MX, 9, 'OTERO REALM  ·  Guía de protección')
        self.drawRightString(W - MX, 9, 'Página %d de %d' % (n, total))
        baldosas(self, 0, H - 12, W, 12, [GRASS, GRASS2, GRASS3], 6, seed=n)
        self.setFillColor(DARK); self.rect(0, H - 14, W, 2, fill=1, stroke=0)


def portada(c, doc):
    baldosas(c, 0, 0, W, H, [DIRT, DIRT2, DIRT3], 14, seed=11)
    baldosas(c, 0, H - 110, W, 110, [GRASS, GRASS2, GRASS3], 14, seed=12)
    c.setFillColor(DARK); c.rect(0, H - 114, W, 4, fill=1, stroke=0)
    for txt, y, col in (('PROTEGE', H - 250, GOLD), ('TU BASE', H - 335, white)):
        pixel_text(c, (W - pixel_w(txt, 10)) / 2, y, txt, 10, col, DARK)
    panel_mc(c, 70, H - 430, W - 140, 56, PANEL)
    c.setFillColor(DARK); c.setFont('Helvetica-Bold', 15); c.drawCentredString(W / 2, H - 402, 'Terreno, grupo, cofres y puertas')
    c.setFont('Helvetica', 10); c.setFillColor(MUTE); c.drawCentredString(W / 2, H - 418, 'Otero Realm  ·  Minecraft Java 1.20.1  ·  Para jugadores nuevos')
    datos = [('mapa', 'Terreno', 'nadie más rompe ni abre'), ('cofre_teclado', 'Cofre', 'con código'), ('puerta_ref', 'Puerta', 'con código'),
             ('removedor', 'Removedor', 'para quitar lo tuyo')]
    ancho, sep = 112, 14; x = (W - (4 * ancho + 3 * sep)) / 2; y = 150
    for ico, tit, sub in datos:
        panel_mc(c, x, y, ancho, 96, PANEL); dibujar_ico(c, ico, x + ancho / 2 - 18, y + 46, 36)
        c.setFillColor(DARK); c.setFont('Helvetica-Bold', 12); c.drawCentredString(x + ancho / 2, y + 28, tit)
        c.setFont('Helvetica', 8.5); c.setFillColor(MUTE); c.drawCentredString(x + ancho / 2, y + 14, sub)
        x += ancho + sep
    baldosas(c, 0, 0, W, 26, [STONE, STONE2, STONE3], 7, seed=5)
    c.setFillColor(white); c.setFont('Helvetica', 8); c.drawCentredString(W / 2, 9, 'Documento de uso privado entre amigos. Sin datos personales.')


def construir(ruta):
    doc = BaseDocTemplate(ruta, pagesize=letter, leftMargin=MX, rightMargin=MX, topMargin=40, bottomMargin=44,
                          title='Otero Realm - Guía de protección', author='Otero Realm', subject='Proteger terreno, cofres y puertas')
    fr_c = Frame(0, 0, W, H, id='c0', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    fr = Frame(MX, 44, W - 2 * MX, H - 40 - 44, id='f', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id='portada', frames=[fr_c], onPage=portada, autoNextPageTemplate='cuerpo'), PageTemplate(id='cuerpo', frames=[fr])])
    st = [Spacer(1, 1), PageBreak()]
    AN = W - 2 * MX

    # ---- resumen ----
    st += [Banner('LO BASICO', 'Tres pasos, en este orden', 'libro', LAPIS), Spacer(1, 8)]
    filas = [[P('Paso', 'th'), P('Qué protege', 'th'), P('Qué se necesita', 'th')],
             [P('<b>1. Reclamar el terreno</b>', 'celn'), P('Todo lo que hay dentro: bloques, cofres, puertas, animales. También contra explosiones y fuego.', 'cel'), P('Nada. Solo una tecla.', 'cel')],
             [P('<b>2. Formar grupo</b>', 'celn'), P('Deja entrar a los amigos del grupo a tu terreno.', 'cel'), P('Un comando.', 'cel')],
             [P('<b>3. Cofre y puerta con código</b>', 'celn'), P('Lo de dentro de tu base, también frente a tu propio grupo.', 'cel'), P('Hierro, redstone y botones de piedra.', 'cel')]]
    t = Table(filas, colWidths=[150, AN - 150 - 140, 140])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), DARK2), ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, HexColor('#ecf3e4')]), ('BOX', (0, 0), (-1, -1), 1.2, DARK),
                           ('LINEBELOW', (0, 0), (-1, -1), .4, HexColor('#c9c9c9')), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
    st += [t, Spacer(1, 10)]
    st.append(ficha('CÓMO LEER LAS RECETAS', DARK2, lista([
        'Abrir la <b>mesa de trabajo</b> con clic derecho y colocar los objetos como en el dibujo.',
        'Los objetos de los mods aparecen <b>en inglés</b> dentro del juego. Junto a cada receta va su nombre tal como se ve.',
        'Si falta una receta: abrir el inventario con <b>E</b>, buscar el objeto en la lista de la derecha (REI) y hacer clic sobre él.'])))
    st += [Spacer(1, 8), ficha('ANTES DE EMPEZAR', RED, lista([
        'Reclamar el terreno <b>el primer día</b>, antes de guardar cosas.',
        'Fuera del terreno reclamado <b>nada está protegido</b>.',
        'Ante cualquier duda o problema, avisar a un administrador.']))]
    st.append(PageBreak())

    # ---- terreno ----
    st += [Banner('1. RECLAMAR TERRENO', 'Open Parties and Claims', 'hierba', GRASS2), Spacer(1, 8)]
    st.append(P('El mundo está dividido en cuadros de 16×16 bloques llamados <b>chunks</b>. Al reclamar un chunk, nadie fuera de tu grupo puede romper, construir ni abrir nada dentro.'))
    izq = [Chunks(), Spacer(1, 4), P('<font size="8.5" color="#555555">Azul: chunks reclamados. Flecha: tu posición.</font>')]
    der = [P('<b>Opción rápida: el menú</b>'), Table([[Tecla("'"), P('Tecla <b>apóstrofo</b>, a la derecha del <b>0</b>.')]], colWidths=[44, None],
                                                    style=[('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LEFTPADDING', (0, 0), (-1, -1), 0)]),
           Spacer(1, 6),
           pasos(['Pararse dentro del chunk que se quiere reclamar.', 'Pulsar la tecla <b>\'</b>.', 'Pulsar el botón <b>Claim</b>.',
                  'Repetir en cada chunk de la base.'])]
    st += [lado_a_lado(izq, der, 200), Spacer(1, 10)]
    st.append(P('<b>Opción cómoda: el mapa</b>'))
    st.append(pasos(['Abrir el mapa del mundo con la tecla <b>M</b>.', 'Hacer clic derecho sobre un chunk, o mantener el clic derecho y arrastrar para marcar varios.',
                     'Elegir la opción para reclamar (<b>Claim</b>).']))
    st += [Spacer(1, 6), P('<b>Opción por comando</b> (escribir en el chat con <b>T</b>):'), comando('/openpac-claims claim'), Spacer(1, 6),
           P('Para soltar el chunk donde se está parado:'), comando('/openpac-claims unclaim'), Spacer(1, 10)]
    st.append(ficha('LÍMITES DEL SERVIDOR', DARK2, lista([
        'Hasta <b>500 chunks</b> por jugador: alcanza para una base grande y sus granjas.',
        'Solo se reclama cerca: hasta <b>5 chunks</b> de distancia de donde se está parado.',
        'La <b>mesa de trabajo</b> siempre la puede usar cualquiera.'])))
    st.append(PageBreak())

    # ---- grupo ----
    st += [Banner('2. FORMAR GRUPO', 'Compartir el terreno con amigos', 'corazon', RED), Spacer(1, 8)]
    st.append(P('Los miembros del grupo pueden entrar, construir y abrir cofres y puertas en el terreno de cualquiera del grupo. Quien no está en el grupo, no.'))
    cmd = '<font face="Courier-Bold" color="#0b5d44">%s</font>'
    st += [Spacer(1, 4), P('<b>Quien crea el grupo</b>'), pasos([
        'Abrir el chat con <b>T</b>.', 'Escribir ' + cmd % '/openpac-parties create' + ' y pulsar Enter.',
        'Invitar a cada amigo con ' + cmd % '/openpac-parties member invite Nombre' + ', cambiando <i>Nombre</i> por su nombre en el juego.']), Spacer(1, 8),
           P('<b>Quien recibe la invitación</b>'), pasos(['Abrir el chat con <b>T</b>.', 'Hacer clic en <b>[ACCEPT]</b> en el mensaje de invitación.']), Spacer(1, 8),
           P('<b>Para salir de un grupo</b>'), pasos(['Escribir ' + cmd % '/openpac-parties leave' + ' en el chat.']), Spacer(1, 10)]
    st.append(ficha('CONSEJOS', GRASS2, lista([
        'Un grupo por casa o por familia: es más fácil de manejar.',
        'Si alguien deja de ser de confianza, avisar a un administrador.',
        'Para algo privado <b>dentro</b> del grupo, usar un cofre con código (página siguiente).'])))
    st.append(PageBreak())

    # ---- cofre con codigo ----
    st += [Banner('3. COFRE CON CODIGO', 'Mod Security', 'cofre', GOLD), Spacer(1, 8)]
    st.append(P('Un cofre de hierro que solo se abre con un número secreto. Solo quien lo coloca puede quitarlo, y resiste explosiones.'))
    st.append(P('<b>Materiales en total:</b> 9 lingotes de hierro, 8 piedras y 1 cofre.', 'pm'))
    st.append(Spacer(1, 4))
    st.append(tarjeta_receta('Panel de teclas', 'Key Panel', Receta('key_panel'), [
        '<b>Botón de piedra:</b> 1 piedra lisa en la mesa da 1 botón.', '<b>Placa de presión pesada:</b> 2 lingotes de hierro, uno al lado del otro.',
        'El panel es la pieza que pide un código.']))
    st.append(tarjeta_receta('Cofre con teclado', 'Reinforced Keypad Chest', Receta('reinforced_keypad_chest'), [
        '7 lingotes de hierro alrededor, el <b>cofre</b> al centro y el <b>panel</b> abajo.',
        'Si ya se tiene un cofre reforzado: cofre reforzado + panel, en cualquier orden.']))
    st.append(KeepTogether([P('<b>Cómo usarlo</b>'), pasos([
        'Colocar el cofre dentro del terreno reclamado.', 'Hacer clic derecho sobre él y escribir un código de números.',
        'Para abrirlo después: clic derecho y escribir el mismo código.', 'No compartir el código fuera de quien deba abrirlo.'])]))
    st.append(PageBreak())

    # ---- puerta con codigo ----
    st += [Banner('4. PUERTA CON CODIGO', 'Mod Security', 'espada', STONE2), Spacer(1, 8)]
    st.append(P('Una puerta de hierro reforzado que se abre al escribir el código en un teclado colocado junto a ella. Se vuelve a cerrar sola a los 3 segundos.'))
    st.append(P('<b>Materiales en total:</b> 23 lingotes de hierro, 1 redstone y 8 piedras (sobran 2 puertas de hierro).', 'pm'))
    st.append(Spacer(1, 4))
    st.append(tarjeta_receta('Puerta reforzada', 'Reinforced Door', Receta('reinforced_door'), [
        '<b>Puerta de hierro:</b> 6 lingotes de hierro en dos columnas de 3 (salen 3 puertas).', 'Rodearla con 8 lingotes de hierro.']))
    st.append(tarjeta_receta('Marco del teclado', 'Keypad Frame', Receta('keypad_frame'), ['7 lingotes de hierro y 1 redstone en el centro; el hueco derecho queda vacío.']))
    st.append(tarjeta_receta('Teclado', 'Keypad', Receta('keypad'), ['Marco + panel de teclas (receta en la página anterior), en cualquier orden.']))
    st.append(KeepTogether([P('<b>Cómo usarla</b>'), pasos([
        'Colocar la puerta reforzada en la entrada.', 'Colocar el teclado en la pared, <b>justo al lado</b> de la puerta.',
        'Hacer clic derecho en el teclado y escribir un código de números.', 'Para entrar: clic derecho en el teclado y escribir el código. La puerta se abre 3 segundos.'])]))
    st.append(PageBreak())

    # ---- extras ----
    st += [Banner('QUITAR Y MOVER', 'Removedor y cofre solo para ti', 'pico', LAPIS), Spacer(1, 8)]
    st.append(P('Los bloques de Security no se rompen a golpes, ni siquiera los propios. Para recogerlos hace falta el <b>Removedor</b>.'))
    st.append(tarjeta_receta('Removedor', 'Remover', Receta('block_remover'), [
        'Tijeras + 2 lingotes de hierro en una fila.', '<b>Tijeras:</b> 2 lingotes de hierro en diagonal.',
        'Romper con él el cofre, la puerta o el teclado propios.', 'Solo funciona con lo que uno mismo colocó.']))
    st.append(Spacer(1, 4))
    st.append(tarjeta_receta('Cofre retinal (más adelante)', 'Reinforced Retinal Chest', Receta('reinforced_retinal_chest'), [
        'Lo abre <b>solo quien lo colocó</b>, sin código.',
        'Necesita un <b>escáner retinal</b>: piedra reforzada, ojo de ender y bloque de redstone.',
        'La piedra reforzada se hace con el <b>Reforzador</b> (lleva diamantes). Conviene dejarlo para cuando sobren diamantes.']))
    st.append(Spacer(1, 6))
    st.append(ficha('RESUMEN', GRASS2, lista([
        '<b>Terreno reclamado</b> = nadie de fuera del grupo toca nada.', '<b>Grupo</b> = los amigos entran y usan todo.',
        '<b>Código</b> = solo quien sepa el número abre ese cofre o esa puerta.', '<b>Removedor</b> = la única forma de recoger los bloques de Security.'])))
    st += [Spacer(1, 8), P('Recetas tomadas de los mods instalados en el servidor (Security 0.1.7 y Open Parties and Claims 0.25.8). '
                           'Las texturas pertenecen a Mojang y a los autores de cada mod.', 'pm')]
    doc.build(st, canvasmaker=Pie)


if __name__ == '__main__':
    ICO.update(cargar_iconos())
    for destino in (os.path.join(RAIZ, 'docs', 'GUIA-PROTECCION.pdf'), os.path.join(RAIZ, 'cliente', 'GUIA-PROTECCION.pdf')):
        construir(destino); print('ok', destino)
