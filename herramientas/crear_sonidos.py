#!/usr/bin/env python3
"""Genera los sonidos del servidor (sin licencias de terceros: síntesis propia).
servidor/scripts/sonidos/encendiendo.wav: ~5 s, arpegio ascendente tipo "note block"/campana (Do mayor) con un acorde final.
Uso: python herramientas/crear_sonidos.py"""
import math, os, struct, wave

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, 'servidor', 'scripts', 'sonidos')
SR = 44100


def nota(hz, dur, vol=0.35, ataque=0.008, caida=3.2):
    """Campana suave: fundamental + armónicos con caída exponencial (parecido al pling de un note block)."""
    n = int(SR * dur)
    out = []
    for i in range(n):
        t = i / SR
        env = min(1.0, t / ataque) * math.exp(-caida * t)
        s = (math.sin(2 * math.pi * hz * t) + 0.45 * math.sin(2 * math.pi * hz * 2 * t) * math.exp(-4 * t)
             + 0.18 * math.sin(2 * math.pi * hz * 3.01 * t) * math.exp(-6 * t))
        out.append(vol * env * s)
    return out


def mezclar(pista, sonido, inicio):
    i0 = int(SR * inicio)
    if len(pista) < i0 + len(sonido):
        pista.extend([0.0] * (i0 + len(sonido) - len(pista)))
    for i, v in enumerate(sonido):
        pista[i0 + i] += v


def encendiendo():
    do, mi, sol = 523.25, 659.25, 783.99
    pista = []
    for k, hz in enumerate([do, mi, sol, do * 2]):          # arpegio ascendente
        mezclar(pista, nota(hz, 1.4, 0.30), 0.16 * k)
    mezclar(pista, nota(sol, 1.2, 0.22), 0.80)               # pequeño eco
    mezclar(pista, nota(do * 2, 1.2, 0.22), 0.96)
    for hz in (do, mi, sol, do * 2):                          # acorde final que se desvanece
        mezclar(pista, nota(hz, 3.5, 0.16, ataque=0.02, caida=0.9), 1.45)
    total = int(SR * 5.0)
    pista = (pista + [0.0] * total)[:total]
    pico = max(abs(v) for v in pista) or 1
    fade = int(SR * 0.6)
    return [v / pico * 0.85 * (min(1.0, (total - i) / fade)) for i, v in enumerate(pista)]


def guardar(nombre, muestras):
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, nombre)
    with wave.open(ruta, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, v)) * 32767)) for v in muestras))
    print(ruta, '%.1f s' % (len(muestras) / SR), os.path.getsize(ruta) // 1024, 'KB')


if __name__ == '__main__':
    guardar('encendiendo.wav', encendiendo())
