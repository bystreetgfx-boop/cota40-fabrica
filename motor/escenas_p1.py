"""Escenas de la parte 1 «Minuto 39», dibujadas con código.
  python escenas_p1.py            → todas
  python escenas_p1.py pasillo    → solo una
Salen en F:\\BUNKER_IA\\assets\\ms01_p1\\codigo\\ a 1080x1920 (o al tamaño que se pida con --escala).
"""
import math
import sys
import time
from pathlib import Path

from grabado import Cera, Lienzo

SALIDA = Path(__file__).resolve().parents[1] / "assets" / "ms01_p1" / "codigo"


def pasillo(w, h, lamparas=True):
    L = Lienzo(w, h, semilla=11, fondo=30, periodo=w / 140)
    fx, fy0, fy1, fx0, fx1 = 0.5, 0.36, 0.56, 0.41, 0.59     # pared del fondo
    L.poli([(0, 0), (1, 0), (fx1, fy0), (fx0, fy0)], 0.10, 0)              # techo
    L.poli([(0, 0), (fx0, fy0), (fx0, fy1), (0, 1)], 0.30, 90)             # pared izquierda
    L.poli([(1, 0), (fx1, fy0), (fx1, fy1), (1, 1)], 0.22, 90)             # pared derecha
    L.poli([(0, 1), (fx0, fy1), (fx1, fy1), (1, 1)], 0.42, 0)              # suelo
    L.rect(fx0, fy0, fx1, fy1, 0.10, 90)                                    # hueco del fondo
    # juntas de las losas del suelo y paneles de las paredes, que convergen al fondo
    for k in range(1, 7):
        f = (k / 7) ** 1.8
        y = fy1 + (1 - fy1) * f
        x0, x1 = fx0 * (1 - f), fx1 + (1 - fx1) * f
        L.linea([(x0, y), (x1, y)], 3)
        L.linea([(x0, fy0 * (1 - f) + 0 * f), (x0, y)], 3)
        L.linea([(x1, fy0 * (1 - f)), (x1, y)], 3)
    # tuberías por la pared izquierda
    for dy in (0.0, 0.022):
        L.linea([(0, 0.07 + dy), (fx0, fy0 + 0.012 + dy * 0.25)], 9, tono=0.25)
    # charcos
    L.elipse(0.38, 0.78, 0.07, 0.012, 0.08, contorno=False)
    L.elipse(0.62, 0.88, 0.09, 0.016, 0.08, contorno=False)
    # repisa y radiocasete al fondo
    L.rect(0.455, 0.475, 0.545, 0.482, 0.6, 0)
    L.rect(0.468, 0.452, 0.532, 0.475, 0.78, 0)
    L.circulo(0.483, 0.4635, 0.008, 0.15)
    L.circulo(0.517, 0.4635, 0.008, 0.15)
    L.luz_verde(elipse=(0.486, 0.43, 0.007, 0.004))
    L.luz_verde(elipse=(0.514, 0.43, 0.007, 0.004))
    L.luz(0.5, 0.44, 0.09, 0.35, verde=0.35)
    # lámparas de techo
    for f in (0.15, 0.55):
        cx = 0.5
        cy = 0.0 + fy0 * (1 - (1 - f) ** 1.5) * 0.95 + 0.02
        r = 0.08 * (1 - f) + 0.012
        L.elipse(cx, cy, r, r * 0.25, 0.97 if lamparas else 0.3)
        if lamparas:
            L.luz(cx, cy + 0.08 * (1 - f), 0.5 * (1 - f) + 0.08, 0.55)
    return L.render(viñeta=0.7)


