"""Imagen de marca de COTA −40 (logo y banner de YouTube), dibujada con el mismo motor de grabado que los vídeos.
  python crear_marca.py   → F:\\BUNKER_IA\\marca\\ logo_800.png, banner_2560x1440.png y previas
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "motor"))
from grabado import Lienzo  # noqa: E402


def volante(L, cx, cy, r, grosor, tono=0.72, radios=(0, 45, 90, 135)):
    k = L.w / L.h
    L.anillo(cx, cy, r, grosor, tono=tono)
    for a in radios:
        ra = math.radians(a)
        dx, dy = math.cos(ra) * r, math.sin(ra) * r * k
        L.linea([(cx - dx, cy - dy), (cx + dx, cy + dy)], grosor * 0.55, tono=tono * 0.9)


def logo(lado=1600):
    L = Lienzo(lado, lado, semilla=40, fondo=14, periodo=lado / 120)
    L.rect(0, 0, 1, 1, 0.16, 35, contorno=False)                       # chapa oscura
    for k in range(12):                                               # remaches en círculo
        a = 2 * math.pi * k / 12
        L.circulo(0.5 + math.cos(a) * 0.455, 0.5 + math.sin(a) * 0.455, 0.014, 0.7, contorno=False)
    volante(L, 0.5, 0.5, 0.40, lado * 0.045, tono=0.70)
    L.circulo(0.5, 0.5, 0.30, 0.03, 0)                                # disco negro del centro
    L.texto(0.5, 0.40, "COTA", tam=0.14, tono=1.0)
    L.texto(0.5, 0.565, "−40", tam=0.25, tono=1.0)
    L.luz_verde(elipse=(0.5, 0.705, 0.03, 0.012))                     # piloto verde
    L.luz(0.5, 0.5, 0.55, 0.25, verde=0.10)
    img = L.render(viñeta=0.5, chips=0.6)
    return img.resize((800, 800), Image.LANCZOS)


def banner(w=2560, h=1440):
    L = Lienzo(w, h, semilla=41, fondo=14, periodo=w / 230)
    L.rect(0, 0, 1, 0.80, 0.09, 90, contorno=False)                    # pared de hormigón
    L.poli([(0, 0.80), (1, 0.80), (1, 1), (0, 1)], 0.30, 0)           # suelo
    for k in range(1, 9):                                              # paneles de la pared
        L.linea([(k / 9, 0.12), (k / 9, 0.80)], 3)
    for dy in (0.0, 0.035):                                            # tuberías arriba
        L.linea([(0, 0.07 + dy), (1, 0.07 + dy)], 12, tono=0.4)
    for x in (0.12, 0.38, 0.62, 0.88):
        L.rect(x - 0.006, 0.055, x + 0.006, 0.12, 0.6)
    # compuerta del búnker a la derecha (fuera de la zona segura: solo se ve en tele/ordenador)
    L.circulo(0.90, 0.47, 0.13, 0.30, 90)
    volante(L, 0.90, 0.47, 0.085, 16, tono=0.72)
    L.luz_verde(elipse=(0.90, 0.70, 0.10, 0.006))
    # compuerta pequeña a la izquierda, simétrica
    L.circulo(0.10, 0.47, 0.13, 0.30, 90)
    volante(L, 0.10, 0.47, 0.085, 16, tono=0.72)
    L.luz_verde(elipse=(0.10, 0.70, 0.10, 0.006))
    # zona segura (1546x423 centrada): cartela negra; las letras van encima, nítidas
    L.rect(0.24, 0.365, 0.76, 0.635, 0.0, 0)
    L.luz(0.5, 0.0, 0.35, 0.35, verde=0.12)                            # lámpara del techo
    img = L.render(viñeta=0.6, chips=0.5)
    from PIL import ImageFont
    d = ImageDraw.Draw(img)
    papel, verde = (236, 228, 207), (182, 255, 59)

    def letra(tam, estilo=b"Bold Condensed"):
        f = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", int(tam))
        f.set_variation_by_name(estilo)
        return f
    d.rectangle((w * 0.248, h * 0.38, w * 0.752, h * 0.62), fill=(20, 18, 16))
    d.text((w / 2, h * 0.455), "COTA \u201340", font=letra(h * 0.19), fill=papel, anchor="mm")
    d.rectangle((w * 0.33, h * 0.548, w * 0.67, h * 0.554), fill=verde)
    d.text((w / 2, h * 0.595), "TÚ VOTAS. ELLOS SOBREVIVEN… O NO", font=letra(h * 0.045, b"SemiBold Condensed"),
           fill=papel, anchor="mm")
    return img


if __name__ == "__main__":
    lg = logo()
    lg.save(AQUI / "logo_800.png")
    previa = lg.copy()                                                # cómo se verá en círculo
    m = Image.new("L", lg.size, 0)
    ImageDraw.Draw(m).ellipse((0, 0, 800, 800), fill=255)
    fondo = Image.new("RGB", lg.size, (255, 255, 255))
    fondo.paste(previa, mask=m)
    fondo.save(AQUI / "previa_logo_circulo.png")
    bn = banner()
    bn.save(AQUI / "banner_2560x1440.png")
    # previa de lo que se ve en el móvil (zona segura 1546x423)
    bn.crop((507, 508, 2053, 931)).save(AQUI / "previa_banner_movil.png")
    print("hecho")
