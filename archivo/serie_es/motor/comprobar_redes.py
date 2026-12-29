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

# YouTube: pedir un token nuevo con el refresh_token (no publica nada)
if yt.get("refresh_token") and yt.get("client_id") and yt.get("client_secret"):
    import urllib.parse
    try:
        datos = urllib.parse.urlencode({"client_id": yt["client_id"], "client_secret": yt["client_secret"],
                                        "refresh_token": yt["refresh_token"], "grant_type": "refresh_token"}).encode()
        tok = json.loads(urllib.request.urlopen("https://oauth2.googleapis.com/token", datos, timeout=30).read())
        print("YouTube: token renovado OK" if tok.get("access_token") else "YouTube: ERROR sin access_token")
    except Exception as e:
        print("YouTube: ERROR al renovar el token", str(e)[:150])

# ntfy: aviso de prueba al móvil (solo texto)
import os
tema = os.environ.get("NTFY_TEMA", "").strip() or c.get("ntfy", {}).get("tema", "")
if tema:
    try:
        cuerpo = json.dumps({"topic": tema, "title": "COTA −40 · prueba desde la nube",
                             "message": "Si ves esto, los avisos para subir a mano funcionan.",
                             "tags": ["white_check_mark"]}).encode()
        urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/", cuerpo, {"Content-Type": "application/json"}), timeout=30)
        print("ntfy: aviso de prueba enviado")
    except Exception as e:
        print("ntfy: ERROR", str(e)[:150])
else:
    print("ntfy: SIN tema (falta el secreto NTFY_TEMA)")
