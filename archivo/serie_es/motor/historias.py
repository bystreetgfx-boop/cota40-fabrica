"""HISTORIAS DIARIAS de Instagram (gratis, API oficial): crean hype con el último episodio.
  python historias.py            → genera y publica la historia de hoy
  python historias.py --prueba   → solo genera la imagen (PRUEBAS\\historia_hoy.png)
Lo lanza Windows cada día a las 20:00 (tarea «Historias COTA -40»).

Cada día elige una plantilla distinta: recuento de votos en directo, pregunta al público, cuenta atrás o teoría.
(La API de Instagram no permite stickers de encuesta: la interacción se pide por mensaje y en los comentarios del reel.)
"""
import datetime as dt
import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "analista"))
import comun  # noqa: E402
import analisis  # noqa: E402
import publicar  # noqa: E402

W, H = 1080, 1920
PAPEL, TINTA, VERDE = (236, 228, 207), (20, 18, 16), (182, 255, 59)
ESTADO = RAIZ / "trabajo" / "piloto_estado.json"
HISTORIA = RAIZ / "trabajo" / "historia.json"


def letra(t, estilo=b"Bold Condensed"):
    from tipografia import letra as _l
    return _l(t, estilo)


def envolver(d, texto, fuente, ancho):
    lineas, actual = [], ""
    for p in texto.split():
        prueba = (actual + " " + p).strip()
        if d.textlength(prueba, font=fuente) > ancho and actual:
            lineas.append(actual)
            actual = p
        else:
            actual = prueba
    return lineas + ([actual] if actual else [])


