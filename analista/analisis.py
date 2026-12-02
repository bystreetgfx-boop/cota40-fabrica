"""Lectura de comentarios (votos A/B y tipo de comentario), comparación con días anteriores y alertas.
Todo por reglas fijas: funciona sin IA y siempre da el mismo resultado con los mismos datos."""
import datetime as dt
import re
import statistics
import unicodedata
from collections import Counter, defaultdict

PLATAFORMAS = ["youtube", "instagram", "facebook", "tiktok"]


def normal(texto):
    t = unicodedata.normalize("NFD", (texto or "").lower())
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")


# ---------------- votos ----------------
NO_ES_VOTO = r"(la|el|los|las|lo|le|por|que|mi|tu|ti|un|una|ver|esto|eso|saber|seguir|todo|todos|tope|muerte|morir)"


def detectar_voto(texto, reglas=None):
    """Devuelve 'A', 'B' o None. Entiende: "A", "la b", "opción A", "voto B", "🅰️", y las palabras del episodio."""
    t = normal(texto).strip()
    if re.search(r"\b[ab]\s+(y|o|u|ni|vs)\s+[ab]\b", t):
        return None  # "A y B", "A o B": no elige
    letras = set()
    if "🅰" in (texto or ""):
        letras.add("A")
    if "🅱" in (texto or ""):
        letras.add("B")
    m = re.fullmatch(r"\W*(?:opcion\s*|la\s*|voto\s*(?:por\s*)?(?:la\s*)?|elijo\s*(?:la\s*)?)?([ab])\W*", t)
    if m:
        letras.add(m.group(1).upper())
    for m in re.finditer(r"\b(?:opcion|voto|elijo|votamos|voy con|team)\s+(?:por\s+)?(?:la\s+)?([ab])\b", t):
        letras.add(m.group(1).upper())
    m = re.search(r"\b(?:la|me quedo con|prefiero|mejor)\s+([ab])\W*$", t)  # "...me quedo con la A"
    if m:
        letras.add(m.group(1).upper())
    m = re.match(rf"^\W*(?:la\s+)?([ab])\b(?!\s+{NO_ES_VOTO}\b)", t)  # "B porque…", "la B sin dudar"
    if m and len(t) < 80:
        letras.add(m.group(1).upper())
    if len(letras) == 1:
        return letras.pop()
    if letras:
        return None  # dice las dos: no cuenta
    if reglas:
        # las frases más largas primero y se quitan del texto: así "no abrir" (B) no cuenta también como "abrir" (A)
        frases = sorted([(normal(p), "A") for p in reglas.get("A", [])] + [(normal(p), "B") for p in reglas.get("B", [])],
                        key=lambda x: -len(x[0]))
        lados = set()
        for frase, lado in frases:
            patron = rf"\b{re.escape(frase)}\b"
            if re.search(patron, t):
                lados.add(lado)
                t = re.sub(patron, " ", t)
        if len(lados) == 1:
            return lados.pop()
    return None


# ---------------- tipo de comentario ----------------
CATEGORIAS = [  # el orden manda: la primera que encaja se queda
    ("queja_ia", [r"se nota (que es |la )?ia", r"\bia\b", r"inteligencia artificial", r"generado", r"\bfake\b", r"falso",
                  r"\bmanos\b", r"deform", r"\bai\b", r"robotic", r"voz.{0,15}(rara|robot|falsa|artificial)", r"suena.{0,10}(robot|artificial)"]),
    ("peticion", [r"parte 2", r"segunda parte", r"\bcontinua", r"\bsigue\b", r"cuando (sale|sacas|la siguiente)", r"quiero (ver|saber|mas)",
                  r"\bmas (capitulos|episodios|videos)\b", r"\bhaz\b", r"deberias", r"podrias", r"siguiente"]),
    ("teoria", [r"creo que", r"teoria", r"seguro que", r"apuesto", r"\by si\b", r"fijo que", r"\bpista", r"\bnumero\b",
                r"se ve (en|al) (el )?fondo", r"nadie se ha dado cuenta", r"os habeis fijado"]),
    ("negativo", [r"aburrid", r"\bmalo\b", r"basura", r"no me gusta", r"\blento\b", r"cringe", r"horrible", r"\bpeor\b", r"👎", r"\bmeh\b"]),
    ("positivo", [r"brutal", r"increible", r"me encanta", r"buenisim", r"\btop\b", r"genial", r"miedo", r"escalofrio", r"\bwow\b",
                  r"🔥", r"😱", r"❤", r"😨", r"👏", r"obra maestra", r"enganch", r"\bjoya\b"]),
]
NOMBRE_CAT = {"queja_ia": "Quejas de «se nota la IA»", "peticion": "Peticiones", "teoria": "Teorías", "negativo": "Negativos",
              "positivo": "Positivos", "voto": "Voto", "otro": "Otros"}
