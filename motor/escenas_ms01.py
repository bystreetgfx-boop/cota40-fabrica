"""Escenas nuevas de la miniserie 1 (EP 2A, EP 2B y EP 3), dibujadas con código con el mismo motor de grabado.
  python escenas_ms01.py [nombre ...]   → assets\\ms01\\codigo\\<nombre>.png (1080x1920) + hoja de contactos
"""
import math
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

from grabado import Cera, Lienzo

SALIDA = Path(__file__).resolve().parents[1] / "assets" / "ms01" / "codigo"


# ---------- piezas reutilizables ----------
def figura(L, cx, suelo, alto, coleta=False, gorra=False, encorvado=0.0, brazos=None):
    """Persona a contraluz (negro macizo). alto en fracción del alto de la imagen."""
    k = L.w / L.h
    cab = alto * 0.12
    r = cab / 2 / k * 1.0
    yc = suelo - alto + cab / 2
    cxh = cx + encorvado * 0.03
    L.silueta(circulo=(cxh, yc, r))
    if gorra:
        L.silueta(elipse=(cxh + 0.004, yc - cab * 0.35, r * 1.4, cab * 0.16))
    if coleta:
        L.silueta(pts=[(cxh + r * 0.6, yc - cab * 0.1), (cxh + r * 1.5, yc + cab * 0.2), (cxh + r * 1.3, yc + cab * 0.5), (cxh + r * 0.7, yc + cab * 0.2)])
    hom = yc + cab * 0.75                      # hombros
    cin = suelo - alto * 0.47                  # cintura
    cad = suelo - alto * 0.40                  # cadera
    a = alto * 0.11 / k                        # medio ancho de hombros (en fracción del ancho)
    L.silueta(pts=[(cxh - a * 0.18, yc + cab * 0.4), (cxh + a * 0.18, yc + cab * 0.4), (cx + a * 0.2, hom), (cx - a * 0.2, hom)])  # cuello
    L.silueta(pts=[(cx - a, hom + 0.006), (cx - a * 0.8, hom - 0.004), (cx + a * 0.8, hom - 0.004), (cx + a, hom + 0.006),
                   (cx + a * 0.72, cin), (cx + a * 0.78, cad), (cx - a * 0.78, cad), (cx - a * 0.72, cin)])           # torso
    L.silueta(pts=[(cx - a * 0.78, cad - 0.01), (cx - a * 0.05, cad - 0.01), (cx - a * 0.12, suelo - 0.012), (cx - a * 0.18, suelo),
                   (cx - a * 0.62, suelo), (cx - a * 0.55, suelo - 0.012)])                                           # pierna izq.
    L.silueta(pts=[(cx + a * 0.05, cad - 0.01), (cx + a * 0.78, cad - 0.01), (cx + a * 0.55, suelo - 0.012), (cx + a * 0.62, suelo),
                   (cx + a * 0.18, suelo), (cx + a * 0.12, suelo - 0.012)])                                           # pierna der.
    if not brazos:                                                                                                      # brazos caídos
        for lado in (-1, 1):
            L.silueta(pts=[(cx + lado * a * 0.98, hom + 0.008), (cx + lado * a * 1.18, hom + 0.02), (cx + lado * a * 1.02, cad + 0.01),
                           (cx + lado * a * 0.86, cad + 0.012), (cx + lado * a * 0.85, hom + 0.03)])
    for (x1, y1) in (brazos or []):           # brazos extendidos hasta un punto
        lado = 1 if x1 > cx else -1
        L.silueta(pts=[(cx + lado * a * 0.8, hom + 0.005), (cx + lado * a, hom + 0.03), (x1, y1 + 0.012), (x1, y1 - 0.006)])


def sala_base(L, fondo=0.30, suelo=0.36):
    L.poli([(0, 0), (1, 0), (0.86, 0.17), (0.14, 0.17)], 0.10, 0)
    L.rect(0.14, 0.17, 0.86, 0.70, fondo, 90)
    L.poli([(0, 0), (0.14, 0.17), (0.14, 0.70), (0, 1)], 0.17, 90)
    L.poli([(1, 0), (0.86, 0.17), (0.86, 0.70), (1, 1)], 0.17, 90)
    L.poli([(0, 1), (0.14, 0.70), (0.86, 0.70), (1, 1)], suelo, 0)


