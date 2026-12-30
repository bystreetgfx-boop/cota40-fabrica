"""RESPONDER COMENTARIOS en inglés, solo en YouTube y solo en los vídeos de la antología (gratis, con la API oficial).
  python responder.py            → lee comentarios nuevos y responde (máx. 40 por vuelta, sin repetir)
  python responder.py --prueba   → enseña qué respondería, sin publicar nada
"""
import datetime as dt
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "motor"))
import antologia  # noqa: E402

import comun  # noqa: E402
import fuentes
import analisis
from comun import ErrorAPI, pedir, rellenado

MAX_POR_VUELTA = 40

VOTO = ["{w}. Noted. The bunker heard you ☢️", "{w} it is. Hope you're right... 🚪", "You said {w}. No way back now 👀",
        "{w}. The door remembers your answer."]
OTRO = ["The bunker is listening 👀 So... {a} or {b}?", "Hold that thought. {a} or {b}? ☢️", "Noted down here at minus forty. {a} or {b}?"]


def elegir(comentario, h):
    v = antologia.voto(comentario["texto"], *h["words"])
    if v:
        return random.choice(VOTO).format(w=h["words"][v == "B"])
    return random.choice(OTRO).format(a=h["words"][0], b=h["words"][1])


def preparar_tabla(db):
    db.execute("CREATE TABLE IF NOT EXISTS respuestas (plataforma TEXT, comentario_id TEXT, texto TEXT, fecha TEXT, "
               "PRIMARY KEY (plataforma, comentario_id))")


def responder_youtube(cfg, comentario_id, texto):
    c = cfg["youtube"]
    tok = pedir("https://oauth2.googleapis.com/token", "POST", form={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": c["refresh_token"], "grant_type": "refresh_token"})["access_token"]
    return pedir("https://www.googleapis.com/youtube/v3/comments?part=snippet", "POST",
                 json_body={"snippet": {"parentId": comentario_id.split(".")[0], "textOriginal": texto}},   # respuesta → su hilo
                 cabeceras={"Authorization": f"Bearer {tok}"})["id"]


def main(prueba=False):
    cfg, db = comun.cargar_config(), comun.abrir_db()
    hoy = dt.date.today().isoformat()
    preparar_tabla(db)
    videos = {h["youtube"]: h for h in antologia.estado()["history"]}   # la serie antigua en español ya no se contesta
    if not videos:
        print("aún no hay vídeos nuevos en inglés: nada que contestar")
        return
    try:
        fuentes.youtube(cfg, db, hoy)
    except Exception as e:  # noqa: BLE001
        print("youtube no se pudo leer:", e)
    analisis.clasificar_pendientes(db, cfg)
    pendientes = db.execute(
        "SELECT * FROM comentarios c WHERE plataforma='youtube' AND NOT EXISTS "
        "(SELECT 1 FROM respuestas r WHERE r.plataforma=c.plataforma AND r.comentario_id=c.comentario_id) "
        "ORDER BY publicado").fetchall()
    hechas = 0
    for co in pendientes:
        if co["video_id"] not in videos:
            continue
        if hechas >= MAX_POR_VUELTA:
            break
        if (co["autor"] or "").lower().lstrip("@") in antologia.PROPIOS or co["categoria"] == "negativo":
            db.execute("INSERT OR IGNORE INTO respuestas VALUES (?,?,?,?)", (co["plataforma"], co["comentario_id"], "", hoy))
            continue
        texto = elegir(co, videos[co["video_id"]])
        if prueba:
            print(f"[{co['plataforma']}] {co['autor']}: {co['texto'][:50]!r} → {texto}")
            continue
        try:
            responder_youtube(cfg, co["comentario_id"], texto)
            db.execute("INSERT OR IGNORE INTO respuestas VALUES (?,?,?,?)", (co["plataforma"], co["comentario_id"], texto, hoy))
            db.commit()
            hechas += 1
            print(f"respondido [{co['plataforma']}] {co['autor']}")
            time.sleep(random.uniform(8, 20))          # ritmo humano: nada de ráfagas
        except ErrorAPI as e:
            print(f"no se pudo responder a {co['autor']} ({co['plataforma']}): {e}")
    db.commit()
    print(f"respuestas publicadas: {hechas}")


if __name__ == "__main__":
    main(prueba="--prueba" in sys.argv)
