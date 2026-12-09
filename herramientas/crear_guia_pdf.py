#!/usr/bin/env python3
"""Genera la guia de instalacion para jugadores en formato de instructivo (estructura segun ISO/IEC/IEEE 82079-1,
lenguaje claro segun ISO 24495-1, mensajes de seguridad con jerarquia de ISO 3864/ANSI Z535).
Salida: cliente/LEEME-PASO-A-PASO.pdf (va dentro de OteroRealm2026-Amigos.zip) y dist/GUIA-PASO-A-PASO.pdf"""
import os
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as cv
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = letter
NAVY, TEAL, BLUE = HexColor('#0e1420'), HexColor('#1fbf86'), HexColor('#2ea8ff')
INK, MUTE, LINE, SOFT = HexColor('#1b2230'), HexColor('#586274'), HexColor('#c9d1de'), HexColor('#f1f4f9')
LOGO = os.path.join(RAIZ, 'cliente', 'payload', 'config', 'fancymenu', 'assets', 'betterm.png')
ICONO = os.path.join(RAIZ, 'iconos', 'oterorealm-512.png')

CODIGO, VERSION, FECHA = 'OR-GU-001', '1.2', '8 de diciembre de 2026'
MX, TOP, BOT = 58, 78, 62

S = {
    'p': ParagraphStyle('p', fontName='Helvetica', fontSize=10.5, leading=15, textColor=INK, spaceAfter=6, alignment=TA_LEFT),
    'h1': ParagraphStyle('h1', fontName='Helvetica-Bold', fontSize=16, leading=20, textColor=NAVY, spaceBefore=14, spaceAfter=8, keepWithNext=1),
    'h2': ParagraphStyle('h2', fontName='Helvetica-Bold', fontSize=12, leading=16, textColor=NAVY, spaceBefore=10, spaceAfter=4, keepWithNext=1),
    'cap': ParagraphStyle('cap', fontName='Helvetica-Oblique', fontSize=9, leading=12, textColor=MUTE, spaceAfter=10, alignment=1),
    'tab': ParagraphStyle('tab', fontName='Helvetica', fontSize=9.5, leading=13, textColor=INK),
    'tabh': ParagraphStyle('tabh', fontName='Helvetica-Bold', fontSize=9.5, leading=13, textColor=white),
    'res': ParagraphStyle('res', fontName='Helvetica', fontSize=10.5, leading=15, textColor=INK, leftIndent=0, spaceAfter=8),
    'code': ParagraphStyle('code', fontName='Courier-Bold', fontSize=9.5, leading=13, textColor=HexColor('#0b5d44'), backColor=SOFT, borderPadding=(5, 6, 5, 6), spaceBefore=3, spaceAfter=9),
    'toc1': ParagraphStyle('toc1', fontName='Helvetica-Bold', fontSize=10.5, leading=17, leftIndent=0),
    'toc2': ParagraphStyle('toc2', fontName='Helvetica', fontSize=10, leading=14, leftIndent=16, textColor=MUTE),
}


def P(t, e='p'):
    return Paragraph(t, S[e])


# ------------------------------------------------------------------ figuras ------------------------------------------------------------------
class Fig(Flowable):
    def __init__(self, fn, w, h):
        super().__init__(); self.fn, self.w, self.h = fn, w, h

    def wrap(self, aw, ah):
        return self.w, self.h

    def draw(self):
        self.fn(self.canv, self.w, self.h)


def _ventana(c, x, y, w, h, titulo, oscuro=False):
    c.setFillColor(HexColor('#0b0f17') if oscuro else white); c.setStrokeColor(MUTE); c.setLineWidth(1)
    c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
    c.setFillColor(HexColor('#2a3345') if oscuro else HexColor('#dbe3f0')); c.rect(x + .5, y + h - 18, w - 1, 17.5, fill=1, stroke=0)
    c.setFillColor(white if oscuro else INK); c.setFont('Helvetica-Bold', 7.5); c.drawString(x + 8, y + h - 12, titulo)
    for i, col in enumerate(['#ff5f57', '#febc2e', '#28c840']):
        c.setFillColor(HexColor(col)); c.circle(x + w - 10 - i * 11, y + h - 9, 3, fill=1, stroke=0)


def _marca(c, x, y, n):
    c.setFillColor(HexColor('#d9480f')); c.circle(x, y, 8, fill=1, stroke=0)
    c.setFillColor(white); c.setFont('Helvetica-Bold', 9); c.drawCentredString(x, y - 3.2, str(n))


