"""RESPONDER COMENTARIOS en inglés, solo en YouTube y solo en los vídeos de la antología (gratis, con la API oficial).
  python responder.py                → una pasada: lee comentarios nuevos y contesta sin repetir
  python responder.py --rondas 90    → pasadas cada 10 minutos durante 90 minutos (tras publicar, que es cuando más comentan)
  python responder.py --prueba       → enseña qué contestaría, sin publicar nada

Las frases están escritas a mano. No contesta a insultos, spam, datos personales ni a quien dice ser un niño, y si alguien
habla de hacerse daño no bromea: avisa al móvil. Si alguien pregunta si es IA, se le dice la verdad.
"""
import datetime as dt
from pathlib import Path
import random
import re
import sys
import time
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "motor"))
import antologia  # noqa: E402

import comun  # noqa: E402
import fuentes  # noqa: E402
from comun import ErrorAPI, pedir  # noqa: E402

MAX_POR_VUELTA = 30
MAX_POR_DIA = 100          # cada respuesta gasta 50 de las 10.000 unidades diarias de la API: queda sitio para subir el vídeo
MAX_POR_PERSONA = 2        # por vídeo: conversa, pero no entra en un bucle
VIDEOS_VIVOS = 14          # solo se miran los últimos vídeos
CADA = 10                  # minutos entre pasadas

# ---------------- a quién no se contesta ----------------
DELICADO = re.compile(r"suicid|kill(ing)? my ?self|\bkms\b|self.?harm|hurt(ing)? my ?self|cut(ting)? my ?self|(want|wanna) (to )?die|"
                      r"end my life|matarme|quiero morir|hacerme dano|quitarme la vida")
CALLAR = re.compile(
    r"https?:|www\.|\b\w+\.(com|net|org|ru|io|xyz)\b|whats ?app|telegram|sub ?(4|for) ?sub|(check|visit|sub(scribe)? to) (out )?my channel|"
    r"\+?\d[\d \-]{7,}\d|@\w+\.\w+|"                                                          # spam, teléfonos, correos
    r"\b(i ?a?'?m|im|i am|soy de|tengo) (only |just )?([4-9]|1[0-2])( ?(years?|yrs?|yo|anos)\b|$|[.,!]| (and|but|y|pero)\b)|"  # dice ser un niño
    r"\b(fuck (you|this|off|u)|bitch|cunt|retard\w*|fag\w*|nigg\w*|puta|mierda|kys|kill your ?self)\b|"
    r"\b(boring|trash|garbage|cringe|sucks?|worst|lame|so bad|slop|dislike|unsubscrib\w*|aburrid\w*|basura)\b|👎")

# ---------------- de qué habla ----------------
TEMAS = [
    ("ia", re.compile(r"\ba\.?i\b|chat ?gpt|\b(a |the )?(ro)?bot\b|artificial|generated|inteligencia artificial|\bia\b|who made this|real person")),
    ("ojos", re.compile(r"\beyes?\b|\bojos\b|\b[0-3] ?/ ?3\b|\b(found|spotted|saw|counted|got|caught) (all|only|just|the|1|2|3|one|two|three|them|both)\b|👀")),
    ("mas", re.compile(r"part (2|two)|next (one|part|video|episode)|more (of|please|videos?|stories)|\bmore\b!*$|keep (going|them|it)|continu|segunda parte|parte 2")),
    ("primero", re.compile(r"^\W*(i'?m )?(first|early|primero)\b")),
    ("pregunta", re.compile(r"\?|\bwhat (if|happen)|\bi (think|bet|knew|guess)\b|theory|\bplot twist\b|\btwist\b|creo que|dont get it|confus")),
    ("miedo", re.compile(r"scar(y|ed|es)|creep|chills?|goose ?bumps|nightmare|terrif|horrif|cant sleep|sleep|wtf|omg|jump(ed)?|miedo|dormir|susto|😱|😨|😰|💀|😭")),
    ("gusta", re.compile(r"love|great|good|amazing|awesome|cool|best|underrated|fire|nice|perfect|insane|sub(scribed|bed)|wow|incre|me encanta|🔥|❤|👏|💯")),
    ("saludo", re.compile(r"^\W*(hi|hey|hello|yo|hola|sup)\b")),
]

