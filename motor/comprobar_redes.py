"""Comprueba, SIN publicar nada, que el permiso de YouTube funciona y qué modo tiene. No imprime claves."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "analista"))
import comun  # noqa: E402
import publicar  # noqa: E402

cfg = comun.cargar_config()
print("Publicación:", "ENCENDIDA" if (RAIZ / "NUBE_EPISODIOS").exists() else "EN PAUSA (no existe NUBE_EPISODIOS)")
print("YouTube, privacidad:", cfg.get("publicar", {}).get("youtube_privacidad", "public"))
publicar._token_youtube(cfg["youtube"])
print("YouTube: permiso renovado OK")
print("PayPal en la descripción:", "sí" if comun.rellenado((cfg.get("enlaces") or {}).get("paypal")) else "no")
