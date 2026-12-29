"""Publicación de COTA −40 en Instagram, YouTube y TikTok con las APIs oficiales (sin navegador ni bots).

  python publicar.py <carpeta de salida del episodio> [--prueba]

Lee de config.json → "publicar" qué hacer en cada plataforma:
  "auto"   → sube y publica sola
  "manual" → prepara el vídeo y el texto en SUBIR_A_MANO\\ y te los manda al móvil por Telegram
  "no"     → nada
Devuelve (y guarda en publicado.json) los IDs de cada plataforma, para que el analista lea sus comentarios.

Límites que pone cada plataforma (no se pueden saltar):
  - Instagram: cuenta profesional + token. Publica de verdad.
  - YouTube: sin pasar la revisión de Google, los vídeos subidos por API quedan PRIVADOS.
  - TikTok: sin pasar la revisión de TikTok, solo deja publicar como "solo yo" (SELF_ONLY).
"""
import http.client
import json
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "analista"))
from comun import ErrorAPI, avisar_ntfy, cargar_config, guardar_config, ntfy_tema, pedir, rellenado  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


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


# ======================= VÍDEO EN LA WEB PROPIA =======================
def url_publica(cfg, video):
    """Copia el vídeo a web/public/v/ y publica la web (Firebase Hosting). Devuelve su URL pública.
    Los vídeos de más de 3 días se quitan de la web en la misma subida."""
    import shutil
    web = Path(__file__).resolve().parents[1] / "web"
    carpeta = web / "public" / "v"
    carpeta.mkdir(parents=True, exist_ok=True)
    for viejo in list(carpeta.glob("*.mp4")) + list(carpeta.glob("*.jpg")):
        if time.time() - viejo.stat().st_mtime > 3 * 86400:
            viejo.unlink()
    destino = carpeta / video.name
    if not destino.exists() or destino.stat().st_size != video.stat().st_size:
        shutil.copy2(video, destino)
    r = subprocess.run([sys.executable, str(web / "subir_web.py")], cwd=str(web), capture_output=True, text=True, timeout=1200)
    if "PUBLICADA" not in r.stdout:
        raise ErrorAPI(f"no se pudo subir el vídeo a la web: {(r.stdout + r.stderr)[-300:]}")
    proyecto = cfg.get("web", {}).get("proyecto", "cota40")
    time.sleep(30)                                   # la web tarda unos segundos en servir el archivo nuevo
    return f"https://{proyecto}.web.app/v/{video.name}"


# ======================= INSTAGRAM =======================
def instagram(cfg, video, texto):
    c = cfg["instagram"]
    if not rellenado(c.get("token")):
        raise ErrorAPI("falta instagram.token en config.json")
    v = c.get("version", "v25.0")
    host = "https://graph.facebook.com" if c["token"].startswith("EAA") else "https://graph.instagram.com"
    if rellenado(c.get("ig_user_id")):        # token de sistema de Meta (no caduca): el ID de Instagram va fijo
        ig = str(c["ig_user_id"])
    else:
        yo = pedir(f"{host}/{v}/me", params={"fields": "user_id,username", "access_token": c["token"]})
        ig = str(yo.get("user_id") or yo["id"])
    # el vídeo se sirve desde la web propia (Firebase) y Instagram lo descarga de ahí: es lo más fiable
    cont = pedir(f"{host}/{v}/{ig}/media", "POST", params={"access_token": c["token"]},
                 json_body={"media_type": "REELS", "video_url": url_publica(cfg, video), "caption": texto,
                            "share_to_feed": True})["id"]
    for _ in range(60):
        time.sleep(10)
        st = pedir(f"{host}/{v}/{cont}", params={"fields": "status_code,status", "access_token": c["token"]})
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise ErrorAPI(f"Instagram rechazó el vídeo: {st.get('status')}")
    else:
        raise ErrorAPI("Instagram tardó más de 10 min en procesar el vídeo")
    pub = pedir(f"{host}/{v}/{ig}/media_publish", "POST", form={"creation_id": cont, "access_token": c["token"]})
    return pub["id"]


