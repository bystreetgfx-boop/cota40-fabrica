"""PILOTO DIARIO DE COTA −40 — un episodio al día, solo, y cada día un poco mejor.

Lo lanza Windows cada día (tarea «Piloto COTA -40»). No necesita a Claude. En cada vuelta:
  1. Lee métricas y comentarios de las 3 plataformas (analista).
  2. Cuenta los votos del último episodio y elige la rama ganadora del árbol (guion\\arbol.json).
  3. Prepara el siguiente guion: insignia «EP n», sello «EL 63 % ABRISTEIS» con el % real,
     y el mejor comentario del público («El búnker te ha leído»).
  4. Lo monta (montar.py) respetando el máximo de 60 s.
  5. Espera a la mejor hora de publicación aprendida y publica (publicar.py).
  6. Aprende: guarda cómo le fue a cada episodio y ajusta hora, duración y ritmo de voz.
Si se acaban los guiones escritos, avisa por Telegram y no publica nada inventado.

  python piloto.py              → vuelta normal (la que hace la tarea diaria)
  python piloto.py --ya         → no espera a la hora buena: monta y publica ya
  python piloto.py --ensayo     → hace todo menos publicar (para probar)
  python piloto.py --estado     → enseña en qué episodio va y qué ha aprendido
"""
import datetime as dt
import json
import random
import re
import sys
import time
import traceback
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "analista"))
sys.path.insert(0, str(AQUI))
import analisis  # noqa: E402
import comun  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GUION = RAIZ / "guion"
ESTADO = RAIZ / "trabajo" / "piloto_estado.json"
APRENDE = RAIZ / "trabajo" / "aprendizaje.json"
HISTORIA = RAIZ / "trabajo" / "historia.json"
LOG = RAIZ / "logs" / "piloto.log"
HORAS = [13, 19, 21]            # horas candidatas de publicación (España)
VOTACION_MIN_HORAS = 19         # no se cierra una votación antes de este tiempo
MIN_VOTOS = 1                   # sin votos (o empate) decide la rama por defecto del árbol
PARAR_SIN_VOTOS = False         # 4 dic 2026, decisión del dueño: la historia NUNCA se para por falta de votos
PALABROTAS = re.compile(r"(puta|puto|mierda|joder|cabr[oó]n|gilipollas|subnormal|maric|negr[oa]t|polla|co[ñn]o|http|www\.|@\w+\.\w+)", re.I)


def log(*a):
    linea = f"{dt.datetime.now():%Y-%m-%d %H:%M} " + " ".join(str(x) for x in a)
    print(linea, flush=True)
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(linea + "\n")


