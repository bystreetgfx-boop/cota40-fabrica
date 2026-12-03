"""MEJORA CONTINUA (automática, cada día, gratis).
1. A las 12 h (provisional) y a las 24 h (definitiva) de publicar cada episodio guarda su «foto»: vistas, me gusta, comentarios, votos A/B, retención y
   cómo era el guion (palabras, escenas, personajes, gancho, llamada a votar que llevaba…).
2. Compara los episodios entre sí (lo que más gustó contra lo que menos) y saca LECCIONES con Gemini (gratis);
   si Gemini no responde, por reglas.
3. El guionista lee esas lecciones antes de escribir el siguiente episodio, y la llamada a votar que mejor funciona
   se usa más (con un 25 % de pruebas de las otras). Así la calidad va subiendo sola, día a día.

  python mejora.py            → revisa lo que toque (lo lanza la nube cada 2 h; solo trabaja una vez al día)
  python mejora.py --ver      → enseña las lecciones actuales
"""
import datetime as dt
import json
import os
import random
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "analista"))
import comun  # noqa: E402

ESTADO = RAIZ / "trabajo" / "piloto_estado.json"
FOTOS = RAIZ / "trabajo" / "rendimiento.json"       # la foto de cada episodio a las 24 h
LECCIONES = RAIZ / "trabajo" / "lecciones.json"     # lo que lee el guionista

# Llamadas a votar que se prueban (la narración del final, el pie de las tarjetas y la línea del texto de la publicación)
CTAS = {
    "para": {"voz": "Comenta A o B. Sin tus votos, la historia se *para*.",
             "pie": "COMENTA A O B · SIN VOTOS NO HAY EP {s}",
             "texto": "⚠️ Sin vuestros votos la historia SE PARA. Comenta A o B 👇"},
    "tu": {"voz": "Mañana pasa lo que tú digas. Escribe A o B en los *comentarios*.",
           "pie": "TU VOTO DECIDE EL EP {s} · COMENTA A O B",
           "texto": "🗳️ Tú decides el EP {s}: escribe A o B en los comentarios 👇"},
    "bunker": {"voz": "Si nadie vota, el búnker elige por vosotros. Y siempre elige lo *peor*.",
               "pie": "COMENTA A O B · SI NO, DECIDE EL BÚNKER",
               "texto": "☢️ Si nadie vota, el búnker elige por vosotros (y siempre elige lo peor). Comenta A o B 👇"},
}