# ======================= FACEBOOK (Reels de la página) =======================
def facebook(cfg, video, texto):
    """Reel en la página de Facebook de la serie. Usa facebook.token (o el token de sistema de Instagram si tiene
    permisos de página) para sacar el token de la página."""
    c = cfg.get("facebook", {})
    pagina = str(c.get("page_id", ""))
    if not rellenado(pagina):
        raise ErrorAPI("falta facebook.page_id en config.json")
    v = c.get("version", "v25.0")
    base_tok = c.get("token") if rellenado(c.get("token")) else cfg["instagram"]["token"]
    try:                                   # facebook.token ya es token de página; si no, se saca de él
        tok = pedir(f"https://graph.facebook.com/{v}/{pagina}", params={"fields": "access_token",
                                                                         "access_token": base_tok}).get("access_token") or base_tok
    except ErrorAPI:
        tok = base_tok
    ini = pedir(f"https://graph.facebook.com/{v}/{pagina}/video_reels", "POST",
                form={"upload_phase": "start", "access_token": tok})
    estado, cuerpo, _ = _put_binario("rupload.facebook.com", f"/video-upload/{v}/{ini['video_id']}",
                                     {"Authorization": f"OAuth {tok}", "offset": "0",
                                      "file_size": str(video.stat().st_size)}, video)
    if estado != 200:
        raise ErrorAPI(f"Facebook no aceptó el archivo ({estado}): {cuerpo[:200]}")
    pedir(f"https://graph.facebook.com/{v}/{pagina}/video_reels", "POST",
          form={"upload_phase": "finish", "video_id": ini["video_id"], "video_state": "PUBLISHED",
                "description": texto[:2200], "access_token": tok})
    return ini["video_id"]


