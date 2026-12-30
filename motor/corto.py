"""CORTO (29 dic 2026): monta un mini relato de COTA -40 en inglés, 1080x1920, 25-35 s, con ritmo de Short.

  python corto.py <guion.json> [--previa]      → salida/<id>/<id>.mp4 + portada + hoja de contactos + SRT

Qué hace distinto del montaje antiguo (archivo/serie_es/montar.py):
  · Cada plano se parte en cortes de 1-2 s: general → acercamiento → detalle, buscando ojos, cabezas y luces.
  · Parallax real: fondo, siluetas y ceniza cercana se mueven a distinta velocidad (capas.py).
  · Temblor en cada golpe. Sin destellos blancos: los sustos oscurecen, nunca aclaran.
  · Subtítulos grandes de 1-3 palabras, sincronizados palabra a palabra, dentro de la zona segura de Shorts.
  · Gancho escrito en pantalla desde el primer fotograma, sin intro ni número de episodio.
  · Final con una sola pregunta: COMMENT <PALABRA> OR <PALABRA>.
  · Retención (30 dic 2026; en los episodios antiguos la gente se iba a los 10-15 s): tres pares de ojos blancos escondidos con marcador
    0/3, cortes y latido que se aceleran hasta el giro, y un final que enlaza con el primer fotograma para que el vídeo se repita solo.
"""
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import capas  # noqa: E402
import sonido  # noqa: E402
import voz_en  # noqa: E402
from tipografia import letra  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

W, H, FPS, SR = 1080, 1920, 30, sonido.SR
SOBRE = 1.35                       # las escenas se dibujan más grandes que el vídeo para poder acercarse
PAPEL, TINTA, VERDE = (240, 232, 212), (14, 13, 11), (182, 255, 59)
MIN_S, MAX_S = 25.0, 35.0
CORTE = 1.55                       # duración ideal de cada corte (baja hasta 1,0 s según se acerca el giro)
BUCLE = 0.45                       # lo que dura el enlace del final con el principio
SUB_Y = 1165                       # centro de los subtítulos: por encima de los botones y el título de Shorts
ANCHO_SEGURO = 860
GOLPES = {"golpe_metal": 1.0, "golpe_grave": 0.8}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ======================= LÍNEA DE TIEMPO =======================
def linea_de_tiempo(g, cache):
    """Coloca las voces y reparte cada plano en cortes de 1-2 s."""
    planos, t = [], 0.0
    for i, s in enumerate(g["shots"]):
        cursor, voces = float(s.get("wait", 0.0)), []
        for v in s.get("voice", []):
            a, pal = voz_en.hablar(v, cache)
            cursor += float(v.get("wait", 0.0))
            voces.append({"t": t + cursor, "a": a, "pal": pal, "who": v["who"], "text": v["text"]})
            cursor += len(a) / SR + 0.06
        dur = max(float(s.get("min", 0.0)), cursor + float(s.get("pause", 0.12)))
        planos.append({"i": i, "s": s, "ini": t, "dur": dur, "voces": voces})
        t += dur
    return planos, t


def cabezas(s):
    """En las escenas compuestas la cámara busca la cara de las figuras antes que las luces."""
    out = []
    for e in (s.get("compose") or {}).get("elementos", []):
        alto = {"ojos": 0.0, "figura_alta": 0.95, "nino": 0.51, "multitud": 0.85, "figura": 0.93, "mujer": 0.93, "hombre": 0.93, "viejo": 0.90}.get(e["tipo"])
        if alto is not None:
            out.append((min(0.85, max(0.15, e["x"])), max(0.08, e["y"] - e["tam"] * alto)))
    if len(out) == 2 and abs(out[0][0] - out[1][0]) < 0.45 and abs(out[0][1] - out[1][1]) < 0.2:      # caben las dos
        out = [((out[0][0] + out[1][0]) / 2, (out[0][1] + out[1][1]) / 2)]
    return out[:2]


def cortes(planos):
    """[(ini, fin, plano, encuadre)] · encuadre = (zoom0, zoom1, punto, giro). Los cortes se acortan hasta el giro; el giro va en uno solo."""
    out = []
    g = next((k for k, p in enumerate(planos) if p["s"].get("twist")), len(planos) - 2)
    for j, p in enumerate(planos):
        ideal = CORTE - 0.55 * (j / max(1, g - 1)) ** 1.5 if j < g else CORTE
        n = max(1, round(p["dur"] / ideal))
        if p["dur"] / n > 1.75:
            n += 1
        if j == g and p["dur"] <= 2.8:                   # después de tanto corte, aguantar la mirada pesa más
            pt = p["pts"][0]
            out.append((p["ini"], p["ini"] + p["dur"], p, (1.25, 1.95, pt, 0.8)))
            continue
        pts, r = p["pts"], np.random.default_rng(100 + p["i"])
        for k in range(n):
            a, b = p["ini"] + p["dur"] * k / n, p["ini"] + p["dur"] * (k + 1) / n
            pt = pts[(max(0, k - 1)) % len(pts)]
            giro = float(r.uniform(-1.4, 1.4))
            if k == 0:                                   # general, entrando
                enc = (1.04, 1.20, (0.5 * 0.55 + pt[0] * 0.45, 0.5 * 0.55 + pt[1] * 0.45), giro * 0.4)
            elif k % 2 == 1:                             # primer plano, sigue entrando
                enc = (1.75, 2.05, pt, giro)
            else:                                        # medio, saliendo despacio
                enc = (1.50, 1.32, pt, -giro)
            if p["s"].get("closeup"):
                enc = (enc[0] * 1.25, enc[1] * 1.3, enc[2], enc[3])
            out.append((a, b, p, enc))
    return out


