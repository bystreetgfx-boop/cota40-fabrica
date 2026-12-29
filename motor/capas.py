"""CAPAS (29 dic 2026): saca de cada escena grabada un FONDO y un PRIMER PLANO recortado, para moverlos a distinta
velocidad (parallax) sin tener que redibujar nada a mano.

  · Escenas de escenas_*.py: se dibujan dos veces con la misma semilla. Una normal y otra sin las siluetas.
    La máscara del primer plano es la propia silueta (Lienzo.opaco), así que el recorte es exacto.
  · Escenas compuestas (compositor.py): igual, porque sus personajes también son siluetas.
También busca los PUNTOS DE INTERÉS (cabezas, ojos, luces verdes) para que los primeros planos caigan donde hay algo.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import compositor  # noqa: E402
import escenas_p1  # noqa: E402
import grabado  # noqa: E402
from grabado import Lienzo  # noqa: E402

ESCENAS = {}
for _f in sorted(AQUI.glob("escenas_*.py")):
    ESCENAS.update(getattr(__import__(_f.stem), "ESCENAS", {}))
ESCENAS["pasillo_apagado"] = lambda w, h: escenas_p1.pasillo(w, h, lamparas=False)
# llevan texto en español: no valen para el formato en inglés
CON_TEXTO = {"pantalla_remitente", "pantalla_alerta", "cuaderno_1986", "dibujo_plano"}
VERSION = "2"
# dónde mirar en las escenas en las que no basta con buscar siluetas y luces verdes
FOCOS = {"tres_siluetas": [(0.46, 0.41)], "palanca": [(0.46, 0.39)], "dani_litera": [(0.43, 0.51)], "puerta_pies": [(0.39, 0.81), (0.39, 0.50)],
         "dibujo_nerea": [(0.55, 0.29), (0.42, 0.50)], "dibujo_trampilla": [(0.50, 0.66), (0.50, 0.14)], "puerta_dentro": [(0.39, 0.50), (0.50, 0.80)],
         "radiocasete": [(0.50, 0.48), (0.24, 0.48)], "balcon_calle": [(0.55, 0.42), (0.18, 0.40)], "tunel": [(0.50, 0.40)],
         "puerta_ayuntamiento": [(0.30, 0.60), (0.62, 0.75)], "rejilla": [(0.50, 0.60), (0.50, 0.93)], "sala_filtros": [(0.50, 0.27), (0.50, 0.80)]}


class _Modo:
    sin_siluetas = False
    ultimo = None


_silueta, _luz_verde, _render = Lienzo.silueta, Lienzo.luz_verde, Lienzo.render


def _silueta2(self, pts=None, circulo=None, elipse=None, contorno=False):
    if not _Modo.sin_siluetas:
        return _silueta(self, pts, circulo, elipse, contorno)
    # en el fondo no se pinta, pero se recuerda dónde iba para no dejar sus ojos flotando
    if not hasattr(self, "hueco"):
        self.hueco = Image.new("L", (self.w, self.h), 0)
    d = grabado.ImageDraw.Draw(self.hueco)
    if circulo:
        cx, cy, r = circulo
        elipse = (cx, cy, r, r * self.w / self.h)
    if elipse:
        cx, cy, rx, ry = elipse
        d.ellipse([(cx - rx) * self.w, (cy - ry) * self.h, (cx + rx) * self.w, (cy + ry) * self.h], fill=255)
    else:
        d.polygon(self.P(pts), fill=255)
    self.nuevo_id(contorno)


def _luz_verde2(self, pts=None, elipse=None, fuerza=255):
    hueco = getattr(self, "hueco", None)
    if _Modo.sin_siluetas and hueco is not None:
        cx, cy = (elipse[0], elipse[1]) if elipse else (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        x, y = int(cx * self.w), int(cy * self.h)
        if 0 <= x < self.w and 0 <= y < self.h and hueco.getpixel((x, y)):
            return None
    return _luz_verde(self, pts, elipse, fuerza)


def _render2(self, *a, **k):
    _Modo.ultimo = self
    return _render(self, *a, **k)


Lienzo.silueta = Lienzo.sombra = _silueta2
Lienzo.luz_verde = _luz_verde2
Lienzo.render = _render2


def _dibuja(plano, w, h):
    if plano.get("compose"):
        return compositor.dibujar(plano["compose"], w, h)
    return ESCENAS[plano["image"]](w, h)


def _puntos(mascara, verde):
    """Hasta 3 puntos (x, y en 0-1) donde merece la pena acercarse: verdes pequeños (ojos, pilotos), cabezas, verdes grandes."""
    h, w = mascara.shape
    n, _, st, cen = cv2.connectedComponentsWithStats((verde > 120).astype(np.uint8))
    chicos, grandes = [], []
    for i in range(1, n):
        area = st[i, cv2.CC_STAT_AREA] / (w * h)
        if area < 0.00002:
            continue
        (chicos if area < 0.01 else grandes).append((area, cen[i][0] / w, cen[i][1] / h))
    cabezas = []
    n, _, st, _ = cv2.connectedComponentsWithStats((mascara > 127).astype(np.uint8))
    for i in sorted(range(1, n), key=lambda i: -st[i, cv2.CC_STAT_AREA])[:3]:
        x, y, a, b, area = st[i]
        if area / (w * h) < 0.004:
            continue
        fila = mascara[y:y + max(2, b // 8), x:x + a].max(0)
        cabezas.append((x + float(np.mean(np.where(fila > 127)[0]))) / w)
        cabezas[-1] = (cabezas[-1], (y + b * 0.10) / h)
    pts = []
    if chicos:
        arriba = sorted(chicos, reverse=True)[:4]
        pts.append((sum(p[1] for p in arriba) / len(arriba), sum(p[2] for p in arriba) / len(arriba))
                   if max(p[1] for p in arriba) - min(p[1] for p in arriba) < 0.35 else arriba[0][1:])
    pts += cabezas
    pts += [g[1:] for g in sorted(grandes, reverse=True)[:1]]
    limpio = []
    for x, y in pts:
        if all(abs(x - a) + abs(y - b) > 0.12 for a, b in limpio):
            limpio.append((float(np.clip(x, 0.15, 0.85)), float(np.clip(y, 0.12, 0.88))))
    return limpio[:3] or [(0.5, 0.45)]


def capas(plano, w, h, cache):
    """→ (fondo RGB uint8, primer plano RGBA uint8 o None, puntos de interés)."""
    cache.mkdir(parents=True, exist_ok=True)
    codigo = "".join((AQUI / f).read_text(encoding="utf-8") for f in ("grabado.py", "compositor.py", "escenas_p1.py", "escenas_ms01.py"))
    clave = hashlib.sha1(json.dumps([VERSION, plano.get("image"), plano.get("compose"), w, h, codigo], sort_keys=True).encode()).hexdigest()[:14]
    f = cache / f"{clave}.npz"
    if f.exists():
        d = np.load(f)
        return d["fondo"], (d["frente"] if d["frente"].size else None), FOCOS.get(plano.get("image")) or [tuple(p) for p in d["puntos"]]
    _Modo.sin_siluetas, _Modo.ultimo = False, None
    entero = np.asarray(_dibuja(plano, w, h).convert("RGB"))
    L = _Modo.ultimo
    frente, fondo = None, entero
    mascara = np.zeros((h, w), np.uint8)
    verde = np.zeros((h, w), np.uint8)
    if L is not None:
        verde = np.asarray(L.verde)
        if hasattr(L, "opaco"):
            mascara = np.asarray(L.opaco)
            parte = float((mascara > 127).mean())
            if 0.002 < parte < 0.55:
                _Modo.sin_siluetas = True
                try:
                    fondo = np.asarray(_dibuja(plano, w, h).convert("RGB"))
                finally:
                    _Modo.sin_siluetas = False
                m = cv2.GaussianBlur(cv2.dilate(mascara, np.ones((3, 3), np.uint8)), (0, 0), 1.0)
                frente = np.dstack([entero, m])
    puntos = FOCOS.get(plano.get("image")) or _puntos(mascara, verde)
    np.savez(f, fondo=fondo, frente=frente if frente is not None else np.zeros(0, np.uint8), puntos=np.array(puntos))
    return fondo, frente, puntos


def validar(plano):
    if plano.get("compose"):
        return compositor.validar(plano["compose"])
    im = plano.get("image")
    if im not in ESCENAS:
        return [f"image '{im}' does not exist"]
    return [f"image '{im}' has Spanish text on it"] if im in CON_TEXTO else []


if __name__ == "__main__":     # galería para revisar: python capas.py <carpeta>
    from concurrent.futures import ProcessPoolExecutor  # noqa: F401  (se dibuja en serie: es rápido a media resolución)
    destino = Path(sys.argv[1])
    destino.mkdir(parents=True, exist_ok=True)
    tiras = []
    for n in sorted(ESCENAS):
        fo, fr, pts = capas({"image": n}, 324, 576, destino / "cache")
        a = fo.copy()
        b = np.zeros_like(fo) + 90
        if fr is not None:
            m = fr[..., 3:] / 255
            b = (b * (1 - m) + fr[..., :3] * m).astype(np.uint8)
        for x, y in pts:
            cv2.circle(a, (int(x * 324), int(y * 576)), 14, (255, 0, 0), 4)
        t = np.hstack([a, b])
        cv2.putText(t, n, (6, 30), 0, 0.8, (255, 60, 60), 2)
        tiras.append(t)
    while len(tiras) % 7:
        tiras.append(np.zeros_like(tiras[0]))
    Image.fromarray(np.vstack([np.hstack(tiras[i:i + 7]) for i in range(0, len(tiras), 7)])).resize((2268, 576 * (len(tiras) // 7) // 2)).save(destino / "galeria.png")
    print(len(ESCENAS), "escenas")