# ======================= YOUTUBE =======================
def _token_youtube(c):
    return pedir("https://oauth2.googleapis.com/token", "POST", form={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": c["refresh_token"], "grant_type": "refresh_token"})["access_token"]


def youtube(cfg, video, titulo, texto, privacidad="public", largo=False):
    c = cfg["youtube"]
    if not all(rellenado(c.get(k)) for k in ("client_id", "client_secret", "refresh_token")):
        raise ErrorAPI("falta autorizar YouTube (python analista\\autorizar_youtube.py)")
    tok = _token_youtube(c)
    meta = {"snippet": {"title": titulo[:100], "description": texto, "categoryId": "24", "defaultLanguage": "es",
                        "defaultAudioLanguage": "es",
                        "tags": ["historias de terror", "terror", "interactivo"] + ([] if largo else ["shorts"])},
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


LISTA_YT = RAIZ / "trabajo" / "youtube_lista.json"


def youtube_extras(cfg, video_id, comentario, lista=True):
    """Tras subir: comenta la pregunta desde el canal (más comentarios = más votos) y mete el vídeo en la lista
    de la temporada para que se vean seguidos. Nada de esto puede tumbar la publicación."""
    c = cfg["youtube"]
    cab = {"Authorization": f"Bearer {_token_youtube(c)}"}
    hechos = []
    if comentario:
        try:
            pedir("https://www.googleapis.com/youtube/v3/commentThreads?part=snippet", "POST", cabeceras=cab,
                  json_body={"snippet": {"videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": comentario}}}})
            hechos.append("comentario")
        except Exception as e:
            print("youtube: no se pudo comentar:", e)
    if not lista:                                   # los resúmenes no van a la lista de la serie
        return hechos
    try:
        lista = json.loads(LISTA_YT.read_text(encoding="utf-8")).get("id") if LISTA_YT.exists() else None
        if not lista:
            lista = pedir("https://www.googleapis.com/youtube/v3/playlists?part=snippet,status", "POST", cabeceras=cab,
                          json_body={"snippet": {"title": "COTA −40 · La serie (en orden)", "defaultLanguage": "es",
                                                 "description": "Serie de terror interactiva: tú decides con A o B en "
                                                                "los comentarios. Empieza por el EP 1."},
                                     "status": {"privacyStatus": "public"}})["id"]
            LISTA_YT.write_text(json.dumps({"id": lista}), encoding="utf-8")
        pedir("https://www.googleapis.com/youtube/v3/playlistItems?part=snippet", "POST", cabeceras=cab,
              json_body={"snippet": {"playlistId": lista, "resourceId": {"kind": "youtube#video", "videoId": video_id}}})
        hechos.append("lista")
    except Exception as e:
        print("youtube: no se pudo añadir a la lista:", e)
    return hechos


def facebook_comentar(cfg, video_id, comentario):
    """La página comenta la pregunta en su propio reel (si el token lo permite)."""
    c = cfg.get("facebook", {})
    if not comentario or not rellenado(c.get("token")):
        return False
    try:
        pedir(f"https://graph.facebook.com/{c.get('version', 'v25.0')}/{video_id}/comments", "POST",
              form={"message": comentario, "access_token": c["token"]})
        return True
    except Exception as e:
        print("facebook: no se pudo comentar:", e)
        return False


# ======================= TIKTOK =======================
def tiktok(cfg, video, texto):
    c = cfg["tiktok"]
    if not all(rellenado(c.get(k)) for k in ("client_key", "client_secret", "refresh_token")):
        raise ErrorAPI("falta conectar TikTok")
    tok = pedir("https://open.tiktokapis.com/v2/oauth/token/", "POST", form={
        "client_key": c["client_key"], "client_secret": c["client_secret"],
        "grant_type": "refresh_token", "refresh_token": c["refresh_token"]})
    if tok.get("refresh_token") and tok["refresh_token"] != c["refresh_token"]:
        c["refresh_token"] = tok["refresh_token"]
        guardar_config(cfg)
    cab = {"Authorization": f"Bearer {tok['access_token']}"}
    info = pedir("https://open.tiktokapis.com/v2/post/publish/creator_info/query/", "POST", json_body={},
                 cabeceras=cab)["data"]
    opciones = info.get("privacy_level_options", [])
    nivel = "PUBLIC_TO_EVERYONE" if "PUBLIC_TO_EVERYONE" in opciones else (opciones[0] if opciones else "SELF_ONLY")
    tam = video.stat().st_size
    ini = pedir("https://open.tiktokapis.com/v2/post/publish/video/init/", "POST", cabeceras=cab, json_body={
        "post_info": {"title": texto[:2200], "privacy_level": nivel, "disable_comment": False,
                      "is_aigc": True},
        "source_info": {"source": "FILE_UPLOAD", "video_size": tam, "chunk_size": tam, "total_chunk_count": 1}})["data"]
    u = urllib.parse.urlparse(ini["upload_url"])
    estado, cuerpo, _ = _put_binario(u.netloc, u.path + ("?" + u.query if u.query else ""),
                                     {"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{tam - 1}/{tam}"}, video, "PUT")
    if estado not in (200, 201):
        raise ErrorAPI(f"TikTok no aceptó el archivo ({estado}): {cuerpo[:200]}")
    return f"{ini['publish_id']} ({nivel})"


# ======================= MANUAL + AVISO =======================
def kit_manual(carpeta, video, titulo, texto, plataformas):
    destino = carpeta / "SUBIR_A_MANO"
    destino.mkdir(exist_ok=True)
    ligero = destino / f"{video.stem}_subir.mp4"
    if not ligero.exists() and video.stat().st_size < 100e6:  # 3 dic 2026: el original, sin recomprimir (regla de Pablo)
        import shutil
        shutil.copy(video, ligero)
    if not ligero.exists():
        import subprocess
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-c:v", "libx264", "-crf", "24", "-preset", "medium",
                        "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                        "-movflags", "+faststart", str(ligero)], check=True)
    (destino / "TEXTO.txt").write_text(f"{titulo}\n\n{texto}\n\nSubir en: {', '.join(plataformas)}\n"
                                       f"Marca la etiqueta de «contenido generado con IA» si la plataforma la ofrece.\n",
                                       encoding="utf-8")
    return ligero


def telegram(cfg, texto, video=None):
    """2 dic 2026: el bot de Telegram murió (token 404). Los avisos van ahora por ntfy (solo texto;
    el vídeo para subir a mano lo manda ntfy_manual). Para volver a Telegram: poner telegram.activo = true."""
    t = cfg.get("telegram", {})
    if not t.get("activo"):
        return avisar_ntfy(cfg, texto)
    if not (rellenado(t.get("bot_token")) and rellenado(t.get("chat_id"))):
        return False
    if video and video.stat().st_size < 49e6:
        import uuid
        limite = uuid.uuid4().hex
        cuerpo = b""
        for k, v in (("chat_id", t["chat_id"]), ("caption", texto[:1000])):
            cuerpo += f"--{limite}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        cuerpo += (f"--{limite}\r\nContent-Disposition: form-data; name=\"video\"; filename=\"{video.name}\"\r\n"
                   f"Content-Type: video/mp4\r\n\r\n").encode() + video.read_bytes() + f"\r\n--{limite}--\r\n".encode()
        con = http.client.HTTPSConnection("api.telegram.org", timeout=300)
        con.request("POST", f"/bot{t['bot_token']}/sendVideo", body=cuerpo,
                    headers={"Content-Type": f"multipart/form-data; boundary={limite}"})
        ok = con.getresponse().status == 200
        con.close()
        return ok
    pedir(f"https://api.telegram.org/bot{t['bot_token']}/sendMessage", "POST", form={"chat_id": t["chat_id"], "text": texto[:4000]})
    return True