def puerta_ayuntamiento(w, h):
    L = Lienzo(w, h, semilla=5, fondo=8, periodo=w / 140)
    L.rect(0, 0, 1, 0.62, 0.04, 0, contorno=False)                        # cielo de noche
    # casas del fondo a la derecha
    L.poli([(0.62, 0.40), (0.80, 0.36), (1, 0.38), (1, 0.70), (0.62, 0.70)], 0.15, 90)
    L.poli([(0.60, 0.40), (0.81, 0.34), (1, 0.36), (1, 0.33), (0.80, 0.31), (0.58, 0.385)], 0.12, 20)
    L.rect(0.70, 0.47, 0.75, 0.53, 0.03)
    L.rect(0.86, 0.46, 0.92, 0.53, 0.03)
    # calle empedrada
    L.poli([(0.0, 0.72), (1, 0.66), (1, 1), (0, 1)], 0.30, 0)
    for k in range(9):
        y = 0.70 + k * 0.035
        L.linea([(0.55, y - 0.03 + k * 0.002), (1, y - 0.04)], 2, tono=0.1)
    # muro de piedra del ayuntamiento (izquierda)
    L.piedras(0.0, 0.14, 0.64, 0.78, filas=13, tono=(0.42, 0.78))
    # alero de tejas
    L.poli([(0, 0.08), (0.70, 0.27), (0.70, 0.30), (0, 0.13)], 0.18, 160)
    for k in range(12):
        x = k / 11 * 0.68
        y = 0.08 + (0.27 - 0.08) * x / 0.70
        L.linea([(x, y), (x + 0.01, y + 0.05)], 5)
    # dintel, puerta de acero y volante
    L.rect(0.12, 0.43, 0.50, 0.465, 0.35, 0)
    L.rect(0.15, 0.465, 0.44, 0.80, 0.10, 90)
    for y in (0.49, 0.56, 0.63, 0.70, 0.77):
        for x in (0.175, 0.415):
            L.circulo(x, y, 0.007, 0.9, contorno=False)
    L.anillo(0.30, 0.62, 0.065, 9, tono=0.75)
    L.linea([(0.235, 0.62), (0.365, 0.62)], 7, tono=0.75)
    L.linea([(0.30, 0.583), (0.30, 0.657)], 7, tono=0.75)
    L.circulo(0.30, 0.62, 0.013, 0.8)
    # rendija verde y luz derramada en el suelo
    L.luz_verde(pts=[(0.44, 0.465), (0.458, 0.465), (0.458, 0.80), (0.44, 0.80)])
    L.luz_verde(pts=[(0.44, 0.80), (0.458, 0.80), (0.80, 0.93), (0.62, 0.95)], fuerza=200)
    L.luz(0.45, 0.70, 0.22, 0.25, verde=0.45)
    # pequeña ventana enrejada arriba
    L.rect(0.25, 0.25, 0.36, 0.35, 0.05)
    for x in (0.277, 0.305, 0.333):
        L.linea([(x, 0.25), (x, 0.35)], 4, tono=0.6)
    return L.render(viñeta=0.6)


