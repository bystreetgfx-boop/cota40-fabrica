"""Publicación de COTA -40: SOLO YouTube Shorts, con la API oficial.

29 dic 2026: Instagram, Facebook y TikTok están desactivados del todo, también los avisos de «súbelo a mano».
El código que los publicaba está en archivo/serie_es/motor/publicar.py.
"""
import http.client
import json
import sys
import urllib.parse
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "analista"))
from comun import ErrorAPI, pedir, rellenado  # noqa: E402


def _put_binario(host, ruta, cabeceras, archivo, metodo="POST"):
    tam = archivo.stat().st_size
    con = http.client.HTTPSConnection(host, timeout=900)
    con.putrequest(metodo, ruta, skip_accept_encoding=True)
    for k, v in {**cabeceras, "Content-Length": str(tam)}.items():
        con.putheader(k, v)
    con.endheaders()
    with archivo.open("rb") as f:
        while True:
            trozo = f.read(1 << 20)
            if not trozo:
                break
            con.send(trozo)
    r = con.getresponse()
    cuerpo = r.read().decode("utf-8", "replace")
    con.close()
    return r.status, cuerpo, r.headers


# ======================= YOUTUBE =======================
def _token_youtube(c):
    return pedir("https://oauth2.googleapis.com/token", "POST", form={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": c["refresh_token"], "grant_type": "refresh_token"})["access_token"]


def youtube(cfg, video, titulo, texto, privacidad="public", idioma="en", etiquetas=()):
    c = cfg["youtube"]
    if not all(rellenado(c.get(k)) for k in ("client_id", "client_secret", "refresh_token")):
        raise ErrorAPI("falta autorizar YouTube (python analista\\autorizar_youtube.py)")
    tok = _token_youtube(c)
    meta = {"snippet": {"title": titulo[:100], "description": texto, "categoryId": "24", "defaultLanguage": idioma,
                        "defaultAudioLanguage": idioma, "tags": list(etiquetas)},
            "status": {"privacyStatus": privacidad, "selfDeclaredMadeForKids": False}}
    from urllib.request import Request, urlopen
    req = Request("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                  data=json.dumps(meta).encode(), method="POST",
                  headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                           "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(video.stat().st_size)})
    with urlopen(req, timeout=60) as r:
        destino = urllib.parse.urlparse(r.headers["Location"])
    estado, cuerpo, _ = _put_binario(destino.netloc, destino.path + "?" + destino.query,
                                     {"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4"}, video, "PUT")
    if estado not in (200, 201):
        raise ErrorAPI(f"YouTube no aceptó el vídeo ({estado}): {cuerpo[:200]}")
    return json.loads(cuerpo)["id"]


def youtube_extras(cfg, video_id, comentario):
    """Deja la pregunta como primer comentario del canal. La API no permite fijarlo: eso solo se hace desde la app."""
    if not comentario:
        return []
    try:
        pedir("https://www.googleapis.com/youtube/v3/commentThreads?part=snippet", "POST",
              cabeceras={"Authorization": f"Bearer {_token_youtube(cfg['youtube'])}"},
              json_body={"snippet": {"videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": comentario}}}})
        return ["comentario"]
    except Exception as e:  # noqa: BLE001  (nada de esto puede tumbar la publicación)
        print("youtube: no se pudo comentar:", str(e)[:200])
        return []


def youtube_portada(cfg, video_id, imagen):
    """Miniatura propia. YouTube solo la acepta en canales verificados y en Shorts no siempre la enseña."""
    try:
        estado, cuerpo, _ = _put_binario("www.googleapis.com", f"/upload/youtube/v3/thumbnails/set?videoId={video_id}&uploadType=media",
                                         {"Authorization": f"Bearer {_token_youtube(cfg['youtube'])}", "Content-Type": "image/jpeg"}, Path(imagen))
        print("youtube: miniatura", "puesta" if estado == 200 else f"no aceptada ({estado}): {cuerpo[:150]}")
    except Exception as e:  # noqa: BLE001
        print("youtube: no se pudo poner la miniatura:", str(e)[:200])