VOTO_A = {   # frases propias de cada palabra; si algún día cambian, se usan las de VOTO
    "OPEN": ["OPEN. Brave. Or that's exactly what it wanted 🚪", "Vote counted. You'd let it in without asking its name?", "OPEN it is. Stand back from the door.",
             "One more hand on the lock. OPEN is counted.", "You'd OPEN it. Okay. You go first 👀", "OPEN, noted. It already knows you said that.",
             "Counted. Just remember who asked you to OPEN it.", "Someone down here votes OPEN too. We don't know who.",
             "OPEN. Then don't look behind you when it swings.", "Your vote is in. We're moving our beds away from the door."],
    "BURN": ["BURN. Cold. We like cold down here 🔥", "Vote counted. Let's hope it was the right one.", "BURN it is. The smell stays for weeks.",
             "You didn't even hesitate. BURN is counted.", "BURN, noted. It stopped knocking when you wrote that.", "Counted. Someone go find the matches.",
             "BURN. And if it was telling the truth? 👀", "One more vote for the fire. It heard you.",
             "Smart. Unless fire is what wakes it up.", "Your vote is in. We'll keep the door shut and the fuel close."],
}
VOTO = ["{w}. Counted. The bunker heard you.", "{w} it is. Hope you're right 🚪", "{w}, noted. No way back now 👀", "Your {w} is in. Tomorrow we find out."]
VOTO_CERRADO = ["{w}. That door is already shut, but the newest one still needs a vote 🚪", "{w}. Late, but heard. The newest video is still voting.",
                "{w}, noted in the margin. The vote moved on to the newest video."]
FRASES = {
    "ia": ["Fair question: yes, AI tools help make these, voice included. The bunker answers automatically too.",
           "No secret: the voice and a lot of the work here is done with AI, and so are these replies.",
           "Yes, made with AI tools, and this is an automatic reply. The votes you leave are real though."],
    "ojos": ["Three pairs. Always three. Did you catch the last one?", "Good eyes. They noticed you too 👀", "The last pair is the hardest. Did you catch it?",
             "Careful. They only blink when you look away.", "Watch it once more. One pair is where you'd never check.", "They move to a new spot in every video."],
    "mas": ["Another story tomorrow. Your vote helps choose it.", "There's a new door every night. Come back tomorrow.", "More is coming up from minus forty. Tomorrow.",
            "The next one is already knocking. Tomorrow."],
    "primero": ["First one down. The door closed behind you.", "You got here before the lights went out.", "Early. It was waiting for someone early."],
    "pregunta": ["We asked the same thing. The answer was in our own handwriting.", "Watch the first two seconds again. Then the last two.", "We could tell you, but it reads the comments.",
                 "That's in the logbook. The page is missing.", "You're closer than you think 👀", "Nobody who worked that out has come back up.",
                 "Good question. We stopped asking it out loud."],
    "miedo": ["Good. Fear is what keeps the door shut.", "Leave a light on. Not the one in the hallway.", "It's only a story. The knocking isn't ours, though.",
              "You'll be fine. Just don't answer if it uses your name.", "Same. And we live down here.", "That sound just now? Probably the pipes."],
    "gusta": ["Glad you came down. Mind the last step.", "Thank you. We'll leave the hatch unlocked for you.", "That means a lot down here. It gets quiet.",
              "Thanks. Stay close, tomorrow's is worse.", "Appreciate it. The thing behind the door does too."],
    "saludo": ["Hello from minus forty.", "Hey. Close the hatch behind you.", "Hi. How many of you came in? We count two 👀"],
    "otro": ["The bunker is listening 👀", "Written down in the logbook at minus forty.", "Hold that thought. Something just moved.", "Heard you. So did it.",
             "Noted. We'll read it out loud tonight.", "Say that again, slower. The walls are thick."],
}
COLA_VOTO = ["So... {a} or {b}?", "{a} or {b}?", "Your call: {a} or {b}?", "Now decide: {a} or {b}?"]
COLA_OJOS = ["And how many pairs of eyes did you find?", "Did you catch all three pairs of eyes?"]


def normal(t):
    t = unicodedata.normalize("NFKD", (t or "").lower().replace("’", "'"))
    t = "".join(c for c in t if not unicodedata.combining(c)).replace("don't", "dont").replace("can't", "cant")
    return re.sub(r"\s+", " ", t).strip()


