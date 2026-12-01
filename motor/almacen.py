"""Almacén de vídeos en la nube: guarda cada episodio publicado como archivo de una «release» de GitHub (gratis)
y lo descarga cuando hace falta (temporadas). Solo actúa dentro de GitHub Actions (GITHUB_TOKEN + GITHUB_REPOSITORY)."""
import json
import os
import urllib.request
from pathlib import Path

ETIQUETA = "videos"


def _api(metodo, url, datos=None, tipo="application/json"):
    cab = {"Authorization": f"token {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}
    if datos is not None:
        cab["Content-Type"] = tipo
    r = urllib.request.Request(url, data=datos, method=metodo, headers=cab)
    with urllib.request.urlopen(r, timeout=600) as f:
        t = f.read()
        return json.loads(t) if t else {}


def activo():
    return bool(os.environ.get("GITHUB_TOKEN") and os.environ.get("GITHUB_REPOSITORY"))


def _release():
    repo = os.environ["GITHUB_REPOSITORY"]
    try:
        return _api("GET", f"https://api.github.com/repos/{repo}/releases/tags/{ETIQUETA}")
    except urllib.error.HTTPError:
        return _api("POST", f"https://api.github.com/repos/{repo}/releases",
                    json.dumps({"tag_name": ETIQUETA, "name": "Vídeos de los episodios",
                                "body": "Almacén automático para montar las temporadas."}).encode())


def guardar(video):
    if not activo():
        return None
    rel = _release()
    if any(a["name"] == video.name for a in rel.get("assets", [])):
        return video.name
    url = rel["upload_url"].split("{")[0] + f"?name={video.name}"
    _api("POST", url, video.read_bytes(), "video/mp4")
    return video.name


def traer(nombre, destino):
    if not activo():
        return False
    rel = _release()
    a = next((x for x in rel.get("assets", []) if x["name"] == nombre), None)
    if not a:
        return False
    r = urllib.request.Request(a["url"], headers={"Authorization": f"token {os.environ['GITHUB_TOKEN']}",
                                                  "Accept": "application/octet-stream"})
    destino.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(r, timeout=600) as f:
        destino.write_bytes(f.read())
    return True
