"""Conclusiones del día. Primero intenta con la IA local (Ollama, en tu PC, gratis y sin depender de nadie).
Si no está disponible, las saca por reglas a partir de los números y las alertas."""
from comun import ErrorAPI, pedir, rellenado
from analisis import NOMBRE_CAT


def datos_en_texto(r):
    """Resumen compacto de los números para dárselo a la IA (y para el aviso de Telegram)."""
    l = [f"Fecha: {r['hoy']}"]
    for plat, d in r["plataformas"].items():
        seg = d["seguidores"]
        dif = f" ({seg - d['seguidores_antes']:+d})" if seg is not None and d["seguidores_antes"] is not None else ""
        l.append(f"{plat}: {seg if seg is not None else '?'} seguidores{dif}, {d['videos']} vídeos, {d['vistas']:,} vistas"
                 + (f", +{d['delta']:,} desde la última lectura" if d["delta"] else ""))
    l.append("Vídeos (vistas | +hoy | retención | interacción):")
    for v in r["videos"][:15]:
        l.append(f"- [{v['plataforma']}] {v['titulo'][:60]} | {v['vistas'] or 0} | "
                 f"{'+' + str(v['delta']) if v['delta'] is not None else '-'} | "
                 f"{str(v['retencion']) + '%' if v['retencion'] is not None else '-'} | "
                 f"{str(v['engagement']) + '%' if v['engagement'] is not None else '-'}")
    for vt in r["votaciones"]:
        l.append(f"Votación {vt['nombre']}: A={vt['A']} B={vt['B']} (hoy {vt['hoy']} votos nuevos)")
    if r["categorias"]:
        l.append("Comentarios nuevos por tipo: " + ", ".join(f"{NOMBRE_CAT.get(k, k)}={n}" for k, n in r["categorias"].items()))
    if r["palabras"]:
        l.append("Palabras más repetidas (7 días): " + ", ".join(f"{p}({n})" for p, n in r["palabras"][:12]))
    muestra = [c for c in r["nuevos"] if c["categoria"] != "voto"][:25]
    if muestra:
        l.append("Comentarios nuevos (muestra):")
        l += [f"- [{c['plataforma']}] {c['texto'][:160]}" for c in muestra]
    if r["alertas"]:
        l.append("Alertas: " + " | ".join(t for _, t in r["alertas"]))
    return "\n".join(l)


PROMPT = """Eres el analista de una serie de terror post-apocalíptico hecha con IA (un búnker tras una explosión nuclear) que se publica en YouTube, Instagram y TikTok. Al final de cada episodio la audiencia vota A o B en comentarios.
Con los datos de hoy, escribe en español, sin rodeos y sin inventar cifras:
1. Qué ha pasado hoy (2-3 frases).
2. Qué está funcionando y por qué crees que funciona.
3. Qué falla o preocupa (si lo hay).
4. Qué piensa y pide la audiencia según sus comentarios.
5. Tres acciones concretas para el próximo episodio o publicación.
Si hay pocos datos, dilo y no saques conclusiones fuertes.

DATOS:
{datos}"""


def concluir(r, cfg):
    texto = datos_en_texto(r)
    ia = cfg.get("ia_local", {})
    if rellenado(ia.get("url")) and rellenado(ia.get("modelo")):
        try:
            res = pedir(ia["url"].rstrip("/") + "/api/generate", "POST", intentos=1, espera=1800, json_body={
                "model": ia["modelo"], "prompt": PROMPT.format(datos=texto), "stream": False,
                "options": {"temperature": 0.3, "num_ctx": 8192, "num_gpu": 0}})
            if res.get("response", "").strip():
                return res["response"].strip(), f"IA local ({ia['modelo']})"
        except ErrorAPI:
            pass
    return por_reglas(r), "reglas (instala Ollama para conclusiones con IA)"


def por_reglas(r):
    l = []
    plats = r["plataformas"]
    if not r["videos"] and not r["nuevos"]:
        return "Todavía no hay datos. En cuanto subas el primer episodio y conectes las cuentas (o rellenes la entrada manual), aquí saldrán las conclusiones."
    if plats:
        mejor = max(plats.items(), key=lambda x: x[1]["delta"] or 0)
        if mejor[1]["delta"]:
            l.append(f"La plataforma que más crece hoy es {mejor[0]} (+{mejor[1]['delta']:,} vistas).")
    con_delta = [v for v in r["videos"] if v["delta"]]
    if con_delta:
        top = max(con_delta, key=lambda v: v["delta"])
        l.append(f"El vídeo que más tira hoy: «{top['titulo'][:60]}» en {top['plataforma']} (+{top['delta']:,}).")
    con_ret = [v for v in r["videos"] if v["retencion"] is not None]
    if len(con_ret) >= 2:
        a, b = max(con_ret, key=lambda v: v["retencion"]), min(con_ret, key=lambda v: v["retencion"])
        l.append(f"Mejor retención: «{a['titulo'][:45]}» ({a['retencion']:.0f}%). Peor: «{b['titulo'][:45]}» ({b['retencion']:.0f}%). "
                 "Compara cómo empiezan los dos.")
    con_eng = [v for v in r["videos"] if v["engagement"] is not None and (v["vistas"] or 0) >= 100]
    if con_eng:
        e = max(con_eng, key=lambda v: v["engagement"])
        l.append(f"El que más hace hablar: «{e['titulo'][:50]}» ({e['engagement']}% de interacción por vista).")
    for vt in r["votaciones"]:
        if vt["total"]:
            g = "A" if vt["A"] > vt["B"] else "B" if vt["B"] > vt["A"] else "empate"
            l.append(f"{vt['nombre']}: gana {g} ({vt['A']} A / {vt['B']} B)." if g != "empate" else f"{vt['nombre']}: empate a {vt['A']}.")
    c = r["categorias"]
    if c:
        l.append("Comentarios de hoy: " + ", ".join(f"{NOMBRE_CAT.get(k, k).lower()} {n}" for k, n in sorted(c.items(), key=lambda x: -x[1])) + ".")
    if r["palabras"]:
        l.append("Lo que más se repite en los comentarios: " + ", ".join(p for p, _ in r["palabras"][:8]) + ".")
    acciones = []
    if c.get("queja_ia"):
        acciones.append("Esconde lo que delata la IA: menos caras de cerca y menos manos, más contraluz y planos de objetos.")
    if c.get("teoria"):
        acciones.append("Hay gente teorizando: responde a la mejor teoría fijando el comentario y mete una pista nueva en el próximo episodio.")
    if c.get("peticion"):
        acciones.append("Piden más: adelanta la siguiente publicación o saca un clip corto de avance.")
    if any(vt["total"] and vt["total"] < 10 for vt in r["votaciones"]):
        acciones.append("Pocos votos: pon la pregunta A/B en pantalla los 3 últimos segundos y en el comentario fijado.")
    if con_ret and min(v["retencion"] for v in con_ret) < 40:
        acciones.append("Retención baja en algún vídeo: empieza por el momento más tenso y quita la presentación.")
    if acciones:
        l.append("Acciones: " + " ".join(f"({i}) {a}" for i, a in enumerate(acciones[:3], 1)))
    return "\n".join(l)