def ntfy_manual(cfg, carpeta, video, titulo, texto, plataformas):
    """2 dic 2026: aviso al móvil por ntfy (la app que Pablo ya usa) con el vídeo para descargar y el texto para copiar.
    El vídeo se sube como «release» del repositorio público (el enlace no caduca). Tema: NTFY_TEMA o config ntfy.tema."""
    import os
    import re
    import shutil
    import tempfile
    import urllib.request
    tema = ntfy_tema(cfg)
    if not rellenado(tema):
        return False
    url = None
    repo = os.environ.get("GITHUB_REPOSITORY")
    if repo and shutil.which("gh"):
        etiqueta = "manual-" + re.sub(r"[^A-Za-z0-9_.-]", "-", Path(carpeta).name)
        copia = Path(tempfile.mkdtemp()) / f"{etiqueta}.mp4"
        shutil.copy(video, copia)
        r = subprocess.run(["gh", "release", "create", etiqueta, str(copia), "-R", repo, "--title", titulo,
                            "--notes", f"Para subir a mano en: {', '.join(plataformas)}\n\n{texto}"],
                           capture_output=True, text=True)
        if r.returncode != 0 and "already exists" in (r.stderr or ""):
            r = subprocess.run(["gh", "release", "upload", etiqueta, str(copia), "-R", repo, "--clobber"],
                               capture_output=True, text=True)
        if r.returncode == 0:
            url = f"https://github.com/{repo}/releases/download/{etiqueta}/{copia.name}"
        else:
            print("ntfy: no se pudo subir el vídeo a releases:", (r.stderr or "")[:200])
    # 2 dic 2026: el mensaje es SOLO el texto del post (mantener pulsado → copiar, sin tener que recortar nada)
    # y los botones abren directamente cada app. El vídeo va adjunto: tocarlo → compartir → Instagram/TikTok.
    ep = re.search(r"EP\s*(\d+)", titulo or "")
    cuerpo = {"topic": tema, "title": f"COTA −40{' · EP ' + ep.group(1) if ep else ''} · súbelo a {', '.join(plataformas)}",
              "tags": ["clapper"], "message": texto or titulo, "priority": 4}  # 3 dic: hay que hacer algo → suena
    botones = []
    if url:
        botones.append({"action": "view", "label": "⬇️ Vídeo", "url": url})
    apps = {"instagram": ("📸 Instagram", "instagram://camera"), "facebook": ("📘 Facebook", "fb://"),
            "tiktok": ("🎵 TikTok", "snssdk1233://")}
    botones += [{"action": "view", "label": apps[p][0], "url": apps[p][1]} for p in plataformas if p in apps]
    cuerpo["actions"] = botones[:3]
    if url:
        cuerpo.update({"attach": url, "filename": f"{Path(carpeta).name}.mp4", "click": url})
    req = urllib.request.Request("https://ntfy.sh/", data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=30).read()
    except Exception as e:  # noqa: BLE001  (3 dic: que la descripción salga aunque falle el del vídeo)
        print("ntfy: falló el aviso del vídeo:", str(e)[:200])
    # 3 dic 2026: con vídeo adjunto el móvil encoge el texto y al tocar abre el vídeo → Pablo no veía la descripción.
    # Ahora va también sola en un segundo mensaje, sin adjunto: mantener pulsado → copiar.
    if texto:
        req2 = urllib.request.Request("https://ntfy.sh/", method="POST", headers={"Content-Type": "application/json"},
                                      data=json.dumps({"topic": tema, "title": f"📋 Descripción{' EP ' + ep.group(1) if ep else ''} (mantén pulsado para copiar)",
                                                       "tags": ["memo"], "message": texto}).encode("utf-8"))
        try:
            urllib.request.urlopen(req2, timeout=30).read()
        except Exception as e:  # noqa: BLE001
            print("ntfy: falló el mensaje de la descripción:", str(e)[:200])
    print("ntfy: aviso enviado" + (f" con el vídeo ({url})" if url else "") + " + descripción aparte")
    return True