def dibujo_nerea(w, h):
    C = Cera(w, h, semilla=9)
    # garabato de fondo a los lados (noche)
    C.garabato(0.03, 0.08, 0.20, 0.78, densidad=22, grosor=12, ang=82)
    C.garabato(0.80, 0.08, 0.97, 0.78, densidad=22, grosor=12, ang=82)
    C.garabato(0.20, 0.05, 0.80, 0.13, densidad=40, grosor=12, ang=20)
    # marco y puerta entreabierta
    C.trazo([(0.22, 0.78), (0.22, 0.17), (0.78, 0.17), (0.78, 0.78)], 11)
    C.trazo([(0.25, 0.17), (0.25, 0.79), (0.48, 0.82), (0.48, 0.20), (0.25, 0.17)], 9)
    C.circulo(0.36, 0.49, 0.042, 8)
    C.trazo([(0.32, 0.49), (0.40, 0.49)], 6)
    C.trazo([(0.36, 0.45), (0.36, 0.53)], 6)
    # la cosa alta detrás de la puerta: cabeza, cuerpo rayado y brazos larguísimos
    C.trazo([(0.50, 0.30), (0.53, 0.25), (0.59, 0.24), (0.63, 0.28), (0.62, 0.34), (0.56, 0.36), (0.50, 0.33), (0.50, 0.30)], 10)
    C.garabato(0.505, 0.26, 0.615, 0.35, densidad=60, grosor=10, ang=88)
    C.garabato(0.50, 0.36, 0.62, 0.62, densidad=60, grosor=11, ang=86)
    C.trazo([(0.60, 0.38), (0.68, 0.50), (0.70, 0.66), (0.71, 0.78)], 9)
    C.trazo([(0.71, 0.78), (0.68, 0.81)], 6); C.trazo([(0.71, 0.78), (0.72, 0.82)], 6); C.trazo([(0.71, 0.78), (0.75, 0.80)], 6)
    C.trazo([(0.52, 0.62), (0.51, 0.80), (0.55, 0.82)], 10)
    C.trazo([(0.60, 0.62), (0.63, 0.80), (0.67, 0.82)], 10)
    C.punto(0.535, 0.29, 0.012)
    C.punto(0.585, 0.29, 0.012)
    # el niño pequeño delante (tú)
    C.trazo([(0.44, 0.73), (0.47, 0.715), (0.50, 0.73), (0.49, 0.755), (0.45, 0.755), (0.44, 0.73)], 7)
    C.trazo([(0.47, 0.755), (0.47, 0.82)], 8)
    C.trazo([(0.47, 0.775), (0.43, 0.80)], 6); C.trazo([(0.47, 0.775), (0.51, 0.80)], 6)
    C.trazo([(0.47, 0.82), (0.445, 0.87)], 6); C.trazo([(0.47, 0.82), (0.495, 0.87)], 6)
    C.punto(0.462, 0.733, 0.004); C.punto(0.48, 0.733, 0.004)
    # suelo
    C.trazo([(0.05, 0.86), (0.95, 0.85)], 8)
    return C.render()


def _manecillas(L, cx, cy, r, hora, minuto, grosor=8):
    """Reloj: marcas y agujas (ángulos desde las 12 en sentido horario)."""
    k = L.w / L.h
    for m in range(12):
        a = math.radians(m * 30)
        L.linea([(cx + math.sin(a) * r * 0.80, cy - math.cos(a) * r * 0.80 * k),
                 (cx + math.sin(a) * r * 0.92, cy - math.cos(a) * r * 0.92 * k)], grosor * 0.6)
    for ang, largo, g in (((hora % 12 + minuto / 60) * 30, 0.5, grosor * 1.3), (minuto * 6, 0.78, grosor)):
        a = math.radians(ang)
        L.linea([(cx, cy), (cx + math.sin(a) * r * largo, cy - math.cos(a) * r * largo * k)], g)


def movil_mesilla(w, h):
    L = Lienzo(w, h, semilla=21, fondo=10, periodo=w / 140)
    L.rect(0, 0, 1, 0.55, 0.10, 90, contorno=False)                                   # pared
    L.poli([(0.55, 0.30), (1, 0.26), (1, 0.78), (0.70, 0.72)], 0.30, 30)              # colchón
    L.elipse(0.84, 0.30, 0.15, 0.045, 0.50, 20)                                       # almohada
    L.poli([(0.58, 0.86), (1, 0.74), (1, 1), (0.52, 1)], 0.36, 140)                   # manta
    for k in range(4):
        L.linea([(0.62 + k * 0.09, 0.85 - k * 0.03), (0.70 + k * 0.08, 1)], 5)
    L.poli([(0.04, 0.47), (0.60, 0.43), (0.69, 0.55), (0.07, 0.60)], 0.46, 0)         # tablero de la mesilla
    L.poli([(0.07, 0.60), (0.69, 0.55), (0.67, 0.96), (0.09, 0.99)], 0.14, 90)        # frente
    L.linea([(0.08, 0.70), (0.68, 0.66)], 5)
    L.circulo(0.38, 0.75, 0.012, 0.7)
    # despertador marcando las 3:12
    L.linea([(0.10, 0.47), (0.08, 0.50)], 9); L.linea([(0.22, 0.465), (0.24, 0.495)], 9)
    L.circulo(0.11, 0.36, 0.025, 0.25); L.circulo(0.21, 0.355, 0.025, 0.25)
    L.circulo(0.16, 0.41, 0.075, 0.08)
    L.circulo(0.16, 0.41, 0.058, 0.92)
    _manecillas(L, 0.16, 0.41, 0.058, 3, 12, 7)
    # vaso de agua
    L.rect(0.50, 0.355, 0.565, 0.455, 0.72, 90)
    L.elipse(0.5325, 0.355, 0.0325, 0.008, 0.85)
    L.linea([(0.50, 0.39), (0.565, 0.39)], 3)
    # el móvil: la pantalla es la única luz de la habitación
    L.poli([(0.23, 0.505), (0.45, 0.488), (0.49, 0.552), (0.26, 0.572)], 0.04)
    L.luz_verde(pts=[(0.245, 0.509), (0.44, 0.494), (0.475, 0.548), (0.272, 0.565)])
    L.luz(0.36, 0.52, 0.32, 0.55, verde=0.5)
    return L.render(viñeta=0.8)


