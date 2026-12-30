"""ANTOLOGÍA COTA -40 (29 dic 2026): un mini relato de terror en inglés al día, solo en YouTube Shorts.

  python antologia.py              → turno normal: publica si toca (ver HORARIO)
  python antologia.py --ensayo     → monta el siguiente vídeo SIN publicar y deja un enlace para verlo en el móvil
  python antologia.py --ensayo --ia  → igual, pero con un guion recién escrito por Gemini (para probar al guionista)
  python antologia.py --estado     → qué ha salido y con qué votos

INTERRUPTOR: solo publica si existe el archivo NUBE_EPISODIOS en la raíz del repositorio.

HORARIO (España): cualquier ejecución que caiga entre las 17:00 y las 22:40 vale como turno. Monta el vídeo, espera a las 19:30 y
publica. GitHub retrasa los turnos 2-5 h, por eso no depende de un solo cron. Pasadas las 22:55 no publica: se deja para mañana.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import traceback
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "analista"))
sys.path.insert(0, str(AQUI))
import comun  # noqa: E402
import guionista_en  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ESTADO = RAIZ / "trabajo" / "antologia.json"
INTERRUPTOR = RAIZ / "NUBE_EPISODIOS"
LOG = RAIZ / "logs" / "antologia.log"
MADRID = ZoneInfo("Europe/Madrid")
ABRE, PUBLICA, ULTIMO_INICIO, CIERRA = dt.time(17, 0), dt.time(19, 30), dt.time(22, 40), dt.time(22, 55)
PROPIOS = {"cota40oficial", "cota40", "waxbabosa", "pablozaragozaferrer", "shatterdaprice", "cota −40", "cota -40"}
HASHTAGS = "#horror #scarystories #shorts #horrorstories #creepy"


def ahora():
    return dt.datetime.now(MADRID)


def log(*a):
    linea = f"{ahora():%Y-%m-%d %H:%M} " + " ".join(str(x) for x in a)
    print(linea, flush=True)
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(linea + "\n")


def estado():
    return json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {"history": []}


def guardar(e):
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=2), encoding="utf-8")


# ======================= VOTOS =======================
def voto(texto, a, b):
    """'A' o 'B' si el comentario dice una de las dos palabras (y no las dos)."""
    t = (texto or "").lower().replace("’", "'")
    for x, y in ((a, b), (b, a)):                 # «don't open it» es un voto a BURN, no a OPEN
        t = re.sub(rf"\b(don'?t|do not|never|not|wouldn'?t)( ever| you)? {re.escape(x.lower())}\b", f" {y.lower()} ", t)
    hay = [k for k, w in (("A", a), ("B", b)) if re.search(rf"\b{re.escape(w.lower())}\b", t)]
    return hay[0] if len(hay) == 1 else None


def recuento(db, h):
    """Un voto por persona: vale el último. Los comentarios del propio canal no cuentan."""
    por = {}
    for c in db.execute("SELECT autor, comentario_id, texto FROM comentarios WHERE plataforma='youtube' AND video_id=? ORDER BY publicado",
                        (h["youtube"],)):
        autor = (c["autor"] or "").lstrip("@").lower()
        if autor in PROPIOS:
            continue
        v = voto(c["texto"], *h["words"])
        if v:
            por[autor or c["comentario_id"]] = v
    return [sum(1 for v in por.values() if v == k) for k in "AB"]


def ganadora(db, e):
    """Palabra ganadora del último vídeo, o None (sin votos o empate: decide el guionista)."""
    if not e["history"]:
        return None
    h = e["history"][-1]
    a, b = recuento(db, h)
    h["votes"] = [a, b]
    gana = h["words"][0] if a > b else h["words"][1] if b > a else None
    log(f"votos de «{h['title']}»: {h['words'][0]}={a} {h['words'][1]}={b} → {gana or 'decide el guionista'}")
    return gana


# ======================= GUION =======================
def _resultados(db, e):
    """Cómo les fue a los últimos vídeos, para que el guionista aprenda."""
    filas = []
    for h in e["history"][-12:]:
        m = db.execute("SELECT MAX(vistas) v, MAX(retencion) r FROM metricas WHERE plataforma='youtube' AND video_id=?", (h["youtube"],)).fetchone()
        if m and m["v"]:
            filas.append((m["v"], f"  {m['v']} views, {m['r'] or '?'}% watched: \"{h['title']}\" (hook: {h.get('hook', '')})"))
    if len(filas) < 3:
        return ""
    return "HOW RECENT SHORTS PERFORMED (best first; learn from the top hooks):\n" + "\n".join(x for _, x in sorted(filas, reverse=True)) + "\n"


def reserva(e, palabra=None):
    usados = {h["id"] for h in e["history"]}
    libres = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(guionista_en.RESERVA.glob("*.json")) if f.stem not in usados]
    if palabra:                                   # primero los relatos que arrancan con la palabra ganadora
        libres.sort(key=lambda g: palabra not in g.get("serves", []))
    return libres


def guiones(e, db, palabra, ia=False):
    """Va dando guiones por orden de preferencia; si uno no se puede montar, se pide el siguiente."""
    res = reserva(e, palabra)
    if res and not ia:                            # los relatos escritos a mano mandan; Gemini solo cuando se acaben
        yield from res
        log("ningún relato escrito a mano se pudo montar: último recurso, Gemini")
    ant = "\n".join(f"  {h['title']} ({'/'.join(h['words'])})" for h in e["history"][-25:])
    ant += "".join(f"\n  {g['title']} ({g['shots'][-1]['question']['a']}/{g['shots'][-1]['question']['b']})" for g in res)
    for _ in range(2):
        g = guionista_en.escribir(f"cota_{ahora():%Y%m%d}", palabra, ant, _resultados(db, e) if db else "")
        if g:
            yield g
    if ia:
        log("sin guion de Gemini: tiro de la reserva")
        yield from res


def preparar(e, db, palabra, ia=False):
    import corto
    for g in guiones(e, db, palabra, ia):
        mal = guionista_en.validar(g)
        if mal:
            log(f"guion {g.get('id')} descartado: {mal}")
            continue
        ruta = RAIZ / "trabajo" / "auto" / f"{g['id']}.json"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            video, dur = corto.montar(ruta)
            return g, video, dur
        except Exception as ex:  # noqa: BLE001  (duración, voz…): se prueba con el siguiente guion
            log(f"no se pudo montar {g['id']}: {type(ex).__name__}: {str(ex)[:300]}")
            traceback.print_exc()
    return None, None, 0


def textos(g, cfg=None):
    q = g["shots"][-1]["question"]
    pie = ""
    pp = ((cfg or {}).get("enlaces") or {}).get("paypal")
    if comun.rellenado(pp):
        pie = f"\n\n☕ Support the bunker: {pp}"
    desc = g["description"].strip()
    if not (re.search(rf"\b{q['a']}\b", desc) and re.search(rf"\b{q['b']}\b", desc)):
        desc += f"\nComment {q['a']} or {q['b']} 👇"
    return g["title"].strip(), f"{desc}\n\nCOTA -40: horror stories from a shelter forty metres underground.{pie}\n\n{HASHTAGS}", g["pinned"].strip() + "\nAnd did you catch all three pairs of white eyes? 👀"


# ======================= ENSAYO =======================
def subir_prueba(video, portada, g):
    """Deja el vídeo en la release «pruebas»: un enlace directo que se abre en el móvil."""
    import subprocess
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        return None
    subprocess.run(["gh", "release", "create", "pruebas", "-R", repo, "--prerelease", "--title", "Pruebas (sin publicar)",
                    "--notes", "Vídeos de prueba de COTA -40. No están publicados en ninguna red."], capture_output=True)
    nombre = f"{ahora():%Y%m%d_%H%M}_{g['id']}"
    archivos = []
    for f in (video, portada):
        n = f.with_name(nombre + f.suffix)
        n.write_bytes(f.read_bytes())
        archivos.append(str(n))
    r = subprocess.run(["gh", "release", "upload", "pruebas", *archivos, "-R", repo, "--clobber"], capture_output=True, text=True)
    if r.returncode:
        log("no se pudo subir la prueba:", r.stderr[:300])
        return None
    return f"https://github.com/{repo}/releases/download/pruebas/{nombre}.mp4"


def ensayo(ia=False):
    e = estado()
    palabra = None
    if ia:                                         # simula que ayer ganó una palabra, para probar también esa parte
        primero = reserva(e)[0]
        palabra = primero["shots"][-1]["question"]["a"]
    g, video, dur = preparar(e, None, palabra, ia)
    if not g:
        raise SystemExit("ensayo: no se pudo montar ningún guion")
    titulo, texto, fijado = textos(g)
    url = subir_prueba(video, video.with_name(f"{g['id']}_portada.jpg"), g)
    resumen = (f"## Prueba sin publicar: {titulo}\n\n[Ver el vídeo]({url})\n\nDura {dur:.1f} s · guion: {g.get('source', 'reserva')}\n\n"
               f"**Descripción**\n\n{texto}\n\n**Comentario**\n\n{fijado}\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(resumen)
    log(f"ENSAYO listo, no se publica: «{titulo}» {dur:.1f} s · {url or video}")


# ======================= TURNO DIARIO =======================
def ya_salio_hoy(e, db):
    hoy = ahora().date()
    if any(dt.datetime.fromisoformat(h["date"]).astimezone(MADRID).date() == hoy for h in e["history"]):
        return True
    # segundo seguro: si el estado no llegó a guardarse, lo dice el propio canal
    for f in db.execute("SELECT DISTINCT video_id, publicado FROM metricas WHERE plataforma='youtube' AND publicado IS NOT NULL"):
        try:
            p = dt.datetime.fromisoformat(f["publicado"].replace("Z", "+00:00")).astimezone(MADRID)
        except ValueError:
            continue
        if p.date() == hoy and p.time() >= ABRE:
            log(f"el canal ya tiene un vídeo de esta tarde ({f['video_id']})")
            return True
    return False


def _espera_contestando(segundos):
    """Espera a la hora de publicar y, mientras, contesta comentarios. Para 15 min antes: nada puede retrasar el vídeo."""
    fin = time.monotonic() + segundos
    if segundos > 25 * 60:
        import responder
        responder.rondas(int(segundos / 60) - 25)
    time.sleep(max(0, fin - time.monotonic()))


def turno():
    if not INTERRUPTOR.exists():
        print("antología: publicación en pausa (no existe NUBE_EPISODIOS)")
        return
    t = ahora()
    if not ABRE <= t.time() <= ULTIMO_INICIO:
        print(f"antología: {t:%H:%M} en España, fuera del horario de turno ({ABRE:%H:%M}-{ULTIMO_INICIO:%H:%M})")
        return
    e = estado()
    if any(dt.datetime.fromisoformat(h["date"]).astimezone(MADRID).date() == t.date() for h in e["history"]):
        print("antología: el vídeo de hoy ya salió")
        return
    import fuentes
    import publicar
    cfg, db = comun.cargar_config(), comun.abrir_db()
    log("=== turno de la antología ===")
    fuentes.youtube(cfg, db, dt.date.today().isoformat())      # votos y métricas al día; si YouTube no responde, el turno falla y avisa
    db.commit()
    if ya_salio_hoy(e, db):
        return
    palabra = ganadora(db, e)
    g, video, dur = preparar(e, db, palabra)
    if not g:
        raise RuntimeError("no hay ningún guion que se pueda montar")
    espera = (dt.datetime.combine(t.date(), PUBLICA, MADRID) - ahora()).total_seconds()
    if espera > 0 and os.environ.get("PUBLICA_YA") == "1":
        log("publicación inmediata pedida a mano: no espero a la hora")
    elif espera > 0:
        log(f"listo «{g['title']}»; espero {espera / 60:.0f} min hasta las {PUBLICA:%H:%M}")
        _espera_contestando(espera)
    if ahora().time() > CIERRA or ahora().date() != t.date():
        log(f"son las {ahora():%H:%M}: demasiado tarde, no publico hoy")
        return
    titulo, texto, fijado = textos(g, cfg)
    vid = publicar.youtube(cfg, video, titulo, texto, cfg.get("publicar", {}).get("youtube_privacidad", "public"), idioma="en",
                           etiquetas=["horror", "scary stories", "horror stories", "creepy", "bunker", "shorts"])
    q = g["shots"][-1]["question"]
    e["history"].append({"id": g["id"], "title": titulo, "hook": g["hook_text"], "date": ahora().isoformat(timespec="minutes"), "youtube": vid,
                         "duration": round(dur, 1), "words": [q["a"], q["b"]], "built_on": palabra if palabra in g.get("serves", []) or g.get("source") == "gemini" else None, "source": g.get("source", "reserva")})
    guardar(e)                                                 # lo primero, para no repetir pase lo que pase después
    log(f"publicado «{titulo}» https://youtu.be/{vid}")
    print("extras:", publicar.youtube_extras(cfg, vid, fijado))
    publicar.youtube_portada(cfg, vid, video.with_name(f"{g['id']}_portada.jpg"))
    quedan = len(reserva(e))
    aviso = f"\nQuedan {quedan} relatos escritos a mano: pide más a Claude." if quedan <= 7 else ""
    comun.avisar_ntfy(cfg, f"Publicado en YouTube: {titulo}\nhttps://youtu.be/{vid}{aviso}", titulo="COTA -40", prioridad=4 if aviso else 2)


def main():
    if "--estado" in sys.argv:
        for h in estado()["history"][-15:]:
            print(h["date"], h["title"], h["words"], h.get("votes"), f"https://youtu.be/{h['youtube']}")
    elif "--ensayo" in sys.argv:
        ensayo(ia="--ia" in sys.argv)
    else:
        try:
            turno()
        except Exception as ex:
            log("ERROR " + traceback.format_exc()[-1500:])
            comun.avisar_ntfy(comun.cargar_config(), f"El vídeo de hoy ha fallado: {str(ex)[:300]}\nSe reintenta en el siguiente turno, "
                              "hasta las 22:40.", titulo="COTA -40 · fallo", etiqueta="warning", prioridad=4)
            raise


if __name__ == "__main__":
    main()