# ======================= TODO JUNTO =======================
def publicar(carpeta, prueba=False):
    carpeta = Path(carpeta)
    cfg = cargar_config()
    modos = dict(cfg.get("publicar", {}))
    if (RAIZ / "PAUSA_INSTAGRAM").exists():   # 2 dic 2026: Meta restringió el porfolio Cota40 → Instagram a mano (aviso por ntfy)
        modos["instagram"] = "manual"
    if (RAIZ / "PAUSA_FACEBOOK").exists():    # 3 dic 2026: Facebook también a mano (porfolio restringido, decisión de Pablo)
        modos["facebook"] = "manual"
    meta = json.loads((carpeta / "episodio.json").read_text(encoding="utf-8"))
    video = carpeta / meta["video"]
    titulo, texto = meta["titulo"], meta["texto"]
    resultado, a_mano, errores = {}, [], []
    en = cfg.get("enlaces", {})

    def pie(red):
        nombres = {"youtube": "▶️ YouTube", "instagram": "📸 Instagram", "facebook": "📘 Facebook"}
        lineas = [f"{v} {en[k]}" for k, v in nombres.items() if k != red and rellenado(en.get(k))]
        try:
            lista = json.loads(LISTA_YT.read_text(encoding="utf-8")).get("id") if LISTA_YT.exists() else None
        except Exception:
            lista = None
        if lista:
            lineas.insert(0, f"📺 La serie entera, en orden: https://www.youtube.com/playlist?list={lista}")
        if rellenado(en.get("paypal")):
            lineas.append(f"☕ Apoya al creador: {en['paypal']}")
        return ("\n\n" + "\n".join(lineas)) if lineas else ""
    for nombre, fn in (("instagram", lambda: instagram(cfg, video, f"{titulo}\n\n{texto}{pie('instagram')}")),
                       ("youtube", lambda: youtube(cfg, video, titulo, texto + pie("youtube"),
                                                   modos.get("youtube_privacidad", "public"))),
                       ("facebook", lambda: facebook(cfg, video, f"{titulo}\n\n{texto}{pie('facebook')}")),
                       ("tiktok", lambda: tiktok(cfg, video, f"{titulo} {texto}"))):
        modo = modos.get(nombre, "manual")
        if modo == "no":
            continue
        if modo == "manual" or prueba:
            a_mano.append(nombre)
            continue
        try:
            resultado[nombre] = fn()
            print(f"{nombre}: publicado ({resultado[nombre]})")
            comentario = meta.get("comentario") or "🗳️ ¿A o B? Comenta tu voto: lo más votado decide el próximo episodio."
            if nombre == "youtube":
                print("youtube extras:", youtube_extras(cfg, resultado[nombre], comentario))
            elif nombre == "facebook":
                print("facebook comentario:", facebook_comentar(cfg, resultado[nombre], comentario))
        except Exception as e:  # una plataforma caída no para las demás: pasa a manual
            errores.append(f"{nombre}: {e}")
            a_mano.append(nombre)
            print(f"{nombre}: ERROR {e} → queda para subir a mano")
    aviso = f"☢️ COTA −40 · {titulo}\n"
    if resultado:
        aviso += "Publicado en: " + ", ".join(resultado) + "\n"
    if a_mano:
        ligero = kit_manual(carpeta, video, titulo, texto, a_mano)
        aviso += f"Súbelo tú en: {', '.join(a_mano)} (vídeo y texto en este mensaje)\n\n{titulo}\n\n{texto}"
        if cfg.get("telegram", {}).get("activo"):  # sin Telegram, ntfy_manual ya lleva vídeo y texto (no duplicar)
            telegram(cfg, aviso, ligero if ligero.stat().st_size < 49e6 else None)
        try:
            texto_mano = f"{titulo}\n\n{texto}{pie('instagram')}" if "instagram" in a_mano else texto  # 3 dic: igual que la automática
            ntfy_manual(cfg, carpeta, ligero, titulo, texto_mano, a_mano)
        except Exception as e:  # el aviso nunca debe parar la publicación
            print("ntfy: error", e)
        if errores:
            telegram(cfg, f"☢️ COTA −40 · {titulo}\nErrores al publicar: " + " | ".join(errores))
    elif errores:
        telegram(cfg, aviso + "\nErrores: " + " | ".join(errores))
    (carpeta / "publicado.json").write_text(json.dumps({"ids": resultado, "a_mano": a_mano, "errores": errores,
                                                        "fecha": time.strftime("%Y-%m-%d %H:%M")},
                                                       ensure_ascii=False, indent=2), encoding="utf-8")
    return resultado, a_mano, errores


if __name__ == "__main__":
    print(publicar(sys.argv[1], prueba="--prueba" in sys.argv))