def barril(L, cx, base, r, alto, tono=0.55):
    k = L.w / L.h
    L.rect(cx - r, base - alto, cx + r, base, tono, 90)
    L.elipse(cx, base - alto, r, r * k * 0.35, min(1, tono + 0.2))
    for f in (0.3, 0.7):
        L.linea([(cx - r, base - alto * f), (cx + r, base - alto * f)], 5)


# ---------- EP 2A ----------
def puerta_abierta(w, h):
    L = Lienzo(w, h, semilla=101, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 0.84, 0.28, 90, contorno=False)
    L.poli([(0, 0.84), (1, 0.82), (1, 1), (0, 1)], 0.16, 0)
    L.rect(0.22, 0.14, 0.80, 0.835, 0.10)                                          # marco
    L.luz_verde(pts=[(0.25, 0.17), (0.77, 0.17), (0.77, 0.815), (0.25, 0.815)])  # hueco: fuera todo es verde
    L.poli([(0.25, 0.17), (0.06, 0.10), (0.06, 0.90), (0.25, 0.815)], 0.34, 90)  # hoja abierta hacia dentro
    for y in (0.2, 0.35, 0.5, 0.65, 0.8):
        L.circulo(0.09, y, 0.008, 0.75, contorno=False)
    L.anillo(0.15, 0.49, 0.05, 12, tono=0.7)
    figura(L, 0.51, 0.815, 0.50)                                                    # Dani en el umbral
    L.luz_verde(pts=[(0.25, 0.815), (0.77, 0.815), (0.98, 0.99), (0.10, 0.99)], fuerza=150)
    for x, y in ((0.40, 0.30), (0.63, 0.26), (0.58, 0.55), (0.35, 0.62), (0.70, 0.45), (0.45, 0.20)):
        L.elipse(x, y, 0.006, 0.0035, 0.85, contorno=False)                         # ceniza flotando
    L.luz(0.51, 0.5, 0.55, 0.45, verde=0.5)
    return L.render(viñeta=0.7)


def geiger(w, h, loco=False):
    L = Lienzo(w, h, semilla=111 + loco, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 1, 0.14, 90, contorno=False)
    L.poli([(0.12, 0.30), (0.80, 0.26), (0.86, 0.70), (0.16, 0.74)], 0.62, 0)      # caja del contador
    L.poli([(0.12, 0.30), (0.80, 0.26), (0.80, 0.30), (0.13, 0.34)], 0.80, 0)
    cx, cy, r = 0.46, 0.46, 0.20
    if loco:
        L.luz_verde(elipse=(cx, cy, r, r * w / h))
    else:
        L.circulo(cx, cy, r, 0.92)
    L.anillo(cx, cy, r, 10, tono=0.05)
    for k in range(9):                                                              # escala
        a = math.radians(-60 + k * 15)
        L.linea([(cx + math.sin(a) * r * 0.78, cy - math.cos(a) * r * 0.78 * w / h),
                 (cx + math.sin(a) * r * 0.92, cy - math.cos(a) * r * 0.92 * w / h)], 5)
    a = math.radians(58 if loco else -52)
    L.linea([(cx, cy + r * 0.25 * w / h), (cx + math.sin(a) * r * 0.85, cy - math.cos(a) * r * 0.85 * w / h)], 9)
    L.circulo(cx, cy + r * 0.25 * w / h, 0.018, 0.1)
    for k in range(5):                                                              # rejilla del altavoz
        L.linea([(0.70, 0.40 + k * 0.03), (0.76, 0.40 + k * 0.03)], 6)
    L.linea([(0.84, 0.55), (0.92, 0.62), (0.95, 0.80), (0.88, 1.0)], 10, tono=0.05)   # cable de la sonda
    # la mano que lo sostiene (abajo)
    L.poli([(0.20, 0.74), (0.55, 0.72), (0.60, 0.85), (0.50, 1.0), (0.22, 1.0)], 0.82, 30)
    for k in range(3):
        L.linea([(0.25 + k * 0.09, 0.74), (0.27 + k * 0.09, 0.80)], 5)
    if loco:
        L.luz(cx, cy, 0.6, 0.35, verde=0.55)
    else:
        L.luz(cx, cy, 0.4, 0.3)
    return L.render(viñeta=0.75)


def geiger_loco(w, h):
    return geiger(w, h, loco=True)