def balcon_calle(w, h):
    L = Lienzo(w, h, semilla=31, fondo=10, periodo=w / 140)
    L.rect(0, 0, 1, 0.5, 0.03, 0, contorno=False)                                     # cielo
    # torre de la iglesia al fondo
    L.rect(0.525, 0.29, 0.585, 0.43, 0.42, 90)
    L.poli([(0.515, 0.295), (0.555, 0.25), (0.595, 0.295)], 0.12, 160)
    L.rect(0.543, 0.31, 0.567, 0.35, 0.03)
    L.linea([(0.555, 0.25), (0.555, 0.225)], 5, tono=0.4); L.linea([(0.545, 0.235), (0.565, 0.235)], 5, tono=0.4)
    # casas de la izquierda y de la derecha, en perspectiva hacia el fondo
    L.poli([(0, 0.21), (0.50, 0.375), (0.50, 0.41), (0, 0.29)], 0.10, 160)            # tejado izq.
    L.poli([(0, 0.29), (0.50, 0.41), (0.52, 0.47), (0.24, 1), (0, 1)], 0.55, 90)      # fachada izq.
    L.poli([(1, 0.24), (0.61, 0.385), (0.61, 0.42), (1, 0.32)], 0.08, 20)             # tejado der.
    L.poli([(1, 0.32), (0.61, 0.42), (0.60, 0.47), (0.86, 1), (1, 1)], 0.38, 90)      # fachada der.
    for k in range(9):                                                                # tejas
        f = k / 9
        L.linea([(f * 0.5, 0.21 + 0.165 * f), (f * 0.5 + 0.015, 0.29 + 0.12 * f)], 4)
        L.linea([(1 - f * 0.39, 0.24 + 0.145 * f), (1 - f * 0.39 - 0.012, 0.32 + 0.10 * f)], 4)
    for f in (0.12, 0.38, 0.62):                                                      # ventanas apagadas
        x = f * 0.46
        y0 = 0.29 + 0.12 * f + 0.05 * (1 - f)
        s = 1 - f * 0.7
        L.rect(x + 0.02, y0, x + 0.02 + 0.07 * s, y0 + 0.10 * s, 0.02)
        xr = 1 - f * 0.37
        L.rect(xr - 0.02 - 0.06 * s, y0 + 0.02, xr - 0.02, y0 + 0.02 + 0.09 * s, 0.02)
    # calle
    L.poli([(0.24, 1), (0.86, 1), (0.60, 0.47), (0.52, 0.47)], 0.50, 0)
    for k in range(1, 8):
        f = (k / 8) ** 1.7
        L.linea([(0.52 - 0.28 * f, 0.47 + 0.53 * f), (0.60 + 0.26 * f, 0.47 + 0.53 * f)], 3)
    # balcón en primer plano
    L.poli([(0, 0.92), (1, 0.895), (1, 1), (0, 1)], 0.20, 0)
    L.linea([(0, 0.80), (1, 0.785)], 18, tono=0.05)
    for k in range(18):
        x = 0.02 + k * 0.058
        L.linea([(x, 0.80 - 0.015 * x), (x, 0.92 - 0.025 * x)], 10, tono=0.05)
    # copos de ceniza brillando (el resto cae en la animación)
    for x, y in ((0.30, 0.12), (0.72, 0.20), (0.62, 0.08), (0.18, 0.33), (0.85, 0.14)):
        L.luz_verde(elipse=(x, y, 0.006, 0.0045))
    return L.render(viñeta=0.6, chips=1.0)