def leer(ruta, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def escribir(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def clave_ep(n):
    return f"COTA -40 · EP {n} ·"          # con el punto final: «EP 2 ·» no casa con «EP 20 ·»


# ======================= VOTOS Y COMENTARIOS =======================
def asegurar_votacion(cfg, n, votos):
    nombre = f"EP {n}"
    cfg["votaciones"] = [v for v in cfg.get("votaciones", []) if v.get("nombre") != nombre]
    cfg["votaciones"].append({"nombre": nombre, "videos": [clave_ep(n), f"c40-ep{n}"],
                              "A": votos.get("A", []), "B": votos.get("B", [])})
    comun.guardar_config(cfg)


def recuento(db, cfg, n):
    analisis.clasificar_pendientes(db, cfg)
    r = analisis.resumen(db, dt.date.today().isoformat(), cfg)
    v = next((x for x in r["votaciones"] if x["nombre"] == f"EP {n}"), None)
    a, b = (v["A"], v["B"]) if v else (0, 0)
    try:  # 2 dic 2026: votos de Instagram contados a mano y mandados por ntfy («ig A 5 B 2»)
        import votos_ig
        votos_ig.actualizar(cfg)
        ia, ib = votos_ig.extra(n)
        if ia or ib:
            log(f"EP {n}: + votos de Instagram (a mano) A={ia} B={ib}")
        a, b = a + ia, b + ib
    except Exception as e:  # noqa: BLE001
        log(f"votos de Instagram: no se pudieron sumar ({e})")
    return a, b


PROPIOS = {"cota40oficial", "cota40", "waxbabosa", "pablozaragozaferrer", "shatterdaprice"}   # cuentas de la casa


def mejor_comentario(db, cfg, n):
    """El comentario con más «me gusta» del episodio (sin votos sueltos, insultos, enlaces ni textos larguísimos)."""
    ep = next((x for x in cfg["votaciones"] if x["nombre"] == f"EP {n}"), None)
    if not ep:
        return None
    tit = analisis.titulos(db)
    mejores = []
    for c in db.execute("SELECT * FROM comentarios WHERE categoria NOT IN ('voto', 'negativo', 'queja_ia') ORDER BY likes DESC"):
        if analisis.episodio_de(cfg, c["video_id"], tit.get((c["plataforma"], c["video_id"]), "")) is not ep:
            continue
        if (c["autor"] or "").lstrip("@").lower() in PROPIOS:   # 4 dic 2026: nunca citar al propio canal ni al dueño
            continue
        t = (c["texto"] or "").strip()
        if not (15 <= len(t) <= 140) or PALABROTAS.search(t) or "lo más votado decide" in t.lower():
            continue
        mejores.append((c["likes"] or 0, len(t), c))
    if not mejores:
        return None
    _, _, c = max(mejores, key=lambda x: (x[0], -abs(x[1] - 70)))
    autor = "@" + c["autor"].lstrip("@") if c["autor"] else "Alguien en los comentarios"
    texto = "".join(ch for ch in c["texto"] if ord(ch) < 0x2000)   # sin emojis: la letra del vídeo no los tiene
    return {"autor": autor[:30], "texto": " ".join(texto.split())}


def especial(arbol, ultimo, n, sin_votos=False):
    """Episodio de emergencia hecho solo con lo que ya existe: repaso de lo votado + la misma pregunta otra vez."""
    previo = leer(GUION / f"{ultimo['guion']}.json", {})
    planos = [p for p in previo.get("planos", []) if p.get("imagen") != "tarjetas"]
    tarjetas = next((p for p in previo.get("planos", []) if p.get("imagen") == "tarjetas"), None)
    historia = leer(HISTORIA, [])
    resumen = " ".join(" ".join((h.get("narracion") or "").replace("*", "").split()[:22]) for h in historia[-1:])
    resumen = " ".join(w for w in resumen.split() if not any(c.isdigit() for c in w))   # sin números para la voz
    resumen = resumen or "una alerta, una puerta y una decisión"
    textos = ["Esta noche el búnker no ha dejado salir a *nadie*.",
              f"Recuerda lo que pasó: {resumen}",
              "Lo que decidisteis sigue *pesando*. Y abajo, algo espera vuestra respuesta.",
              "La votación sigue *abierta*. Elegid bien: mañana no habrá vuelta atrás."]
    if False:   # 4 dic 2026: retirado. Decía «nadie ha votado» aunque hubiera votos; la historia ya no se para nunca
        textos = ["Nadie ha votado. Y el búnker no se mueve sin una *decisión*.",
                  f"Recuerda lo que pasó: {resumen}",
                  "Ahí abajo siguen esperando. Las luces parpadean. Nadie se atreve a *elegir* por vosotros.",
                  "Comenta A o B. Sin vuestros votos, esta historia se *detiene* aquí."]
    nuevos = []
    for k, (p, t) in enumerate(zip((planos * 4)[:4], textos)):
        q = {key: p[key] for key in ("imagen", "camara", "compone") if key in p}
        q.update({"id": f"s{k + 1}", "voces": [{"id": f"s{k + 1}", "tipo": "narrador", "texto": t}], "voz_en": 0.1, "pausa": 0.25})
        if k == 0:
            q["sonidos"] = [{"s": "golpe_metal", "en": 0.0, "vol": 0.8}]
        nuevos.append(q)
    if tarjetas:
        nuevos.append(tarjetas)
    id_e = f"especial_ep{n:02d}"
    g = {"_ayuda": "Episodio especial automático (no había guion).", "serie": previo.get("serie", "COTA −40"),
         "miniserie": previo.get("miniserie", ""), "parte": previo.get("parte", "especial"),
         "duracion_max": 60, "gancho": "Especial: la votación sigue abierta",
         "titulo": (f"COTA -40 · EP {n} · Nadie ha votado: la historia se ha parado" if False
                    else "COTA -40 · Especial: la votación sigue abierta"), "votos": previo.get("votos", {}),
         "publicacion": {"texto": (previo.get("publicacion", {}).get("texto", "") +
                                   "\n\n⚠️ Especial: repetimos la votación. Comenta A o B 👇"),
                         "comentario_fijado": "🗳️ Votación abierta otra vez. ¿A o B?"},
         "portada": {"plano": "s1", "texto": "VOTACIÓN ABIERTA"}, "planos": nuevos}
    escribir(GUION / f"{id_e}.json", g)
    arbol["episodios"][id_e] = dict(arbol["episodios"].get(ultimo["guion"], {}), escrito_por="especial")
    escribir(GUION / "arbol.json", arbol)
    return id_e


def opcion_ganadora(ultimo, gana):
    historia = leer(HISTORIA, [])
    h = next((x for x in reversed(historia) if x["ep"] == ultimo["ep"]), {})
    return (h.get("opciones") or {}).get(gana) or f"la opción {gana}"


def teorias(db, cfg, n, cuantas=5):
    """Las teorías del público con más «me gusta» (sin insultos ni enlaces), para inspirar al escritor."""
    ep = next((x for x in cfg["votaciones"] if x["nombre"] == f"EP {n}"), None)
    if not ep:
        return []
    tit = analisis.titulos(db)
    out = []
    for c in db.execute("SELECT * FROM comentarios WHERE categoria IN ('teoria', 'peticion', 'otro') ORDER BY likes DESC"):
        if analisis.episodio_de(cfg, c["video_id"], tit.get((c["plataforma"], c["video_id"]), "")) is ep:
            t = (c["texto"] or "").strip()
            if 12 <= len(t) <= 200 and not PALABROTAS.search(t):
                out.append(t)
        if len(out) >= cuantas:
            break
    return out


# ======================= APRENDIZAJE =======================
def aprender(db, estado):
    """Apunta cómo le fue a cada episodio publicado (vistas, retención, comentarios, votos) y decide ajustes."""
    ap = leer(APRENDE, {"episodios": {}, "ajustes": {"duracion_max": 60, "velocidad_voz": 1.0}})
    for h in estado.get("historial", []):
        n = h["ep"]
        filas = db.execute("SELECT plataforma, MAX(vistas) v, MAX(comentarios) c, MAX(retencion) r FROM metricas "
                           "WHERE titulo LIKE ? GROUP BY plataforma", (f"%{clave_ep(n)}%",)).fetchall()
        if not filas:
            continue
        ap["episodios"][str(n)] = {
            "hora": h.get("hora"), "duracion": h.get("duracion"), "guion": h["guion"],
            "vistas": sum(f["v"] or 0 for f in filas), "comentarios": sum(f["c"] or 0 for f in filas),
            "retencion": max((f["r"] for f in filas if f["r"] is not None), default=None),
            "votos": h.get("votos_recibidos"),
        }
    eps = list(ap["episodios"].values())
    ret = [e["retencion"] for e in eps[-5:] if e.get("retencion") is not None]
    aj = ap["ajustes"]
    if ret:
        media = sum(ret) / len(ret)
        aj["duracion_max"], aj["velocidad_voz"] = 60, 1.0   # siempre el minuto entero (lo pide el dueño)
        aj["retencion_media"] = round(media, 1)
    escribir(APRENDE, ap)
    return ap


def elegir_hora(ap):
    """Prueba las 3 horas al principio; luego usa la que más vistas da, explorando 1 de cada 5 días."""
    por_hora = {h: [e["vistas"] for e in ap["episodios"].values() if e.get("hora") == h] for h in HORAS}
    sin_probar = [h for h in HORAS if len(por_hora[h]) < 2]
    if sin_probar:
        return sin_probar[0]
    if random.random() < 0.2:
        return random.choice(HORAS)
    return max(HORAS, key=lambda h: sum(por_hora[h]) / len(por_hora[h]))


# ======================= PREPARAR EL EPISODIO =======================
def preparar(arbol, id_guion, n, sello, eco, camino, ap):
    g = leer(GUION / f"{id_guion}.json", None)
    if g is None:
        return None
    if camino and g.get("aperturas"):                     # la parte 3 cambia su arranque según el camino
        g["planos"] = [g["aperturas"][camino]] + g["planos"]
    g.pop("aperturas", None)
    g["insignia"] = f"EP {n}"
    g["titulo"] = f"{clave_ep(n)} {g.get('gancho', g.get('titulo', ''))}".strip()
    g["duracion_max"] = 60                              # el episodio dura su minuto; la promo de PayPal va después
    g["velocidad_voz"] = ap["ajustes"].get("velocidad_voz", g.get("velocidad_voz", 1.0))
    if sello:
        g["sello"] = sello
    if eco:
        g["eco"] = eco
    llamada_a_votar(g, n)
    destino = RAIZ / "trabajo" / "auto" / f"ep{n:02d}_{id_guion}.json"
    escribir(destino, g)
    return destino


def llamada_a_votar(g, n):
    """Sin votos la historia no sigue: se pide de forma clara al final del vídeo (voz + tarjetas) y arriba del texto.
    La frase se elige entre varias según cuál consigue más votos (mejora.py)."""
    import mejora
    clave = g.get("cta") if g.get("cta") in mejora.CTAS else mejora.elegir_cta()
    c = mejora.CTAS[clave]
    g["cta"] = clave
    for p in g.get("planos", []):
        if p.get("tarjetas"):
            p["tarjetas"]["pie"] = c["pie"].format(s=n + 1)
            if not any(v.get("id") == "cta" for v in p.get("voces", [])):
                p.setdefault("voces", []).append({"id": "cta", "tipo": "narrador", "texto": c["voz"]})
            p["pausa"] = max(p.get("pausa", 0.3), 1.2)
    pub = g.setdefault("publicacion", {})
    texto = pub.get("texto", "")
    linea = c["texto"].format(s=n + 1)
    if linea not in texto:
        primera, _, resto = texto.partition(chr(10))
        pub["texto"] = chr(10).join(x for x in (primera, linea, resto) if x).strip()
    # 8 dic 2026: EP 5-8 con 0 votos; el comentario fijado era una pregunta suelta («¿Confías en Dani? 👀») sin A ni B.
    # En el móvil es lo único que se lee: siempre lleva las dos opciones y cómo votar.
    gancho = (pub.get("comentario_fijado") or "").replace("🗳️", "").strip()
    opciones = next((l.strip() for l in pub.get("texto", "").split(chr(10)) if l.strip().startswith("A =") and "B =" in l), "")
    pub["comentario_fijado"] = chr(10).join(x for x in (
        f"🗳️ {gancho}" if gancho else "🗳️ ¿A o B?",
        opciones,
        f"👇 Responde aquí con A o B. Lo más votado decide el EP {n + 1}.") if x)


def montar_seguro(ruta):
    import montar
    try:
        return montar.montar(str(ruta))
    except SystemExit as e:
        g = leer(ruta, {})
        if "dura" in str(e) and g.get("eco"):              # no cabe con el comentario: se monta sin él
            log("  no cabe con el comentario destacado; lo monto sin él")
            g.pop("eco")
            escribir(ruta, g)
            return montar.montar(str(ruta))
        raise


# ======================= VUELTA DIARIA =======================
def vuelta(ya=False, ensayo=False, escribir_ia=False):
    import analista
    import publicar
    cfg = comun.cargar_config()
    arbol = leer(GUION / "arbol.json", None)
    estado = leer(ESTADO, {"historial": []})
    log("=== vuelta del piloto ===")
    if not cfg.get("publicar", {}).get("activo") and not ensayo:
        log("piloto apagado (config.json → publicar → activo: false). Enciéndelo cuando las cuentas estén listas.")
        return
    if estado.get("pendiente") and not ensayo:
        p = estado["pendiente"]
        log(f"EP {p['ep']} montado y esperando TU aprobación: python piloto.py --aprobar  (o --descartar)")
        publicar.telegram(cfg, f"⏸️ COTA −40: el EP {p['ep']} sigue esperando tu aprobación. No se publica nada hasta que digas.")
        return

    # una sola vuelta a la vez: si otra sigue montando o esperando la hora, esta no hace nada (evita publicar dos veces)
    cerrojo = RAIZ / "trabajo" / "piloto_en_marcha.lock"
    if cerrojo.exists():
        try:
            pid = int(cerrojo.read_text().strip())
            from montar import proceso_vivo
            if proceso_vivo(pid):
                log(f"ya hay otra vuelta del piloto en marcha (PID {pid}); esta no hace nada")
                return
        except ValueError:
            pass
    cerrojo.write_text(str(__import__("os").getpid()))
    import atexit
    atexit.register(lambda: cerrojo.unlink(missing_ok=True))

    limpiar_publicados(estado)                            # libera espacio de lo ya publicado
    analista.ejecutar()                                   # métricas y comentarios al día
    db = comun.abrir_db()
    ap = aprender(db, estado)
    try:                                                  # cada día: analiza los vídeos con +24 h y saca lecciones
        import mejora
        mejora.revisar()
    except Exception as e:
        log(f"mejora: no se pudo revisar ({e})")

    ultimo = estado["historial"][-1] if estado["historial"] else None
    hoy = dt.date.today().isoformat()
    # con hora fija de madrugada (00:35) el episodio de "hoy" se publicó esta misma madrugada: lo que cuenta son las horas
    if ultimo and not ensayo and (dt.datetime.now() - dt.datetime.fromisoformat(ultimo["fecha"])).total_seconds() < 12 * 3600:
        log("hoy ya se publicó un episodio; nada que hacer")
        return
    sello = eco = camino = None
    if not ultimo:
        siguiente, n = arbol["inicio"], 1
    else:
        horas = (dt.datetime.now() - dt.datetime.fromisoformat(ultimo["fecha"])).total_seconds() / 3600
        if horas < VOTACION_MIN_HORAS and not ya:
            log(f"la votación del EP {ultimo['ep']} lleva {horas:.0f} h abierta; espero a mañana")
            return
        nodo = arbol["episodios"][ultimo["guion"]]
        a, b = recuento(db, cfg, ultimo["ep"])
        if str(ultimo["guion"]).startswith("especial_"):   # el especial repite la votación: suman los dos episodios
            previo = next((h for h in reversed(estado["historial"][:-1])), None)
            if previo:
                a2, b2 = recuento(db, cfg, previo["ep"])
                a, b = a + a2, b + b2
        total = a + b
        minimo = int(cfg.get("publicar", {}).get("votos_minimos", MIN_VOTOS))
        ciegos = [x for x in analista.FALLOS if x in ("YouTube", "Instagram", "Facebook")]
        if total < minimo and ciegos:
            log(f"EP {ultimo['ep']}: {total} votos, pero hoy no se pudo leer {', '.join(ciegos)}: no se para; decide el búnker")
        if PARAR_SIN_VOTOS and total < minimo and not ciegos and not str(ultimo["guion"]).startswith("especial_") and not ensayo:
            # SIN VOTOS NO HAY HISTORIA: hoy no se avanza; especial que lo dice claro y repite la misma pregunta
            log(f"EP {ultimo['ep']}: solo {total} votos (mínimo {minimo}) → la historia se para y se repite la votación")
            n = ultimo["ep"] + 1
            ruta = preparar(arbol, especial(arbol, ultimo, n, sin_votos=True), n, None, None, None, ap)
            g = leer(ruta, {})
            asegurar_votacion(cfg, n, g.get("votos", {}))
            video = montar_seguro(ruta)
            escribir(video.parent / "episodio.json", {"video": video.name, "titulo": g["titulo"], "comentario": g.get("publicacion", {}).get("comentario_fijado", ""),
                                                      "texto": g.get("publicacion", {}).get("texto", "")})
            pend = {"ep": n, "guion": f"especial_ep{n:02d}", "ruta_guion": str(ruta), "video": str(video),
                    "hora": elegir_hora(ap), "sello": None, "eco": None, "cta": g.get("cta"),
                    "montado": dt.datetime.now().isoformat(timespec="minutes")}
            esperar_hora(cfg, ya, pend["hora"])
            publicar_y_registrar(cfg, estado, pend)
            return
        if total >= minimo and a != b:
            gana = "A" if a > b else "B"
        else:
            gana = nodo.get("defecto", "A") if total < minimo else random.choice("AB")
        ultimo["votos_recibidos"] = {"A": a, "B": b}
        pct = round(100 * (a if gana == "A" else b) / total) if total else None
        if pct:
            sello = f"EL {pct} %\n{nodo['sello'][gana]}"
        siguiente = nodo["siguiente"][gana]
        historia = leer(HISTORIA, [])
        if historia and historia[-1]["ep"] == ultimo["ep"]:
            historia[-1]["eligieron"] = f"{gana} ({(historia[-1].get('opciones') or {}).get(gana, '')}) con {a} votos A y {b} votos B"
            escribir(HISTORIA, historia)
        camino = (nodo.get("camino") or {}).get(gana)
        n = ultimo["ep"] + 1
        eco = mejor_comentario(db, cfg, ultimo["ep"])
        log(f"EP {ultimo['ep']}: A={a} B={b} → gana {gana} → {siguiente}" + (f" (camino {camino})" if camino else ""))

    if siguiente and not (GUION / f"{siguiente}.json").exists() and not (escribir_ia or cfg.get("escritor", {}).get("automatico")):
        # sin tu permiso la IA no escribe nada: te avisa y se para
        eleccion = opcion_ganadora(ultimo, gana) if ultimo else "empieza la historia"
        aviso = (f"✍️ COTA −40: no hay guion escrito para el EP {n} (el público eligió: {eleccion}). "
                 f"Escríbelo tú en guion\\{siguiente}.json o pide a la IA local que lo escriba: python piloto.py --escribir")
        log(aviso)
        publicar.telegram(cfg, aviso)
        return
    if siguiente and not (GUION / f"{siguiente}.json").exists():
        # lo escribe la IA local con lo que ha elegido el público (solo porque se lo has pedido con --escribir)
        import escritor
        eleccion = opcion_ganadora(ultimo, gana) if ultimo else "empieza la historia"
        log(f"no hay guion para «{siguiente}»: lo escribe la IA local (el público eligió: {eleccion})")
        ruta_g = None
        try:                                          # 1.º la nube gratis (Gemini), 2.º la IA local (Ollama)
            import guionista_nube
            ruta_g = guionista_nube.escribir(siguiente, n, eleccion)
        except Exception as e:
            log(f"guionista en la nube no disponible: {e}")
        if not ruta_g:
            ruta_g = escritor.escribir(cfg, siguiente, n, eleccion, teorias(db, cfg, ultimo["ep"]) if ultimo else [])
        if ruta_g:
            nuevo = leer(ruta_g, {})
            arbol["episodios"][siguiente] = {"siguiente": {"A": f"auto_ep{n + 1:02d}", "B": f"auto_ep{n + 1:02d}"},
                                             "sello": nuevo.get("sellos", {"A": "ELEGISTEIS A", "B": "ELEGISTEIS B"}),
                                             "defecto": "A", "escrito_por": "ia_local"}
            escribir(GUION / "arbol.json", arbol)
            publicar.telegram(cfg, f"✍️ COTA −40: la IA local ha escrito el EP {n} («{nuevo.get('gancho', '')}»). "
                                   f"Lo monto y te lo mando para que lo apruebes.")
    if (not siguiente or not (GUION / f"{siguiente}.json").exists()) and ultimo:
        # ÚLTIMO RECURSO (nunca se queda un día sin episodio): «especial» que repasa lo decidido y repite la
        # votación; el árbol vuelve a apuntar al guion que faltaba, así que mañana se intenta escribir otra vez
        log(f"no hay guion para «{siguiente}»: monto un episodio ESPECIAL y repito la votación")
        siguiente = especial(arbol, ultimo, n)
        camino = None
    if not siguiente or not (GUION / f"{siguiente}.json").exists():
        aviso = f"☢️ COTA −40: no hay guion para «{siguiente}». El piloto se para."
        log(aviso)
        publicar.telegram(cfg, aviso)
        escribir(ESTADO, estado)
        return

    ruta = preparar(arbol, siguiente, n, sello, eco, camino, ap)
    g = leer(ruta, {})
    asegurar_votacion(cfg, n, g.get("votos", {}))
    log(f"montando EP {n} ({siguiente})…")
    video = montar_seguro(ruta)
    carpeta = video.parent
    escribir(carpeta / "episodio.json", {"video": video.name, "titulo": g["titulo"], "comentario": g.get("publicacion", {}).get("comentario_fijado", ""),
                                         "texto": g.get("publicacion", {}).get("texto", "")})

    hora = elegir_hora(ap)
    if ensayo:
        log(f"ENSAYO: EP {n} montado en {video}; no se publica")
        return
    pend = {"ep": n, "guion": siguiente, "ruta_guion": str(ruta), "video": str(video), "hora": hora,
            "sello": sello, "eco": eco, "cta": g.get("cta"), "montado": dt.datetime.now().isoformat(timespec="minutes")}
    if cfg.get("publicar", {}).get("aprobacion", True):
        # NADA se publica sin tu OK: se queda pendiente y te llega al móvil para revisarlo
        estado["pendiente"] = pend
        escribir(ESTADO, estado)
        movil = publicar.kit_manual(carpeta, video, g["titulo"], g.get("publicacion", {}).get("texto", ""), ["revisión"])
        publicar.telegram(cfg, f"👀 COTA −40 · EP {n} montado y esperando tu OK.\n{g['titulo']}\n\n"
                               f"Para publicarlo: python piloto.py --aprobar\nPara tirarlo: python piloto.py --descartar", movil)
        log(f"EP {n} montado en {video}. Esperando aprobación (--aprobar / --descartar)")
        return
    esperar_hora(cfg, ya, hora)
    publicar_y_registrar(cfg, estado, pend)


def esperar_hora(cfg, ya, hora=None):
    """Espera a la hora de publicar (hora fija del dueño, o la mejor hora aprendida)."""
    fija = cfg.get("publicar", {}).get("hora_fija")       # p. ej. "00:35": el dueño quiere siempre la misma hora
    if fija and "--ahora" not in sys.argv:
        hh, mm = (int(x) for x in fija.split(":"))
        momento = dt.datetime.combine(dt.date.today(), dt.time(hh, mm))
        tarde = (dt.datetime.now() - momento).total_seconds()
        if tarde > 6 * 3600:                              # la hora de hoy pasó hace mucho: toca la de mañana
            momento += dt.timedelta(days=1)
        elif tarde > 0:                                   # GitHub se retrasó: se publica ya, no 24 h después
            log(f"voy {int(tarde // 60)} min tarde sobre las {fija}: publico ya")
            return
        espera = (momento - dt.datetime.now()).total_seconds()
        if espera > 0:
            log(f"listo; espero a las {fija} para publicar")
            time.sleep(espera)
    elif not ya and hora is not None:
        espera = (dt.datetime.combine(dt.date.today(), dt.time(hora)) - dt.datetime.now()).total_seconds()
        if espera > 0:
            log(f"listo; espero a las {hora}:00 para publicar")
            time.sleep(espera)


def publicar_y_registrar(cfg, estado, pend):
    import publicar
    import subprocess
    video = Path(pend["video"])
    g = leer(Path(pend["ruta_guion"]), {})
    n = pend["ep"]
    ids, a_mano, errores = publicar.publicar(video.parent)
    try:                                              # en la nube: guarda el vídeo para la temporada
        import almacen
        almacen.guardar(video)
    except Exception as e:
        log(f"no se pudo guardar el vídeo en el almacén: {e}")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                               capture_output=True, text=True).stdout or 0)
    tj = next((p["tarjetas"] for p in g["planos"] if p.get("tarjetas")), {})
    narracion = " ".join(v["texto"] for p in g["planos"] for v in p.get("voces", []) if not p.get("tarjetas"))
    historia = leer(HISTORIA, [])
    historia.append({"ep": n, "guion": pend["guion"], "resumen": g.get("resumen", ""), "narracion": narracion.replace("*", ""),
                     "opciones": {"A": tj.get("A"), "B": tj.get("B")}})
    escribir(HISTORIA, historia)
    estado["historial"].append({"ep": n, "guion": pend["guion"], "fecha": dt.datetime.now().isoformat(timespec="minutes"),
                                "hora": dt.datetime.now().hour, "duracion": round(dur, 1), "ids": ids, "a_mano": a_mano,
                                "sello": pend.get("sello"), "eco": pend.get("eco"), "cta": pend.get("cta"),
                                "ruta_guion": pend.get("ruta_guion")})
    estado.pop("pendiente", None)
    escribir(ESTADO, estado)
    log(f"EP {n} publicado · auto: {list(ids)} · a mano: {a_mano}" + (f" · errores: {errores}" if errores else ""))
    # cada 15 episodios: la temporada entera como vídeo largo en YouTube
    import temporada
    if n % temporada.EPISODIOS_POR_TEMPORADA == 0:
        tp = n // temporada.EPISODIOS_POR_TEMPORADA
        try:
            log(f"temporada {tp}: montando el vídeo largo…")
            final, texto = temporada.montar_temporada(tp)
            temporada.subir(tp, final, texto)
            log(f"temporada {tp} subida a YouTube")
        except Exception as e:
            log(f"temporada {tp}: ERROR {e} (se puede repetir con: python motor\\temporada.py {tp})")


