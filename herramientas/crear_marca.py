#!/usr/bin/env python3
"""Genera la identidad visual de Otero Realm a partir de las imagenes en iconos/:
  iconos/oterorealmicono.jpg  -> icono del servidor, del perfil del launcher, del .ico y de la ventana; de aqui se recortan las letras
  iconos/oterofondo.jpg       -> fondo del menu principal y de la pantalla de carga
Salidas: cliente/payload/config/fancymenu/assets/{betterm.png (logo), oterofondo.jpg, loading.jpg, icon16x16.png, icon32x32.png},
         servidor/server-icon.png, servidor/config/MiniMOTD/icons/otero.png, iconos/oterorealm.ico, cliente/payload/icono-64.png
Requiere: pip install pillow numpy scipy"""
import os
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: os.path.join(RAIZ, *p)
ASSETS = J('cliente', 'payload', 'config', 'fancymenu', 'assets')
icono = Image.open(J('iconos', 'oterorealmicono.jpg')).convert('RGB')
fondo = Image.open(J('iconos', 'oterofondo.jpg')).convert('RGB')
S = icono.width / 1932  # las cajas de abajo se midieron sobre una vista de 1932 px


def recortar_letras(caja):
    """Recorta las letras de piedra (con su contorno negro) y devuelve RGBA con fondo transparente."""
    c = icono.crop(tuple(int(v * S) for v in caja))
    a = np.asarray(c).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = (a.max(-1) - a.min(-1)) / np.maximum(a.max(-1), 1)
    piedra = ndi.binary_opening((lum > 105) & (sat < 0.30) & (r >= b), iterations=2)
    lab, n = ndi.label(piedra)
    tam = ndi.sum(piedra, lab, range(1, n + 1))
    piedra = np.isin(lab, [i + 1 for i, t in enumerate(tam) if t > 900])
    piedra = ndi.binary_fill_holes(ndi.binary_closing(piedra, iterations=6))
    oscuro = lum < 95
    madera = ((r - b) > 28) & (r > g) & (g > b) & (lum > 40)
    fg = (piedra | (oscuro & ~madera)) & ndi.binary_dilation(piedra, iterations=24)
    fg = ndi.binary_fill_holes(ndi.binary_closing(fg, iterations=3))
    # lo que queda fuera del contorno negro cerrado (brillos, alas, madera) no es parte de las letras
    anillo = ndi.binary_closing((lum < 80) & ~madera & ndi.binary_dilation(piedra, iterations=24), iterations=4)
    fg &= ndi.binary_dilation(ndi.binary_fill_holes(anillo), iterations=2)
    lab, n = ndi.label(fg)
    tam = ndi.sum(fg, lab, range(1, n + 1))
    fg = ndi.binary_opening(np.isin(lab, [i + 1 for i, t in enumerate(tam) if t > 3000]), structure=np.ones((3, 3)), iterations=7)
    alfa = Image.fromarray((fg * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))
    alfa = alfa.point(lambda v: 0 if v < 90 else min(255, int((v - 90) * 255 / 120)))
    out = c.convert('RGBA')
    out.putalpha(alfa)
    return out.crop(out.getbbox())


def sombra(img, radio=14, op=150, desp=(0, 8)):
    lienzo = Image.new('RGBA', (img.width + 80, img.height + 80), (0, 0, 0, 0))
    s = Image.new('RGBA', lienzo.size, (0, 0, 0, 0))
    negro = Image.new('RGBA', img.size, (0, 0, 0, op))
    s.paste(negro, (40 + desp[0], 40 + desp[1]), img.split()[3])
    lienzo = Image.alpha_composite(lienzo, s.filter(ImageFilter.GaussianBlur(radio)))
    lienzo.alpha_composite(img, (40, 40))
    return lienzo


otero = recortar_letras((440, 570, 1500, 900))
realm = recortar_letras((600, 895, 1350, 1140))