def dani_litera(w, h):
    L = Lienzo(w, h, semilla=121, fondo=10, periodo=w / 140)
    L.rect(0, 0, 1, 1, 0.07, 90, contorno=False)
    L.luz_verde(pts=[(0.86, 0.30), (0.87, 0.30), (0.87, 0.75), (0.86, 0.75)], fuerza=200)   # rendija de la puerta al fondo
    for x in (0.10, 0.70):                                                          # litera de perfil
        L.linea([(x, 0.25), (x, 0.92)], 16, tono=0.3)
    for y in (0.40, 0.70):
        L.rect(0.08, y, 0.72, y + 0.04, 0.42, 0)
        L.linea([(0.08, y + 0.045), (0.72, y + 0.045)], 9, tono=0.3)
    # Dani sentado en el borde de la litera de abajo, de espaldas, cabeza ladeada
    L.silueta(circulo=(0.43, 0.505, 0.042))
    L.silueta(pts=[(0.36, 0.53), (0.50, 0.535), (0.52, 0.70), (0.34, 0.70)])
    L.silueta(pts=[(0.36, 0.70), (0.52, 0.70), (0.54, 0.74), (0.33, 0.74)])
    L.luz(0.86, 0.55, 0.45, 0.35, verde=0.25)
    L.luz(0.43, 0.6, 0.25, 0.2)
    return L.render(viñeta=0.8)


def bidones(w, h):
    L = Lienzo(w, h, semilla=131, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 0.66, 0.26, 90, contorno=False)
    L.poli([(0, 0.66), (1, 0.66), (1, 1), (0, 1)], 0.36, 0)
    L.rect(0.04, 0.30, 0.96, 0.32, 0.5)                                             # estante
    for k, x in enumerate((0.18, 0.40, 0.62)):
        barril(L, x, 0.66, 0.085, 0.24, 0.55 + 0.05 * k)
    for x in (0.16, 0.30, 0.44, 0.58, 0.72):
        barril(L, x, 0.30, 0.05, 0.12, 0.6)
    # bidón tumbado y charco verde
    L.poli([(0.60, 0.80), (0.92, 0.74), (0.95, 0.85), (0.63, 0.91)], 0.55, 75)
    L.elipse(0.615, 0.855, 0.03, 0.055, 0.75)
    L.luz_verde(elipse=(0.48, 0.90, 0.16, 0.03), fuerza=200)
    L.luz(0.5, 0.75, 0.5, 0.35, verde=0.3)
    return L.render(viñeta=0.7)


def palanca(w, h):
    L = Lienzo(w, h, semilla=141, fondo=20, periodo=w / 140)
    sala_base(L)
    L.linea([(0.5, 0.0), (0.5, 0.11)], 6)
    L.luz_verde(pts=[(0.44, 0.155), (0.56, 0.155), (0.535, 0.11), (0.465, 0.11)])
    L.luz(0.5, 0.35, 0.5, 0.6, verde=0.35)
    figura(L, 0.30, 0.82, 0.50, gorra=True, encorvado=0.4)                           # Ramiro
    L.linea([(0.38, 0.60), (0.19, 0.20)], 24, tono=0.02)                            # la palanca en alto
    figura(L, 0.60, 0.84, 0.47, coleta=True, brazos=[(0.47, 0.48), (0.76, 0.47)])  # Lucía en medio
    return L.render(viñeta=0.75)


# ---------- EP 2B ----------
def espalda_puerta(w, h):
    L = Lienzo(w, h, semilla=151, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 0.84, 0.28, 90, contorno=False)
    L.poli([(0, 0.84), (1, 0.82), (1, 1), (0, 1)], 0.16, 0)
    L.rect(0.14, 0.14, 0.86, 0.835, 0.14)
    L.rect(0.17, 0.17, 0.83, 0.815, 0.36, 90)
    L.anillo(0.5, 0.40, 0.14, 22, tono=0.72)
    L.luz_verde(pts=[(0.17, 0.815), (0.83, 0.815), (0.83, 0.83), (0.17, 0.83)])
    # tú, sentado de espaldas contra la puerta, rodillas arriba, cabeza entre las manos
    L.silueta(circulo=(0.50, 0.60, 0.05))
    L.silueta(pts=[(0.40, 0.63), (0.60, 0.63), (0.64, 0.80), (0.36, 0.80)])
    L.silueta(pts=[(0.33, 0.70), (0.42, 0.66), (0.45, 0.82), (0.30, 0.83)])
    L.silueta(pts=[(0.67, 0.70), (0.58, 0.66), (0.55, 0.82), (0.70, 0.83)])
    L.luz(0.5, 0.86, 0.45, 0.3, verde=0.4)
    return L.render(viñeta=0.75)