def tema(texto):
    t = normal(texto)
    return next((n for n, p in TEMAS if p.search(t)), "otro")


def _varia(frases, usadas):
    """La frase menos usada en ese vídeo (al azar entre las empatadas): así no se lee dos veces lo mismo."""
    veces = [sum(f in u for u in usadas) for f in frases]
    return random.choice([f for f, n in zip(frases, veces) if n == min(veces)])


def abierta(h, historial):
    """¿Este voto aún decide algo? Solo en el último vídeo y hasta que se hace el recuento del siguiente (unas 21 h)."""
    return h is historial[-1] and antologia.ahora() - dt.datetime.fromisoformat(h["date"]) < dt.timedelta(hours=21)


def elegir(texto, h, usadas=(), ha_votado=False, cuenta=True):
    """Respuesta para un comentario, o None si lo mejor es callarse."""
    t = normal(texto)
    if not t or DELICADO.search(t) or CALLAR.search(t):
        return None
    a, b = h["words"]
    v, asunto = antologia.voto(texto, a, b), tema(texto)
    if asunto == "ia":                                   # la verdad siempre va delante, aunque también vote
        return _varia(FRASES["ia"], usadas)
    if v:
        w = a if v == "A" else b
        if not cuenta:                                   # votación cerrada: no se le dice «contado» si ya no cuenta
            return _varia([f.format(w=w) for f in VOTO_CERRADO], usadas)
        r = _varia(VOTO_A.get(w) or [f.format(w=w) for f in VOTO], usadas)
        if w.lower() not in t and w not in r:            # votó con un «don't…»: que quede claro qué se le ha contado
            r = f"{w}, then. {r}"
        return r if asunto == "ojos" or "?" in r or random.random() < .6 else f"{r} {random.choice(COLA_OJOS)}"
    r = _varia(FRASES[asunto], usadas)
    return r if ha_votado or "?" in r else f"{r} {random.choice(COLA_VOTO).format(a=a, b=b)}"


# ---------------- base de datos ----------------
def preparar_tabla(db):
    db.execute("CREATE TABLE IF NOT EXISTS respuestas (plataforma TEXT, comentario_id TEXT, texto TEXT, fecha TEXT, "
               "PRIMARY KEY (plataforma, comentario_id))")


def anotar(db, cid, texto, hoy):
    db.execute("INSERT OR IGNORE INTO respuestas VALUES ('youtube',?,?,?)", (cid, texto, hoy))
    db.commit()


def propio(autor):
    return (autor or "").lower().lstrip("@") in antologia.PROPIOS


def ya_contestado(co, todos):
    """Segundo seguro (por si el estado no se guardó, o contestó el dueño a mano): lo dice el propio hilo."""
    hilo = co["comentario_id"].split(".")[0]
    for o in todos:
        if propio(o["autor"]) and "." in o["comentario_id"] and o["comentario_id"].split(".")[0] == hilo \
                and (o["publicado"] or "") >= (co["publicado"] or ""):
            if "." not in co["comentario_id"] or (co["autor"] or "").lstrip("@").lower() in (o["texto"] or "").lower():
                return True
    return False


def pendientes(db, h):
    todos = [dict(c) for c in db.execute("SELECT * FROM comentarios WHERE plataforma='youtube' AND video_id=? ORDER BY publicado", (h["youtube"],))]
    dadas = {r["comentario_id"]: r["texto"] for r in db.execute("SELECT comentario_id, texto FROM respuestas WHERE plataforma='youtube'")}
    return todos, dadas, [c for c in todos if c["comentario_id"] not in dadas]


# ---------------- YouTube ----------------
def responder_youtube(tok, comentario_id, texto):
    return pedir("https://www.googleapis.com/youtube/v3/comments?part=snippet", "POST", intentos=1,      # sin reintentos: no duplicar
                 json_body={"snippet": {"parentId": comentario_id.split(".")[0], "textOriginal": texto}},   # respuesta → su hilo
                 cabeceras={"Authorization": f"Bearer {tok}"})["id"]