def limpiar_publicados(estado, dias=3):
    """Libera espacio: borra los vídeos y temporales de episodios YA PUBLICADOS hace más de `dias` días.
    Solo toca episodios que están en el historial (publicados de verdad); guarda guion, subtítulos y portada."""
    libre = 0
    for h in estado.get("historial", []):
        if (dt.datetime.now() - dt.datetime.fromisoformat(h["fecha"])).days < dias or h.get("limpio") == "todo":
            continue
        nombre = f"ep{h['ep']:02d}_{h['guion']}"
        guardar_para_temporada = not h.get("en_temporada")      # el vídeo final se queda hasta montar la temporada
        for carpeta in (RAIZ / "salida" / nombre, RAIZ / "trabajo" / nombre):
            if not carpeta.is_dir() or RAIZ not in carpeta.resolve().parents:
                continue
            for f in list(carpeta.rglob("*")):
                if guardar_para_temporada and f.name == f"{nombre}.mp4":
                    continue
                if f.is_file() and f.suffix.lower() in (".mp4", ".wav", ".png", ".mov"):
                    libre += f.stat().st_size
                    f.unlink()
        h["limpio"] = "parcial" if guardar_para_temporada else "todo"
    if libre:
        escribir(ESTADO, estado)
        log(f"limpieza: borrados {libre / 1e6:.0f} MB de vídeos ya publicados")
    return libre