# --- logo del menu (mismo formato 3.04:1 que el original betterm.png) ---
W, H = 2500, 822
logo = Image.new('RGBA', (W, H), (0, 0, 0, 0))
o = otero.resize((1480, int(otero.height * 1480 / otero.width)), Image.LANCZOS)
rl = realm.resize((1040, int(realm.height * 1040 / realm.width)), Image.LANCZOS)
alto = o.height + rl.height - 36
y0 = (H - alto) // 2
logo.alpha_composite(o, ((W - o.width) // 2, y0))
logo.alpha_composite(rl, ((W - rl.width) // 2, y0 + o.height - 36))
logo_s = sombra(logo.crop(logo.getbbox()))
canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
f = min(W / logo_s.width, H / logo_s.height)
logo_s = logo_s.resize((int(logo_s.width * f), int(logo_s.height * f)), Image.LANCZOS)
canvas.alpha_composite(logo_s, ((W - logo_s.width) // 2, (H - logo_s.height) // 2))
canvas.save(os.path.join(ASSETS, 'betterm.png'), optimize=True)

# --- fondos ---
fondo.resize((1920, int(1920 * fondo.height / fondo.width)), Image.LANCZOS).save(os.path.join(ASSETS, 'oterofondo.jpg'), quality=88, optimize=True)
carga = fondo.resize((1920, 1072), Image.LANCZOS).filter(ImageFilter.GaussianBlur(3))
carga = Image.blend(carga, Image.new('RGB', carga.size, (8, 12, 20)), 0.45).convert('RGBA')
lg = logo.crop(logo.getbbox())
lg = lg.resize((int(lg.width * 0.62), int(lg.height * 0.62)), Image.LANCZOS)
carga.alpha_composite(sombra(lg), ((carga.width - lg.width) // 2 - 40, (carga.height - lg.height) // 2 - 70))
carga.convert('RGB').save(os.path.join(ASSETS, 'loading.jpg'), quality=88, optimize=True)

# --- barra de progreso de la pantalla de carga (reemplaza el logo LUNA que traia el pack) ---
fill = Image.new('RGBA', (512, 32))
px = fill.load()
for x in range(512):
    t = x / 511
    c = (int(53 + (46 - 53) * t), int(224 + (168 - 224) * t), int(161 + (255 - 161) * t), 255)
    for y in range(32):
        k = 1.25 if y < 4 else (0.75 if y > 26 else 1.0)
        px[x, y] = (min(255, int(c[0] * k)), min(255, int(c[1] * k)), min(255, int(c[2] * k)), 255)
fill.save(os.path.join(ASSETS, 'barra.png'))
fondo_b = Image.new('RGBA', (512, 32), (200, 210, 225, 255))
fondo_b.paste(Image.new('RGBA', (508, 28), (10, 16, 28, 235)), (2, 2))
fondo_b.save(os.path.join(ASSETS, 'barra_fondo.png'))

# --- iconos ---
cuadrado = icono.resize((512, 512), Image.LANCZOS)
cuadrado.save(J('iconos', 'oterorealm-512.png'))
i64 = icono.resize((64, 64), Image.LANCZOS)
for dest in (J('servidor', 'server-icon.png'), J('servidor', 'config', 'MiniMOTD', 'icons', 'otero.png'),
             J('cliente', 'payload', 'icono-64.png'), J('iconos', 'oterorealm-64.png')):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    i64.save(dest)
icono.convert('RGBA').save(J('iconos', 'oterorealm.ico'), sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
for n in (16, 32):
    icono.resize((n, n), Image.LANCZOS).convert('RGBA').save(os.path.join(ASSETS, 'icon%dx%d.png' % (n, n)))
    d = J('cliente', 'payload', 'config', 'fancymenu', 'minecraftwindow', 'icons')
    os.makedirs(d, exist_ok=True)
    icono.resize((n, n), Image.LANCZOS).convert('RGBA').save(os.path.join(d, 'icon%dx%d.png' % (n, n)))
print('marca generada')