def telefono(w, h, colgando=False):
    L = Lienzo(w, h, semilla=161 + colgando, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 1, 0.30, 90, contorno=False)
    L.linea([(0.52, 0.0), (0.52, 0.22)], 7, tono=0.05)                               # cable al techo
    L.rect(0.30, 0.22, 0.74, 0.27, 0.5)                                              # soporte
    L.luz_verde(pts=[(0.28, 0.27), (0.76, 0.27), (0.80, 0.55), (0.24, 0.55)])       # cuerpo de baquelita verde
    L.anillo(0.52, 0.41, 0.11, 12, tono=0.05)                                        # disco
    for k in range(10):
        a = math.radians(-120 + k * 26)
        L.circulo(0.52 + math.cos(a) * 0.075, 0.41 + math.sin(a) * 0.075 * w / h, 0.012, 0.05, contorno=False)
    L.circulo(0.52, 0.41, 0.03, 0.05)
    if colgando:
        L.linea([(0.30, 0.50), (0.26, 0.58), (0.30, 0.62), (0.25, 0.66), (0.30, 0.70), (0.25, 0.74), (0.29, 0.78)], 7, tono=0.05)
        L.luz_verde(pts=[(0.22, 0.78), (0.34, 0.78), (0.36, 0.95), (0.20, 0.95)])   # auricular colgando
    else:
        L.luz_verde(pts=[(0.22, 0.20), (0.82, 0.20), (0.82, 0.25), (0.22, 0.25)])   # auricular en su sitio
        L.linea([(0.28, 0.25), (0.20, 0.40), (0.26, 0.50), (0.22, 0.60)], 7, tono=0.05)
    L.luz(0.52, 0.42, 0.55, 0.3, verde=0.55)
    return L.render(viñeta=0.75)


def telefono_colgando(w, h):
    return telefono(w, h, colgando=True)


def dibujo_plano(w, h):
    C = Cera(w, h, semilla=171)
    C.trazo([(0.15, 0.20), (0.85, 0.20), (0.85, 0.72), (0.15, 0.72), (0.15, 0.20)], 11)   # refugio desde arriba
    C.trazo([(0.15, 0.45), (0.55, 0.45)], 9)
    C.trazo([(0.55, 0.20), (0.55, 0.72)], 9)
    C.trazo([(0.55, 0.55), (0.85, 0.55)], 9)
    C.garabato(0.60, 0.58, 0.82, 0.70, densidad=40, grosor=8, ang=30)                   # sala de filtros
    C.trazo([(0.20, 0.30), (0.45, 0.30)], 6); C.trazo([(0.20, 0.36), (0.45, 0.36)], 6)    # literas
    for x in (0.25, 0.32, 0.39):
        C.punto(x, 0.58, 0.012, "negro")                                                 # vosotros
    # el túnel que nadie conocía, en verde, desde fuera hasta la sala de filtros
    C.trazo([(0.02, 0.95), (0.20, 0.88), (0.35, 0.92), (0.55, 0.84), (0.70, 0.76), (0.72, 0.70)], 16, "verde", pasadas=3)
    C.trazo([(0.05, 0.99), (0.22, 0.93), (0.37, 0.97), (0.58, 0.89), (0.75, 0.80), (0.76, 0.70)], 12, "verde", pasadas=2)
    C.trazo([(0.66, 0.66), (0.72, 0.62)], 9); C.trazo([(0.66, 0.62), (0.72, 0.66)], 9)  # una X
    return C.render()


def rejilla(w, h):
    L = Lienzo(w, h, semilla=181, fondo=20, periodo=w / 140)
    L.poli([(0, 0), (1, 0), (1, 0.30), (0, 0.38)], 0.16, 0)                           # techo
    L.poli([(0, 0.38), (1, 0.30), (1, 1), (0, 1)], 0.28, 90)                          # pared
    L.poli([(0.30, 0.10), (0.70, 0.08), (0.72, 0.24), (0.32, 0.27)], 0.08)            # rejilla
    for k in range(7):
        f = k / 6
        L.linea([(0.31, 0.12 + f * 0.13), (0.71, 0.10 + f * 0.13)], 7, tono=0.6)
    import random
    r = random.Random(4)
    for k in range(70):                                                                # hilo de ceniza
        y = 0.27 + k * 0.01
        x = 0.52 + r.uniform(-0.03, 0.03) * (1 + k / 40)
        if r.random() < 0.12:
            L.luz_verde(elipse=(x, y, 0.005, 0.003))
        else:
            L.elipse(x, y, 0.004, 0.0025, 0.85, contorno=False)
    L.luz_verde(elipse=(0.52, 0.97, 0.09, 0.012), fuerza=170)                          # montoncito brillando
    L.luz(0.52, 0.5, 0.4, 0.35, verde=0.25)
    return L.render(viñeta=0.75)