def _archivo(c, x, y, nombre, resalta=False, engrane=False):
    if resalta:
        c.setStrokeColor(TEAL); c.setFillColor(HexColor('#e3fff3')); c.setLineWidth(2); c.roundRect(x - 8, y - 20, 76, 72, 6, fill=1, stroke=1)
    c.setFillColor(white); c.setStrokeColor(MUTE); c.setLineWidth(1); c.roundRect(x + 14, y + 8, 32, 40, 3, fill=1, stroke=1)
    if engrane:
        c.setFillColor(HexColor('#8a94a8')); c.circle(x + 30, y + 28, 9, fill=1, stroke=0); c.setFillColor(white); c.circle(x + 30, y + 28, 3.5, fill=1, stroke=0)
    else:
        c.setFillColor(HexColor('#b8c2d6'))
        for i in range(4): c.rect(x + 19, y + 14 + i * 7, 22, 2.5, fill=1, stroke=0)
    c.setFillColor(INK); c.setFont('Helvetica-Bold' if resalta else 'Helvetica', 6.8); c.drawCentredString(x + 30, y - 10, nombre)


def fig_zip(c, w, h):
    _ventana(c, 0, 0, w, h, 'Escritorio')
    c.setFillColor(HexColor('#e3fff3')); c.setStrokeColor(TEAL); c.setLineWidth(2); c.roundRect(40, 24, 112, 84, 6, fill=1, stroke=1)
    c.setFillColor(white); c.setStrokeColor(MUTE); c.setLineWidth(1); c.roundRect(82, 46, 28, 48, 3, fill=1, stroke=1)
    c.setFillColor(HexColor('#ffcf5c')); c.rect(93, 48, 6, 44, fill=1, stroke=0)
    c.setFillColor(INK); c.setFont('Helvetica-Bold', 7); c.drawCentredString(96, 33, 'OteroRealm2026-Amigos.zip')
    c.setFillColor(HexColor('#ffcf5c')); c.setStrokeColor(HexColor('#d9a21f'))
    c.roundRect(260, 44, 70, 46, 5, fill=1, stroke=1); c.roundRect(260, 80, 28, 14, 4, fill=1, stroke=1)
    c.setFillColor(INK); c.setFont('Helvetica', 7); c.drawCentredString(295, 30, 'Otra carpeta')
    _marca(c, 146, 100, 1)


def fig_menu(c, w, h):
    _ventana(c, 0, 0, w, h, 'Escritorio')
    c.setFillColor(HexColor('#e3fff3')); c.setStrokeColor(TEAL); c.setLineWidth(2); c.roundRect(30, 38, 100, 70, 6, fill=1, stroke=1)
    c.setFillColor(white); c.setStrokeColor(MUTE); c.setLineWidth(1); c.roundRect(68, 56, 24, 40, 3, fill=1, stroke=1)
    c.setFillColor(HexColor('#ffcf5c')); c.rect(77, 58, 6, 36, fill=1, stroke=0)
    c.setStrokeColor(MUTE); c.setFillColor(white); c.roundRect(190, 12, 150, 96, 4, fill=1, stroke=1)
    for i, (t, s) in enumerate([('Abrir', 0), ('Extraer todo...', 1), ('Copiar', 0), ('Cortar', 0), ('Eliminar', 0)]):
        yy = 90 - i * 18
        if s: c.setFillColor(HexColor('#cdeeff')); c.rect(191, yy - 5, 148, 17, fill=1, stroke=0)
        c.setFillColor(INK); c.setFont('Helvetica-Bold' if s else 'Helvetica', 8.5); c.drawString(200, yy, t)
    _marca(c, 124, 100, 1); _marca(c, 184, 90 - 18, 2)


def fig_instalador(c, w, h):
    _ventana(c, 0, 0, w, h, 'OteroRealm2026-Amigos')
    _archivo(c, 30, 50, 'INSTALAR-CLIENTE', True, True)
    _archivo(c, 130, 50, 'config-cliente'); _archivo(c, 230, 50, 'instalar-cliente'); _archivo(c, 330, 50, 'manifest')
    c.setFillColor(HexColor('#ffcf5c')); c.setStrokeColor(HexColor('#d9a21f')); c.setLineWidth(1)
    c.roundRect(130, 4, 40, 20, 3, fill=1, stroke=1)
    c.setFillColor(INK); c.setFont('Helvetica', 6.8); c.drawString(176, 11, 'payload (carpeta)')
    _marca(c, 82, 94, 1)