def radiocasete(w, h):
    L = Lienzo(w, h, semilla=41, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 1, 0.16, 90, contorno=False)                                      # pared de hormigón
    L.poli([(0, 0.585), (1, 0.555), (1, 0.60), (0, 0.635)], 0.58, 0)                 # repisa
    L.poli([(0, 0.635), (1, 0.60), (1, 0.66), (0, 0.695)], 0.30, 90)
    L.rect(0, 0.695, 1, 1, 0.06, 90, contorno=False)
    # asa
    L.linea([(0.22, 0.37), (0.22, 0.30), (0.78, 0.30), (0.78, 0.37)], 20, tono=0.05)
    # cuerpo
    L.rect(0.10, 0.36, 0.90, 0.575, 0.80, 0)
    L.rect(0.10, 0.36, 0.90, 0.40, 0.62, 0)
    for k in range(6):
        x = 0.36 + k * 0.05
        L.rect(x, 0.342, x + 0.035, 0.36, 0.45, 0)                                     # teclas
    L.rect(0.36, 0.372, 0.64, 0.392, 0.92, 0)                                         # dial de la radio
    for k in range(12):
        x = 0.37 + k * 0.023
        L.linea([(x, 0.374), (x, 0.383 if k % 2 else 0.389)], 3)
    # altavoces
    for cx in (0.24, 0.76):
        L.circulo(cx, 0.485, 0.105, 0.14, 45)
        L.anillo(cx, 0.485, 0.08, 4, tono=0.5)
        L.anillo(cx, 0.485, 0.055, 4, tono=0.5)
        L.circulo(cx, 0.485, 0.025, 0.62)
    # ventana del casete con las bobinas
    L.rect(0.385, 0.425, 0.615, 0.53, 0.06)
    for cx in (0.45, 0.55):
        L.circulo(cx, 0.475, 0.033, 0.78)
        L.circulo(cx, 0.475, 0.012, 0.08)
    L.rect(0.43, 0.505, 0.57, 0.512, 0.35)
    # pilotos verdes
    L.luz_verde(elipse=(0.175, 0.38, 0.016, 0.009))
    L.luz_verde(elipse=(0.825, 0.38, 0.016, 0.009))
    # cable que cuelga
    L.linea([(0.10, 0.52), (0.06, 0.56), (0.05, 0.64), (0.07, 0.80), (0.05, 1.0)], 8, tono=0.05)
    L.luz(0.5, 0.45, 0.45, 0.30, verde=0.18)
    return L.render(viñeta=0.7)


