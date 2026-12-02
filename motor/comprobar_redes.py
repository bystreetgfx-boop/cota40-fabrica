"""Comprueba, SIN publicar nada, en qué redes publicaría la nube esta noche (2 dic 2026).
Lee config.json (en la nube sale del secreto CONFIG_JSON) y prueba cada permiso con lecturas. No imprime claves."""
import json, sys, urllib.request, urllib.error
from pathlib import Path

c = json.loads((Path(__file__).resolve().parent.parent / "config.json").read_text(encoding="utf-8"))
modos = c.get("publicar", {})
print("Modos de publicación:", {k: modos.get(k) for k in ("activo", "aprobacion", "instagram", "youtube", "facebook", "tiktok", "hora_fija")})

def get(url):
    try:
        return json.loads(urllib.request.urlopen(url, timeout=30).read()), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}: {e.read().decode()[:150]}"
    except Exception as e:
        return None, str(e)[:150]

fb = c.get("facebook", {})
if fb.get("token") and fb.get("page_id"):
    d, err = get(f"https://graph.facebook.com/v25.0/{fb['page_id']}?fields=name,access_token&access_token={fb['token']}")
    print("Facebook:", f"OK, página «{d.get('name')}», token de página: {bool(d.get('access_token'))}" if d else f"ERROR {err}")
else:
    print("Facebook: SIN CONFIGURAR (falta token o page_id)")

ig = c.get("instagram", {})
if ig.get("token") and ig.get("ig_user_id"):
    d, err = get(f"https://graph.facebook.com/v25.0/{ig['ig_user_id']}?fields=username&access_token={ig['token']}")
    print("Instagram:", f"OK, @{d.get('username')}" if d else f"ERROR {err}")
else:
    print("Instagram: SIN CONFIGURAR")

yt = c.get("youtube", {})
print("YouTube:", "configurado (refresh_token)" if yt.get("refresh_token") else "SIN refresh_token")
