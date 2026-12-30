"""Lectura diaria de cada plataforma: YouTube, Instagram, TikTok y la entrada manual.
Cada función guarda en la base de datos la foto del día (métricas, seguidores y comentarios nuevos)."""
import csv
import datetime as dt
import hashlib
from pathlib import Path

from comun import (ENTRADA, ErrorAPI, guardar_comentario, guardar_config, guardar_cuenta, guardar_video,
                   pedir, rellenado)

YT = "https://www.googleapis.com/youtube/v3"


# ======================= YOUTUBE =======================
def youtube(cfg, db, hoy):
    c = cfg["youtube"]
    oauth = all(rellenado(c.get(x)) for x in ("client_id", "client_secret", "refresh_token"))
    if not oauth and not (rellenado(c.get("api_key")) and rellenado(c.get("canal_id"))):
        return "sin configurar"
    if oauth:   # con el permiso del canal (no hace falta clave API)
        tok = pedir("https://oauth2.googleapis.com/token", "POST", form={
            "client_id": c["client_id"], "client_secret": c["client_secret"],
            "refresh_token": c["refresh_token"], "grant_type": "refresh_token"})["access_token"]
        cab = {"Authorization": f"Bearer {tok}"}
        _get = lambda url, params, **kw: pedir(url, params={k2: v2 for k2, v2 in params.items() if k2 != "key"}, cabeceras=cab, **kw)
        canal = _get(f"{YT}/channels", {"part": "statistics,contentDetails,snippet", "mine": "true"})
    else:
        _get = lambda url, params, **kw: pedir(url, params=params, **kw)
        canal = _get(f"{YT}/channels", {"part": "statistics,contentDetails,snippet", "id": c["canal_id"], "key": c["api_key"]})
    k = c.get("api_key", "")
    if not canal.get("items"):
        raise ErrorAPI("no encuentro el canal: revisa canal_id")
    ch = canal["items"][0]
    guardar_cuenta(db, hoy, "youtube", ch["snippet"]["title"], int(ch["statistics"].get("subscriberCount", 0)))

    # todos los vídeos subidos (hasta 200)
    ids, token = [], None
    lista = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    while len(ids) < 200:
        p = {"part": "contentDetails", "playlistId": lista, "maxResults": 50, "key": k}
        if token:
            p["pageToken"] = token
        r = _get(f"{YT}/playlistItems", p)
        ids += [x["contentDetails"]["videoId"] for x in r.get("items", [])]
        token = r.get("nextPageToken")
        if not token:
            break

    for i in range(0, len(ids), 50):
        r = _get(f"{YT}/videos", {"part": "snippet,statistics", "id": ",".join(ids[i:i + 50]), "key": k})
        for v in r.get("items", []):
            s = v["statistics"]
            guardar_video(db, hoy, "youtube", v["id"], titulo=v["snippet"]["title"], publicado=v["snippet"]["publishedAt"],
                          enlace=f"https://youtu.be/{v['id']}", vistas=int(s.get("viewCount", 0)),
                          likes=int(s.get("likeCount", 0)), comentarios=int(s.get("commentCount", 0)))

    # comentarios (los 100 más recientes de cada vídeo; los ya vistos no se repiten)
    _comentarios(db, hoy, ids, _get, k)

    if rellenado(c.get("refresh_token")):
        _youtube_analytics(c, db, hoy)
    return f"{len(ids)} vídeos"