def tres_siluetas(w, h):
    L = Lienzo(w, h, semilla=51, fondo=20, periodo=w / 140)
    L.poli([(0, 0), (1, 0), (0.88, 0.18), (0.12, 0.18)], 0.10, 0)                     # techo
    L.rect(0.12, 0.18, 0.88, 0.70, 0.36, 90)                                          # pared del fondo
    L.poli([(0, 0), (0.12, 0.18), (0.12, 0.70), (0, 1)], 0.18, 90)
    L.poli([(1, 0), (0.88, 0.18), (0.88, 0.70), (1, 1)], 0.18, 90)
    L.poli([(0, 1), (0.12, 0.70), (0.88, 0.70), (1, 1)], 0.38, 0)                     # suelo
    # literas a los lados
    for x0, x1 in ((0.0, 0.22), (0.78, 1.0)):
        for x in (x0 + 0.02, x1 - 0.02):
            L.linea([(x, 0.24), (x, 0.88)], 14, tono=0.05)
        for y in (0.36, 0.62):
            L.rect(x0, y, x1, y + 0.045, 0.80, 0)
            L.linea([(x0, y + 0.05), (x1, y + 0.05)], 8, tono=0.05)
        L.linea([(x0, 0.30), (x1, 0.30)], 8, tono=0.05)
    # lámpara verde
    L.linea([(0.5, 0.0), (0.5, 0.12)], 6)
    L.luz_verde(pts=[(0.44, 0.165), (0.56, 0.165), (0.535, 0.12), (0.465, 0.12)])
    L.luz(0.5, 0.33, 0.48, 0.62, verde=0.38)
    # Lucía: coleta, pijama sanitario y botiquín
    L.silueta(circulo=(0.33, 0.375, 0.036))
    L.silueta(pts=[(0.355, 0.37), (0.385, 0.385), (0.39, 0.42), (0.37, 0.40)])
    L.silueta(pts=[(0.285, 0.405), (0.375, 0.405), (0.385, 0.565), (0.275, 0.565)])
    L.silueta(pts=[(0.28, 0.56), (0.38, 0.56), (0.375, 0.80), (0.34, 0.80), (0.33, 0.62), (0.32, 0.80), (0.285, 0.80)])
    L.silueta(pts=[(0.285, 0.42), (0.255, 0.50), (0.245, 0.57), (0.26, 0.57), (0.28, 0.50)])
    L.rect(0.20, 0.565, 0.275, 0.615, 0.88)
    L.linea([(0.2375, 0.575), (0.2375, 0.605)], 7); L.linea([(0.222, 0.59), (0.253, 0.59)], 7)
    # Ramiro: boina, algo encorvado y con bastón
    L.silueta(elipse=(0.585, 0.352, 0.045, 0.011))
    L.silueta(circulo=(0.58, 0.375, 0.032))
    L.silueta(pts=[(0.53, 0.40), (0.63, 0.395), (0.65, 0.58), (0.515, 0.58)])
    L.silueta(pts=[(0.52, 0.575), (0.645, 0.575), (0.635, 0.80), (0.598, 0.80), (0.582, 0.64), (0.567, 0.80), (0.53, 0.80)])
    L.linea([(0.648, 0.55), (0.69, 0.80)], 8)
    # Nerea: sentada en el suelo, con el chubasquero claro y el cuaderno
    L.poli([(0.655, 0.665), (0.785, 0.665), (0.815, 0.79), (0.63, 0.79)], 0.82, 60)
    L.circulo(0.72, 0.635, 0.045, 0.82, 60)
    L.silueta(circulo=(0.714, 0.643, 0.027))
    L.poli([(0.565, 0.776), (0.69, 0.768), (0.70, 0.798), (0.555, 0.805)], 0.95)
    return L.render(viñeta=0.75)


def puerta_dentro(w, h, pies=False):
    L = Lienzo(w, h, semilla=61, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 0.84, 0.30, 90, contorno=False)                                   # pared
    L.poli([(0, 0.84), (1, 0.82), (1, 1), (0, 1)], 0.16, 0)                           # suelo
    L.rect(0.08, 0.17, 0.70, 0.835, 0.14)                                             # marco
    L.rect(0.11, 0.20, 0.67, 0.815, 0.36, 90)                                         # hoja de acero
    for y in [0.22 + k * 0.059 for k in range(11)]:
        for x in (0.13, 0.65):
            L.circulo(x, y, 0.008, 0.78, contorno=False)
    for y in (0.27, 0.70):
        L.rect(0.085, y, 0.125, y + 0.06, 0.62)                                       # bisagras
        L.rect(0.64, y + 0.02, 0.69, y + 0.04, 0.55)                                  # cerrojos
    # volante
    L.anillo(0.39, 0.50, 0.14, 24, tono=0.72)
    for a in (0, 45, 90, 135):
        r = math.radians(a)
        dx, dy = math.cos(r) * 0.14, math.sin(r) * 0.14 * w / h
        L.linea([(0.39 - dx, 0.50 - dy), (0.39 + dx, 0.50 + dy)], 12, tono=0.65)
    L.circulo(0.39, 0.50, 0.03, 0.75)
    # rendija verde bajo la puerta y por el lado
    L.luz_verde(pts=[(0.11, 0.815), (0.67, 0.815), (0.67, 0.83), (0.11, 0.83)])
    L.luz_verde(pts=[(0.668, 0.20), (0.676, 0.20), (0.676, 0.83), (0.668, 0.83)], fuerza=170)
    L.luz(0.40, 0.86, 0.38, 0.30, verde=0.45)
    if pies:                                                                          # alguien al otro lado
        L.sombra(pts=[(0.28, 0.812), (0.355, 0.812), (0.35, 0.833), (0.285, 0.833)])
        L.sombra(pts=[(0.42, 0.812), (0.495, 0.812), (0.49, 0.833), (0.425, 0.833)])
    # reloj de pared: las 3:51, justo 39 minutos después de la alerta
    L.circulo(0.86, 0.29, 0.085, 0.10)
    L.circulo(0.86, 0.29, 0.07, 0.92)
    _manecillas(L, 0.86, 0.29, 0.07, 3, 51, 6)
    return L.render(viñeta=0.65)