def aprobar():
    cfg, estado = comun.cargar_config(), leer(ESTADO, {"historial": []})
    if not estado.get("pendiente"):
        print("No hay ningún episodio esperando aprobación.")
        return
    log(f"APROBADO por ti: EP {estado['pendiente']['ep']}")
    publicar_y_registrar(cfg, estado, estado["pendiente"])


def descartar():
    estado = leer(ESTADO, {"historial": []})
    p = estado.pop("pendiente", None)
    escribir(ESTADO, estado)
    print(f"Descartado el EP {p['ep']} (no se ha publicado). La próxima vuelta lo vuelve a montar." if p else "No había nada pendiente.")


def ver_estado():
    estado, ap = leer(ESTADO, {"historial": []}), leer(APRENDE, {"episodios": {}, "ajustes": {}})
    print(f"Episodios publicados: {len(estado['historial'])}")
    for h in estado["historial"][-10:]:
        print(f"  EP {h['ep']:>2} · {h['guion']:<12} · {h['fecha']} · votos que recibió: {h.get('votos_recibidos')}")
    print("Ajustes aprendidos:", ap.get("ajustes"))


if __name__ == "__main__":
    if "--estado" in sys.argv:
        ver_estado()
    elif "--aprobar" in sys.argv:
        aprobar()
    elif "--descartar" in sys.argv:
        descartar()
    else:
        try:
            vuelta(ya="--ya" in sys.argv, ensayo="--ensayo" in sys.argv, escribir_ia="--escribir" in sys.argv)
        except Exception:
            log("ERROR\n" + traceback.format_exc())
            try:
                import publicar
                publicar.telegram(comun.cargar_config(), "☢️ COTA −40: el piloto ha fallado hoy. Mira logs\\piloto.log")
            except Exception:
                pass
            raise