def fig_smart(c, w, h):
    _ventana(c, 40, 0, w - 80, h, 'Windows SmartScreen')
    c.setFillColor(HexColor('#1f5fbf')); c.rect(41, 1, w - 82, h - 19, fill=1, stroke=0)
    c.setFillColor(white); c.setFont('Helvetica-Bold', 12); c.drawString(60, h - 45, 'Windows protegió su PC')
    c.setFont('Helvetica', 7.5); c.drawString(60, h - 60, 'Microsoft Defender SmartScreen impidió el inicio de una aplicación no reconocida.')
    c.setFont('Helvetica', 8.5); c.drawString(60, h - 82, 'Más información'); c.setStrokeColor(white); c.setLineWidth(.6); c.line(60, h - 84, 118, h - 84)
    c.setFillColor(white); c.roundRect(w - 200, 12, 130, 22, 3, fill=1, stroke=0)
    c.setFillColor(HexColor('#1f5fbf')); c.setFont('Helvetica-Bold', 8); c.drawCentredString(w - 135, 20, 'Ejecutar de todas formas')
    _marca(c, 140, h - 80, 1); _marca(c, w - 212, 24, 2)


def fig_consola(c, w, h):
    _ventana(c, 40, 0, w - 80, h, 'Instalar Otero Realm', oscuro=True)
    c.setFont('Courier-Bold', 8)
    for i, (t, col) in enumerate([('RAM de la PC: 16 GB -> RAM para Minecraft: 6G', '#9fb0cc'), ('>> Instalando Fabric Loader...', '#4cc9f0'), ('>> Descargando mods y recursos', '#4cc9f0'),
                                  ('   OK  353 archivos verificados', '#35e0a1'), ('LISTO. Abra su launcher de Minecraft.', '#35e0a1')]):
        c.setFillColor(HexColor(col)); c.drawString(54, h - 36 - i * 14, t)


def fig_launcher(c, w, h):
    _ventana(c, 40, 0, w - 80, h, 'Launcher de Minecraft')
    c.setFillColor(white); c.setStrokeColor(BLUE); c.setLineWidth(2); c.roundRect(60, h - 62, w - 120, 30, 4, fill=1, stroke=1)
    c.setFillColor(INK); c.setFont('Helvetica-Bold', 10); c.drawString(72, h - 44, 'Otero Realm Java Edition 2026')
    c.setFillColor(MUTE); c.setFont('Helvetica', 7); c.drawString(72, h - 56, 'Fabric - 1.20.1')
    c.setFillColor(HexColor('#2e9b3e')); c.roundRect(w / 2 - 50, 14, 100, 26, 4, fill=1, stroke=0)
    c.setFillColor(white); c.setFont('Helvetica-Bold', 11); c.drawCentredString(w / 2, 22, 'JUGAR')
    _marca(c, 52, h - 47, 1); _marca(c, w / 2 - 62, 27, 2)


def fig_servidores(c, w, h):
    c.setFillColor(HexColor('#1b1f2b')); c.setStrokeColor(MUTE); c.setLineWidth(1); c.roundRect(20, 0, w - 40, h, 5, fill=1, stroke=1)
    if os.path.exists(ICONO):
        c.drawImage(ImageReader(ICONO), 34, h / 2 - 22, width=44, height=44, mask='auto')
    c.setFillColor(white); c.setFont('Helvetica-Bold', 11); c.drawString(90, h / 2 + 6, 'Otero Realm Java Edition 2026')
    c.setFillColor(HexColor('#9fb0cc')); c.setFont('Helvetica', 8.5); c.drawString(90, h / 2 - 10, 'Dimensiones - Dragones - Jefes - Chat de voz')
    c.setFillColor(TEAL); c.roundRect(w - 120, h / 2 - 11, 74, 22, 3, fill=1, stroke=0)
    c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 9); c.drawCentredString(w - 83, h / 2 - 3, 'Unirse')
    _marca(c, 28, h - 10, 1); _marca(c, w - 128, h / 2, 2)


def fig_voz(c, w, h):
    for x, tecla, txt in [(30, 'Bloq Mayús', 'Mantener pulsada para hablar'), (230, 'V', 'Abre el menú de voz')]:
        c.setFillColor(white); c.setStrokeColor(MUTE); c.setLineWidth(1.5); c.roundRect(x, 24, 76, 40, 6, fill=1, stroke=1)
        c.setFillColor(INK); c.setFont('Helvetica-Bold', 9 if len(tecla) > 2 else 20); c.drawCentredString(x + 38, 38 if len(tecla) > 2 else 35, tecla)
        c.setFont('Helvetica', 8); c.setFillColor(MUTE); c.drawString(x + 84, 41, txt)


def figura(fn, w, h, num, texto):
    return KeepTogether([Spacer(1, 4), Fig(fn, w, h), Spacer(1, 3), P('Figura %d. %s' % (num, texto), 'cap')])


