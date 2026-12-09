#!/usr/bin/env python3
"""Genera los íconos del altavoz en pixel art con el mismo formato que los de Simple Voice Chat:
textures/icons/altavoz_button.png (32x32: izquierda 16x16 apagado en gris, derecha 16x16 encendido en dorado) e icon.png (128x128).
Requiere Pillow. Uso: python herramientas/crear_iconos.py"""
import os
from PIL import Image

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(AQUI, 'src', 'main', 'resources', 'assets', 'otero_altavoz')


def forma(x, y):
    """Megáfono apuntando a la derecha: boquilla, cono que se abre y asa."""
    if 2 <= x <= 4 and 6 <= y <= 9:            # boquilla
        return True
    if 5 <= x <= 11:                           # cono
        h = 2 + (x - 5) * 0.75
        return 7.5 - h <= y <= 7.5 + h
    if 5 <= x <= 6 and 10 <= y <= 12:          # asa
        return True
    return False


def megafono(base, luz, sombra, ondas):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y in range(16):
        for x in range(16):
            if forma(x, y):
                # luz arriba, sombra abajo y un poco de textura en ajedrez, como los íconos del mod
                c = luz if y <= 5 or (x <= 4 and y == 6) else sombra if y >= 10 else base
                if c is base and (x + y) % 2 == 0:
                    c = tuple(max(0, v - 10) if i < 3 else v for i, v in enumerate(c))
                px[x, y] = c
    contorno = [(x, y) for y in range(16) for x in range(16) if not forma(x, y)
                and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and forma(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in contorno:
        px[x, y] = (0, 0, 0, 255)
    if ondas:                                   # ondas de sonido a la derecha (solo encendido)
        for x, y in ((13, 5), (14, 6), (14, 7), (14, 8), (14, 9), (13, 10)):
            px[x, y] = ondas
    return im


apagado = megafono((74, 74, 78, 255), (96, 96, 100, 255), (52, 52, 56, 255), None)
encendido = megafono((255, 200, 61, 255), (255, 231, 154, 255), (201, 138, 0, 255), (255, 255, 255, 255))
atlas = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
atlas.paste(apagado, (0, 0))
atlas.paste(encendido, (16, 0))
os.makedirs(os.path.join(ASSETS, 'textures', 'icons'), exist_ok=True)
atlas.save(os.path.join(ASSETS, 'textures', 'icons', 'altavoz_button.png'))
encendido.resize((128, 128), Image.NEAREST).save(os.path.join(ASSETS, 'icon.png'))
print('Iconos generados en', ASSETS)
