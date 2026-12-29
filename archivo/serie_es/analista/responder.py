"""RESPONDER COMENTARIOS: contesta a cada comentario nuevo de YouTube e Instagram (gratis, con las APIs oficiales).
  python responder.py            → lee comentarios nuevos y responde (máx. 40 por vuelta, sin repetir)
  python responder.py --prueba   → enseña qué respondería, sin publicar nada
Lo lanza Windows cada 2 horas (tarea «Respuestas COTA -40»).

Nota: dar «me gusta» a comentarios NO es posible con las APIs oficiales de YouTube ni de Instagram
(solo desde la app). La respuesta personalizada cumple la misma función: el autor recibe notificación.
"""
import datetime as dt
from pathlib import Path
import random
import sys
import time

import comun
import fuentes
import analisis
from comun import ErrorAPI, pedir, rellenado

MAX_POR_VUELTA = 40
PROPIAS = {"cota40oficial", "@cota40oficial", "cota −40", "cota -40"}

VOTO = {
    "A": ["🗳️ Voto A apuntado. Gracias por decidir el destino de la historia… mañana sabrás si fue buena idea.",
          "A registrada ☢️ Tu decisión ya cuenta. Mañana el búnker responde.",
          "Has elegido A. Gracias por tomar partido: la historia ahora también es tuya 👀",
          "Voto A contado. Ojalá no te arrepientas… 🚪"],
    "B": ["🗳️ Voto B apuntado. Gracias por decidir el destino de la historia… mañana sabrás si fue buena idea.",
          "B registrada ☢️ Tu decisión ya cuenta. Mañana el búnker responde.",
          "Has elegido B. Gracias por tomar partido: la historia ahora también es tuya 👀",
          "Voto B contado. A veces no abrir también es abrir otra cosa… 🚪"],
}
OTRO = ["👀 El búnker te ha leído. Gracias por estar aquí. ¿Votas A o B?",
        "Interesante… guarda esa teoría, puede que la necesites. ¿A o B? ☢️",
        "Gracias por comentar. Recuerda: la opción más votada decide el siguiente episodio 🗳️",
        "Cota −40 toma nota. ¿Tu voto, A o B? 👇"]


def elegir(comentario):
    voto = (comentario["voto"] or "").upper()
    return random.choice(VOTO.get(voto, OTRO))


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


def responder_instagram(cfg, comentario_id, texto):
    c = cfg["instagram"]
    return pedir(f"https://graph.facebook.com/{c.get('version', 'v25.0')}/{comentario_id}/replies", "POST",
                 form={"message": texto, "access_token": c["token"]})["id"]


def main(prueba=False):
    cfg, db = comun.cargar_config(), comun.abrir_db()
    hoy = dt.date.today().isoformat()
    preparar_tabla(db)
    pausa_ig = (Path(__file__).resolve().parent.parent / "PAUSA_INSTAGRAM").exists()   # 2 dic 2026: IG de COTA bloqueado por Meta
    plataformas = ("youtube",) if pausa_ig else ("youtube", "instagram")
    if pausa_ig:
        print("Instagram en pausa (PAUSA_INSTAGRAM): solo YouTube")
    for nombre in plataformas:                         # comentarios al día
        try:
            getattr(fuentes, nombre)(cfg, db, hoy)
        except Exception as e:
            print(nombre, "no se pudo leer:", e)
    analisis.clasificar_pendientes(db, cfg)
    pendientes = db.execute(
        f"SELECT * FROM comentarios c WHERE plataforma IN ({','.join(repr(x) for x in plataformas)}) AND NOT EXISTS "
        "(SELECT 1 FROM respuestas r WHERE r.plataforma=c.plataforma AND r.comentario_id=c.comentario_id) "
        "ORDER BY publicado").fetchall()
    hechas = 0
    for co in pendientes:
        if hechas >= MAX_POR_VUELTA:
            break
        if (co["autor"] or "").lower().lstrip("@") in {p.lstrip("@") for p in PROPIAS} or co["categoria"] == "negativo":
            db.execute("INSERT OR IGNORE INTO respuestas VALUES (?,?,?,?)", (co["plataforma"], co["comentario_id"], "", hoy))
            continue
        texto = elegir(co)
        if prueba:
            print(f"[{co['plataforma']}] {co['autor']}: {co['texto'][:50]!r} → {texto}")
            continue
        try:
            fn = responder_youtube if co["plataforma"] == "youtube" else responder_instagram
            fn(cfg, co["comentario_id"], texto)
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
