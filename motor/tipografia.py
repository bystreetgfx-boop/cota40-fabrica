"""Fuente de letra para todo el proyecto, en Windows y en Linux (GitHub Actions).
En Windows usa Bahnschrift (la original); en cualquier otro sistema, Barlow Condensed (libre, OFL, en fuentes_libres/),
que es casi idéntica pero un 12 % más ancha: se reduce el tamaño para que todo ocupe lo mismo que con Bahnschrift."""
from pathlib import Path

from PIL import ImageFont

_WIN = Path("C:/Windows/Fonts/bahnschrift.ttf")
_LIB = Path(__file__).resolve().parent / "fuentes_libres"
EN_WINDOWS = _WIN.exists()
_ARCHIVO = {b"Bold Condensed": "Bold", b"Bold": "Bold", b"SemiBold Condensed": "SemiBold", b"SemiBold": "SemiBold",
            b"Regular": "Regular", b"Condensed": "Regular", b"Light Condensed": "Light", b"Light": "Light"}
ESCALA = 1.0 if EN_WINDOWS else 0.895          # ancho de Barlow Condensed → ancho de Bahnschrift Condensed
RUTA = _WIN if EN_WINDOWS else _LIB / "BarlowCondensed-Bold.ttf"


def letra(tam, estilo=b"Bold Condensed"):
    if EN_WINDOWS:
        f = ImageFont.truetype(str(_WIN), max(8, int(tam)))
        try:
            f.set_variation_by_name(estilo)
        except Exception:
            pass
        return f
    return ImageFont.truetype(str(_LIB / f"BarlowCondensed-{_ARCHIVO.get(estilo, 'Bold')}.ttf"), max(8, int(tam * ESCALA)))


def ruta_ffmpeg():
    """Ruta escapada para el filtro drawtext de ffmpeg."""
    return str(RUTA).replace("\\", "/").replace(":", "\\:")