# ------------------------------------------------------------------ bloques ------------------------------------------------------------------
def aviso(tipo, texto):
    cfg = {'PRECAUCIÓN': (HexColor('#b45309'), HexColor('#fff6e5')), 'AVISO': (HexColor('#1d4ed8'), HexColor('#eaf1ff')), 'NOTA': (HexColor('#4b5563'), HexColor('#f1f3f6')),
           'ALTAVOZ': (HexColor('#a16207'), HexColor('#fff8db'))}
    col, fondo = cfg[tipo]
    et = ParagraphStyle('e', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=col)
    tx = ParagraphStyle('t', fontName='Helvetica', fontSize=10, leading=14, textColor=INK)
    t = Table([[Paragraph(tipo, et), Paragraph(texto, tx)]], colWidths=[88, W - 2 * MX - 88 - 6])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), fondo), ('LINEBEFORE', (0, 0), (0, -1), 3.5, col), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                           ('LEFTPADDING', (0, 0), (-1, -1), 8), ('RIGHTPADDING', (0, 0), (-1, -1), 8), ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 7)]))
    return KeepTogether([t, Spacer(1, 9)])


def pasos(lista, inicio=1):
    filas = [[Paragraph('<b>%d.</b>' % (inicio + i), S['p']), Paragraph(t, S['p'])] for i, t in enumerate(lista)]
    t = Table(filas, colWidths=[22, W - 2 * MX - 22])
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0), ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 1)]))
    t._pasos = True
    return t


def resultado(t):
    return Paragraph('<b>Resultado esperado:</b> ' + t, S['res'])


def tabla(cab, filas, anchos):
    d = [[Paragraph(x, S['tabh']) for x in cab]] + [[Paragraph(x, S['tab']) for x in f] for f in filas]
    t = Table(d, colWidths=anchos, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), NAVY), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('GRID', (0, 0), (-1, -1), .5, LINE),
                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, SOFT]), ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                           ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
    return [t, Spacer(1, 10)]