# ---------- EP 3 ----------
def sala_filtros(w, h):
    L = Lienzo(w, h, semilla=191, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 0.55, 0.26, 90, contorno=False)
    L.poli([(0, 0.55), (1, 0.55), (1, 1), (0, 1)], 0.34, 0)
    # ventilador gigante en la pared
    L.circulo(0.5, 0.27, 0.30, 0.10)
    L.anillo(0.5, 0.27, 0.30, 14, tono=0.6)
    for k in range(5):
        a = math.radians(k * 72 + 15)
        L.poli([(0.5, 0.27), (0.5 + math.cos(a) * 0.27, 0.27 + math.sin(a) * 0.27 * w / h),
                (0.5 + math.cos(a + 0.45) * 0.25, 0.27 + math.sin(a + 0.45) * 0.25 * w / h)], 0.45, 30)
    L.circulo(0.5, 0.27, 0.04, 0.7)
    for y in (0.05, 0.08):
        L.linea([(0, y), (0.18, y)], 12, tono=0.4)
    # trampilla en el suelo, en perspectiva, con rendijas verdes
    tr = [(0.22, 0.66), (0.78, 0.66), (0.90, 0.92), (0.10, 0.92)]
    L.luz_verde(pts=[(0.215, 0.655), (0.785, 0.655), (0.905, 0.925), (0.095, 0.925)], fuerza=230)
    L.poli(tr, 0.30, 0)
    for x, y in ((0.26, 0.69), (0.74, 0.69), (0.15, 0.89), (0.85, 0.89)):
        L.circulo(x, y, 0.01, 0.75, contorno=False)
    L.texto(0.5, 0.79, "COTA −40", 0.09, tono=0.05)
    L.luz(0.5, 0.80, 0.5, 0.4, verde=0.55)
    return L.render(viñeta=0.7)


def tunel(w, h):
    L = Lienzo(w, h, semilla=201, fondo=8, periodo=w / 140)
    L.rect(0, 0, 1, 1, 0.05, 0, contorno=False)
    for k in range(9):                                                                  # anillos de hormigón
        f = (k / 9) ** 1.6
        r = 0.62 * (1 - f) + 0.04
        L.anillo(0.5, 0.45 + 0.05 * f, r, max(3, 16 * (1 - f)), tono=0.35 + 0.3 * (1 - f))
    L.poli([(0.0, 1.0), (0.44, 0.52), (0.56, 0.52), (1.0, 1.0)], 0.30, 0)              # suelo
    for k in range(6):                                                                  # huellas descalzas hacia ti
        f = k / 6
        y = 0.56 + f * 0.40
        x = 0.5 + (0.03 if k % 2 else -0.03) * (1 + f * 3)
        s = 0.012 + f * 0.03
        L.silueta(elipse=(x, y, s * 0.55, s * 0.9 * w / h * 0.6))
    L.luz(0.5, 0.75, 0.45, 0.65)                                                         # haz de tu linterna
    L.luz(0.5, 0.45, 0.06, 0.25, verde=0.3)
    return L.render(viñeta=0.85)


def cuaderno_1986(w, h):
    L = Lienzo(w, h, semilla=211, fondo=20, periodo=w / 140)
    L.rect(0, 0, 1, 1, 0.22, 20, contorno=False)                                        # mesa
    L.poli([(0.06, 0.18), (0.50, 0.22), (0.50, 0.86), (0.08, 0.82)], 0.88, 0)          # página izquierda
    L.poli([(0.50, 0.22), (0.94, 0.17), (0.92, 0.81), (0.50, 0.86)], 0.88, 0)          # página derecha
    for k in range(14):                                                                  # renglones escritos
        y = 0.27 + k * 0.038
        L.linea([(0.11, y), (0.44, y + 0.004)], 3, tono=0.55)
        if k % 3 != 2:
            L.linea([(0.12, y - 0.008), (0.12 + 0.30 * ((k * 37) % 10) / 10 + 0.05, y - 0.006)], 4, tono=0.15)
    L.texto(0.27, 0.235, "OBRA POZO · 1986", 0.04, tono=0.1)
    # dibujo del pozo con algo enroscado al fondo
    L.linea([(0.62, 0.26), (0.62, 0.70)], 7); L.linea([(0.80, 0.25), (0.80, 0.70)], 7)
    for k in range(6):
        L.linea([(0.62, 0.30 + k * 0.07), (0.80, 0.30 + k * 0.07)], 3, tono=0.4)
    pts = [(0.71 + math.cos(a) * (0.02 + a * 0.008), 0.70 + math.sin(a) * (0.012 + a * 0.004)) for a in [x * 0.3 for x in range(40)]]
    L.linea(pts, 6)
    L.luz_verde(elipse=(0.71, 0.705, 0.012, 0.006))
    L.texto(0.71, 0.76, "−40 m", 0.04, tono=0.1)
    L.linea([(0.50, 0.22), (0.50, 0.86)], 6)
    L.luz(0.5, 0.5, 0.6, 0.3)
    return L.render(viñeta=0.7)