def gancho_visual(g, planos, cor):
    """El primer medio segundo enseña lo peor del vídeo (la figura, los ojos): el fotograma 0 tiene que asustar solo."""
    def miedo(p):
        el = {e.get("tipo") for e in (p["s"].get("compose") or {}).get("elementos", [])}
        return 3 if el & {"figura_alta", "ojos"} else 2 if p["i"] == g.get("cover", {}).get("shot") else 0
    p = planos[g["teaser"]] if "teaser" in g else max(planos[1:-1], key=miedo)
    a, b, p0, enc = cor[0]
    if p is planos[0] or b - a < 1.0 or ("teaser" not in g and not miedo(p)):
        return cor
    fin = 0.6
    return [(0.0, fin, p, (1.9, 2.25, p["pts"][0], -1.5)), (fin, b, p0, enc)] + cor[1:]


def bucle(cor, total):
    """El último medio segundo ya se acerca a la imagen del fotograma 0: al repetirse, el vídeo no parece que haya terminado."""
    _, _, p0, (z0, _, pt, giro) = cor[0]
    a, b, p, enc = cor[-1]
    ini = total - BUCLE
    return cor[:-1] + [(a, ini, p, enc), (ini, b, p0, (z0 * 0.80, z0 * 1.07, pt, giro))]


def latidos(planos, total):
    """Momentos del latido: empieza lento a los 4 s, se acelera y se para de golpe justo antes del giro."""
    giro = next((p["ini"] for p in planos if p["s"].get("twist")), total * 0.7)
    out, t = [], 4.0
    while t < giro - 0.25:
        out.append(t)
        t += 1.05 - 0.60 * ((t - 4.0) / max(1.0, giro - 4.0)) ** 1.3
    return out