NOMBRE_PLAT = {"youtube": "YouTube", "instagram": "Instagram", "tiktok": "TikTok"}


def categoria(texto):
    t = normal(texto)
    for nombre, patrones in CATEGORIAS:
        if any(re.search(p, t) or re.search(p, texto or "") for p in patrones):
            return nombre
    return "otro"


def episodio_de(cfg, video_id, titulo):
    for v in cfg.get("votaciones", []):
        for clave in v.get("videos", []):
            if clave and (clave == video_id or normal(clave) in normal(titulo) or normal(clave) == normal(video_id)):
                return v
    return None


def titulos(db):
    # en SQLite, con MAX() las demás columnas salen de la fila más reciente
    return {(r["plataforma"], r["video_id"]): r["titulo"] or "" for r in db.execute(
        "SELECT plataforma, video_id, titulo, MAX(fecha) FROM metricas GROUP BY plataforma, video_id")}


def clasificar_pendientes(db, cfg):
    tit = titulos(db)
    for c in db.execute("SELECT * FROM comentarios WHERE categoria IS NULL").fetchall():
        ep = episodio_de(cfg, c["video_id"], tit.get((c["plataforma"], c["video_id"]), ""))
        voto = detectar_voto(c["texto"], ep)
        cat = "voto" if voto and len(normal(c["texto"])) < 25 else categoria(c["texto"])
        db.execute("UPDATE comentarios SET voto=?, categoria=? WHERE plataforma=? AND comentario_id=?",
                   (voto, cat, c["plataforma"], c["comentario_id"]))


# ---------------- resumen del día ----------------
VACIAS = set(normal(p) for p in """a al algo alguien ante antes como con contra cual cuando de del desde donde dos el ella ellos en entre era es
esa ese eso esta este esto estos fue ha hay la las le les lo los mas me mi mis muy nada ni no nos o os para pero poco por porque que
quien se ser si sin sobre son su sus tambien te ti tu un una uno unos ya yo va voy eres soy estoy estan the and you is it to of this
jaja jajaja jajajaja xd q k pa tan asi bien aqui hace hacer tiene tengo video videos opcion voto elijo dudar""".split())