def leer(ruta, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def escribir(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------- llamada a votar ----------
def elegir_cta():
    """La que más votos por vista consigue; al principio prueba todas y luego explora 1 de cada 4 veces."""
    fotos = leer(FOTOS, {})
    por = {k: [f["tasa_voto"] for f in fotos.values() if f.get("cta") == k and f.get("tasa_voto") is not None] for k in CTAS}
    sin_probar = [k for k, v in por.items() if len(v) < 2]
    if sin_probar:
        return random.choice(sin_probar)
    if random.random() < 0.25:
        return random.choice(list(CTAS))
    return max(por, key=lambda k: sum(por[k]) / len(por[k]))


# ---------- la foto de cada episodio ----------
def rasgos(guion):
    """Cómo era el guion, para relacionarlo con lo que gustó."""
    g = leer(Path(guion), {}) if guion else {}
    planos = g.get("planos", [])
    voces = [v for p in planos for v in p.get("voces", [])]
    return {"gancho": g.get("gancho", ""),
            "primera_frase": re.sub(r"\*", "", voces[0]["texto"]) if voces else "",
            "pregunta": next((f"A: {p['tarjetas']['A']} / B: {p['tarjetas']['B']}" for p in planos if p.get("tarjetas")), ""),
            "palabras": sum(len(re.sub(r"\*", "", v.get("voz") or v["texto"]).split()) for v in voces),
            "escenas": len([p for p in planos if p.get("imagen") != "tarjetas"]),
            "personajes": sorted({v["tipo"] for v in voces} - {"narrador"}),
            "escenas_nuevas": len([p for p in planos if str(p.get("imagen", "")).startswith("nueva_")])}


def foto(db, cfg, h):
    clave = f"COTA -40 · EP {h['ep']} ·"
    filas = db.execute("SELECT plataforma, MAX(vistas) v, MAX(likes) l, MAX(comentarios) c, MAX(retencion) r, "
                       "MAX(duracion_media) d FROM metricas WHERE titulo LIKE ? GROUP BY plataforma",
                       (f"%{clave}%",)).fetchall()
    import analisis
    r = analisis.resumen(db, dt.date.today().isoformat(), cfg)
    vt = next((x for x in r["votaciones"] if x["nombre"] == f"EP {h['ep']}"), {})
    vistas = sum(f["v"] or 0 for f in filas)
    votos = (vt.get("A") or 0) + (vt.get("B") or 0)
    gusta = sum(f["l"] or 0 for f in filas)
    coment = sum(f["c"] or 0 for f in filas)
    ret = [f["r"] for f in filas if f["r"] is not None]
    return {"ep": h["ep"], "guion": h["guion"], "fecha": h["fecha"], "duracion": h.get("duracion"), "cta": h.get("cta"),
            "vistas": vistas, "me_gusta": gusta, "comentarios": coment, "votos": votos,
            "votos_A": vt.get("A", 0), "votos_B": vt.get("B", 0),
            "retencion": round(sum(ret) / len(ret), 1) if ret else None,
            "tasa_voto": round(100 * votos / vistas, 2) if vistas else None,
            "tasa_gusta": round(100 * (gusta + coment) / vistas, 2) if vistas else None,
            "por_plataforma": {f["plataforma"]: {"vistas": f["v"], "me_gusta": f["l"], "comentarios": f["c"],
                                                 "retencion": f["r"]} for f in filas},
            **rasgos(h.get("ruta_guion") or RAIZ / "guion" / f"{h['guion']}.json")}


def nota(f):
    """Una sola nota para ordenar episodios: votos (lo que hace avanzar la historia), retención y me gusta."""
    return (f.get("tasa_voto") or 0) * 3 + (f.get("tasa_gusta") or 0) + (f.get("retencion") or 0) / 10


# ---------- lecciones ----------
def comentarios_publico(db, n=40):
    filas = db.execute("SELECT texto FROM comentarios WHERE categoria NOT IN ('voto') ORDER BY likes DESC, publicado DESC "
                       "LIMIT ?", (n,)).fetchall()
    return [re.sub(r"\s+", " ", f["texto"] or "")[:160] for f in filas if f["texto"]]


def por_reglas(fotos):
    eps = sorted(fotos, key=nota, reverse=True)
    mejor, peor = eps[0], eps[-1]
    l = [f"El episodio que más gustó fue el EP {mejor['ep']} (gancho: «{mejor['gancho']}»). Imita su arranque y su ritmo."]
    if len(eps) > 1:
        l.append(f"El que menos gustó fue el EP {peor['ep']} (gancho: «{peor['gancho']}»): evita repetir ese tipo de arranque.")
        if mejor["palabras"] > peor["palabras"]:
            l.append("Los episodios más largos y con más escenas funcionan mejor: usa el minuto entero.")
        if len(mejor["personajes"]) > len(peor["personajes"]):
            l.append("Que hablen más personajes (no solo el narrador): funciona mejor.")
    if all((f.get("tasa_voto") or 0) < 1 for f in fotos):
        l.append("Casi nadie vota: la pregunta final tiene que ser más polémica y personal (una elección moral difícil).")
    return {"lecciones": l, "evitar": [], "probar": []}


def con_gemini(fotos, coment):
    clave = os.environ.get("GEMINI_API_KEY") or comun.cargar_config().get("escritor", {}).get("gemini_key", "")
    if not clave or clave.startswith("PEGA"):
        return None
    import guionista_nube
    tabla = "\n".join(
        f"EP {f['ep']}: nota {nota(f):.1f} | vistas {f['vistas']} | votos {f['votos']} ({f['tasa_voto']} % de las vistas) | "
        f"me gusta+coment. {f['tasa_gusta']} % | retención {f['retencion']} % | {f['palabras']} palabras, {f['escenas']} escenas, "
        f"personajes {f['personajes']} | gancho «{f['gancho']}» | 1.ª frase «{f['primera_frase']}» | pregunta {f['pregunta']} | "
        f"llamada a votar «{f.get('cta')}»" for f in fotos)
    prompt = f"""Eres el director creativo de COTA −40, una serie de terror interactiva en Shorts/Reels de 1 minuto donde el
público vota A o B en comentarios para decidir el siguiente episodio. Analiza cómo le ha ido a cada episodio (foto a las 12 h, provisional, y a las 24 h)
y di qué hay que hacer para que el siguiente guste MÁS y tenga MÁS votos. Sé concreto (nada de consejos genéricos).

RENDIMIENTO (de mejor a peor nota):
{tabla}

LO QUE COMENTA EL PÚBLICO:
{chr(10).join('- ' + c for c in coment[:30])}

Devuelve SOLO un JSON: {{"lecciones": [5 frases concretas para el guionista],
"evitar": [hasta 3 cosas que no deben repetirse], "probar": [hasta 3 ideas nuevas para el próximo episodio]}}"""
    texto = guionista_nube.llamar(clave, prompt) if hasattr(guionista_nube, "llamar") else None
    if not texto:
        return None
    m = re.search(r"\{.*\}", texto, re.S)
    try:
        d = json.loads(m.group(0)) if m else None
    except ValueError:
        return None
    return d if d and d.get("lecciones") else None


def revisar(forzar=False):
    estado = leer(ESTADO, {"historial": []})
    fotos = leer(FOTOS, {})
    les = leer(LECCIONES, {})
    ahora = dt.datetime.now()
    # cada episodio se mira DOS veces: a las 12 h (foto provisional, a tiempo para el guionista de las 14:30 UTC
    # y para el episodio de esa noche) y a las 24 h (foto definitiva). Las lecciones se rehacen cuando hay foto nueva.
    pendientes = []
    for h in estado.get("historial", []):
        horas = (ahora - dt.datetime.fromisoformat(h["fecha"])).total_seconds() / 3600
        previa = fotos.get(str(h["ep"]), {})
        if (horas >= 12 and not previa) or (horas >= 24 and previa.get("provisional")):
            pendientes.append((h, horas))
    if not pendientes and not forzar:
        return les
    if pendientes:                                       # métricas y comentarios recién leídos antes de la foto
        try:
            import analista
            analista.ejecutar()
        except Exception as e:
            print("no se pudieron refrescar las métricas:", e)
    cfg, db = comun.cargar_config(), comun.abrir_db()
    nuevas = 0
    for h, horas in pendientes:
        f = foto(db, cfg, h)
        f["horas"], f["provisional"] = round(horas), horas < 24
        fotos[str(h["ep"])] = f
        nuevas += 1
    escribir(FOTOS, fotos)
    if not fotos:
        return les
    lista = sorted(fotos.values(), key=nota, reverse=True)
    d = None
    try:
        d = con_gemini(lista, comentarios_publico(db))
    except Exception as e:
        print("lecciones con Gemini no disponibles:", e)
    d = d or por_reglas(lista)
    d.update({"fecha": ahora.isoformat(timespec="minutes"), "episodios_analizados": len(lista), "nuevas_fotos": nuevas,
              "mejores": [{"ep": f["ep"], "gancho": f["gancho"], "primera_frase": f["primera_frase"], "nota": round(nota(f), 1)}
                          for f in lista[:3]]})
    escribir(LECCIONES, d)
    print(f"lecciones al día ({len(lista)} episodios analizados, {nuevas} nuevos)")
    return d


def para_el_guionista():
    """Texto que se pega en el encargo del guionista."""
    d = leer(LECCIONES, {})
    if not d.get("lecciones"):
        return ""
    partes = ["LO QUE HA APRENDIDO EL EQUIPO CON LOS DATOS DEL PÚBLICO (aplícalo, es lo más importante; pero la duración NO se toca: 135-150 palabras, unos 60 s de episodio):"]
    partes += [f"- {x}" for x in d.get("lecciones", [])]
    if d.get("evitar"):
        partes += ["EVITA:"] + [f"- {x}" for x in d["evitar"]]
    if d.get("probar"):
        partes += ["PRUEBA:"] + [f"- {x}" for x in d["probar"]]
    if d.get("mejores"):
        partes += ["ARRANQUES QUE MÁS GUSTARON:"] + [f"- EP {m['ep']}: «{m['primera_frase']}»" for m in d["mejores"]]
    return "\n".join(partes)


if __name__ == "__main__":
    if "--ver" in sys.argv:
        print(para_el_guionista() or "aún no hay lecciones (hace falta un episodio con 24 h)")
    else:
        revisar(forzar="--forzar" in sys.argv)