def escondites(planos, cor, total):
    """Dónde y cuándo se esconden los tres pares de ojos: [(ini, fin, plano, (x, y) en la escena, tamaño)].
    Busca el rincón más oscuro de cada corte, lejos de la figura, del rótulo del gancho y de los subtítulos."""
    giro = next((p["ini"] for p in planos if p["s"].get("twist")), total * 0.7)
    cand = []
    for a, b, p, (z0, z1, (cx, cy), g0) in cor:
        if a < 2.8 or b - a < 0.8 or p["s"].get("question") or p["s"].get("twist") or b > total - BUCLE:
            continue
        pena = 5.0 if p["s"].get("move") in ("rise", "appear", "vanish", "enter", "cross", "blackout") else 0.0      # ahí ya pasa algo: solo si no hay otro
        if any(e.get("tipo") == "ojos" for e in (p["s"].get("compose") or {}).get("elementos", [])):              # ya hay unos ojos verdes
            pena += 4.0
        ih, iw = p["fondo"].shape[:2]
        M = _matriz(iw, ih, (z0 + z1) / 2, cx, cy, g0, 0, 0)
        im = cv2.warpAffine(p["fondo"], M, (W, H)).astype(np.float32).mean(2)
        if p["frente"] is not None:
            fig = cv2.warpAffine(p["frente"][..., 3], M, (W, H))
            im = np.where(cv2.dilate(fig, np.ones((90, 90), np.uint8)) > 60, 255, im)
        im = cv2.resize(im, (W // 10, H // 10), interpolation=cv2.INTER_AREA)
        caja = cv2.blur(im, (20, 9)) + 0.6 * cv2.blur(np.abs(im - cv2.blur(im, (20, 9))), (20, 9))
        for lado, x0 in ((0, 17), (1, 56)):                                                       # el mejor rincón de cada mitad
            zona = caja[36:100, x0:x0 + 32]
            y, x = np.unravel_index(int(zona.argmin()), zona.shape)
            sx, sy = cv2.invertAffineTransform(M) @ np.float32([(x + x0 + 0.5) * 10, (y + 36.5) * 10, 1])
            cand.append((a, b, p, (float(sx), float(sy)), float(zona.min()) / 12 + pena, lado))
    out = []
    for n, meta in enumerate((4.8, 9.5, giro + 0.62 * (planos[-1]["ini"] - giro))):                 # el segundo cae donde se iba la gente
        libres = [c for c in cand if all(c[0] >= o[1] + 1.0 or c[1] <= o[0] - 1.0 for o in out) and (not out or c[0] > out[-1][0])]
        if not libres:
            continue
        a, b, p, xy, _, previo = min(libres, key=lambda c: abs(c[0] - meta) + c[4] + (0 if not out else 2.0 * (c[5] == previo) + 3.0 * (c[2] is out[-1][2])))
        out.append((a + 0.10, min(b - 0.03, a + 1.45), p, xy, (44, 56, 72)[n]))                      # cada vez más cerca
    return out


# ======================= SONIDO =======================
def _latido():
    """Dos golpes de corazón. Lleva armónicos de 110-170 Hz porque el altavoz de un móvil no da los graves."""
    t = np.arange(int(0.42 * SR)) / SR
    def g(t0, f, v):
        u = np.clip(t - t0, 0, None)
        return v * (t >= t0) * np.minimum(1, u / 0.006) * np.exp(-u * 24) * (np.sin(2 * np.pi * f * u) + 0.7 * np.sin(2 * np.pi * f * 2.1 * u))
    return (g(0, 56, 0.6) + g(0.17, 68, 0.42)).astype(np.float32)


def _soplido(seg=0.30):
    """Aire que pasa al cambiar de escena: sube y se corta en el cambio."""
    n = int(seg * SR)
    u = np.arange(n) / n
    r = np.random.default_rng(21).standard_normal(n).astype(np.float32)
    r = sonido._paso_alto_rapido(sonido._paso_bajo_rapido(r, 2600), 350)
    return (r / np.abs(r).max() * u ** 2.5 * np.minimum(1, (1 - u) / 0.06)).astype(np.float32)


def _impacto():
    """Golpe seco para el primer segundo: grave + metal, corto."""
    a, b = sonido.BANCO["golpe_grave"](), sonido.BANCO["golpe_metal"]()
    n = max(len(a), len(b))
    x = np.zeros(n, np.float32)
    x[:len(a)] += a * 0.8
    x[:len(b)] += b * 0.6
    return x


def _subida(seg):
    """Tensión que crece hacia el giro (ruido filtrado y un tono que sube)."""
    n = int(seg * SR)
    t = np.arange(n) / SR
    f = 90 * (1 + 1.6 * (t / seg) ** 2)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5 + np.sin(2 * np.pi * np.cumsum(f * 1.503) / SR) * 0.3
    r = np.random.default_rng(5).standard_normal(n).astype(np.float32)
    r = sonido._paso_bajo_rapido(r, 900) * 1.2
    return ((x + r) * (t / seg) ** 2.2 * 0.5).astype(np.float32)


def mezcla(g, planos, total, destino, ojos=()):
    n = int((total + 0.05) * SR)
    voz, efe, fondo = (np.zeros(n, np.float32) for _ in range(3))

    def pon(pista, t, a, vol=1.0):
        i = max(0, int(t * SR))
        a = a[:max(0, n - i)]
        pista[i:i + len(a)] += a * vol

    pon(efe, 0.0, _impacto(), 0.9)
    golpes = [(0.0, 1.0)]
    for p in planos:
        for v in p["voces"]:
            pon(voz, v["t"], v["a"])
        if p["i"] and not p["s"].get("twist"):
            pon(efe, p["ini"] - 0.30, _soplido(), 0.34 if p["i"] % 2 else 0.22)
        for s in p["s"].get("sounds", []):
            t = p["ini"] + (p["dur"] + s["at"] if s.get("at", 0) < 0 else s.get("at", 0.0))
            fn = sonido.BANCO[s["s"]]
            seg = s.get("dur") or (p["dur"] if s["s"] in ("siseo", "viento", "pasos", "aranazo", "geiger", "geiger_loco") else None)
            pon(efe, t, fn(seg=seg) if seg else fn(), s.get("vol", 0.7))
            if s["s"] in GOLPES:
                golpes.append((t, GOLPES[s["s"]] * s.get("vol", 0.7)))
        if p["s"].get("question"):
            for t in tiempos_pregunta(p):
                pon(efe, t, sonido.BANCO["golpe_grave"]()[:int(0.5 * SR)], 0.45)
                golpes.append((t, 0.35))
    for t in latidos(planos, total):
        pon(efe, t, _latido(), 0.75)
    for o in ojos:                                                                  # el marcador suma: un clic seco
        pon(efe, o[1], sonido.BANCO["clic"](), 0.9)
    giro = next((p["ini"] for p in planos if p["s"].get("twist")), total * 0.7)
    sub = min(9.0, giro - 1.0)
    pon(fondo, giro - sub, _subida(sub), 0.30)
    fondo += sonido.drone(total + 1)[:n] * 0.16
    a, z = int((giro - 0.02) * SR), int((giro + 0.35) * SR)                         # silencio justo en el giro
    fondo[a:z] *= 0.05
    env = np.convolve(np.abs(voz), np.ones(9600, np.float32) / 9600, mode="same")
    hablando = np.clip(env / 0.06, 0, 1)
    x = voz * 1.25 + efe * 0.42 * (1 - 0.5 * hablando) + fondo * (1 - 0.45 * hablando)
    fin = min(1.1, total - max(v["t"] + len(v["a"]) / SR for v in planos[-1]["voces"]) + 0.1)      # tras la voz, tensión que resuelve el golpe del segundo 0
    sube = _subida(fin)
    i = max(0, len(x) - len(sube))
    x[i:] += sube[:len(x) - i] * 0.42
    x[-int(0.012 * SR):] *= np.linspace(1, 0, int(0.012 * SR))
    x = np.tanh(x * 1.2) / 1.2
    bruto = destino.with_name("bruto.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-af", "highpass=f=35,acompressor=threshold=-24dB:ratio=2.5:attack=10:release=200", str(bruto)],
                   input=x.astype(np.float32).tobytes(), check=True)
    med = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(bruto), "-af", "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json",
                          "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = json.loads(med[med.rindex("{"):med.rindex("}") + 1])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(bruto), "-af",
                    f"loudnorm=I=-16:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
                    f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true", "-ar", str(SR), str(destino)], check=True)
    return golpes


# ======================= SUBTÍTULOS Y RÓTULOS =======================
def subtitulos(planos):
    """[(ini, fin, [(palabra, clave)], [inicio de cada palabra])] de 1 a 3 palabras, sin solapes."""
    ev = []
    for p in planos:
        if p["s"].get("question"):
            continue
        for v in p["voces"]:
            claves = {re.sub(r"\W", "", w).lower() for m in re.findall(r"\*([^*]+)\*", v["text"]) for w in m.split()}
            grupo, crudo = [], []
            for k, (w, a, b) in enumerate(v["pal"]):
                w = w.strip().replace("“", "").replace("”", "").replace('"', "")
                if not w:
                    continue
                grupo.append((w, re.sub(r"\W", "", w).lower() in claves, a, b))
                largo = sum(len(x[0]) + 1 for x in grupo)
                hueco = v["pal"][k + 1][1] - b if k + 1 < len(v["pal"]) else 9
                if len(grupo) == 3 or largo > 13 or re.search(r"[.,!?;:…—]$", w) or hueco > 0.25:
                    crudo.append(grupo)
                    grupo = []
            if grupo:
                crudo.append(grupo)
            for k, gr in enumerate(crudo):
                ini = v["t"] + gr[0][2]
                fin = v["t"] + (crudo[k + 1][0][2] if k + 1 < len(crudo) else len(v["a"]) / SR)
                ev.append((ini, max(fin, ini + 0.18), [(re.sub(r"[.,;:—]+$", "", w).upper(), c) for w, c, _, _ in gr],
                           [v["t"] + x[2] for x in gr]))
    ev.sort(key=lambda e: e[0])
    return [(a, min(b, ev[k + 1][0]) if k + 1 < len(ev) else b, w, ts) for k, (a, b, w, ts) in enumerate(ev)]


def _cabe(d, texto, tam, ancho):
    while d.textlength(texto, font=letra(tam)) > ancho and tam > 40:
        tam -= 4
    return letra(tam)


def capa_sub(palabras, dichas=9):
    """Las palabras que aún no se han dicho van apagadas: se encienden con la voz."""
    im = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    txt = " ".join(w for w, _ in palabras)
    f = _cabe(d, txt, 150, ANCHO_SEGURO)
    x = (W - d.textlength(txt, font=f)) / 2
    for k, (w, c) in enumerate(palabras):
        color = (VERDE if c else PAPEL) if k < dichas else (150, 145, 132)
        d.text((x, 130), w, font=f, fill=color + (255,), stroke_width=13, stroke_fill=TINTA + (255,), anchor="lm")
        x += d.textlength(w + " ", font=f)
    return np.asarray(im)


def _lineas(d, texto, tam, ancho):
    f, out, act = letra(tam), [], ""
    for w in texto.split():
        pr = (act + " " + w).strip()
        if act and d.textlength(pr, font=f) > ancho:
            out.append(act)
            act = w
        else:
            act = pr
    out.append(act)
    if len(out) == 2:                                    # dos líneas parecidas, sin palabra huérfana
        ws = texto.split()
        out = min(([" ".join(ws[:k]), " ".join(ws[k:])] for k in range(1, len(ws))),
                  key=lambda x: max(d.textlength(y, font=f) for y in x))
    return out


def capa_gancho(texto, placa=VERDE, tinta=TINTA):
    """Rótulo del gancho: cartel verde sobre negro, como una etiqueta de Protección Civil."""
    im = Image.new("RGBA", (W, 620), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tam = 158
    while True:
        ls = _lineas(d, texto.upper(), tam, 840)
        if (len(ls) <= 3 and max(d.textlength(x, font=letra(tam)) for x in ls) <= 840) or tam <= 80:
            break
        tam -= 6
    alto = int(tam * 1.12)
    y = (620 - alto * len(ls)) // 2
    for k, x in enumerate(ls):
        an = d.textlength(x, font=letra(tam))
        cy = y + alto * k + alto // 2
        d.rectangle([(W - an) / 2 - 26, cy - alto / 2 + 3, (W + an) / 2 + 26, cy + alto / 2 - 3], fill=placa + (255,),
                    outline=(TINTA if placa == VERDE else VERDE) + (255,), width=7)
        d.text((W / 2, cy), x, font=letra(tam), fill=tinta + (255,), anchor="mm")
    return np.asarray(im.rotate(-2.2, resample=Image.BICUBIC))


def capa_pregunta(q):
    """COMMENT / OPEN or BURN → (texto fijo, placa A, placa B). Las placas son carteles rectos, iguales que el del gancho."""
    im = Image.new("RGBA", (W, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((W / 2, 80), q["text"].upper(), font=_cabe(d, q["text"].upper(), 92, 780), fill=PAPEL + (255,), stroke_width=9,
           stroke_fill=TINTA + (255,), anchor="mm")
    d.text((W / 2, 215), "COMMENT", font=letra(120), fill=VERDE + (255,), stroke_width=11, stroke_fill=TINTA + (255,), anchor="mm")
    placas = []
    for w, fondo in ((q["a"], VERDE), (q["b"], PAPEL)):
        pl = Image.new("RGBA", (W, 400), (0, 0, 0, 0))
        d = ImageDraw.Draw(pl)
        d.rectangle([190, 92, W - 190, 307], fill=fondo + (255,), outline=TINTA + (255,), width=10)
        d.text((W / 2, 200), w.upper(), font=_cabe(d, w.upper(), 200, 620), fill=TINTA + (255,), anchor="mm")
        placas.append(np.asarray(pl))
    o = Image.new("RGBA", (W, 100), (0, 0, 0, 0))
    d = ImageDraw.Draw(o)
    d.text((W / 2, 50), "OR", font=letra(76), fill=PAPEL + (255,), stroke_width=9, stroke_fill=TINTA + (255,), anchor="mm")
    return np.asarray(im), placas, np.asarray(o)


def _ojo(d, cx, cy, an, abierto, color):
    """Un ojo almendrado con la pupila en rendija. an = ancho; abierto 0-1."""
    al = max(1.5, an * 0.30 * abierto)
    arco = [(cx + an / 2 * math.cos(k * math.pi / 12), cy - al * math.sin(k * math.pi / 12)) for k in range(24)]
    d.polygon(arco, fill=color)
    if abierto > 0.35:
        d.ellipse([cx - an * 0.09, cy - al * 0.82, cx + an * 0.09, cy + al * 0.82], fill=TINTA + (255,))


def capa_ojos(an, abierto):
    """El par de ojos blancos escondido, con un poco de negro alrededor para que se lea sobre el rayado."""
    lx, ly = int(an * 4), int(an * 2.2)
    im = Image.new("RGBA", (lx * 2, ly * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([lx * 0.18, ly * 0.30, lx * 1.82, ly * 1.70], fill=(4, 4, 4, 235))
    x = cv2.GaussianBlur(np.asarray(im), (0, 0), an * 0.22)
    im = Image.fromarray(x)
    d = ImageDraw.Draw(im)
    for lado in (-1, 1):
        _ojo(d, lx + lado * an * 1.5, ly, an * 2, abierto, PAPEL + (255,))
    return np.asarray(im.resize((lx, ly), Image.LANCZOS))


def capa_marcador(van, total, largo):
    """Etiqueta de arriba: los ojos que hay que encontrar y cuántos llevas."""
    im = Image.new("RGBA", (W, 110), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = letra(64)
    txt = f"FIND THE WHITE EYES  {van}/{total}" if largo else f"{van}/{total}"
    an = d.textlength(txt, font=f) + 128
    x = (W - an) / 2
    d.rectangle([x - 22, 8, x + an + 22, 102], fill=TINTA + (255,), outline=PAPEL + (255,), width=5)
    _ojo(d, x + 24, 55, 46, 1.0, PAPEL + (255,))
    _ojo(d, x + 78, 55, 46, 1.0, PAPEL + (255,))
    d.text((x + 120, 55), txt, font=f, fill=PAPEL + (255,), anchor="lm")
    return np.asarray(im)


def pega_en(img, capa, cx, cy, alfa=1.0):
    """Pega una capa pequeña centrada en (cx, cy)."""
    h, w = capa.shape[:2]
    x, y = int(cx - w / 2), int(cy - h / 2)
    x0, x1, y0, y1 = max(0, x), min(W, x + w), max(0, y), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    c = capa[y0 - y:y1 - y, x0 - x:x1 - x]
    m = c[..., 3:].astype(np.float32) / 255 * alfa
    img[y0:y1, x0:x1] = (img[y0:y1, x0:x1] * (1 - m) + c[..., :3] * m).astype(np.uint8)


def pega(img, capa, y, alfa=1.0, escala=1.0):
    if escala != 1.0:
        h, w = capa.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, escala)
        capa = cv2.warpAffine(capa, M, (w, h), flags=cv2.INTER_LINEAR)
    y0, y1 = max(0, y), min(H, y + capa.shape[0])
    c = capa[y0 - y:y1 - y]
    m = c[..., 3:].astype(np.float32) / 255 * alfa
    z = img[y0:y1].astype(np.float32)
    img[y0:y1] = (z * (1 - m) + c[..., :3] * m).astype(np.uint8)


# ======================= IMAGEN =======================
def _matriz(iw, ih, zoom, cx, cy, giro, dx, dy, libre=False):
    """Lleva la escena (iw x ih) al fotograma, con el punto (cx, cy) lo más centrado posible sin enseñar los bordes."""
    e = zoom * W / iw
    mx, my = 0.5 / zoom, 0.5 / zoom
    cx, cy = min(max(cx, mx), 1 - mx) + dx, (cy if libre else min(max(cy, my), 1 - my)) + dy
    a = math.radians(giro)
    c, s = e * math.cos(a), e * math.sin(a)
    x, y = cx * iw, cy * ih
    return np.float32([[c, -s, W / 2 - c * x + s * y], [s, c, H / 2 - s * x - c * y]])


class Ceniza:
    """Motas delante de la cámara: la capa más cercana del parallax."""

    def __init__(self):
        r = np.random.default_rng(1)
        self.n = 46
        self.x, self.y, self.z = r.random(self.n), r.random(self.n), r.uniform(0.4, 2.2, self.n)
        self.f, self.verde = r.random(self.n) * 6.28, r.random(self.n) < 0.15

    def pinta(self, img, t, ox, oy):
        for i in range(self.n):
            z = self.z[i]
            x = ((self.x[i] + ox * z * 0.6 + 0.02 * math.sin(t * 1.1 + self.f[i])) % 1) * W
            y = ((self.y[i] + oy * z * 0.6 + 0.05 * z * t) % 1) * H
            cv2.circle(img, (int(x * 8), int(y * 8)), int((1.6 + 2.6 * z) * 8), VERDE if self.verde[i] else (150, 145, 132), -1, cv2.LINE_AA, 3)


def _vineta():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx / W - 0.5) / 0.62) ** 2 + ((yy / H - 0.48) / 0.62) ** 2)
    return (1 - 0.55 * np.clip((d - 0.55) / 0.6, 0, 1) ** 1.5)[..., None].astype(np.float32)


def _marco():
    """Algo oscuro y desenfocado pegado a la cámara (una tubería, un quicio): da profundidad a las escenas sin personajes."""
    m = np.zeros((H // 4, W // 2), np.float32)
    cv2.fillPoly(m, [np.int32([(0, 0), (120, 0), (92, 160), (104, 300), (84, 480), (0, 480)])], 1.0)
    m = cv2.GaussianBlur(m, (0, 0), 11)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC)[..., None].clip(0, 1) * 0.93


def tiempos_pregunta(q):
    """Cuándo dice la voz cada una de las dos palabras."""
    out = []
    for k, x in (("a", 0.35), ("b", 0.65)):
        w = q["s"]["question"][k].lower()
        t = [v["t"] + ini for v in q["voces"] for p, ini, _ in v["pal"] if re.sub(r"\W", "", p).lower() == w]
        out.append(max(q["ini"], (t[-1] if t else q["ini"] + q["dur"] * x) - 0.05))
    return sorted(out)


def _suave(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def animar(p, t):
    """Lo que hace la figura dentro del plano → dict(escala, x, y, giro, alfa, luz, apagon, atras). x, y en fracciones de pantalla.

    Normas de movimiento (guías de LottieFiles y GSAP): nada se mueve a velocidad constante; lo que entra frena y lo que sale acelera;
    antes de un movimiento grande hay un aviso pequeño (asoma, espera y sale); la figura respira aunque esté quieta; y cuando ella
    actúa, el fondo se apaga un poco (atras) para que se la mire a ella.

    rise: se levanta desde abajo · appear / vanish: está o deja de estar tras un parpadeo a oscuras · approach / recede: viene o se va ·
    enter: entra de lado · cross: cruza el plano · sway: se mece · twitch: da tirones · flicker: la luz falla · blackout: se va la luz y
    solo queda lo verde (los ojos).  "at" (0-1) = cuándo pasa dentro del plano."""
    m = p["s"].get("move")
    r = dict(escala=1.0, x=0.0, y=0.0, giro=0.0, alfa=1.0, luz=1.0, apagon=0.0, atras=1.0)
    if t < p["ini"]:                                  # (en el gancho del segundo cero la figura sale entera)
        return r
    u, s = (t - p["ini"]) / p["dur"], t - p["ini"]
    r["escala"] = 1 + 0.007 * math.sin(s * 1.7)                # respira: casi no se ve, pero deja de parecer un recorte
    if not m:
        return r
    at = p["s"].get("at", 0.45)
    pasado = (u - at) * p["dur"]                               # segundos desde el momento clave
    lado = 1 if p["i"] % 2 else -1
    if m == "rise":
        r["y"] = 0.47 * (1 - _suave(pasado / 0.9)) if u >= at else 0.62 - 0.15 * _suave((pasado + 0.5) / 0.3)     # asoma, espera y se levanta
        r["giro"] = 1.6 * math.sin(max(0.0, pasado) * 5) * math.exp(-max(0.0, pasado) * 2.2)                      # el cuerpo llega y aún se mece
        r["atras"] = 1 - 0.28 * _suave(pasado / 0.9)
    elif m in ("appear", "vanish"):
        esta = u >= at
        r["alfa"] = float(esta if m == "appear" else not esta)
        r["luz"] = 0.12 if abs(pasado) < 0.07 else 1.0
    elif m == "approach":
        r["escala"] *= 1 + 0.42 * u ** 1.8
        r["atras"] = 1 - 0.34 * u ** 1.5
    elif m == "recede":
        r["escala"] *= 1.30 - 0.30 * _suave(u)
        r["atras"] = 0.76 + 0.24 * _suave(u)
    elif m == "enter":
        r["x"] = lado * (0.50 * (1 - _suave(pasado / 0.7)) if u >= at else 0.85 - 0.35 * _suave((pasado + 0.5) / 0.3))
        r["atras"] = 1 - 0.22 * _suave(pasado / 0.7)
    elif m == "cross":
        v = 2 * u - 1                                          # entra deprisa, casi se para delante de ti y se va acelerando
        r["x"] = -lado * 0.68 * math.copysign(abs(v) ** 1.6, v)
        r["y"], r["giro"] = -0.010 * abs(math.sin(s * 6.5)), 0.9 * math.sin(s * 6.5)                              # pasos
    elif m == "sway":
        r["giro"] = 2.2 * math.sin(s * 2.4)
        r["x"] = 0.012 * math.sin(s * 2.4 + 0.6)
    elif m == "twitch":
        k = int(s / 0.10)                                      # tirones secos de una décima, con pausas
        if (k * 7919) % 5 < 2:
            r["giro"], r["x"] = ((k * 31) % 7 - 3) * 1.1, ((k * 17) % 5 - 2) * 0.008
    elif m == "flicker":
        r["luz"] = 0.22 if 0.45 < (s % 1.15) < 0.58 or 0.95 < (s % 1.9) < 1.03 else 1.0     # solo baja, y menos de 3 veces por segundo
    elif m == "blackout" and u >= at:
        r["apagon"] = min(1.0, pasado / 0.08)
    return r


def sombra(mascara, detras, lado, escala):
    """Sombra que la figura echa sobre lo que tiene detrás: cuanto más cerca de la cámara, más separada y más blanda.
    A contraluz no hay sombra: sobre una puerta verde encendida la luz viene de atrás."""
    m = cv2.resize(mascara, (W // 8, H // 8), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    m = cv2.warpAffine(m, np.float32([[1, 0, -lado * 6 * escala ** 2], [0, 1, 3 * escala ** 2]]), (W // 8, H // 8))
    c = cv2.resize(detras, (W // 8, H // 8), interpolation=cv2.INTER_AREA).astype(np.float32)
    luz = cv2.GaussianBlur(np.clip((c[..., 1] - c[..., 2] - 60) / 60, 0, 1), (0, 0), 3.0)
    return cv2.resize(cv2.GaussianBlur(m, (0, 0), 3.2 * escala) * (1 - luz), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]


def fotogramas(g, planos, cor, ev, golpes, total, ojos=()):
    vin, cen, marco = _vineta(), Ceniza(), _marco()
    subs = [(a, b, [capa_sub(p, k + 1) for k in range(len(p))], ts, next((x for x, w in zip(ts, p) if w[1]), None))
            for a, b, p, ts in ev]
    gancho = capa_gancho(g["hook_text"])
    q = next((p for p in planos if p["s"].get("question")), None)
    preg = capa_pregunta(q["s"]["question"]) if q else None
    caen = tiempos_pregunta(q) if q else []
    fin_gancho = min(2.6, planos[0]["ini"] + planos[0]["dur"])
    giro_t = next((p["ini"] for p in planos if p["s"].get("twist")), -9)
    pulso = latidos(planos, total)
    marcas = [(capa_marcador(n, len(ojos), True), capa_marcador(n, len(ojos), False)) for n in range(len(ojos) + 1)]
    r, antes = np.random.default_rng(3), 999.0
    for k in range(int(total * FPS)):
        t = k / FPS
        a, b, p, (z0, z1, (cx, cy), giro) = next((c for c in cor if c[0] <= t < c[1]), cor[-1])
        f = (t - a) / (b - a)
        entra = 1 - (1 - min(1.0, (t - a) / 0.22)) ** 3                 # cada corte entra con un empujón corto
        fz = f * f * (3 - 2 * f) if z1 > z0 and z0 > 1.6 else 1 - (1 - f) ** 2.2   # primer plano: suave por los dos lados; resto: frena largo
        z = (z0 + (z1 - z0) * fz) * (1.07 - 0.07 * entra)
        for tp in pulso:                                                # la imagen late con el corazón, casi nada
            if 0 <= t - tp < 0.4:
                z *= 1 + 0.014 * math.exp(-(t - tp) / 0.10)
        lado = 1 if (p["i"] + int(a * 10)) % 2 else -1
        ox, oy = lado * 0.030 * (f - 0.5), 0.012 * (f - 0.5)
        sx = sy = tg = 0.0
        for tg0, fu in golpes:                                          # temblor en los golpes
            if 0 <= t - tg0 < 0.45:
                q0 = (1 - (t - tg0) / 0.45) ** 2 * fu
                sx, sy, tg = sx + r.uniform(-1, 1) * 0.020 * q0, sy + r.uniform(-1, 1) * 0.012 * q0, tg + r.uniform(-1, 1) * 1.3 * q0
        sx += 0.0016 * math.sin(t * 2.3)                                # cámara en mano, casi nada
        sy += 0.0012 * math.sin(t * 3.1 + 1)
        vuelve = a > 0 and a >= total - BUCLE - 1e-6                     # ya enlaza con el fotograma 0
        libre = t < p["ini"] or (vuelve and cor[0][2] is not planos[0])  # gancho del segundo cero: la cabeza, siempre bajo el rótulo
        fondo, frente = p["fondo"], p["frente"]
        an = animar(p, -1.0 if libre else p["ini"] if vuelve else t)        # al enlazar, la figura está como en el fotograma 0
        ih, iw = fondo.shape[:2]
        M = _matriz(iw, ih, z, cx, cy, giro + tg, sx - ox * 0.35, sy - oy * 0.35, libre)
        img = cv2.warpAffine(fondo, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        if frente is not None:                                          # las siluetas se mueven más y crecen más
            M2 = _matriz(iw, ih, z * (1.02 + 0.05 * f), cx, cy, giro + tg * 1.3 + an["giro"], sx * 1.6 + ox * 0.55, sy * 1.6 + oy * 0.55, libre)
            if an["escala"] != 1.0:                                     # crece desde la cabeza: así no se sale de cuadro
                hx, hy = M2 @ np.float32([p["pts"][0][0] * iw, p["pts"][0][1] * ih, 1])
                hy = min(max(hy, 0.16 * H), 0.6 * H)
                M2[:, :2] *= an["escala"]
                M2[0, 2] = hx + (M2[0, 2] - hx) * an["escala"]
                M2[1, 2] = hy + (M2[1, 2] - hy) * an["escala"]
            M2[0, 2] += an["x"] * W
            M2[1, 2] += an["y"] * H
            fr = cv2.warpAffine(frente, M2, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
            m = fr[..., 3:].astype(np.float32) / 255 * an["alfa"]
            som = sombra(fr[..., 3], img, lado, an["escala"]) * an["alfa"]
            img = (img * ((1 - 0.5 * som) * an["atras"]) * (1 - m) + fr[..., :3] * m).astype(np.uint8)
        elif z < 1.6:                                                   # sin personajes: marco cercano que cruza más deprisa
            mm = marco if lado > 0 else marco[:, ::-1]
            d = int(-lado * (150 + 260 * f * (1 if p["i"] % 2 else -1) * 0.5 + sx * 3000))
            mm = cv2.warpAffine(mm, np.float32([[1, 0, d], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REPLICATE)[..., None]
            img = (img * (1 - mm)).astype(np.uint8)
        luz = 1.0 - 0.05 * (math.sin(t * 13) * math.sin(t * 7.7) > 0.55)   # fluorescente cansado (solo baja, nunca destella)
        luz *= an["luz"]
        if 0 <= t - giro_t < 0.30:
            luz *= 0.35 + 0.65 * ((t - giro_t) / 0.30)                  # el giro entra desde la oscuridad
        if 0 < p["ini"] + p["dur"] - t <= 0.10 and p is not planos[-1]:   # justo antes de cambiar de escena, un parpadeo a oscuro
            luz *= 0.6
        en_q = q is not None and t >= q["ini"]
        if en_q:
            luz *= 0.42 + (0.30 * f if vuelve else 0.0)
        brillo = float(img[::24, ::24].mean()) * luz * 0.85             # exposición: una puerta verde llena de luz no deslumbra
        luz *= min(1.0, 95 / max(1.0, brillo))
        brillo = float(img[::24, ::24].mean()) * luz * 0.85 * (1 - 0.88 * an["apagon"])
        if brillo > antes + 300 / FPS:                                         # de oscuro a claro se sube en unas décimas, nunca de golpe
            luz *= (antes + 300 / FPS) / brillo
            brillo = antes + 300 / FPS
        antes = brillo
        if an["apagon"]:                                                # sin luz: solo brilla lo verde puro
            c = img.astype(np.int16)
            vivo = ((c[..., 1] > 170) & (c[..., 1] - c[..., 2] > 110) & (c[..., 1] - c[..., 0] > 35)).astype(np.float32)
            vivo = cv2.GaussianBlur(cv2.erode(vivo, np.ones((3, 3), np.uint8)), (0, 0), 2.0)[..., None]
            img = (img * (1 - an["apagon"] * (0.88 - 0.88 * np.clip(vivo * 1.4, 0, 1)))).astype(np.uint8)
        img = (img * (vin * luz)).astype(np.uint8)
        for o0, o1, po, (ex, ey), tam in ojos:                          # los ojos escondidos: se abren, parpadean y se van
            if o0 <= t < o1 and po is p:
                s, d = t - o0, o1 - o0
                abre = min(1.0, s / 0.10, (d - s) / 0.08, 0.05 + abs(s - d * 0.62) / 0.07)
                qx, qy = M @ np.float32([ex, ey, 1])
                pega_en(img, capa_ojos(tam, max(0.05, abre)), qx, qy)
        cen.pinta(img, t, ox * 2 + cx, oy * 2 + cy)
        if t < fin_gancho:                                              # gancho ya puesto en el fotograma 0
            pega(img, gancho, 260, min(1.0, (fin_gancho - t) / 0.15), 1.0 + 0.10 * max(0.0, 1 - t / 0.14))
        if ojos and fin_gancho <= t and not en_q:                       # marcador: primero explica el juego, luego solo cuenta
            van = sum(o[1] <= t for o in ojos)
            ult = max([o[1] for o in ojos if o[1] <= t], default=-9)
            pega(img, marcas[van][0 if t < fin_gancho + 2.0 else 1], 165, min(1.0, (t - fin_gancho) / 0.12), 1.0 + 0.16 * (1 - _suave((t - ult) / 0.25)))
        if en_q:
            pega(img, preg[0], 400, 1.0, 1.0 + 0.07 * (1 - _suave((t - q["ini"]) / 0.2)))
            for n, x in enumerate(caen):                                # cae solo la placa que se nombra; la otra no se mueve
                if t >= x:
                    if n:
                        pega(img, preg[2], 902, min(1.0, (t - x) / 0.1))
                    pega(img, preg[1][n], 608 + 290 * n, min(1.0, (t - x) / 0.06), 1.0 + 0.24 * (1 - _suave((t - x) / 0.2)))
        else:
            for s0, s1, cs, ts, clave in subs:
                if s0 <= t < s1:
                    c = cs[max(0, sum(x <= t + 0.03 for x in ts) - 1)]
                    esc = 0.86 + 0.14 * _suave((t - s0) / 0.13 + 0.25)
                    if clave is not None and t + 0.03 >= clave:         # la palabra que importa pega al decirse y se asienta
                        esc += 0.075 * (1 - _suave((t + 0.03 - clave) / 0.26))
                    pega(img, c, SUB_Y - 130, 1.0, esc)
                    break
        yield img


def srt(ev, destino):
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    destino.write_text("\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{' '.join(w for w, _ in p)}\n" for i, (a, b, p, _) in enumerate(ev, 1)),
                       encoding="utf-8")


def portada(g, planos, destino):
    p = next((p for p in planos if p["i"] == g.get("cover", {}).get("shot", 0)), planos[0])
    f = p["fondo"].copy()
    if p["frente"] is not None:
        m = p["frente"][..., 3:] / 255
        f = (f * (1 - m) + p["frente"][..., :3] * m).astype(np.uint8)
    ih, iw = f.shape[:2]
    img = cv2.warpAffine(f, _matriz(iw, ih, 1.45, *p["pts"][0], 0, 0, 0), (W, H), flags=cv2.INTER_AREA)
    img = (img * _vineta()).astype(np.uint8)
    zona = img[1050:1560, 150:930].reshape(-1, 3).mean(0)
    verde = zona[1] > 110 and zona[1] - zona[2] > 40            # sobre fondo verde, placa negra con letra verde
    pega(img, capa_gancho(g.get("cover", {}).get("text") or g["hook_text"], *((TINTA, VERDE) if verde else (VERDE, TINTA))), 1000)
    Image.fromarray(img).save(destino, quality=92)


def montar(ruta, previa=False):
    t0 = time.time()
    g = json.loads(Path(ruta).read_text(encoding="utf-8"))
    nombre = g.get("id") or Path(ruta).stem
    trabajo, salida = RAIZ / "trabajo" / nombre, RAIZ / "salida" / nombre
    trabajo.mkdir(parents=True, exist_ok=True)
    salida.mkdir(parents=True, exist_ok=True)
    log("1/4 voz (Kokoro, inglés)")
    planos, total = linea_de_tiempo(g, trabajo / "voz")
    log(f"    dura {total:.1f} s")
    if total < MIN_S:                       # le falta aire: se reparte en las pausas (como mucho 0,45 s por plano)
        extra = min(0.45, (MIN_S + 0.3 - total) / len(g["shots"]))
        for s in g["shots"]:
            s["pause"] = s.get("pause", 0.12) + extra
        planos, total = linea_de_tiempo(g, trabajo / "voz")
    elif total > MAX_S:
        f = min(1.12, total / (MAX_S - 0.4))
        for s in g["shots"]:
            s["pause"] = min(s.get("pause", 0.12), 0.05)
            for v in s.get("voice", []):
                v["speed"] = v.get("speed", 1.0) * f
        planos, total = linea_de_tiempo(g, trabajo / "voz")
    if not MIN_S - 0.5 <= total <= MAX_S + 0.5:
        raise ValueError(f"dura {total:.1f} s y tiene que durar entre {MIN_S:.0f} y {MAX_S:.0f}")
    log(f"    final {total:.1f} s · 2/4 escenas por capas")
    iw, ih = int(W * SOBRE), int(H * SOBRE)
    for p in planos:
        p["fondo"], p["frente"], p["pts"] = capas.capas(p["s"], iw, ih, RAIZ / "trabajo" / "capas_cache")
        p["pts"] = cabezas(p["s"]) or p["pts"]             # si hay alguien, la cámara no se va a otro sitio
        if p["s"].get("focus"):
            p["pts"] = [tuple(p["s"]["focus"])] + p["pts"]
    cor = bucle(gancho_visual(g, planos, cortes(planos)), total)
    ojos = escondites(planos, cor, total)
    if len(ojos) < 3:
        log(f"    AVISO: solo caben {len(ojos)} pares de ojos escondidos")
    log(f"    {len(cor)} cortes, uno cada {total / len(cor):.2f} s · 3/4 sonido")
    golpes = mezcla(g, planos, total, trabajo / "mezcla.wav", ojos)
    ev = subtitulos(planos)
    srt(ev, salida / f"{nombre}.srt")
    log("4/4 imagen")
    destino = salida / f"{nombre}.mp4"
    esc = ["-vf", "scale=540:960"] if previa else []
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", str(trabajo / "mezcla.wav"), "-map", "0:v", "-map", "1:a", *esc, "-c:v", "libx264",
                           "-preset", "veryfast" if previa else "medium", "-crf", "24" if previa else "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(destino)], stdin=subprocess.PIPE)
    brillo, antes, quieto, peor_quieto = [], None, 0.0, 0.0
    for k, img in enumerate(fotogramas(g, planos, cor, ev, golpes, total, ojos)):
        pr.stdin.write(img.tobytes())
        mini = cv2.resize(img, (54, 96), interpolation=cv2.INTER_AREA).astype(np.float32)
        brillo.append(float(mini.mean()))
        quieto = quieto + 1 / FPS if antes is not None and np.abs(mini - antes).mean() < 0.25 else 0.0
        peor_quieto, antes = max(peor_quieto, quieto), mini
        if k % (FPS * 10) == 0:
            log(f"    {k / FPS:4.1f} / {total:.1f} s")
    pr.stdin.close()
    if pr.wait():
        raise RuntimeError("ffmpeg falló al codificar")
    salto = max((b - a for a, b in zip(brillo, brillo[4:])), default=0)
    log(f"    revisión: brillo máx {max(brillo):.0f}/255 · subida más brusca {salto:.0f} · quieto como mucho {peor_quieto:.1f} s")
    if max(brillo) > 120 or peor_quieto > 2:
        log("    AVISO: demasiado brillo o plano quieto; mira la hoja de contactos")
    portada(g, planos, salida / f"{nombre}_portada.jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(destino), "-vf", "fps=2,scale=180:320,tile=12x6", "-frames:v", "1",
                    str(salida / f"{nombre}_hoja.jpg")], check=True)
    log(f"hecho en {(time.time() - t0) / 60:.1f} min → {destino}")
    return destino, total


if __name__ == "__main__":
    montar(sys.argv[1], previa="--previa" in sys.argv)