def token_youtube(cfg):
    c = cfg["youtube"]
    return pedir("https://oauth2.googleapis.com/token", "POST", form={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": c["refresh_token"], "grant_type": "refresh_token"})["access_token"]


def youtube_comentarios(db, hoy, ids, tok):
    """Solo los comentarios de unos vídeos (gasta 1 unidad por vídeo): para contestar a menudo sin acabar el cupo."""
    cab = {"Authorization": f"Bearer {tok}"}
    _comentarios(db, hoy, ids, lambda url, params, **kw: pedir(
        url, params={a: b for a, b in params.items() if a != "key"}, cabeceras=cab, **kw), "")


def _comentarios(db, hoy, ids, _get, k):
    for vid in ids:
        try:
            r = _get(f"{YT}/commentThreads", {"part": "snippet,replies", "videoId": vid, "maxResults": 100,
                                                      "order": "time", "textFormat": "plainText", "key": k}, intentos=1)
        except ErrorAPI:
            continue  # comentarios desactivados
        for t in r.get("items", []):
            sn = t["snippet"]["topLevelComment"]["snippet"]
            guardar_comentario(db, hoy, "youtube", vid, t["id"], sn.get("authorDisplayName"), sn.get("textOriginal"),
                               sn.get("publishedAt"), sn.get("likeCount", 0))
            hilo = (t.get("replies") or {}).get("comments", [])
            if t["snippet"].get("totalReplyCount", 0) > len(hilo):      # YouTube solo adjunta unas pocas: el resto se pide aparte
                hilo = _hilo_entero(_get, k, t["id"]) or hilo
            for rp in hilo:   # 8 dic 2026: «A» contestado al comentario fijado también vota
                rs = rp["snippet"]
                guardar_comentario(db, hoy, "youtube", vid, rp["id"], rs.get("authorDisplayName"), rs.get("textOriginal"),
                                   rs.get("publishedAt"), rs.get("likeCount", 0))


def _hilo_entero(_get, k, padre):
    todo, token = [], None
    for _ in range(5):                                       # hasta 500 respuestas por hilo
        p = {"part": "snippet", "parentId": padre, "maxResults": 100, "textFormat": "plainText", "key": k}
        if token:
            p["pageToken"] = token
        try:
            r = _get(f"{YT}/comments", p, intentos=1)
        except ErrorAPI:
            break
        todo += r.get("items", [])
        token = r.get("nextPageToken")
        if not token:
            break
    return todo


def _youtube_analytics(c, db, hoy):
    """Retención, duración media y suscriptores ganados por vídeo (necesita la autorización OAuth)."""
    tok = pedir("https://oauth2.googleapis.com/token", "POST", form={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": c["refresh_token"], "grant_type": "refresh_token"})["access_token"]
    r = pedir("https://youtubeanalytics.googleapis.com/v2/reports", cabeceras={"Authorization": f"Bearer {tok}"}, params={
        "ids": "channel==MINE", "startDate": "2020-01-01", "endDate": hoy, "dimensions": "video",
        "metrics": "views,averageViewPercentage,averageViewDuration,subscribersGained",
        "sort": "-views", "maxResults": 200})
    for fila in r.get("rows", []):
        vid, _, pct, dur, subs = fila
        guardar_video(db, hoy, "youtube", vid, retencion=round(pct, 1), duracion_media=dur, subs_ganados=subs)


# ======================= INSTAGRAM =======================
def instagram(cfg, db, hoy):
    c = cfg["instagram"]
    if not rellenado(c.get("token")):
        return "sin configurar"
    if (Path(__file__).resolve().parent.parent / "PAUSA_INSTAGRAM").exists():   # 2 dic 2026: IG de COTA bloqueado por Meta
        return "en pausa (votos a mano por ntfy)"
    host = "https://graph.facebook.com" if c["token"].startswith("EAA") else "https://graph.instagram.com"
    base = f"{host}/{c.get('version', 'v25.0')}"
    _instagram_renovar(c, cfg, host)
    t = c["token"]

    yo_id = str(c["ig_user_id"]) if rellenado(c.get("ig_user_id")) else "me"   # token de sistema: ID de Instagram fijo
    yo = pedir(f"{base}/{yo_id}", params={"fields": "username,followers_count,media_count", "access_token": t})
    guardar_cuenta(db, hoy, "instagram", yo.get("username", ""), yo.get("followers_count", 0))

    medios, url, p = [], f"{base}/{yo_id}/media", {
        "fields": "id,caption,timestamp,permalink,like_count,comments_count,media_type", "limit": 50, "access_token": t}
    while url and len(medios) < 200:
        r = pedir(url, params=p)
        medios += r.get("data", [])
        url, p = r.get("paging", {}).get("next"), None

    for m in medios:
        ins = {}
        try:
            r = pedir(f"{base}/{m['id']}/insights", params={"metric": "views,reach,saved,shares", "access_token": t}, intentos=1)
            ins = {x["name"]: (x.get("values") or [{}])[0].get("value", 0) for x in r.get("data", [])}
        except ErrorAPI:
            pass  # publicaciones antiguas o sin permiso de estadísticas
        titulo = (m.get("caption") or "").split("\n")[0][:90]
        guardar_video(db, hoy, "instagram", m["id"], titulo=titulo, publicado=m.get("timestamp"), enlace=m.get("permalink"),
                      vistas=ins.get("views"), alcance=ins.get("reach"), guardados=ins.get("saved"),
                      compartidos=ins.get("shares"), likes=m.get("like_count", 0), comentarios=m.get("comments_count", 0))
        if m.get("comments_count"):
            try:
                r = pedir(f"{base}/{m['id']}/comments", params={
                    "fields": "id,text,username,timestamp,like_count", "limit": 50, "access_token": t}, intentos=1)
                for co in r.get("data", []):
                    guardar_comentario(db, hoy, "instagram", m["id"], co["id"], co.get("username"), co.get("text"),
                                       co.get("timestamp"), co.get("like_count", 0))
            except ErrorAPI:
                pass
    return f"{len(medios)} publicaciones"


def _instagram_renovar(c, cfg, host):
    """Los tokens de Instagram duran 60 días: se renuevan solos una vez por semana."""
    if host != "https://graph.instagram.com":
        return
    ultima = c.get("_renovado", "2000-01-01")
    if (dt.date.today() - dt.date.fromisoformat(ultima)).days < 7:
        return
    try:
        r = pedir(f"{host}/refresh_access_token", params={"grant_type": "ig_refresh_token", "access_token": c["token"]}, intentos=1)
        c["token"] = r["access_token"]
        c["_renovado"] = dt.date.today().isoformat()
        guardar_config(cfg)
    except (ErrorAPI, KeyError):
        pass  # token recién creado (menos de 24 h): se intenta otro día


# ======================= FACEBOOK (Reels de la página) =======================
def facebook(cfg, db, hoy):
    """Reels de la página: me gusta, comentarios (votos A/B) y, si el token tiene read_insights, reproducciones."""
    c = cfg.get("facebook", {})
    if not (rellenado(c.get("token")) and rellenado(str(c.get("page_id", "")))):
        return "sin configurar"
    base = f"https://graph.facebook.com/{c.get('version', 'v25.0')}"
    t, pagina = c["token"], str(c["page_id"])
    try:
        yo = pedir(f"{base}/{pagina}", params={"fields": "name,followers_count", "access_token": t})
        guardar_cuenta(db, hoy, "facebook", yo.get("name", ""), yo.get("followers_count", 0) or 0)
    except ErrorAPI:
        pass
    reels, url, p = [], f"{base}/{pagina}/video_reels", {
        "fields": "id,description,created_time,permalink_url,likes.summary(true).limit(0),comments.summary(true).limit(0)",
        "limit": 50, "access_token": t}
    while url and len(reels) < 200:
        r = pedir(url, params=p)
        reels += r.get("data", [])
        url, p = r.get("paging", {}).get("next"), None
    for m in reels:
        vistas = None
        try:
            r = pedir(f"{base}/{m['id']}/video_insights", params={"metric": "blue_reels_play_count", "access_token": t}, intentos=1)
            vistas = next((x["values"][0]["value"] for x in r.get("data", []) if x.get("values")), None)
        except ErrorAPI:
            pass  # sin permiso read_insights
        n_com = (m.get("comments") or {}).get("summary", {}).get("total_count", 0)
        enlace = m.get("permalink_url") or ""
        guardar_video(db, hoy, "facebook", m["id"], titulo=(m.get("description") or "").split(chr(10))[0][:90],
                      publicado=m.get("created_time"),
                      enlace=("https://www.facebook.com" + enlace) if enlace.startswith("/") else enlace, vistas=vistas,
                      likes=(m.get("likes") or {}).get("summary", {}).get("total_count", 0), comentarios=n_com)
        if n_com:
            try:
                r = pedir(f"{base}/{m['id']}/comments", params={
                    "fields": "id,message,from,created_time,like_count", "limit": 100, "access_token": t}, intentos=1)
                for co in r.get("data", []):
                    guardar_comentario(db, hoy, "facebook", m["id"], co["id"], (co.get("from") or {}).get("name"),
                                       co.get("message"), co.get("created_time"), co.get("like_count", 0))
            except ErrorAPI:
                pass
    return f"{len(reels)} reels"


# ======================= TIKTOK =======================
def tiktok(cfg, db, hoy):
    c = cfg["tiktok"]
    if not all(rellenado(c.get(x)) for x in ("client_key", "client_secret", "refresh_token")):
        return "sin configurar (usa la entrada manual)"
    tok = pedir("https://open.tiktokapis.com/v2/oauth/token/", "POST", form={
        "client_key": c["client_key"], "client_secret": c["client_secret"],
        "grant_type": "refresh_token", "refresh_token": c["refresh_token"]})
    if tok.get("refresh_token") and tok["refresh_token"] != c["refresh_token"]:
        c["refresh_token"] = tok["refresh_token"]
        guardar_config(cfg)
    cab = {"Authorization": f"Bearer {tok['access_token']}"}

    u = pedir("https://open.tiktokapis.com/v2/user/info/", cabeceras=cab,
              params={"fields": "display_name,follower_count,likes_count,video_count"}).get("data", {}).get("user", {})
    guardar_cuenta(db, hoy, "tiktok", u.get("display_name", ""), u.get("follower_count", 0))

    n, cursor = 0, None
    campos = "id,title,video_description,create_time,share_url,view_count,like_count,comment_count,share_count"
    while n < 200:
        cuerpo = {"max_count": 20} | ({"cursor": cursor} if cursor else {})
        r = pedir(f"https://open.tiktokapis.com/v2/video/list/?fields={campos}", "POST", json_body=cuerpo, cabeceras=cab)["data"]
        for v in r.get("videos", []):
            n += 1
            guardar_video(db, hoy, "tiktok", v["id"], titulo=(v.get("title") or v.get("video_description") or "")[:90],
                          publicado=dt.datetime.fromtimestamp(v.get("create_time", 0)).isoformat(), enlace=v.get("share_url"),
                          vistas=v.get("view_count"), likes=v.get("like_count"), comentarios=v.get("comment_count"),
                          compartidos=v.get("share_count"))
        if not r.get("has_more"):
            break
        cursor = r.get("cursor")
    return f"{n} vídeos (los comentarios de TikTok van por la entrada manual)"


# ======================= ENTRADA MANUAL =======================
def manual(cfg, db, hoy):
    """Para lo que no se puede automatizar (cuentas nuevas, TikTok, estadísticas de Studio):
    - entrada/metricas_manual.csv  → una fila por vídeo y día (se puede repetir: manda la última)
    - entrada/comentarios/<plataforma>__<video>.txt → un comentario por línea ("usuario: texto" o solo texto)"""
    hechos = []
    archivo = ENTRADA / "metricas_manual.csv"
    if archivo.exists():
        filas = 0
        with archivo.open(encoding="utf-8-sig", newline="") as f:
            for fila in csv.DictReader(f, delimiter=";" if ";" in archivo.read_text(encoding="utf-8-sig")[:300] else ","):
                if not (fila.get("plataforma") and fila.get("video")):
                    continue
                num = lambda k: int(float(fila[k].replace(",", "."))) if (fila.get(k) or "").strip() else None
                ret = (fila.get("retencion") or "").replace("%", "").replace(",", ".").strip()
                plat = fila["plataforma"].strip().lower()
                if plat in ("youtube", "instagram") and cfg_tiene_api(cfg, plat):
                    # ya se lee sola: del CSV solo se toma la retención (sacada a mano de Studio), sin pisar el resto
                    if ret:
                        guardar_video(db, (fila.get("fecha") or hoy).strip(), plat, fila["video"].strip(), retencion=float(ret))
                        filas += 1
                    continue
                guardar_video(db, (fila.get("fecha") or hoy).strip(), plat, fila["video"].strip(),
                              titulo=(fila.get("titulo") or fila["video"]).strip(), vistas=num("vistas"), likes=num("likes"),
                              comentarios=num("comentarios"), compartidos=num("compartidos"), guardados=num("guardados"),
                              retencion=float(ret) if ret else None)
                filas += 1
        hechos.append(f"{filas} filas de métricas")
    n = 0
    for txt in sorted((ENTRADA / "comentarios").glob("*.txt")):
        plat, _, video = txt.stem.partition("__")
        if not video:
            continue
        for linea in txt.read_text(encoding="utf-8-sig").splitlines():
            linea = linea.strip()
            if not linea:
                continue
            autor, sep, texto = linea.partition(": ")
            if not sep or " " in autor.strip():
                autor, texto = "", linea
            cid = hashlib.sha1(f"{plat}|{video}|{linea}".encode()).hexdigest()[:16]
            guardar_comentario(db, hoy, plat.lower(), video, cid, autor.strip().lstrip("@"), texto.strip())
            n += 1
    hechos.append(f"{n} comentarios pegados")
    return ", ".join(hechos)


def cfg_tiene_api(cfg, plat):
    if plat == "youtube":
        return rellenado(cfg["youtube"].get("api_key")) and rellenado(cfg["youtube"].get("canal_id"))
    return rellenado(cfg["instagram"].get("token"))
