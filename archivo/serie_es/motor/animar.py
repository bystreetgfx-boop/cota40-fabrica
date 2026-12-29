"""Animación de planos con código: movimientos de cámara, parpadeo de luces, ceniza y sacudidas.
Cada plano se dibuja UNA vez a más resolución (para poder acercar sin perder calidad) y luego
se recorta fotograma a fotograma. Los fotogramas van directos a ffmpeg, sin guardar miles de PNG.

  python animar.py prueba     → plano de prueba del pasillo (5 s) en assets\\ms01_p1\\codigo\\
"""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

FPS = 24
W, H = 1080, 1920
SOBRE = 1.3            # las escenas se dibujan un 30 % más grandes para poder acercar


def suave(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def camara(img, zoom=1.0, cx=0.5, cy=0.5, temblor=(0.0, 0.0)):
    """Recorte de 9:16 centrado en (cx, cy) con el zoom dado (1 = escena entera)."""
    iw, ih = img.size
    cw, ch = iw / zoom, ih / zoom
    x0 = min(max(cx * iw - cw / 2 + temblor[0] * iw, 0), iw - cw)
    y0 = min(max(cy * ih - ch / 2 + temblor[1] * ih, 0), ih - ch)
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


class Ceniza:
    """Partículas de ceniza que caen; algunas brillan en verde."""

    def __init__(self, n=140, semilla=1, verdes=0.12):
        r = np.random.default_rng(semilla)
        self.x, self.y = r.random(n), r.random(n)
        self.v = r.uniform(0.03, 0.09, n)
        self.tam = r.uniform(2, 6, n)
        self.fase = r.random(n) * 6.28
        self.verde = r.random(n) < verdes

    def pinta(self, arr, t):
        for i in range(len(self.x)):
            x = (self.x[i] + 0.015 * math.sin(t * 1.3 + self.fase[i])) % 1 * W
            y = (self.y[i] + self.v[i] * t) % 1 * H
            r = self.tam[i]
            x0, x1, y0, y1 = int(max(x - r, 0)), int(min(x + r, W)), int(max(y - r, 0)), int(min(y + r, H))
            if x1 > x0 and y1 > y0:
                arr[y0:y1, x0:x1] = (182, 255, 59) if self.verde[i] else (205, 200, 188)


def codificar(fotogramas, destino, segundos):
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                             "-crf", "18", "-pix_fmt", "yuv420p", str(destino)], stdin=subprocess.PIPE)
    for k in range(int(segundos * FPS)):
        proc.stdin.write(np.ascontiguousarray(fotogramas(k / FPS)).tobytes())
    proc.stdin.close()
    proc.wait()
    return destino


def prueba():
    sys.path.insert(0, str(Path(__file__).parent))
    from escenas_p1 import pasillo
    dest = Path(__file__).resolve().parents[1] / "assets" / "ms01_p1" / "codigo"
    w, h = int(W * SOBRE), int(H * SOBRE)
    encendido, apagado = pasillo(w, h, lamparas=True), pasillo(w, h, lamparas=False)
    on, off = np.asarray(encendido, np.float32), np.asarray(apagado, np.float32)
    dur = 5.0

    def fotograma(t):
        # parpadeo de fluorescente: casi siempre encendido, con dos fallos cortos
        fallo = 1.0
        for t0, d in ((1.6, 0.12), (1.85, 0.06), (3.9, 0.2)):
            if t0 <= t < t0 + d:
                fallo = 0.15
        mezcla = Image.fromarray((on * fallo + off * (1 - fallo)).astype(np.uint8))
        z = 1.0 + 0.28 * suave(t / dur)                       # empuje lento hacia el fondo
        return np.asarray(camara(mezcla, z, 0.5, 0.47))

    print(codificar(fotograma, dest / "prueba_pasillo.mp4", dur))


if __name__ == "__main__":
    if "prueba" in sys.argv:
        prueba()