def puerta_pies(w, h):
    return puerta_dentro(w, h, pies=True)


def mano_volante(w, h):
    L = Lienzo(w, h, semilla=71, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 1, 0.34, 90, contorno=False)                                      # chapa de acero
    for y in (0.06, 0.94):
        for k in range(7):
            L.circulo(0.08 + k * 0.14, y, 0.016, 0.75)
    for k in range(5):
        L.circulo(0.06, 0.2 + k * 0.15, 0.016, 0.75)
    # volante grande
    cx, cy, R = 0.45, 0.52, 0.30
    L.anillo(cx, cy, R + 0.035, 10, tono=0.05)
    L.anillo(cx, cy, R, 46, tono=0.66)
    for a in (0, 60, 120):
        r = math.radians(a)
        dx, dy = math.cos(r) * R, math.sin(r) * R * w / h
        L.linea([(cx - dx, cy - dy), (cx + dx, cy + dy)], 26, tono=0.6)
    L.circulo(cx, cy, 0.06, 0.70)
    L.circulo(cx, cy, 0.025, 0.25)
    # brazo: manga de sudadera gris, muñeca con la pulsera verde y puño agarrando el aro
    L.poli([(1.0, 0.395), (0.865, 0.425), (0.845, 0.605), (1.0, 0.655)], 0.44, 60)
    L.poli([(0.87, 0.445), (0.79, 0.455), (0.785, 0.585), (0.855, 0.595)], 0.84, 40)
    L.luz_verde(pts=[(0.853, 0.443), (0.868, 0.441), (0.855, 0.597), (0.840, 0.595)])
    L.poli([(0.80, 0.448), (0.71, 0.452), (0.70, 0.595), (0.80, 0.592)], 0.80, 30)   # dorso
    for k in range(4):                                                                # cuatro dedos que rodean el aro
        y = 0.468 + k * 0.034
        L.elipse(0.692, y, 0.05, 0.0165, 0.86, 30)
        L.elipse(0.648, y + 0.002, 0.012, 0.012, 0.80, 30)                            # yema
    L.poli([(0.79, 0.452), (0.73, 0.418), (0.685, 0.418), (0.69, 0.44), (0.735, 0.462)], 0.88, 30)   # pulgar
    L.luz(0.72, 0.45, 0.35, 0.35)
    return L.render(viñeta=0.7)


ESCENAS = {"movil_mesilla": movil_mesilla, "balcon_calle": balcon_calle, "puerta_ayuntamiento": puerta_ayuntamiento,
           "pasillo": pasillo, "radiocasete": radiocasete, "tres_siluetas": tres_siluetas,
           "puerta_dentro": puerta_dentro, "puerta_pies": puerta_pies, "dibujo_nerea": dibujo_nerea,
           "mano_volante": mano_volante}

if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    escala = float(sys.argv[sys.argv.index("--escala") + 1]) if "--escala" in sys.argv else 1.0
    nombres = [a for a in sys.argv[1:] if a in ESCENAS] or list(ESCENAS)
    for n in nombres:
        t0 = time.time()
        img = ESCENAS[n](int(1080 * escala), int(1920 * escala))
        img.save(SALIDA / f"{n}.png")
        print(f"{n}: {time.time() - t0:.1f} s")