def resumen(db, hoy, cfg):
    al = cfg.get("alertas", {})
    fechas = [r[0] for r in db.execute("SELECT DISTINCT fecha FROM metricas WHERE fecha <= ? ORDER BY fecha", (hoy,))]
    ultimas = fechas[-14:]
    hay_hoy = hoy in fechas

    # ---- vídeos ----
    hist = defaultdict(dict)
    for r in db.execute(f"SELECT * FROM metricas WHERE fecha IN ({','.join('?' * len(ultimas))})", ultimas):
        hist[(r["plataforma"], r["video_id"])][r["fecha"]] = dict(r)
    videos = []
    for (plat, vid), dias in hist.items():
        fechas_v = sorted(dias)
        hoyv = dias[fechas_v[-1]]
        antes = dias[fechas_v[-2]] if len(fechas_v) > 1 else None
        vistas = hoyv["vistas"] or 0
        interac = sum(hoyv[k] or 0 for k in ("likes", "comentarios", "compartidos", "guardados"))
        videos.append({**hoyv, "plataforma": plat, "video_id": vid, "ultima_fecha": fechas_v[-1],
                       "delta": (vistas - (antes["vistas"] or 0)) if antes else None,
                       "serie": [dias.get(f, {}).get("vistas") for f in ultimas],
                       "engagement": round(100 * interac / vistas, 1) if vistas else None})
    videos.sort(key=lambda v: (PLATAFORMAS.index(v["plataforma"]) if v["plataforma"] in PLATAFORMAS else 9, -(v["vistas"] or 0)))

    # ---- cuentas ----
    plats = {}
    for plat in sorted({v["plataforma"] for v in videos} | {r[0] for r in db.execute("SELECT DISTINCT plataforma FROM cuenta")}):
        filas = db.execute("SELECT * FROM cuenta WHERE plataforma=? AND fecha<=? ORDER BY fecha DESC LIMIT 8", (plat, hoy)).fetchall()
        vs = [v for v in videos if v["plataforma"] == plat]
        plats[plat] = {
            "usuario": filas[0]["usuario"] if filas else "",
            "seguidores": filas[0]["seguidores"] if filas else None,
            "seguidores_antes": filas[1]["seguidores"] if len(filas) > 1 else None,
            "serie_seguidores": [f["seguidores"] for f in reversed(filas)],
            "videos": len(vs), "vistas": sum(v["vistas"] or 0 for v in vs),
            "delta": sum(v["delta"] or 0 for v in vs) if any(v["delta"] is not None for v in vs) else None,
        }

    # ---- comentarios ----
    tit = titulos(db)
    nuevos = [dict(c) for c in db.execute("SELECT * FROM comentarios WHERE visto_el=? ORDER BY likes DESC", (hoy,))]
    semana = (dt.date.fromisoformat(hoy) - dt.timedelta(days=7)).isoformat()
    recientes = [dict(c) for c in db.execute("SELECT * FROM comentarios WHERE visto_el>=?", (semana,))]
    cats = Counter(c["categoria"] or "otro" for c in nuevos)
    palabras = Counter()
    for c in recientes:
        if c["categoria"] == "voto":
            continue
        for p in re.findall(r"[a-zñ]{3,}", normal(c["texto"])):
            if p not in VACIAS:
                palabras[p] += 1
    for c in nuevos:
        c["titulo"] = tit.get((c["plataforma"], c["video_id"]), c["video_id"])

    # ---- votaciones (un voto por persona y episodio: vale el último) ----
    votaciones = []
    todos = db.execute("SELECT * FROM comentarios WHERE voto IS NOT NULL ORDER BY publicado, visto_el").fetchall()
    for ep in cfg.get("votaciones", []):
        por_autor, por_plat = {}, defaultdict(Counter)
        for c in todos:
            if episodio_de(cfg, c["video_id"], tit.get((c["plataforma"], c["video_id"]), "")) is ep:
                clave = (c["plataforma"], c["autor"]) if c["autor"] else (c["plataforma"], c["comentario_id"])
                por_autor[clave] = c["voto"]
        for (plat, _), voto in por_autor.items():
            por_plat[plat][voto] += 1
        a = sum(1 for v in por_autor.values() if v == "A")
        b = sum(1 for v in por_autor.values() if v == "B")
        votaciones.append({"nombre": ep["nombre"], "A": a, "B": b, "total": a + b,
                           "por_plataforma": {p: dict(c) for p, c in por_plat.items()},
                           "hoy": sum(1 for c in nuevos if c["voto"] and episodio_de(cfg, c["video_id"], c["titulo"]) is ep)})

    # ---- alertas ----
    alertas = []
    if not hay_hoy and not nuevos:
        alertas.append(("roja", "Hoy no ha entrado ningún dato. Revisa la conexión o las claves en config.json (mira logs\\)."))
    for plat in PLATAFORMAS:
        vs = [v for v in videos if v["plataforma"] == plat and v["delta"] is not None and v["ultima_fecha"] == hoy]
        mediana = statistics.median([v["delta"] for v in vs]) if len(vs) >= 2 else None
        for v in vs:
            if mediana is not None and v["delta"] >= max(50, 2 * mediana) and len(vs) >= 3:
                alertas.append(("verde", f"{plat}: «{v['titulo'][:50]}» despega: +{v['delta']:,} vistas hoy (el doble de lo normal). Repite su fórmula."))
    for v in videos:
        if v["retencion"] is not None and v["retencion"] < al.get("retencion_minima", 40) and v["ultima_fecha"] == hoy:
            alertas.append(("amarilla", f"{v['plataforma']}: «{v['titulo'][:50]}» retiene solo el {v['retencion']:.0f}%. Revisa los 3 primeros segundos."))
    for plat, d in plats.items():
        if d["seguidores"] is not None and d["seguidores_antes"] is not None and d["seguidores"] < d["seguidores_antes"]:
            alertas.append(("amarilla", f"{plat}: pierdes seguidores ({d['seguidores_antes']} → {d['seguidores']})."))
    for vt in votaciones:
        if vt["total"] >= 10 and abs(vt["A"] - vt["B"]) * 100 / vt["total"] < al.get("margen_empate_votos", 10):
            alertas.append(("verde", f"{vt['nombre']}: votación empatada ({vt['A']} A / {vt['B']} B). Buen momento para un vídeo pidiendo el voto decisivo."))
    clasif = sum(cats[k] for k in ("positivo", "negativo", "queja_ia"))
    if clasif >= 8 and (cats["negativo"] + cats["queja_ia"]) * 100 / clasif > al.get("porcentaje_negativos", 30):
        alertas.append(("roja", f"Muchos comentarios negativos hoy ({cats['negativo'] + cats['queja_ia']} de {clasif} con opinión)."))
    if cats["queja_ia"] >= al.get("quejas_ia_al_dia", 3):
        alertas.append(("amarilla", f"{cats['queja_ia']} comentarios dicen que «se nota la IA». Mira qué plano lo provoca (manos, caras, voz)."))
    if cats["peticion"] >= 3:
        alertas.append(("verde", f"{cats['peticion']} personas piden más hoy: la audiencia está enganchada."))

    return {"hoy": hoy, "fechas": ultimas, "plataformas": plats, "videos": videos, "votaciones": votaciones,
            "nuevos": nuevos, "categorias": dict(cats), "palabras": palabras.most_common(20),
            "total_comentarios": len(recientes), "alertas": alertas}
