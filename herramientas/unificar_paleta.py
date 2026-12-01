"""Pasa cualquier imagen a la paleta de COTA −40: negro → crema, y solo el verde ácido se conserva.
Sirve para corregir imágenes donde el modelo ha metido colores (piel, madera, cielo…).
  python unificar_paleta.py imagen.png [más.png ...]      → crea imagen_paleta.png al lado
  python unificar_paleta.py carpeta\\                        → todas las .png de la carpeta
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

NEGRO = np.array([18, 16, 14], dtype=np.float32)
CREMA = np.array([238, 230, 210], dtype=np.float32)
VERDE = np.array([182, 255, 59], dtype=np.float32)


def tratar(ruta):
    img = Image.open(ruta).convert("RGB")
    a = np.asarray(img).astype(np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(axis=2), a.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    # tono en grados
    d = np.maximum(mx - mn, 1e-6)
    tono = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    # luminancia → degradado negro-crema
    lum = (0.299 * r + 0.587 * g + 0.114 * b)[..., None]
    base = NEGRO + (CREMA - NEGRO) * lum
    # máscara de verde ácido: tono 70–150°, saturado y con brillo
    verde = ((tono > 70) & (tono < 150) & (sat > 0.35) & (mx > 0.35)).astype(np.float32)
    verde = np.clip(verde * np.clip((sat - 0.35) / 0.25, 0, 1), 0, 1)[..., None]
    acento = VERDE * np.clip(lum * 1.4, 0.45, 1.0)
    out = base * (1 - verde) + acento * verde
    dest = Path(ruta).with_name(Path(ruta).stem + "_paleta.png")
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(dest)
    return dest


if __name__ == "__main__":
    rutas = []
    for x in sys.argv[1:]:
        p = Path(x)
        rutas += sorted(q for q in p.glob("*.png") if not q.stem.endswith("_paleta")) if p.is_dir() else [p]
    for p in rutas:
        print(tratar(p))
