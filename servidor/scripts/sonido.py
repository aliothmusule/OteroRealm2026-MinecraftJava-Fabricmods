"""Reproduce un sonido de scripts/sonidos/ en la PC (Windows), sin ventana. Uso: pythonw scripts/sonido.py encendiendo
Lo lanza la tarea "Otero Realm\\Sonido" en la sesión abierta de Windows: así suena aunque el servidor corra sin sesión (S4U)."""
import os
import sys

nombre = (sys.argv[1] if len(sys.argv) > 1 else 'encendiendo').replace('/', '').replace('\\', '')
wav = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sonidos', nombre + '.wav')
if os.name == 'nt' and os.path.isfile(wav):
    import winsound
    winsound.PlaySound(wav, winsound.SND_FILENAME)