def pasada(prueba=False, leer=True):
    cfg, db = comun.cargar_config(), comun.abrir_db()
    hoy = dt.date.today().isoformat()
    preparar_tabla(db)
    videos = antologia.estado()["history"][-VIDEOS_VIVOS:]      # la serie antigua en español ya no se contesta
    if not videos:
        print("aún no hay vídeos nuevos en inglés: nada que contestar")
        return 0
    tok = None
    if leer:
        tok = fuentes.token_youtube(cfg)
        fuentes.youtube_comentarios(db, hoy, [h["youtube"] for h in videos], tok)
        db.commit()
    gastadas = db.execute("SELECT COUNT(*) FROM respuestas WHERE plataforma='youtube' AND texto!='' AND fecha=?", (hoy,)).fetchone()[0]
    tope, hechas, calladas = min(MAX_POR_VUELTA, MAX_POR_DIA - gastadas), 0, 0
    for h in reversed(videos):                                   # primero el vídeo más nuevo
        todos, dadas, faltan = pendientes(db, h)
        usadas = [dadas[c["comentario_id"]] for c in todos if dadas.get(c["comentario_id"])]
        por_persona = {}
        for c in todos:
            if dadas.get(c["comentario_id"]):
                por_persona[c["autor"]] = por_persona.get(c["autor"], 0) + 1
        for co in faltan:
            if hechas >= tope:
                break
            cid, texto = co["comentario_id"], co["texto"] or ""
            if propio(co["autor"]):
                if not prueba:
                    anotar(db, cid, "", hoy)
                continue
            es_respuesta = "." in cid
            entre_ellos = es_respuesta and re.match(r"\s*@", texto) and not any(p in texto.lower()[:40] for p in antologia.PROPIOS)
            r = None
            if not (entre_ellos or ya_contestado(co, todos) or (co["autor"] and por_persona.get(co["autor"], 0) >= MAX_POR_PERSONA)):
                votado = any(antologia.voto(c["texto"], *h["words"]) for c in todos if c["autor"] == co["autor"])
                r = elegir(texto, h, usadas, votado, abierta(h, videos))
                if DELICADO.search(normal(texto)) and not prueba:
                    comun.avisar_ntfy(cfg, "Un comentario habla de hacerse daño. El bot no contesta: míralo tú.\n"
                                      f"https://www.youtube.com/watch?v={h['youtube']}&lc={cid}", titulo="COTA -40 · comentario delicado",
                                      etiqueta="warning", prioridad=4)
            if not r:
                calladas += 1
                if not prueba:
                    anotar(db, cid, "", hoy)
                continue
            if es_respuesta and co["autor"]:
                r = f"@{co['autor'].lstrip('@')} {r}"            # en un hilo se dice a quién se contesta
            if prueba:
                print(f"{texto[:60]!r} → {r}")
            else:
                try:
                    responder_youtube(tok, cid, r)
                except ErrorAPI as e:
                    print("no se pudo contestar:", str(e)[:200])
                    if re.search(r"quota|rateLimit|HTTP 401", str(e)):
                        return hechas                            # sin cupo: se sigue en otra pasada
                    if re.search(r"HTTP 40[034]", str(e)):
                        anotar(db, cid, "", hoy)                 # borrado o cerrado: no insistir
                    continue
                anotar(db, cid, r, hoy)
                time.sleep(random.uniform(6, 15))                # ritmo tranquilo: nada de ráfagas
            usadas.append(r)
            por_persona[co["autor"]] = por_persona.get(co["autor"], 0) + 1
            hechas += 1
    print(f"{dt.datetime.now():%H:%M} respuestas {'de prueba' if prueba else 'publicadas'}: {hechas} · sin contestar a propósito: {calladas}", flush=True)
    return hechas


def rondas(minutos):
    """Pasadas cada 10 minutos. Un fallo suelto (red, YouTube) no corta las siguientes."""
    fin = time.monotonic() + minutos * 60
    while True:
        try:
            pasada()
        except Exception as e:  # noqa: BLE001
            print("pasada fallida:", type(e).__name__, str(e)[:200], flush=True)
        if time.monotonic() + CADA * 60 > fin:
            return
        time.sleep(CADA * 60)


if __name__ == "__main__":
    if "--rondas" in sys.argv:
        rondas(int(sys.argv[sys.argv.index("--rondas") + 1]))
    else:
        pasada(prueba="--prueba" in sys.argv)