# ------------------------------------------------------------------ documento ------------------------------------------------------------------
class Doc(BaseDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ('h1', 'h2'):
            self.notify('TOCEntry', (0 if f.style.name == 'h1' else 1, f.getPlainText(), self.page))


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
        self.drawString(MX, BOT - 26, 'Otero Realm Java Edition 2026 · Guía de instalación para jugadores')
        self.drawRightString(W - MX, BOT - 26, 'Página %d de %d' % (n, total))
        self.line(MX, H - TOP + 14, W - MX, H - TOP + 14)
        self.drawString(MX, H - TOP + 20, 'Documento %s · Versión %s' % (CODIGO, VERSION)); self.drawRightString(W - MX, H - TOP + 20, FECHA)


def portada(c, d):
    c.saveState()
    c.setFillColor(NAVY); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(TEAL); c.rect(0, 0, W / 2, 8, fill=1, stroke=0); c.setFillColor(BLUE); c.rect(W / 2, 0, W / 2, 8, fill=1, stroke=0)
    if os.path.exists(LOGO):
        c.drawImage(ImageReader(LOGO), 70, H - 270, width=W - 140, height=(W - 140) * 822 / 2500, mask='auto')
    c.setFillColor(white); c.setFont('Helvetica-Bold', 26); c.drawCentredString(W / 2, H - 340, 'Guía de instalación para jugadores')
    c.setFillColor(HexColor('#9fb0cc')); c.setFont('Helvetica', 13); c.drawCentredString(W / 2, H - 364, 'Instalación del cliente y conexión al servidor Otero Realm Java Edition 2026')
    c.setStrokeColor(HexColor('#2a3345')); c.line(120, H - 392, W - 120, H - 392)
    c.setFont('Helvetica', 10.5); c.setFillColor(white)
    for i, (k, v) in enumerate([('Documento', CODIGO), ('Versión', VERSION), ('Fecha de emisión', FECHA), ('Sistema operativo', 'Windows 10 u 11 (64 bits); Mac en anexo B'), ('Minecraft', 'Java Edition 1.20.1 con Fabric'),
                                ('Tiempo estimado', '20 a 40 minutos (primera instalación)')]):
        c.setFillColor(HexColor('#9fb0cc')); c.drawRightString(W / 2 - 8, H - 420 - i * 20, k + ':'); c.setFillColor(white); c.drawString(W / 2 + 4, H - 420 - i * 20, v)
    c.setFillColor(HexColor('#7d8aa3')); c.setFont('Helvetica', 8.5)
    c.drawCentredString(W / 2, 60, 'Uso privado. Servidor no comercial, sin relación con Mojang ni Microsoft.')
    c.restoreState()


def build(ruta):
    d = Doc(ruta, pagesize=letter, title='Guía de instalación para jugadores - Otero Realm Java Edition 2026', author='Otero Realm', subject='Instalación del cliente y conexión al servidor')
    marco = Frame(MX, BOT, W - 2 * MX, H - TOP - BOT + 4, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    d.addPageTemplates([PageTemplate('portada', [Frame(0, 0, 1, 1)], onPage=portada), PageTemplate('cuerpo', [marco])])
    from reportlab.platypus import NextPageTemplate
    toc = TableOfContents(); toc.levelStyles = [S['toc1'], S['toc2']]; toc.dotsMinLevel = 0
    f = [NextPageTemplate('cuerpo'), PageBreak(), Paragraph('Contenido', ParagraphStyle('tit', parent=S['h1'])), toc, PageBreak()]
    nf = [0]

    def fg(fn, w, h, t):
        nf[0] += 1; return figura(fn, w, h, nf[0], t)
    AN = W - 2 * MX

    f += [P('1. Introducción', 'h1'),
          P('1.1 Objetivo', 'h2'),
          P('Este documento describe el procedimiento para instalar el cliente de Minecraft modificado y conectarse al servidor privado <b>Otero Realm Java Edition 2026</b>. '
            'Al finalizar, el usuario podrá iniciar el juego con todos los mods requeridos, entrar al servidor y utilizar el chat de voz.'),
          P('1.2 Destinatarios', 'h2'),
          P('Jugadores invitados por el administrador del servidor. No se requieren conocimientos técnicos. El procedimiento consiste en descomprimir un archivo, '
            'ejecutar un instalador y abrir el juego.'),
          P('1.3 Alcance', 'h2'),
          P('El procedimiento aplica a equipos con Windows 10 u 11. Para otros launchers (SKLauncher, Modrinth App, Prism) consulte los anexos A y B. '
            'No incluye la administración del servidor, que se describe en otro documento.'),
          P('1.4 Mensajes de seguridad y de información', 'h2'),
          P('En este documento se emplean tres tipos de mensaje. Léalos antes de ejecutar el paso que los acompaña.'),
          aviso('PRECAUCIÓN', 'Indica una acción que, de omitirse o realizarse incorrectamente, puede impedir la instalación o provocar la pérdida de datos.'),
          aviso('AVISO', 'Indica información importante para completar correctamente el procedimiento.'),
          aviso('NOTA', 'Indica información complementaria que facilita la tarea.'),
          P('1.5 Convenciones tipográficas', 'h2'),
          P('Los nombres de botones, menús y archivos se escriben en <b>negrita</b>. Los textos que debe escribir o copiar se muestran en <font face="Courier-Bold">fuente de ancho fijo</font>. '
            'Las ilustraciones son esquemas: el aspecto real puede variar ligeramente según la versión de Windows y del launcher.'),

          P('2. Requisitos previos', 'h1'),
          P('Antes de iniciar, verifique que dispone de los siguientes elementos.'),
          ] + tabla(['N.º', 'Requisito', 'Detalle'], [
              ['1', 'Equipo con Windows', 'Windows 10 u 11, 64 bits.'],
              ['2', 'Minecraft Java Edition', 'Launcher oficial o SKLauncher, ya instalado.'],
              ['3', 'Memoria (RAM)', 'Mínimo 8 GB en el equipo; se recomiendan 16 GB.'],
              ['4', 'Espacio en disco', 'Al menos 8 GB libres.'],
              ['5', 'Conexión a internet', 'Necesaria durante la instalación (descarga de mods).'],
              ['6', 'Archivo de instalación', '<b>OteroRealm2026-Amigos.zip</b>, proporcionado por el administrador.'],
              ['7', 'Nombre de jugador registrado', 'El administrador debe haber registrado su nombre de Minecraft en la lista de acceso del servidor.']],
              [30, 140, AN - 170]) + [
          aviso('PRECAUCIÓN', 'El nombre de jugador debe coincidir exactamente con el registrado por el administrador, incluidas mayúsculas, minúsculas y guiones bajos. De lo contrario, el servidor rechazará la conexión.')]

    f += [P('3. Procedimiento de instalación', 'h1'),
          P('3.1 Guardar el archivo de instalación', 'h2'),
          pasos(['Descargue o copie el archivo <b>OteroRealm2026-Amigos.zip</b> en su equipo.',
                 'Guárdelo en el <b>Escritorio</b>. Si lo descargó desde internet, se encuentra en la carpeta <b>Descargas</b>; arrástrelo al Escritorio.']),
          Spacer(1, 4), fg(fig_zip, AN, 120, 'Archivo de instalación en el Escritorio (1).'),
          P('3.2 Extraer el contenido', 'h2'),
          pasos(['Haga clic con el botón <b>derecho</b> del ratón sobre <b>OteroRealm2026-Amigos.zip</b>.',
                 'Seleccione <b>Extraer todo...</b>.', 'En la ventana siguiente, pulse <b>Extraer</b>.']),
          Spacer(1, 4), fg(fig_menu, AN, 124, 'Menú contextual del archivo comprimido: archivo (1) y opción Extraer todo... (2).'),
          resultado('aparece una carpeta llamada <b>OteroRealm2026-Amigos</b>.'),
          aviso('PRECAUCIÓN', 'No ejecute el instalador desde el interior del archivo comprimido. Extraiga primero todo el contenido.'),
          P('3.3 Preparar Minecraft', 'h2'),
          pasos(['Abra el launcher de Minecraft (oficial, SKLauncher u otro).', 'Espere a que cargue la pantalla principal.', 'Cierre el launcher.']),
          Spacer(1, 4),
          aviso('AVISO', 'Este paso permite que Minecraft cree sus carpetas de trabajo. Si se omite, el instalador puede no encontrar la ubicación correcta.'),
          P('3.4 Ejecutar el instalador', 'h2'),
          pasos(['Abra la carpeta <b>OteroRealm2026-Amigos</b> con doble clic.', 'Localice el archivo <b>INSTALAR-CLIENTE</b> (icono de engranaje).', 'Haga <b>doble clic</b> sobre él.']),
          Spacer(1, 4), fg(fig_instalador, AN, 124, 'Contenido de la carpeta: el archivo INSTALAR-CLIENTE (1) es el único que debe ejecutarse.'),
          aviso('NOTA', 'Si no ve la extensión <b>.bat</b> al final del nombre, es normal: Windows la oculta por defecto. No modifique ningún otro archivo de la carpeta.'),
          aviso('NOTA', '<b>En Mac</b> el archivo INSTALAR-CLIENTE no funciona. Instale el modpack <b>OteroRealm2026.mrpack</b> como indica el anexo B.'),
          P('3.5 Autorizar la ejecución (si Windows lo solicita)', 'h2'),
          P('Windows puede mostrar la ventana <b>Windows protegió su PC</b>, porque el instalador no cuenta con firma digital de una empresa. El archivo es seguro y fue preparado por el administrador del servidor. Si la ventana aparece:'),
          pasos(['Pulse <b>Más información</b>.', 'Pulse el botón <b>Ejecutar de todas formas</b>.']),
          Spacer(1, 4), fg(fig_smart, AN, 118, 'Ventana de Windows SmartScreen: Más información (1) y Ejecutar de todas formas (2).'),
          P('Si la ventana no aparece, continúe con el apartado siguiente.'),
          P('3.6 Esperar la finalización de la instalación', 'h2'),
          pasos(['Se abrirá una ventana negra con texto. Corresponde al instalador, que descarga los mods y recursos necesarios.', 'No cierre la ventana. Espere hasta que aparezca la palabra <b>LISTO</b> en color verde.',
                 'Pulse cualquier tecla para cerrar la ventana.']),
          Spacer(1, 4), fg(fig_consola, AN, 100, 'Ventana del instalador al concluir correctamente.'),
          P('La primera instalación tarda entre <b>5 y 30 minutos</b>, según la velocidad de internet. La ventana puede parecer inactiva durante la descarga; esto es normal.'),
          aviso('AVISO', 'Si la conexión se interrumpe o cierra la ventana por error, vuelva a ejecutar <b>INSTALAR-CLIENTE</b>. El proceso continúa desde el punto en que se detuvo.'),
          P('3.7 Iniciar el juego', 'h2'),
          pasos(['Abra el launcher de Minecraft.', 'Seleccione el perfil <b>Otero Realm Java Edition 2026</b> (versión Fabric 1.20.1).', 'Pulse <b>JUGAR</b>.']),
          Spacer(1, 4), fg(fig_launcher, AN, 110, 'Perfil de Otero Realm (1) y botón JUGAR (2).'),
          resultado('se muestra la pantalla de carga con el logotipo de Otero Realm y, a continuación, el menú principal.'),
          aviso('AVISO', 'La primera carga puede tardar varios minutos, ya que el juego incorpora más de 400 mods. Los inicios posteriores son más rápidos.'),
          aviso('NOTA', 'Los usuarios de SKLauncher deben seleccionar manualmente la versión indicada en el anexo A.'),

          P('4. Conexión al servidor', 'h1'),
          pasos(['En el menú principal, pulse <b>Multijugador</b>.', 'Seleccione <b>Otero Realm Java Edition 2026</b> en la lista de servidores.', 'Pulse <b>Unirse al servidor</b>.']),
          Spacer(1, 4), fg(fig_servidores, AN, 76, 'Entrada del servidor en la lista (1) y botón de conexión (2).'),
          P('El instalador agrega el servidor a la lista de forma automática. Si no aparece, pulse <b>Añadir servidor</b>, escriba <b>Otero Realm</b> como nombre y, como dirección, la que le haya proporcionado el administrador.'),
          resultado('el jugador aparece en el mundo del servidor.'),

          P('5. Chat de voz', 'h1'),
          P('El servidor incluye chat de voz por proximidad: los jugadores se escuchan únicamente cuando están cerca unos de otros.'),
          Spacer(1, 4), fg(fig_voz, AN, 78, 'Teclas del chat de voz.'),
          pasos(['Si Windows solicita permiso para usar el micrófono, seleccione <b>Permitir</b>.',
                 'Mantenga pulsada la tecla <b>Bloq Mayús</b> mientras habla (configuración inicial).',
                 'Pulse <b>V</b> para abrir el menú de voz, donde puede elegir el micrófono o activar la transmisión continua.']),
          Spacer(1, 4),
          aviso('NOTA', 'Si en pantalla aparece un icono de altavoz o enchufe tachado, la voz no está conectada. Informe al administrador del servidor.'),
          aviso('ALTAVOZ', 'Los administradores pueden hablar a todo el servidor con el <b>altavoz</b>: su voz se escucha en cualquier lugar y dimensión, y en el chat aparece <b>[Altavoz]</b>. No requiere ninguna acción del jugador.')]

    f += [P('6. Solución de problemas', 'h1'),
          P('Si se presenta alguno de los siguientes síntomas, aplique la acción correctiva indicada. Si el problema persiste, comuníquese con el administrador e indique el síntoma exacto.')] + tabla(
        ['Síntoma', 'Causa probable', 'Acción correctiva'], [
            ['Mensaje <i>cliente incompatible</i> o <i>handshake failure</i> al conectar', 'Falta algún mod o el instalador no concluyó.', 'Ejecute de nuevo <b>INSTALAR-CLIENTE</b> y espere el mensaje <b>LISTO</b>.'],
            ['Mensaje <i>You are not whitelisted</i>', 'El nombre de jugador no está registrado en el servidor.', 'Informe al administrador su nombre exacto de Minecraft.'],
            ['El servidor no aparece en la lista', 'La lista no se actualizó.', 'Pulse <b>Añadir servidor</b> e introduzca la dirección proporcionada.'],
            ['Minecraft se cierra al iniciar', 'Memoria insuficiente.', 'Cierre otros programas (navegador, etc.). Si persiste, solicite al administrador ajustar <b>RAM_CLIENTE</b> (anexo C).'],
            ['Rendimiento bajo o pocos FPS', 'Configuración gráfica elevada.', 'En <b>Opciones &gt; Ajustes de vídeo</b>, reduzca la <b>Distancia de renderizado</b> a 8 y desactive los shaders.'],
            ['Mensaje <i>REI not yet fully initialized</i> en el inventario', 'El buscador de recetas (REI) sigue cargando; con muchos mods tarda de 1 a 3 minutos tras entrar al mundo.', 'Espere. El mensaje desaparece solo al terminar la carga. No es necesario reiniciar.'],
            ['Sin sonido en el chat de voz', 'Micrófono no permitido o no seleccionado.', 'Verifique el permiso de micrófono en Windows y pulse <b>V</b> para elegir el dispositivo.'],
            ['El instalador se detiene', 'Corte de conexión o cierre accidental.', 'Ciérrelo y vuelva a ejecutarlo; continúa desde donde quedó.']],
        [AN * .30, AN * .30, AN * .40])

    f += [P('Anexos', 'h1'),
          P('Anexo A. Uso con SKLauncher (cuenta no oficial)', 'h2'),
          pasos(['Abra SKLauncher.', 'Seleccione la versión <font face="Courier-Bold">fabric-loader-0.19.3-1.20.1</font>.',
                 'En los ajustes del launcher, establezca como <b>carpeta del juego</b> la siguiente ruta, sustituyendo <font face="Courier-Bold">USUARIO</font> por su nombre de usuario de Windows:']),
          Spacer(1, 3), P('C:\\Users\\USUARIO\\AppData\\Roaming\\.minecraft\\OteroRealm2026', 'code'),
          aviso('NOTA', 'La denominación de los botones puede variar según la versión del launcher.'),
          P('Anexo B. Instalación alternativa con Modrinth App o Prism Launcher', 'h2'),
          P('Como alternativa, importe el archivo <b>OteroRealm2026.mrpack</b> proporcionado por el administrador mediante la función <b>Importar modpack</b>. El launcher descarga e instala los componentes de forma automática. Es el método para <b>Mac</b>.'),
          P('En Mac, la carpeta del juego está en la ruta siguiente (en Finder: <b>Ir &gt; Ir a la carpeta</b>):'),
          P('~/Library/Application Support/minecraft', 'code'),
          P('Anexo C. Ubicación de los archivos y memoria asignada', 'h2'),
          P('Para abrir la carpeta del juego, pulse <b>Windows + R</b>, escriba la ruta siguiente y presione Intro:'),
          P('%appdata%\\.minecraft\\OteroRealm2026', 'code'),
          P('La carpeta contiene <b>mods</b>, <b>config</b> y <b>resourcepacks</b>. No es necesario modificarlos manualmente. '
            'El instalador asigna la memoria del juego según la RAM del equipo (3 GB si tiene menos de 6 GB; 4 GB hasta 9 GB; 5 GB hasta 12 GB; 6 GB hasta 20 GB; 8 GB en adelante). '
            'Para cambiarla, abra <b>config-cliente</b> con el Bloc de notas, modifique el valor de <b>RAM_CLIENTE</b> (por ejemplo, <font face="Courier-Bold">RAM_CLIENTE=6G</font>) y ejecute de nuevo el instalador.'),
          P('Anexo D. Glosario', 'h2')] + tabla(['Término', 'Definición'], [
              ['Mod', 'Complemento que añade contenido o funciones a Minecraft.'],
              ['Fabric', 'Sistema que permite cargar mods en Minecraft.'],
              ['Launcher', 'Programa desde el que se inicia Minecraft.'],
              ['Archivo .zip', 'Archivo comprimido que agrupa varios archivos y carpetas.'],
              ['RAM', 'Memoria temporal del equipo que utiliza el juego mientras se ejecuta.'],
              ['Lista de acceso (whitelist)', 'Relación de jugadores autorizados a entrar al servidor.'],
              ['REI', 'Buscador de recetas integrado en el inventario del juego.']], [AN * .28, AN * .72]) + [
          P('Anexo E. Control de versiones', 'h2')] + tabla(['Versión', 'Fecha', 'Descripción'], [
              ['1.0', '5 de diciembre de 2026', 'Edición inicial. Estructura conforme a ISO/IEC/IEEE 82079-1.'],
              ['1.1', '7 de diciembre de 2026', 'Nota para Mac (sección 3.4 y anexo B).'],
              [VERSION, FECHA, 'Altavoz de los administradores (sección 5).']], [AN * .15, AN * .30, AN * .55])

    def grupo(i):
        """Devuelve (elementos, siguiente_indice): une pasos + figura para que no se separen."""
        if getattr(f[i], '_pasos', False) and i + 2 < len(f) and isinstance(f[i + 1], Spacer) and isinstance(f[i + 2], KeepTogether):
            return [f[i], f[i + 1], f[i + 2]], i + 3
        return [f[i]], i + 1
    g, i = [], 0
    while i < len(f):
        es_t = isinstance(f[i], Paragraph) and f[i].style.name in ('h1', 'h2')
        if es_t and i + 1 < len(f):
            cab = [f[i]]; i += 1
            while isinstance(f[i], Paragraph) and f[i].style.name in ('h1', 'h2') and i + 1 < len(f):
                cab.append(f[i]); i += 1
            sig, i = grupo(i); g.append(KeepTogether(cab + sig))
        else:
            sig, i = grupo(i); g.append(KeepTogether(sig) if len(sig) > 1 else sig[0])
    def plano(xs):
        r = []
        for x in xs:
            r += plano(x._content) if isinstance(x, KeepTogether) else [x]
        return r
    g = [KeepTogether(plano([x])) if isinstance(x, KeepTogether) else x for x in g]
    d.multiBuild(g, canvasmaker=Numerado)


if __name__ == '__main__':
    for destino in (os.path.join(RAIZ, 'cliente', 'LEEME-PASO-A-PASO.pdf'), os.path.join(RAIZ, 'dist', 'GUIA-PASO-A-PASO.pdf')):
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        build(destino)
        print('creado', destino, os.path.getsize(destino) // 1024, 'KB')
