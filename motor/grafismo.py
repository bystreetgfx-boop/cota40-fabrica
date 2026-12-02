"""Grafismo de COTA −40 hecho con código: pantalla de la alerta, tarjetas A/B y sello del porcentaje.
Fuente: Bahnschrift Bold Condensed (viene con Windows), con aire de rótulo de Protección Civil.
  python grafismo.py      → genera los gráficos de la parte 1 en assets\\ms01_p1\\codigo\\
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from grabado import PAPEL, TINTA, VERDE, ruido  # noqa: E402

W, H = 1080, 1920
SALIDA = Path(__file__).resolve().parents[1] / "assets" / "ms01_p1" / "codigo"
C_PAPEL, C_TINTA, C_VERDE = tuple(int(v) for v in PAPEL), tuple(int(v) for v in TINTA), tuple(int(v) for v in VERDE)


def fuente(tam, estilo=b"Bold Condensed"):
    from tipografia import letra
    return letra(tam, estilo)


def papel(w, h, color=PAPEL, semilla=1, oscuro=False):
    rng = np.random.default_rng(semilla)
    base = np.broadcast_to(np.array(color, np.float32), (h, w, 3)).copy()
    base += ((ruido(h, w, 50, rng) - 0.5) * (8 if oscuro else 16))[..., None] + ((rng.random((h, w)) - 0.5) * 7)[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


def tinta_gastada(img, semilla=2):
    """Rompe un poco los textos y bordes, como un tampón o una impresión vieja."""
    rng = np.random.default_rng(semilla)
    a = np.asarray(img, np.float32)
    claro = np.asarray(papel(img.width, img.height), np.float32)
    m = (ruido(img.height, img.width, 2, rng) > 0.82).astype(np.float32)[..., None] * 0.55
    return Image.fromarray(np.clip(a * (1 - m) + claro * m, 0, 255).astype(np.uint8))


def centrado(d, y, texto, f, color, w=W):
    texto = texto.replace("−", "–")   # la fuente no trae el signo menos
    x0, _, x1, _ = d.textbbox((0, 0), texto, font=f)
    d.text(((w - (x1 - x0)) / 2, y), texto, font=f, fill=color)


def pantalla_alerta():
    """Plano 2: la pantalla del móvil con la alerta (verde ácido, como en el plano 1)."""
    img = papel(W, H, TINTA + 6, oscuro=True)
    d = ImageDraw.Draw(img)
    # cuerpo del móvil y pantalla verde
    d.rounded_rectangle([70, 160, W - 70, H - 160], radius=90, fill=(10, 9, 8), outline=(70, 66, 60), width=6)
    d.rounded_rectangle([110, 230, W - 110, H - 230], radius=50, fill=C_VERDE)
    d.ellipse([W / 2 - 22, 190, W / 2 + 22, 212], fill=(40, 38, 34))
    tinta = (22, 26, 10)
    d.rectangle([150, 300, W - 150, 420], fill=tinta)
    centrado(d, 318, "ES-ALERT", fuente(92), C_VERDE)
    centrado(d, 440, "03:12", fuente(70, b"SemiBold"), tinta)
    # triángulo de aviso dibujado (la fuente no trae el símbolo)
    cx, y0, lado = W / 2, 560, 200
    d.polygon([(cx, y0), (cx + lado / 2, y0 + lado * 0.87), (cx - lado / 2, y0 + lado * 0.87)], outline=tinta, width=16)
    d.line([(cx, y0 + 55), (cx, y0 + 125)], fill=tinta, width=18)
    d.ellipse([cx - 11, y0 + 140, cx + 11, y0 + 162], fill=tinta)
    centrado(d, 800, "ALERTA", fuente(170), tinta)
    centrado(d, 970, "NUCLEAR", fuente(170), tinta)
    f = fuente(66, b"SemiBold Condensed")
    for i, linea in enumerate(["Diríjase al refugio", "municipal más cercano.", "", "Siga las instrucciones", "de Protección Civil."]):
        centrado(d, 1220 + i * 86, linea, f, tinta)
    # vibración: marcas a los lados
    for y in (700, 820, 940):
        d.line([(20, y), (50, y - 30)], fill=C_VERDE, width=8)
        d.line([(W - 20, y), (W - 50, y - 30)], fill=C_VERDE, width=8)
    return tinta_gastada(img)


def ficha(w, h, letra, texto, miniatura, destacada):
    """Una ficha de registro de 1986 con miniatura, sello con la letra y la opción."""
    f = papel(w, h, semilla=ord(letra))
    d = ImageDraw.Draw(f)
    borde = C_VERDE if destacada else C_TINTA
    d.rectangle([6, 6, w - 7, h - 7], outline=borde, width=12)
    d.rectangle([28, 28, w - 29, 86], fill=C_TINTA)
    d.text((48, 36), "PROTECCIÓN CIVIL · VALDECRUCES · 1986", font=fuente(38, b"SemiBold Condensed"), fill=C_PAPEL)
    lado = h - 140
    mini = miniatura.copy()
    mini.thumbnail((10_000, lado))
    x = (mini.width - lado) // 2
    f.paste(mini.crop((x, 0, x + lado, lado)), (36, 108))
    d.rectangle([36, 108, 36 + lado, 108 + lado], outline=C_TINTA, width=6)
    # sello con la letra
    cx, cy, r = 36 + lado + 150, 108 + 130, 105
    color_sello = (28, 26, 22)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color_sello, width=14)
    d.ellipse([cx - r + 24, cy - r + 24, cx + r - 24, cy + r - 24], outline=color_sello, width=4)
    fl = fuente(150)
    bx = d.textbbox((0, 0), letra, font=fl)
    d.text((cx - (bx[2] - bx[0]) / 2 - bx[0], cy - (bx[3] - bx[1]) / 2 - bx[1]), letra, font=fl, fill=color_sello)
    # texto de la opción, en varias líneas si hace falta
    ancho = w - (36 + lado + 40) - 40
    y0 = cy + r + 22                         # el texto empieza justo debajo del sello
    alto = h - 34 - y0                       # y nunca se sale por abajo de la ficha
    for tam in (70, 62, 56, 50, 45, 40, 36):  # la letra se encoge hasta que TODA la opción cabe
        ft = fuente(tam)
        palabras, lineas, actual = texto.upper().replace("−", "–").split(), [], ""
        for p in palabras:
            prueba = (actual + " " + p).strip()
            if d.textlength(prueba, font=ft) > ancho and actual:
                lineas.append(actual)
                actual = p
            else:
                actual = prueba
        lineas.append(actual)
        if len(lineas) * tam * 1.09 <= alto and max(d.textlength(l, font=ft) for l in lineas) <= ancho:
            break
    for i, l in enumerate(lineas):
        d.text((36 + lado + 40, y0 + i * int(tam * 1.09)), l, font=ft, fill=C_TINTA)
    return tinta_gastada(f, semilla=ord(letra) + 5)


def tarjetas(texto_a, texto_b, mini_a, mini_b, pregunta="¿QUÉ HACES?", ganadora=None,
             pie="LO MÁS VOTADO DECIDE LA PARTE 2"):
    img = papel(W, H, TINTA + 6, oscuro=True)
    d = ImageDraw.Draw(img)
    centrado(d, 170, pregunta, fuente(130), C_PAPEL)
    centrado(d, 330, "COMENTA  A  O  B", fuente(64, b"SemiBold Condensed"), C_VERDE)
    fa = ficha(960, 560, "A", texto_a, mini_a, destacada=(ganadora in (None, "A")))
    fb = ficha(960, 560, "B", texto_b, mini_b, destacada=(ganadora == "B"))
    img.paste(fa.rotate(-1.2, expand=True, fillcolor=C_TINTA), (50, 470))
    img.paste(fb.rotate(1.0, expand=True, fillcolor=C_TINTA), (50, 1120))
    centrado(d, H - 120, pie, fuente(54, b"SemiBold Condensed"), C_PAPEL)
    return img


def sello(texto, base=None):
    """Apertura de la parte 2 en adelante: ficha con el porcentaje estampado."""
    img = base.copy() if base else papel(W, H)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    f = fuente(150)
    lineas = texto.upper().split("\n")
    alto = len(lineas) * 170
    d.rounded_rectangle([90, H / 2 - alto / 2 - 60, W - 90, H / 2 + alto / 2 + 60], radius=30, outline=C_VERDE + (255,), width=18)
    for i, l in enumerate(lineas):
        bx = d.textbbox((0, 0), l, font=f)
        d.text(((W - (bx[2] - bx[0])) / 2, H / 2 - alto / 2 + i * 170), l, font=f, fill=C_VERDE + (255,))
    capa = capa.rotate(-8, resample=Image.BICUBIC)
    img.paste(capa, (0, 0), capa)
    return tinta_gastada(img.convert("RGB"), semilla=9)


def sello_capa(texto, W=1080, H=1920):
    """Solo el sello (RGBA transparente) para estamparlo encima de la primera escena: «EL 63 % / ABRISTEIS»."""
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    k = W / 1080
    lineas = texto.upper().replace("−", "–").split("\n")
    tam = 150
    while tam > 70:                                  # la letra se encoge hasta que la línea más larga cabe en la caja
        f = fuente(int(tam * k))
        if max(d.textlength(l, font=f) for l in lineas) <= W - 260 * k:
            break
        tam -= 10
    paso = tam * 1.13 * k
    alto = len(lineas) * paso
    caja = [90 * k, H * 0.42 - alto / 2 - 60 * k, W - 90 * k, H * 0.42 + alto / 2 + 60 * k]
    d.rounded_rectangle(caja, radius=int(30 * k), fill=C_TINTA + (150,), outline=C_VERDE + (255,), width=int(18 * k))
    for i, l in enumerate(lineas):
        bx = d.textbbox((0, 0), l, font=f)
        d.text(((W - (bx[2] - bx[0])) / 2, H * 0.42 - alto / 2 + i * paso), l, font=f, fill=C_VERDE + (255,))
    capa = capa.rotate(-7, resample=Image.BICUBIC)
    # tinta de tampón gastada: agujeritos en la capa
    a = np.asarray(capa).copy()
    hueco = ruido(H, W, 2, np.random.default_rng(3)) > 0.8
    a[..., 3] = np.where(hueco, (a[..., 3] * 0.35).astype(np.uint8), a[..., 3])
    return Image.fromarray(a, "RGBA")


def eco(autor, texto):
    """«El búnker te ha leído»: el mejor comentario del episodio anterior, como una nota clavada en el refugio."""
    img = papel(W, H, TINTA + 6, oscuro=True)
    d = ImageDraw.Draw(img)
    centrado(d, 260, "EL BÚNKER TE HA LEÍDO", fuente(84), C_VERDE)
    nota = papel(900, 900, semilla=11)
    dn = ImageDraw.Draw(nota)
    dn.rectangle([6, 6, 893, 893], outline=C_TINTA, width=10)
    ft = fuente(76, b"SemiBold Condensed")
    import re
    texto = re.sub(r"(?<![\wÁÉÍÓÚáéíóúñ])([ab])(?![\wÁÉÍÓÚáéíóúñ])", lambda m: m.group(1).upper(), texto.strip())
    texto = texto[:1].upper() + texto[1:]          # «la a al mil…» → «La A al mil…»
    palabras, lineas, actual = f"«{texto}»".split(), [], ""
    for p in palabras:
        prueba = (actual + " " + p).strip()
        if dn.textlength(prueba, font=ft) > 780 and actual:
            lineas.append(actual)
            actual = p
        else:
            actual = prueba
    lineas.append(actual)
    lineas = lineas[:7]
    y = 450 - len(lineas) * 44
    for l in lineas:
        bx = dn.textbbox((0, 0), l, font=ft)
        dn.text(((900 - bx[2]) / 2, y), l, font=ft, fill=C_TINTA)
        y += 88
    fa = fuente(58)
    bx = dn.textbbox((0, 0), autor, font=fa)
    dn.text(((900 - bx[2]) / 2, 790), autor, font=fa, fill=(60, 90, 20))
    nota = tinta_gastada(nota, semilla=12).rotate(2.5, expand=True, fillcolor=C_TINTA)
    img.paste(nota, ((W - nota.width) // 2, 470))
    d.ellipse([W / 2 - 22, 470, W / 2 + 22, 514], fill=(150, 30, 20))   # chincheta
    centrado(d, 1480, "COMENTA Y QUIZÁ SALGAS EN EL SIGUIENTE", fuente(50, b"SemiBold Condensed"), C_PAPEL)
    return img


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    pantalla_alerta().save(SALIDA / "pantalla_alerta.png")
    pies = Image.open(SALIDA / "puerta_pies.png").crop((140, 1350, 940, 1750))
    mano = Image.open(SALIDA / "mano_volante.png").crop((300, 600, 1080, 1400))
    tarjetas("Abres a Dani", "Dejas que se selle", pies, mano).save(SALIDA / "tarjetas_p1.png")
    sello("El 63 %\nabristeis", Image.open(SALIDA / "puerta_dentro.png").convert("RGB")).save(SALIDA / "_ejemplo_sello.png")
    print("ok")
