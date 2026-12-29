"""COMPOSITOR de COTA −40: escenas nuevas montadas con decorados + personajes + objetos, todo dibujado con código.

Una escena se describe con un diccionario (lo escribe la IA local o una persona):
  {"fondo": "carretera", "hora": "noche",
   "elementos": [{"tipo": "coche", "x": 0.5, "y": 0.78, "tam": 0.5},
                 {"tipo": "figura", "x": 0.5, "y": 0.62, "tam": 0.25},
                 {"tipo": "ojos", "x": 0.85, "y": 0.55, "tam": 0.1}],
   "luz": {"x": 0.5, "y": 0.75, "color": "verde"}, "ceniza": true}
x, y = posición (0-1; y es donde el objeto toca el suelo); tam = tamaño relativo (0-1).

  python compositor.py galeria   → dibuja una muestra de cada decorado con objetos (assets\\compositor\\_galeria.png)
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from grabado import Lienzo
from escenas_ms01 import figura, barril

SALIDA = Path(__file__).resolve().parents[1] / "assets" / "compositor"


# ======================= DECORADOS =======================
def f_calle_pueblo(L, r):
    L.rect(0, 0, 1, 0.5, 0.03, 0, contorno=False)
    L.luz(0.55, 0.46, 0.5, 0.3)
    L.rect(0.525, 0.30, 0.585, 0.43, 0.40, 90); L.poli([(0.515, 0.305), (0.555, 0.26), (0.595, 0.305)], 0.12, 160)
    L.poli([(0, 0.20), (0.48, 0.36), (0.48, 0.40), (0, 0.28)], 0.10, 160)
    L.poli([(0, 0.28), (0.48, 0.40), (0.50, 0.46), (0.18, 1), (0, 1)], 0.50, 90)
    L.poli([(1, 0.22), (0.62, 0.37), (0.62, 0.41), (1, 0.30)], 0.08, 20)
    L.poli([(1, 0.30), (0.62, 0.41), (0.61, 0.46), (0.86, 1), (1, 1)], 0.36, 90)
    for f in (0.15, 0.45):
        s = 1 - f * 0.7
        L.rect(f * 0.44 + 0.02, 0.33 + 0.05 * (1 - f), f * 0.44 + 0.02 + 0.06 * s, 0.33 + 0.05 * (1 - f) + 0.09 * s, 0.02)
        L.rect(1 - f * 0.36 - 0.02 - 0.05 * s, 0.35 + 0.04 * (1 - f), 1 - f * 0.36 - 0.02, 0.35 + 0.04 * (1 - f) + 0.08 * s, 0.02)
    L.poli([(0.18, 1), (0.86, 1), (0.61, 0.46), (0.50, 0.46)], 0.46, 0)
    for k in range(1, 8):
        f = (k / 8) ** 1.7
        L.linea([(0.50 - 0.32 * f, 0.46 + 0.54 * f), (0.61 + 0.25 * f, 0.46 + 0.54 * f)], 3)


def f_plaza(L, r):
    L.rect(0, 0, 1, 0.55, 0.03, 0, contorno=False)
    L.luz(0.5, 0.75, 0.7, 0.3)
    L.piedras(0.08, 0.18, 0.92, 0.62, filas=9, tono=(0.40, 0.70))
    L.poli([(0.05, 0.18), (0.5, 0.08), (0.95, 0.18)], 0.12, 160)
    L.rect(0.44, 0.40, 0.56, 0.62, 0.05)                                         # portón
    L.rect(0.20, 0.30, 0.28, 0.38, 0.03); L.rect(0.72, 0.30, 0.80, 0.38, 0.03)
    L.poli([(0, 0.62), (1, 0.62), (1, 1), (0, 1)], 0.42, 0)
    L.elipse(0.5, 0.82, 0.22, 0.04, 0.55); L.rect(0.47, 0.70, 0.53, 0.82, 0.5, 90)   # fuente
    L.elipse(0.5, 0.70, 0.06, 0.012, 0.6)


def f_carretera(L, r):
    L.rect(0, 0, 1, 0.55, 0.03, 0, contorno=False)
    L.luz(0.5, 0.55, 0.9, 0.35)                                   # resplandor del horizonte: las siluetas se recortan
    L.poli([(0, 0.55), (1, 0.55), (1, 1), (0, 1)], 0.30, 0)                        # llanura
    L.poli([(0.47, 0.55), (0.53, 0.55), (0.95, 1), (0.05, 1)], 0.18, 0)            # asfalto
    for k in range(7):
        f = (k / 7) ** 1.8
        y0, y1 = 0.56 + 0.44 * f, 0.56 + 0.44 * min(1, f + 0.035)
        L.poli([(0.498 - 0.01 * f, y0), (0.502 + 0.01 * f, y0), (0.503 + 0.012 * f, y1), (0.497 - 0.012 * f, y1)], 0.92)
    for k in range(5):                                                               # postes
        f = (k / 5) ** 1.6
        x, y = 0.56 + 0.40 * f, 0.55 + 0.42 * f
        L.linea([(x, y), (x, y - 0.06 - 0.25 * f)], 3 + 8 * f, tono=0.05)
    L.linea([(0.56, 0.49), (0.96, 0.72)], 2, tono=0.3)
    L.poli([(0, 0.55), (0.12, 0.50), (0.22, 0.53), (0.35, 0.51), (0.47, 0.55)], 0.10, 0)   # lomas


def f_campo(L, r):
    L.rect(0, 0, 1, 0.6, 0.04, 0, contorno=False)
    L.luz(0.5, 0.58, 0.9, 0.35)
    L.poli([(0, 0.6), (0.3, 0.56), (0.6, 0.59), (1, 0.55), (1, 1), (0, 1)], 0.34, 0)
    for k in range(9):
        y = 0.62 + k * 0.045
        L.linea([(0, y + 0.02), (1, y - 0.01)], 2, tono=0.15)                         # surcos
    for x, s in ((0.15, 0.6), (0.78, 0.9), (0.55, 0.4)):                              # encinas
        elemento(L, {"tipo": "arbol", "x": x, "y": 0.59, "tam": 0.25 * s}, r)


def f_bosque(L, r):
    L.rect(0, 0, 1, 1, 0.06, 90, contorno=False)
    L.poli([(0, 0.78), (1, 0.75), (1, 1), (0, 1)], 0.22, 0)
    for k in range(14):
        x = r.uniform(0, 1)
        prof = r.uniform(0.2, 1.0)
        ancho = 0.015 + 0.05 * prof
        L.rect(x - ancho, 0, x + ancho, 0.76 + 0.03 * prof, 0.10 + 0.35 * (1 - prof), 90)


def f_interior_casa(L, r):
    L.rect(0, 0, 1, 0.68, 0.30, 90, contorno=False)
    L.poli([(0, 0.68), (1, 0.68), (1, 1), (0, 1)], 0.40, 0)
    for k in range(10):
        L.linea([(k * 0.11, 0.68), (k * 0.11 - 0.15, 1)], 3, tono=0.2)                # tarima
    L.rect(0.60, 0.16, 0.88, 0.46, 0.62)                                              # ventana de noche
    L.linea([(0.74, 0.16), (0.74, 0.46)], 8, tono=0.05); L.linea([(0.60, 0.31), (0.88, 0.31)], 8, tono=0.05)
    L.rect(0.08, 0.50, 0.46, 0.68, 0.22, 0); L.rect(0.08, 0.44, 0.46, 0.52, 0.30, 0)   # sofá
    L.rect(0.18, 0.12, 0.34, 0.30, 0.5); L.rect(0.20, 0.14, 0.32, 0.28, 0.25)          # cuadro


def f_dormitorio(L, r):
    L.rect(0, 0, 1, 0.62, 0.26, 90, contorno=False)
    L.poli([(0, 0.62), (1, 0.62), (1, 1), (0, 1)], 0.36, 0)
    L.rect(0.12, 0.14, 0.40, 0.42, 0.60)                                              # ventana con luna: las siluetas se recortan
    L.linea([(0.26, 0.14), (0.26, 0.42)], 7, tono=0.05)
    L.poli([(0.40, 0.58), (1, 0.55), (1, 0.85), (0.32, 0.90)], 0.66, 20)               # cama
    L.elipse(0.85, 0.57, 0.12, 0.03, 0.80)
    L.rect(0.40, 0.48, 0.44, 0.92, 0.18, 90)


def f_iglesia(L, r):
    L.rect(0, 0, 1, 1, 0.12, 90, contorno=False)
    L.poli([(0.30, 0.55), (0.5, 0.10), (0.70, 0.55)], 0.30, 90)                       # nave al fondo
    L.rect(0.42, 0.40, 0.58, 0.55, 0.65, 0)                                           # altar
    L.linea([(0.5, 0.20), (0.5, 0.36)], 8, tono=0.8); L.linea([(0.46, 0.25), (0.54, 0.25)], 8, tono=0.8)
    L.poli([(0, 0.55), (1, 0.55), (1, 1), (0, 1)], 0.28, 0)
    for k in range(5):                                                                 # bancos
        f = k / 5
        y = 0.60 + 0.38 * f ** 1.2
        L.rect(0.05 - 0.05 * f, y, 0.42 - 0.02 * f, y + 0.02 + 0.03 * f, 0.45, 0)
        L.rect(0.58 + 0.02 * f, y, 0.95 + 0.05 * f, y + 0.02 + 0.03 * f, 0.45, 0)
    for x in (0.2, 0.8):
        L.luz_verde(elipse=(x, 0.30, 0.008, 0.006))


def f_pozo(L, r):
    L.rect(0, 0, 1, 0.58, 0.04, 0, contorno=False)
    L.piedras(0.0, 0.25, 1.0, 0.58, filas=7, tono=(0.30, 0.55))                     # tapia del patio
    L.poli([(0, 0.58), (1, 0.58), (1, 1), (0, 1)], 0.38, 0)
    L.rect(0.30, 0.62, 0.70, 0.84, 0.55, 90)                                          # brocal
    L.elipse(0.5, 0.62, 0.20, 0.035, 0.02)
    L.luz_verde(elipse=(0.5, 0.62, 0.14, 0.018), fuerza=180)
    L.linea([(0.33, 0.62), (0.33, 0.36)], 12, tono=0.1); L.linea([(0.67, 0.62), (0.67, 0.36)], 12, tono=0.1)
    L.linea([(0.31, 0.37), (0.69, 0.37)], 12, tono=0.1)
    L.linea([(0.5, 0.37), (0.5, 0.58)], 3, tono=0.6)


def f_pozo_dentro(L, r):
    L.rect(0, 0, 1, 1, 0.04, 0, contorno=False)
    for k in range(10):
        f = (k / 10) ** 1.4
        rr = 0.75 * (1 - f) + 0.03
        L.anillo(0.5, 0.5, rr, max(3, 22 * (1 - f)), tono=0.25 + 0.4 * (1 - f))
    if not getattr(L, "en_pozo", False):                                              # con ojos, esta luz parecía una boca
        L.luz_verde(elipse=(0.5, 0.5, 0.035, 0.02))
    for k in range(12):                                                               # peldaños metálicos
        f = k / 12
        L.linea([(0.12 + 0.3 * f, 0.15 + 0.32 * f), (0.18 + 0.29 * f, 0.13 + 0.32 * f)], 8 * (1 - f) + 2, tono=0.7)


def f_hospital(L, r):
    L.poli([(0, 0), (1, 0), (0.60, 0.36), (0.40, 0.36)], 0.40, 0)
    L.poli([(0, 0), (0.40, 0.36), (0.40, 0.56), (0, 1)], 0.62, 90)
    L.poli([(1, 0), (0.60, 0.36), (0.60, 0.56), (1, 1)], 0.55, 90)
    L.poli([(0, 1), (0.40, 0.56), (0.60, 0.56), (1, 1)], 0.70, 0)
    L.rect(0.40, 0.36, 0.60, 0.56, 0.08, 90)
    for f in (0.3, 0.6):
        x0 = 0.40 * (1 - f)
        L.poli([(x0, 0.36 * (1 - f) + 0.05), (x0 + 0.05 * (1 - f) + 0.02, 0.36 * (1 - f) + 0.07),
                (x0 + 0.05 * (1 - f) + 0.02, 0.56 + 0.44 * f - 0.1), (x0, 0.56 + 0.44 * f - 0.05)], 0.15, 90)
    L.poli([(0.55, 0.85), (0.85, 0.80), (0.9, 0.86), (0.6, 0.92)], 0.85, 0)           # camilla
    for k, f in enumerate((0.25, 0.55)):
        L.elipse(0.5, 0.36 * (1 - f) + 0.01, 0.06 * (1 - f) + 0.01, 0.006, 0.95)


def f_coche_dentro(L, r):
    L.rect(0, 0, 1, 1, 0.04, 0, contorno=False)
    L.poli([(0.05, 0.12), (0.95, 0.12), (0.88, 0.50), (0.12, 0.50)], 0.06, 0)         # parabrisas
    L.poli([(0.40, 0.50), (0.46, 0.30), (0.54, 0.30), (0.60, 0.50)], 0.22, 0)        # carretera fuera
    L.luz(0.5, 0.42, 0.25, 0.4)
    L.poli([(0, 0.50), (1, 0.50), (1, 1), (0, 1)], 0.16, 0)                           # salpicadero
    L.anillo(0.30, 0.74, 0.20, 26, tono=0.08)                                         # volante
    L.circulo(0.30, 0.74, 0.04, 0.2)
    L.rect(0.60, 0.56, 0.80, 0.62, 0.3)
    L.linea([(0.5, 0.12), (0.5, 0.20)], 5, tono=0.2); L.rect(0.44, 0.18, 0.56, 0.22, 0.3)   # retrovisor


FONDOS = {
    "calle_pueblo": (f_calle_pueblo, "una calle del pueblo de noche, casas a los lados y la torre de la iglesia"),
    "plaza": (f_plaza, "la plaza del pueblo con el ayuntamiento de piedra y una fuente"),
    "carretera": (f_carretera, "una carretera recta en la llanura de noche, postes de luz"),
    "campo": (f_campo, "campo abierto de Castilla de noche, surcos y encinas"),
    "bosque": (f_bosque, "un bosque oscuro de troncos altos"),
    "interior_casa": (f_interior_casa, "el salón de una casa del pueblo, ventana de noche y sofá"),
    "dormitorio": (f_dormitorio, "un dormitorio con cama y ventana"),
    "iglesia": (f_iglesia, "el interior de la iglesia con bancos y altar"),
    "pozo": (f_pozo, "el pozo del patio, brocal de piedra con luz verde dentro"),
    "pozo_dentro": (f_pozo_dentro, "dentro del pozo, mirando hacia abajo, peldaños y una luz verde al fondo"),
    "hospital": (f_hospital, "el pasillo del centro de salud con camillas"),
    "coche_dentro": (f_coche_dentro, "dentro de un coche de noche, volante y parabrisas"),
}


# ======================= ELEMENTOS =======================
def elemento(L, e, r):
    t = e.get("tipo")
    x, y, s = float(e.get("x", 0.5)), float(e.get("y", 0.8)), float(e.get("tam", 0.3))
    k = L.w / L.h
    if t in ("figura", "mujer", "hombre", "viejo"):
        L.luz(x, y - s * 0.6, s * 0.55, 0.38)                    # resplandor detrás para que no sea una mancha
        figura(L, x, y, s, coleta=(t == "mujer"), gorra=(t == "viejo"), encorvado=0.4 if t == "viejo" else 0.0)
    elif t == "nino":
        figura(L, x, y, s * 0.55)
    elif t == "figura_alta":                                     # la cosa: altísima, delgada, brazos hasta el suelo
        a = s * 0.05 / k
        L.luz(x, y - s * 0.55, s * 0.7, 0.5, verde=0.45)          # halo verde detrás: se recorta en cualquier fondo
        L.silueta(elipse=(x, y - s + s * 0.04, a * 0.9, s * 0.04))
        L.silueta(pts=[(x - a, y - s + s * 0.1), (x + a, y - s + s * 0.1), (x + a * 0.8, y - s * 0.35), (x - a * 0.8, y - s * 0.35)])
        for lado in (-1, 1):
            L.silueta(pts=[(x + lado * a * 0.6, y - s * 0.35), (x + lado * a * 0.2, y - s * 0.35), (x + lado * a * 0.4, y), (x + lado * a * 0.9, y)])
            L.silueta(pts=[(x + lado * a, y - s + s * 0.12), (x + lado * a * 1.3, y - s + s * 0.15), (x + lado * a * 2.4, y - 0.01), (x + lado * a * 2.0, y)])
        L.luz_verde(elipse=(x - a * 0.4, y - s + s * 0.05, a * 0.18, s * 0.008))
        L.luz_verde(elipse=(x + a * 0.4, y - s + s * 0.05, a * 0.18, s * 0.008))
    elif t == "multitud":
        for i in range(int(e.get("cuantos", 5))):
            figura(L, x - s * 0.6 + i * s * 0.3, y + (i % 2) * 0.01, s * (0.9 + 0.2 * ((i * 7) % 3) / 3))
    elif t == "ojos":
        g = s * 0.15
        if getattr(L, "en_pozo", False):                         # en el fondo del pozo, los ojos sustituyen a la luz
            x, y = 0.5, 0.5
        L.luz_verde(elipse=(x - g, y, g * 0.6, g * 0.35 * k)); L.luz_verde(elipse=(x + g, y, g * 0.6, g * 0.35 * k))
    elif t == "coche":
        w_, h_ = s * 0.9, s * 0.30
        L.poli([(x - w_ / 2, y - h_ * 0.15), (x + w_ / 2, y - h_ * 0.15), (x + w_ / 2, y - h_ * 0.55), (x + w_ * 0.25, y - h_ * 0.6),
                (x + w_ * 0.15, y - h_ * 0.95), (x - w_ * 0.25, y - h_ * 0.95), (x - w_ * 0.35, y - h_ * 0.6), (x - w_ / 2, y - h_ * 0.55)], 0.20, 0)
        L.poli([(x - w_ * 0.22, y - h_ * 0.62), (x + w_ * 0.12, y - h_ * 0.62), (x + w_ * 0.08, y - h_ * 0.88), (x - w_ * 0.18, y - h_ * 0.88)], 0.05)
        for dx in (-0.3, 0.3):
            L.circulo(x + dx * w_, y - h_ * 0.12, w_ * 0.09, 0.05)
        if e.get("luces", True):
            L.luz_verde(elipse=(x + w_ * 0.47, y - h_ * 0.42, w_ * 0.03, h_ * 0.05), fuerza=200)
            L.luz(x + w_ * 0.6, y - h_ * 0.35, s * 0.6, 0.45)
    elif t == "farola":
        L.linea([(x, y), (x, y - s)], 10 * s + 4, tono=0.05)
        L.linea([(x, y - s), (x + s * 0.15, y - s)], 8 * s + 3, tono=0.05)
        L.luz_verde(elipse=(x + s * 0.15, y - s + 0.01, s * 0.04, s * 0.012))
        L.luz(x + s * 0.15, y - s * 0.3, s * 0.8, 0.45, verde=0.25)
    elif t == "arbol":
        L.linea([(x, y), (x, y - s * 0.5)], 18 * s + 4, tono=0.1)
        L.elipse(x, y - s * 0.75, s * 0.5 / (1 / k) * 0.9, s * 0.30, 0.12, 30)
    elif t == "ventana_luz":
        L.luz_verde(pts=[(x - s * 0.15, y - s * 0.4), (x + s * 0.15, y - s * 0.4), (x + s * 0.15, y), (x - s * 0.15, y)])
        L.linea([(x, y - s * 0.4), (x, y)], 6, tono=0.05); L.linea([(x - s * 0.15, y - s * 0.2), (x + s * 0.15, y - s * 0.2)], 6, tono=0.05)
        if e.get("silueta"):
            L.silueta(circulo=(x, y - s * 0.28, s * 0.05))
            L.silueta(pts=[(x - s * 0.07, y - s * 0.22), (x + s * 0.07, y - s * 0.22), (x + s * 0.09, y), (x - s * 0.09, y)])
    elif t == "puerta":
        L.rect(x - s * 0.18, y - s, x + s * 0.18, y, 0.08 if e.get("cerrada", True) else 0.0)
        if not e.get("cerrada", True):
            L.luz_verde(pts=[(x - s * 0.16, y - s * 0.97), (x + s * 0.16, y - s * 0.97), (x + s * 0.16, y), (x - s * 0.16, y)])
    elif t == "linterna":                                        # haz de luz de tu linterna
        L.luz(x, y, s, 0.6)
    elif t == "luz_verde":
        L.luz(x, y, s, 0.4, verde=0.6)
    elif t == "luna":
        L.circulo(x, y, s * 0.12, 0.95)
    elif t == "huellas":
        for i in range(6):
            f = i / 6
            L.silueta(elipse=(x + (0.02 if i % 2 else -0.02) * (1 + f), y - s * (1 - f) * 0.5, 0.008 + 0.012 * f, 0.004 + 0.008 * f))
    elif t == "charco_verde":
        L.luz_verde(elipse=(x, y, s * 0.3, s * 0.04), fuerza=200)
    elif t == "cruz":
        L.linea([(x, y), (x, y - s)], 10, tono=0.6); L.linea([(x - s * 0.25, y - s * 0.7), (x + s * 0.25, y - s * 0.7)], 10, tono=0.6)
    elif t == "valla":
        for i in range(10):
            xx = x - s / 2 + i * s / 9
            L.linea([(xx, y), (xx, y - s * 0.25)], 6, tono=0.1)
        L.linea([(x - s / 2, y - s * 0.18), (x + s / 2, y - s * 0.18)], 5, tono=0.1)
    elif t == "bidon":
        barril(L, x, y, s * 0.12, s * 0.35, 0.55)
    elif t == "mano":                                            # una mano que asoma por el borde
        L.luz(x, y, s * 1.6, 0.5, verde=0.5)
        lado = 1 if x > 0.5 else -1
        L.silueta(pts=[(1 if lado > 0 else 0, y - s * 0.05), (x, y - s * 0.08), (x - lado * s * 0.05, y - s * 0.02),
                       (x, y + s * 0.04), (1 if lado > 0 else 0, y + s * 0.05)])
        for i in range(4):
            L.linea([(x, y - s * 0.06 + i * s * 0.035), (x - lado * s * 0.18, y - s * 0.1 + i * s * 0.03)], 8, tono=0.0)
    elif t == "letrero":
        L.rect(x - s * 0.4, y - s * 0.15, x + s * 0.4, y, 0.85)
        L.texto(x, y - s * 0.075, str(e.get("texto", ""))[:18].upper(), s * 0.09, tono=0.05)


TIPOS = {"figura": "persona de pie", "mujer": "mujer (coleta)", "hombre": "hombre", "viejo": "viejo con boina (Ramiro)",
         "nino": "niño o niña", "figura_alta": "LA COSA: figura altísima y delgada, ojos verdes", "multitud": "varias personas en fila",
         "ojos": "dos ojos verdes brillando en la oscuridad", "coche": "un coche con los faros encendidos", "farola": "farola",
         "arbol": "árbol (encina)", "ventana_luz": "ventana iluminada en verde (opción 'silueta': true)",
         "puerta": "puerta (opción 'cerrada': false = abierta con luz verde)", "linterna": "haz de linterna",
         "luz_verde": "resplandor verde", "luna": "luna", "huellas": "huellas descalzas", "charco_verde": "charco verde brillante",
         "cruz": "cruz", "valla": "valla", "bidon": "bidón", "mano": "una mano que asoma por el borde", "letrero": "cartel con texto ('texto')"}


def validar(spec):
    fallos = []
    if not isinstance(spec, dict) or spec.get("fondo") not in FONDOS:
        return [f"fondo «{(spec or {}).get('fondo')}» no existe"]
    els = spec.get("elementos") or []
    if len(els) > 7:
        fallos.append("demasiados elementos (máx. 7)")
    for e in els:
        if e.get("tipo") not in TIPOS:
            fallos.append(f"elemento «{e.get('tipo')}» no existe")
        for c in ("x", "y", "tam"):
            v = e.get(c, 0.5)
            if not isinstance(v, (int, float)) or not 0 <= v <= 1.2:
                fallos.append(f"«{c}» de «{e.get('tipo')}» fuera de 0-1")
    return fallos


def nombre(spec):
    return "comp_" + hashlib.sha1(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


def dibujar(spec, w=1080, h=1920):
    r = np.random.default_rng(int(hashlib.sha1(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:8], 16))
    L = Lienzo(w, h, semilla=int(r.integers(1, 9999)), fondo=15, periodo=w / 140)
    import random
    rr = random.Random(int(r.integers(1, 9999)))
    L.en_pozo = spec["fondo"] == "pozo_dentro" and any(e.get("tipo") == "ojos" for e in spec.get("elementos", []))
    FONDOS[spec["fondo"]][0](L, rr)
    for e in sorted(spec.get("elementos", []), key=lambda e: float(e.get("y", 0.8))):   # lo de atrás primero
        elemento(L, e, rr)
    luz = spec.get("luz")
    if luz:
        L.luz(float(luz.get("x", 0.5)), float(luz.get("y", 0.5)), float(luz.get("radio", 0.4)), 0.45,
              verde=0.5 if luz.get("color", "verde") == "verde" else 0.0)
    return L.render(viñeta=0.75, chips=1.0 if spec.get("hora", "noche") == "noche" else 0.25)


if __name__ == "__main__":
    if "galeria" in sys.argv:
        SALIDA.mkdir(parents=True, exist_ok=True)
        muestras = [
            {"fondo": "carretera", "elementos": [{"tipo": "coche", "x": 0.5, "y": 0.86, "tam": 0.6}, {"tipo": "figura_alta", "x": 0.5, "y": 0.62, "tam": 0.30}]},
            {"fondo": "calle_pueblo", "elementos": [{"tipo": "multitud", "x": 0.55, "y": 0.78, "tam": 0.25, "cuantos": 5}, {"tipo": "farola", "x": 0.22, "y": 0.85, "tam": 0.5}], "ceniza": True},
            {"fondo": "plaza", "elementos": [{"tipo": "nino", "x": 0.5, "y": 0.92, "tam": 0.3}, {"tipo": "ojos", "x": 0.5, "y": 0.5, "tam": 0.2}]},
            {"fondo": "campo", "elementos": [{"tipo": "luna", "x": 0.75, "y": 0.15, "tam": 0.6}, {"tipo": "figura", "x": 0.4, "y": 0.80, "tam": 0.3}, {"tipo": "huellas", "x": 0.5, "y": 0.98, "tam": 0.4}]},
            {"fondo": "bosque", "elementos": [{"tipo": "ojos", "x": 0.6, "y": 0.45, "tam": 0.15}, {"tipo": "linterna", "x": 0.5, "y": 0.8, "tam": 0.4}]},
            {"fondo": "interior_casa", "elementos": [{"tipo": "figura", "x": 0.74, "y": 0.80, "tam": 0.45}, {"tipo": "ventana_luz", "x": 0.74, "y": 0.46, "tam": 0.6, "silueta": True}]},
            {"fondo": "dormitorio", "elementos": [{"tipo": "figura_alta", "x": 0.22, "y": 0.92, "tam": 0.75}]},
            {"fondo": "iglesia", "elementos": [{"tipo": "multitud", "x": 0.5, "y": 0.70, "tam": 0.18, "cuantos": 6}]},
            {"fondo": "pozo", "elementos": [{"tipo": "viejo", "x": 0.2, "y": 0.92, "tam": 0.45}, {"tipo": "mano", "x": 0.55, "y": 0.60, "tam": 0.25}]},
            {"fondo": "pozo_dentro", "elementos": [{"tipo": "ojos", "x": 0.5, "y": 0.5, "tam": 0.1}]},
            {"fondo": "hospital", "elementos": [{"tipo": "mujer", "x": 0.45, "y": 0.75, "tam": 0.4}]},
            {"fondo": "coche_dentro", "elementos": [{"tipo": "figura_alta", "x": 0.5, "y": 0.50, "tam": 0.2}]},
        ]
        tw, th, cols = 270, 480, 6
        hoja = Image.new("RGB", (cols * (tw + 10) + 10, 2 * (th + 10) + 10), (18, 16, 14))
        for i, m in enumerate(muestras):
            img = dibujar(m)
            img.save(SALIDA / f"muestra_{m['fondo']}.png")
            hoja.paste(img.resize((tw, th)), (10 + (i % cols) * (tw + 10), 10 + (i // cols) * (th + 10)))
            print(m["fondo"], flush=True)
        hoja.save(SALIDA / "_galeria.png")
