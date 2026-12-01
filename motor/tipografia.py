"""Fuente de letra para todo el proyecto, en Windows y en Linux (GitHub Actions).
En Windows usa Bahnschrift (la original); en cualquier otro sistema, Oswald (libre, OFL, en fuentes_libres/)."""
from pathlib import Path

from PIL import ImageFont

_WIN = Path("C:/Windows/Fonts/bahnschrift.ttf")
_LIBRE = Path(__file__).resolve().parent / "fuentes_libres" / "Oswald.ttf"
RUTA = _WIN if _WIN.exists() else _LIBRE
_EQUIV = {b"Bold Condensed": b"Bold", b"SemiBold Condensed": b"SemiBold", b"Regular": b"Regular",
          b"Condensed": b"Regular", b"Light Condensed": b"Light"}


def letra(tam, estilo=b"Bold Condensed"):
    f = ImageFont.truetype(str(RUTA), max(8, int(tam)))
    try:
        f.set_variation_by_name(estilo if RUTA == _WIN else _EQUIV.get(estilo, b"Bold"))
    except Exception:
        pass
    return f


def ruta_ffmpeg():
    """Ruta escapada para el filtro drawtext de ffmpeg."""
    return str(RUTA).replace("\\", "/").replace(":", "\\:")