def dibujo_trampilla(w, h):
    C = Cera(w, h, semilla=221)
    C.trazo([(0.20, 0.55), (0.80, 0.55), (0.88, 0.80), (0.12, 0.80), (0.20, 0.55)], 12)   # trampilla
    for k in range(26):
        x = 0.20 + k * 0.024
        C.trazo([(x - 0.01 * (k % 2), 0.57), (x + 0.012, 0.78)], 9, pasadas=1, amp=3)
    C.punto(0.45, 0.66, 0.016); C.punto(0.55, 0.66, 0.016)                                # ojos por la rendija
    for x0, x1 in ((0.30, 0.10), (0.42, 0.25), (0.58, 0.72), (0.70, 0.92)):              # brazos que salen
        C.trazo([(x0, 0.58), ((x0 + x1) / 2, 0.42), (x1, 0.30)], 10)
        C.trazo([(x1, 0.30), (x1 - 0.03, 0.26)], 6); C.trazo([(x1, 0.30), (x1 + 0.02, 0.25)], 6)
    for x in (0.18, 0.40, 0.60, 0.82):                                                     # los cuatro
        C.circulo(x, 0.12, 0.022, 6)
        C.trazo([(x, 0.135), (x, 0.20)], 6)
        C.trazo([(x, 0.20), (x - 0.02, 0.24)], 5); C.trazo([(x, 0.20), (x + 0.02, 0.24)], 5)
    return C.render()


def pantalla_remitente(w, h):
    import grafismo
    img = grafismo.pantalla_alerta()
    d = ImageDraw.Draw(img)
    d.rectangle([150, 1200, 930, 1660], fill=grafismo.C_VERDE)
    tinta = (22, 26, 10)
    f = grafismo.fuente(64, b"SemiBold Condensed")
    for i, l in enumerate(["REMITENTE:", "Refugio municipal", "de Valdecruces", "(sótano del ayuntamiento)"]):
        grafismo.centrado(d, 1230 + i * 92, l, f if i else grafismo.fuente(70), tinta)
    return img.resize((w, h), Image.LANCZOS)


ESCENAS = {"puerta_abierta": puerta_abierta, "geiger": geiger, "geiger_loco": geiger_loco, "dani_litera": dani_litera,
           "bidones": bidones, "palanca": palanca, "espalda_puerta": espalda_puerta, "telefono": telefono,
           "telefono_colgando": telefono_colgando, "dibujo_plano": dibujo_plano, "rejilla": rejilla,
           "sala_filtros": sala_filtros, "tunel": tunel, "cuaderno_1986": cuaderno_1986,
           "dibujo_trampilla": dibujo_trampilla, "pantalla_remitente": pantalla_remitente}

if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    nombres = [a for a in sys.argv[1:] if a in ESCENAS] or list(ESCENAS)
    for n in nombres:
        t0 = time.time()
        ESCENAS[n](1080, 1920).save(SALIDA / f"{n}.png")
        print(f"{n}: {time.time() - t0:.1f} s")
    tw, th, cols = 270, 480, 6
    fs = [SALIDA / f"{n}.png" for n in ESCENAS if (SALIDA / f"{n}.png").exists()]
    hoja = Image.new("RGB", (cols * (tw + 10) + 10, ((len(fs) + cols - 1) // cols) * (th + 10) + 10), (18, 16, 14))
    for i, f in enumerate(fs):
        hoja.paste(Image.open(f).convert("RGB").resize((tw, th)), (10 + (i % cols) * (tw + 10), 10 + (i // cols) * (th + 10)))
    hoja.save(SALIDA / "_hoja.png")