def datos():
    estado = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {"historial": []}
    if not estado["historial"]:
        return None
    u = estado["historial"][-1]
    n = u["ep"]
    nombre = f"ep{n:02d}_{u['guion']}"
    portada = RAIZ / "salida" / nombre / f"{nombre}_portada.jpg"
    historia = json.loads(HISTORIA.read_text(encoding="utf-8")) if HISTORIA.exists() else []
    h = next((x for x in reversed(historia) if x["ep"] == n), {})
    cfg, db = comun.cargar_config(), comun.abrir_db()
    v = next((x for x in analisis.resumen(db, dt.date.today().isoformat(), cfg)["votaciones"] if x["nombre"] == f"EP {n}"), {})
    horas = 24 - int((dt.datetime.now() - dt.datetime.fromisoformat(u["fecha"])).total_seconds() // 3600)
    return {"n": n, "nombre": nombre, "portada": portada, "opciones": h.get("opciones") or {}, "A": v.get("A", 0), "B": v.get("B", 0),
            "horas": max(horas, 1), "resumen": h.get("resumen", "")}


def caber(d, texto, tam, ancho, estilo=b"Bold Condensed"):
    """Letra lo más grande posible (hasta tam) sin pasarse del ancho: nada se sale por los lados."""
    while tam > 30 and d.textlength(texto, font=letra(tam, estilo)) > ancho:
        tam -= 4
    return letra(tam, estilo)


def fondo_de(d0):
    """Portada del episodio; en la nube no hay carpeta salida/: se saca un fotograma del vídeo guardado."""
    if d0["portada"].exists():
        return d0["portada"]
    try:
        import subprocess
        import almacen
        video = RAIZ / "trabajo" / f"{d0['nombre']}.mp4"
        if not video.exists():
            almacen.traer(f"{d0['nombre']}.mp4", video)
        if video.exists():
            jpg = RAIZ / "trabajo" / f"{d0['nombre']}_fondo.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "3", "-i", str(video), "-frames:v", "1", str(jpg)], check=True)
            return jpg
    except Exception as e:
        print("sin portada para la historia:", e)
    return None


# Zona segura de las historias: Instagram tapa unos 250 px arriba (perfil) y 280 abajo (responder).
ARRIBA, ABAJO = 270, H - 300


def imagen(d0):
    portada = fondo_de(d0)
    if portada:
        fondo = Image.open(portada).convert("RGB")
        k = max(W / fondo.width, H / fondo.height)                   # escala SIN deformar y recorta al centro
        fondo = fondo.resize((round(fondo.width * k), round(fondo.height * k)), Image.LANCZOS)
        x, y = (fondo.width - W) // 2, (fondo.height - H) // 2
        fondo = fondo.crop((x, y, x + W, y + H))
        fondo = fondo.filter(ImageFilter.GaussianBlur(6)).point(lambda p: int(p * 0.30))
    else:
        fondo = Image.new("RGB", (W, H), TINTA)
    d = ImageDraw.Draw(fondo)
    d.text((W / 2, ARRIBA + 40), f"COTA -40 · EP {d0['n']}", font=letra(70), fill=VERDE, anchor="mm")
    a, b = d0["opciones"].get("A") or "Opción A", d0["opciones"].get("B") or "Opción B"
    total = d0["A"] + d0["B"]
    tipo = random.choice(["recuento", "pregunta", "cuenta"] if total else ["pregunta", "cuenta"])
    if tipo == "recuento":
        titulo = "ASÍ VA LA VOTACIÓN"
        pa = round(100 * d0["A"] / total)
        cuerpo = [(f"A · {a}", pa), (f"B · {b}", 100 - pa)]
        pie = "Aún puedes cambiarlo. Comenta A o B en el último reel."
    elif tipo == "pregunta":
        titulo = random.choice(["¿TÚ QUÉ HARÍAS?", "¿ABRIRÍAS LA PUERTA?", "¿EN QUIÉN CONFÍAS?", "DECIDE TÚ"])
        cuerpo = [(f"A · {a}", None), (f"B · {b}", None)]
        pie = "Responde a esta historia o comenta en el reel. Lo más votado pasa mañana."
    else:
        titulo = f"QUEDAN {d0['horas']} H"
        cuerpo = [(f"A · {a}", None), (f"B · {b}", None)]
        pie = "Después se cierra la votación y el búnker decide por vosotros."
    d.text((W / 2, 520), titulo, font=caber(d, titulo, 140, W - 120), fill=PAPEL, anchor="mm")
    y = 800
    for texto, pct in cuerpo:
        d.rounded_rectangle((90, y - 90, W - 90, y + 90), radius=28, fill=TINTA, outline=VERDE, width=6)
        if pct is not None:
            d.rounded_rectangle((96, y - 84, 96 + (W - 192) * pct / 100, y + 84), radius=24, fill=(60, 80, 25))
            d.text((W - 130, y), f"{pct} %", font=letra(70), fill=VERDE, anchor="rm")
        hueco = (W - 300 if pct is not None else W - 140) - 140
        d.text((140, y), texto, font=caber(d, texto, 64, hueco, b"SemiBold Condensed"), fill=PAPEL, anchor="lm")
        y += 240
    yy = 1350
    d.rounded_rectangle((60, 1290, W - 60, 1520), radius=30, fill=TINTA)
    for linea in envolver(d, pie, letra(54, b"SemiBold Condensed"), W - 200):
        d.text((W / 2, yy), linea, font=letra(54, b"SemiBold Condensed"), fill=PAPEL, anchor="mm")
        yy += 70
    d.text((W / 2, ABAJO - 40), "@cota40oficial", font=letra(56), fill=VERDE, anchor="mm")
    return fondo


def main(prueba=False):
    if not prueba and (RAIZ / "PAUSA_INSTAGRAM").exists():   # 2 dic 2026: Instagram de COTA en pausa (Meta)
        print("Instagram en pausa (PAUSA_INSTAGRAM): no se sube la historia")
        return
    d0 = datos()
    if not d0:
        print("Aún no hay episodios publicados")
        return
    img = imagen(d0)
    if prueba:
        destino = RAIZ / "PRUEBAS" / "historia_hoy.png"
        img.save(destino)
        print(destino)
        return
    cfg = comun.cargar_config()
    archivo = RAIZ / "trabajo" / f"historia_{dt.date.today().isoformat()}.jpg"
    img.save(archivo, quality=92)
    url = publicar.url_publica(cfg, archivo)
    c = cfg["instagram"]
    v = c.get("version", "v25.0")
    import time
    for intento in range(4):                       # la web tarda unos segundos en servir el archivo nuevo
        time.sleep(20)
        try:
            cont = comun.pedir(f"https://graph.facebook.com/{v}/{c['ig_user_id']}/media", "POST", intentos=1,
                               params={"access_token": c["token"]}, json_body={"media_type": "STORIES", "image_url": url})["id"]
            break
        except comun.ErrorAPI:
            if intento == 3:
                raise
    for _ in range(30):
        time.sleep(5)
        st = comun.pedir(f"https://graph.facebook.com/{v}/{cont}", params={"fields": "status_code", "access_token": c["token"]})
        if st.get("status_code") in ("FINISHED", "ERROR"):
            break
    pub = comun.pedir(f"https://graph.facebook.com/{v}/{c['ig_user_id']}/media_publish", "POST",
                      form={"creation_id": cont, "access_token": c["token"]})
    print("historia publicada:", pub.get("id"))


if __name__ == "__main__":
    main(prueba="--prueba" in sys.argv)
