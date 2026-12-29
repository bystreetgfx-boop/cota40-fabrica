"""ESCRITOR LOCAL de COTA −40: escribe el siguiente episodio con una IA que corre en este PC (Ollama), gratis.

Lo llama el piloto cuando se acaban los guiones escritos a mano. Escribe SOLO la rama que ha ganado la votación
(ya se sabe qué eligió la gente), con lo que se ha contado hasta ahora, las teorías del público y las reglas de la serie.
La IA solo puede usar escenas, voces y sonidos que el motor ya sabe dibujar y sintetizar (CATALOGO).
Cada guion se comprueba (escenas válidas, longitud, opciones A/B…) y, si falla, se le pide que lo corrija (3 intentos).

  python escritor.py prueba     → escribe un episodio de prueba en trabajo\\escritor_prueba.json (no toca el árbol)
"""
import json
import re
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "analista"))
from comun import ErrorAPI, cargar_config, pedir  # noqa: E402
sys.path.insert(0, str(AQUI))
import compositor  # noqa: E402

GUION = RAIZ / "guion"
HISTORIA = RAIZ / "trabajo" / "historia.json"

# escena → (qué se ve, centro para acercar la cámara, recorte para miniatura de tarjeta, sonido de ambiente, extras)
CATALOGO = {
    "movil_mesilla": ("el móvil brillando en verde en la mesilla de noche", (0.36, 0.53), (100, 700, 900, 1400), None, {}),
    "balcon_calle": ("la calle del pueblo de noche vista desde un balcón, cae ceniza", (0.5, 0.5), (140, 500, 940, 1200), "viento", {"ceniza": True}),
    "puerta_ayuntamiento": ("la puerta del refugio en el muro de piedra del ayuntamiento, rendija de luz verde", (0.42, 0.62), (100, 800, 900, 1500), "viento", {"ceniza": True}),
    "pasillo": ("el pasillo de hormigón del refugio con fluorescentes", (0.5, 0.46), (140, 600, 940, 1300), None, {"parpadeo": "pasillo_apagado"}),
    "radiocasete": ("el radiocasete de 1986 que dicta las normas (para la voz «cinta»)", (0.5, 0.47), (100, 600, 980, 1200), "siseo", {}),
    "tres_siluetas": ("la sala común con literas: Lucía, Ramiro y Nerea a contraluz", (0.5, 0.55), (140, 600, 940, 1500), None, {}),
    "puerta_dentro": ("la puerta de acero vista desde dentro, reloj en la pared", (0.4, 0.55), (140, 500, 940, 1300), None, {}),
    "puerta_pies": ("la puerta de acero con la sombra de unos pies al otro lado", (0.4, 0.8), (140, 1350, 940, 1750), None, {}),
    "dibujo_nerea": ("dibujo infantil de Nerea: una puerta y una figura altísima detrás", (0.57, 0.36), (200, 300, 1000, 1100), None, {}),
    "mano_volante": ("tu mano agarrando el volante de la puerta", (0.62, 0.52), (300, 600, 1080, 1400), "volante", {}),
    "puerta_abierta": ("la puerta abierta con una silueta en el umbral y luz verde fuera", (0.51, 0.45), (140, 300, 940, 1000), None, {}),
    "geiger": ("un contador Geiger en la mano, la aguja en reposo", (0.46, 0.46), (140, 500, 940, 1200), "geiger", {}),
    "geiger_loco": ("el contador Geiger disparado, esfera verde", (0.46, 0.46), (140, 500, 940, 1200), "geiger_loco", {}),
    "dani_litera": ("alguien sentado de espaldas en una litera a oscuras", (0.43, 0.58), (200, 700, 1000, 1500), "susurro", {}),
    "bidones": ("el almacén de agua: bidones, uno tumbado y un charco verde", (0.52, 0.8), (140, 1100, 940, 1800), None, {}),
    "palanca": ("Ramiro con una palanca en alto y Lucía en medio", (0.45, 0.5), (140, 400, 940, 1300), None, {}),
    "espalda_puerta": ("tú, sentado de espaldas contra la puerta", (0.5, 0.62), (140, 900, 940, 1700), None, {}),
    "telefono": ("el teléfono verde de baquelita en la pared", (0.52, 0.4), (140, 300, 940, 1100), "timbre", {}),
    "telefono_colgando": ("el auricular del teléfono colgando del cable", (0.3, 0.85), (0, 1200, 800, 1900), "siseo", {}),
    "dibujo_plano": ("dibujo de Nerea: el refugio visto desde arriba y un túnel verde", (0.5, 0.78), (0, 1100, 800, 1800), None, {}),
    "rejilla": ("la rejilla de ventilación del techo de la que cae ceniza", (0.52, 0.3), (140, 100, 940, 800), "aranazo", {"ceniza": True}),
    "sala_filtros": ("la sala de filtros: ventilador gigante y la trampilla COTA −40 en el suelo", (0.5, 0.78), (140, 1200, 940, 1800), None, {}),
    "tunel": ("un túnel de hormigón con huellas descalzas a la luz de la linterna", (0.5, 0.7), (140, 700, 940, 1400), None, {}),
    "cuaderno_1986": ("el cuaderno de obra de 1986 de Ramiro con el dibujo del pozo", (0.71, 0.6), (550, 400, 1050, 1500), None, {}),
    "dibujo_trampilla": ("dibujo de Nerea: una trampilla de la que salen brazos y dos ojos verdes", (0.5, 0.65), (140, 900, 940, 1650), None, {}),
}
VOCES = {"narrador": "el narrador (te habla de tú)", "cinta": "la cinta de 1986 (normas)", "ramiro": "Ramiro, viejo y grave",
         "nerea": "Nerea, niña (habla muy poco, frases de 2-4 palabras)", "dani": "Dani tras una puerta", "linea": "voz por teléfono"}
MAX_PALABRAS = 150                # casi 60 s de voz; la promo de PayPal va después

REGLAS = """Eres el guionista de COTA −40, una serie de terror interactiva en vídeos verticales de menos de 60 segundos.
MUNDO: un refugio antinuclear de 1986 bajo el ayuntamiento de Valdecruces, un pueblo de Castilla. A las 3:12 llegó una alerta
nuclear al móvil. Una cinta de casete dicta normas: 1) la puerta se sella a los 40 minutos; 2) no abras a quien te llame por tu
nombre; 3) el agua es para los vivos; 4) lo que entra después del minuto 39 no se queda. Debajo, a 40 metros (la cota −40), hay
algo que se encontró en 1986 al ampliar el pozo: el refugio es una TAPA, no una protección. Personajes: TÚ (el espectador,
segunda persona), Lucía (enfermera, quiere salvar a todos), Ramiro (viejo albañil, construyó el refugio, sabe más de lo que dice),
Nerea (niña de 8 años que casi no habla y dibuja lo que va a pasar), Dani (tu hermano pequeño, o algo que copia su voz).
ESTILO: frases cortas, segunda persona («abres», «oyes»), tensión que sube, un detalle raro o pista por episodio, terror
psicológico, nada de gore explícito. El episodio termina en una decisión con dos opciones claras y cortas (A y B).
ESTRUCTURA: 10 planos + la pregunta final. Entre 135 y {max} palabras en total (casi 60 segundos de voz). El narrador cuenta al menos 7 planos, de 12 a 18 palabras cada uno; al menos 2 personajes dicen frases cortas. Cada plano en una escena distinta. Gancho fuerte al empezar, una pista nueva en cada plano y un giro antes de la pregunta.
Marca con *asteriscos* la palabra clave de cada plano (sale en verde).
ESCENAS YA DIBUJADAS (dentro del refugio): {escenas}
ESCENAS NUEVAS: también puedes salir del refugio componiendo una escena con "escena": "nueva" y un campo "compone":
  {{"fondo": uno de [{fondos}], "elementos": [{{"tipo": ..., "x": 0-1, "y": 0-1 (donde toca el suelo), "tam": 0-1}}], "ceniza": true/false}}
  Tipos de elemento: {tipos}
  Pon como mucho 5 elementos, lo importante en el centro (x≈0.5), personas con tam 0.3-0.5 e y≈0.8.
  Usa escenas nuevas cuando la historia salga al pueblo, al campo, al pozo, a una casa, a la iglesia, al centro de salud o a la carretera.
Voces disponibles: {voces}
Responde SOLO con un JSON válido, sin texto antes ni después, con esta forma:
{{"gancho": "frase corta para el título (máx 70 caracteres)",
  "resumen": "2 frases con lo que pasa en este episodio",
  "planos": [{{"escena": "nombre_de_escena", "voz": "narrador", "texto": "Texto con una *palabra* clave."}},
             {{"escena": "nueva", "compone": {{"fondo": "carretera", "elementos": [{{"tipo": "coche", "x": 0.5, "y": 0.85, "tam": 0.5}}]}}, "voz": "narrador", "texto": "..."}}, ...],
  "pregunta": "¿Haces esto, o lo otro? *A o B.*",
  "opcion_A": "Texto corto de la opción A (máx 6 palabras)", "opcion_B": "Texto corto de la opción B (máx 6 palabras)",
  "votos_A": ["2 a 4 palabras sueltas que la gente escribiría para votar A"], "votos_B": ["igual para B"],
  "sello_A": "lo que se estampará si gana A, en 2ª persona del plural y mayúsculas, ej. BAJASTEIS",
  "sello_B": "igual para B"}}"""


def leer(ruta, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def _ollama(cfg, mensajes):
    ia = cfg.get("escritor", {})
    url = ia.get("url", "http://localhost:11434").rstrip("/")
    r = pedir(f"{url}/api/chat", "POST", intentos=1, espera=1800, json_body={  # en CPU tarda varios minutos
        "model": __import__("os").environ.get("ESCRITOR_MODELO") or ia.get("modelo", "qwen2.5:7b"), "messages": mensajes, "stream": False, "format": "json",
        "options": {"temperature": ia.get("temperatura", 0.8), "num_ctx": 6144, "num_predict": 1400, "num_gpu": 0}})
    return r.get("message", {}).get("content", "")


def _recorta(texto, maximo):
    """Deja el texto en `maximo` palabras como mucho, cortando mejor en un final de frase."""
    palabras = str(texto).split()
    if len(palabras) <= maximo:
        return str(texto).strip()
    corto = " ".join(palabras[:maximo])
    fin = max(corto.rfind("."), corto.rfind("?"), corto.rfind("!"), corto.rfind("…"))
    return corto[:fin + 1] if fin > len(corto) * 0.5 else corto.rstrip(",;:") + "…"


def reparar(e):
    """La IA pequeña se pasa a menudo (demasiados planos, escenas inventadas, opciones largas).
    En vez de rechazarlo todo, se arregla lo que se puede arreglar sin cambiar la historia."""
    if not isinstance(e, dict):
        return e
    planos = []
    for p in e.get("planos") or []:
        if not isinstance(p, dict) or not str(p.get("texto", "")).strip():
            continue
        esc = p.get("escena")
        if esc != "nueva" and esc not in CATALOGO:
            if esc in compositor.FONDOS:                          # ha puesto un decorado como escena
                p = {**p, "escena": "nueva", "compone": {"fondo": esc, "elementos": []}}
            elif esc in compositor.TIPOS:                         # ha puesto un elemento como escena
                p = {**p, "escena": "nueva",
                     "compone": {"fondo": "calle_pueblo", "elementos": [{"tipo": esc, "x": 0.5, "y": 0.82, "tam": 0.4}]}}
            else:
                continue                                          # escena inventada: fuera
        if p.get("escena") == "nueva" and compositor.validar(p.get("compone")):
            continue
        if p.get("voz") not in VOCES or (p.get("voz") == "cinta" and p.get("escena") != "radiocasete"):
            p["voz"] = "narrador"                                 # la cinta solo habla desde el radiocasete
        p["texto"] = _recorta(p["texto"], 22)
        clave = json.dumps(p.get("compone"), sort_keys=True) if p.get("escena") == "nueva" else p.get("escena")
        corto = p["voz"] == "narrador" and len(p["texto"].split()) < 3
        if planos and corto and planos[-1][1]["voz"] == "narrador":  # narrador de 1-2 palabras: se une al anterior
            planos[-1][1]["texto"] = _recorta(planos[-1][1]["texto"] + " " + p["texto"], 24)
            continue
        if planos and planos[-1][0] == clave:                     # misma escena dos veces seguidas: se juntan
            planos[-1][1]["texto"] = _recorta(planos[-1][1]["texto"] + " " + p["texto"], 22)
            continue
        planos.append((clave, p))
    planos = [p for _, p in planos]
    if len(planos) > 12:                                          # se queda con el arranque y el final
        planos = planos[:9] + planos[-3:]
    palabras = lambda: sum(len(p["texto"].split()) for p in planos) + len(str(e.get("pregunta", "")).split())
    while palabras() > MAX_PALABRAS and len(planos) > 9:
        del planos[len(planos) // 2]
    e["planos"] = planos
    for k in ("opcion_A", "opcion_B"):
        if e.get(k):
            e[k] = _recorta(e[k], 6).rstrip("…")
    for x in ("A", "B"):
        if not e.get(f"votos_{x}") and e.get(f"opcion_{x}"):
            e[f"votos_{x}"] = [w for w in re.findall(r"\w{4,}", e[f"opcion_{x}"].lower())][:3]
        if not e.get(f"sello_{x}") and e.get(f"opcion_{x}"):
            e[f"sello_{x}"] = e[f"opcion_{x}"].upper()
    if not e.get("pregunta") and e.get("opcion_A") and e.get("opcion_B"):
        e["pregunta"] = f"¿{e['opcion_A']}, o {e['opcion_B'].lower()}? *A o B.*"
    return e


def alargar(cfg, e):
    """La IA local escribe muy escueto. Si se queda corto, se le pide solo una cosa fácil:
    reescribir cada frase del narrador más larga, sin cambiar lo que pasa."""
    if not isinstance(e, dict) or not e.get("planos"):
        return e
    narr = [p for p in e["planos"] if p.get("voz") == "narrador"]
    total = sum(len(str(p.get("texto", "")).split()) for p in e["planos"])
    if total >= 80 or not narr:
        return e
    pedido = ("Eres narrador de una serie de terror en español de España. Te hablo de tú. Reescribe CADA frase "
              "para que tenga entre 14 y 20 palabras: añade un detalle de lo que ves, oyes o sientes, con tensión. "
              "No cambies lo que pasa, no inventes personajes, segunda persona, nada en inglés. Mantén una palabra "
              "entre *asteriscos*. Responde SOLO con JSON: {\"textos\": [\"...\", ...]} con el mismo número de frases.\n"
              + json.dumps([p["texto"] for p in narr], ensure_ascii=False))
    try:
        r = json.loads(_ollama(cfg, [{"role": "user", "content": pedido}]))
        nuevos = r.get("textos") if isinstance(r, dict) else None
    except (ErrorAPI, ValueError):
        return e
    if isinstance(nuevos, list) and len(nuevos) == len(narr):
        for p, t in zip(narr, nuevos):
            if isinstance(t, str) and len(t.split()) > len(p["texto"].split()):
                p["texto"] = _recorta(t, 22)
        print(f"escritor: alargado de {total} a {sum(len(p['texto'].split()) for p in e['planos'])} palabras")
    return e


def comprobar(e):
    """Lista de problemas del guion propuesto (vacía = vale)."""
    fallos = []
    if not isinstance(e, dict):
        return ["no es un objeto JSON"]
    for k in ("gancho", "planos", "pregunta", "opcion_A", "opcion_B", "votos_A", "votos_B", "sello_A", "sello_B"):
        if not e.get(k):
            fallos.append(f"falta «{k}»")
    planos = e.get("planos") or []
    if not 4 <= len(planos) <= 8:
        fallos.append(f"tiene {len(planos)} planos y deben ser entre 5 y 7")
    total = len(str(e.get("pregunta", "")).split())
    for i, p in enumerate(planos, 1):
        if p.get("escena") == "nueva":
            fallos += [f"plano {i}: {f}" for f in compositor.validar(p.get("compone"))]
        elif p.get("escena") not in CATALOGO:
            fallos.append(f"plano {i}: la escena «{p.get('escena')}» no existe; usa una de la lista o «nueva» con «compone»")
        if p.get("voz") not in VOCES:
            fallos.append(f"plano {i}: la voz «{p.get('voz')}» no existe")
        n = len(str(p.get("texto", "")).split())
        total += n
        minimo = 3 if p.get("voz") == "narrador" else 1          # Nerea o Dani pueden decir una sola palabra
        if not minimo <= n <= 26:
            fallos.append(f"plano {i}: tiene {n} palabras (el narrador, entre 6 y 22)")
    if total > MAX_PALABRAS + 10:
        fallos.append(f"tiene {total} palabras en total y el máximo es {MAX_PALABRAS}: acorta")
    for k in ("opcion_A", "opcion_B"):
        if len(str(e.get(k, "")).split()) > 8:
            fallos.append(f"«{k}» es demasiado larga")
    if len(planos) < 5:
        fallos.append(f"solo tiene {len(planos)} planos: escribe 6")
    if total < 60:
        fallos.append(f"solo tiene {total} palabras: el episodio se queda corto, escribe entre 80 y 115")
    if sum(1 for p in planos if p.get("voz") == "narrador") < 3:
        fallos.append("el narrador tiene que contar al menos 3 planos (te habla de tú)")
    for i, p in enumerate(planos, 1):
        if p.get("voz") == "cinta" and p.get("escena") != "radiocasete":
            fallos.append(f"plano {i}: la voz «cinta» solo suena con la escena «radiocasete»")
    raras = set(re.findall(r"\b(the|and|dirt|light|door|you|with|of|is|are|green)\b",
                           " ".join(str(p.get("texto", "")) for p in planos) + " " + str(e.get("pregunta", "")), re.I))
    if raras:
        fallos.append(f"hay palabras en inglés ({', '.join(sorted(raras))}): todo en español")
    if "esto, o lo otro" in str(e.get("pregunta", "")).lower():
        fallos.append("la «pregunta» es la del ejemplo: escribe la pregunta real con las dos opciones")
    if planos and planos[0].get("escena") == "movil_mesilla":
        fallos.append("el plano 1 no puede volver al móvil: empieza con la consecuencia de lo que eligió el público")
    if sum(1 for p in planos if re.match(r"^\W*[A-ZÁÉÍÓÚÑ]{2,} [A-ZÁÉÍÓÚÑ]", str(p.get("texto", "")))) >= 2:
        fallos.append("no escribas palabras en MAYÚSCULAS al principio de las frases")
    if len({json.dumps(p.get("compone"), sort_keys=True) if p.get("escena") == "nueva" else p.get("escena") for p in planos}) < len(planos) - 1:
        fallos.append("repite demasiado la misma escena; varía")
    return fallos


def a_guion(e, n, eleccion_previa):
    """Convierte la propuesta de la IA en un guion completo del motor (cámara, sonidos, tarjetas…)."""
    planos, marcador = [], None
    comps = {}
    for p in e["planos"]:                                   # las escenas nuevas se registran como «comp_xxxx»
        if p.get("escena") == "nueva":
            spec = p["compone"]
            p["escena"] = compositor.nombre(spec)
            comps[p["escena"]] = spec
            amb = "viento" if spec["fondo"] in ("carretera", "campo", "calle_pueblo", "plaza", "bosque", "pozo") else None
            CATALOGO[p["escena"]] = ("escena compuesta", (0.5, 0.55), (140, 500, 940, 1300), amb,
                                     {"ceniza": True} if spec.get("ceniza") else {})
    for i, p in enumerate(e["planos"], 1):
        desc, centro, _, sonido_amb, extras = CATALOGO[p["escena"]]
        voz = p["voz"]
        texto = p["texto"].strip()
        if voz in ("ramiro", "nerea", "dani", "linea") and not texto.startswith("«"):
            texto = f"«{texto}»"
        plano = {"id": f"{i:02d}", "imagen": p["escena"], **{k: v for k, v in extras.items()},
                 "camara": {"zoom": [1.0, 1.25], "centro": [[0.5, 0.5], list(centro)]},
                 "voces": [{"id": f"g{i:02d}", "tipo": voz, "texto": texto}],
                 "voz_en": 0.3 if i == 1 else 0.1, "pausa": 0.25}
        if sonido_amb:
            plano["sonidos"] = [{"s": sonido_amb, "en": 0.0, "dur": "plano", "vol": 0.45}] if sonido_amb in (
                "viento", "siseo", "geiger", "geiger_loco", "susurro", "timbre") else [{"s": sonido_amb, "fin": -1.4, "vol": 0.5}]
        if i == len(e["planos"]):
            plano["pausa"] = 0.5
            plano.setdefault("sonidos", []).append({"s": "golpe_grave", "fin": -0.6, "vol": 0.7})
            plano["temblor"] = [["fin-0.6", 0.5, 0.012]]
        planos.append(plano)
    cr_a = CATALOGO[e["planos"][-1]["escena"]][2]
    cr_b = CATALOGO[e["planos"][max(0, len(e["planos"]) - 3)]["escena"]][2]
    planos.append({"id": "99", "imagen": "tarjetas",
                   "tarjetas": {"A": e["opcion_A"], "B": e["opcion_B"], "pie": "VOTA A O B EN LOS COMENTARIOS",
                                "mini_a": [e["planos"][-1]["escena"], list(cr_a)],
                                "mini_b": [e["planos"][max(0, len(e["planos"]) - 3)]["escena"], list(cr_b)]},
                   "camara": {"zoom": [1.0, 1.0], "centro": [[0.5, 0.5], [0.5, 0.5]]},
                   "voces": [{"id": "g99", "tipo": "narrador", "texto": e["pregunta"]}],
                   "voz_en": 0.1, "pausa": 1.0, "sin_subtitulos": True, "sonidos": [{"s": "clic", "en": 0.05, "vol": 0.6}]})
    limpio = lambda xs: [re.sub(r"[^\wáéíóúñü ]", "", str(x).lower()).strip() for x in xs if str(x).strip()][:6]
    return {
        "_ayuda": f"Escrito por la IA local el {time.strftime('%Y-%m-%d %H:%M')} tras elegir el público: {eleccion_previa}",
        "serie": "COTA −40", "miniserie": "CONTINUACIÓN", "parte": n, "duracion_max": 60, "velocidad_voz": 1.0,
        "gancho": e["gancho"][:80], "titulo": f"COTA -40 · EP {n} · {e['gancho'][:80]}",
        "resumen": e.get("resumen", ""),
        "votos": {"A": limpio(e["votos_A"]), "B": limpio(e["votos_B"])},
        "sellos": {"A": str(e["sello_A"]).upper()[:28], "B": str(e["sello_B"]).upper()[:28]},
        "publicacion": {"texto": f"{e['gancho']}\nA = {e['opcion_A']}  ·  B = {e['opcion_B']}\nComenta A o B 👇 Lo más votado decide el siguiente.\n"
                                 "#historiasdeterror #terror #tudecides #historiasinteractivas #refugio",
                        "comentario_fijado": "🗳️ Votos abiertos 24 h. Solo cuenta tu último voto. ¿Qué crees que pasa? 👀"},
        "portada": {"plano": f"{max(1, len(e['planos']) - 1):02d}", "texto": "¿A O B?"},
        "planos": planos,
        "composiciones": comps,
    }


def escribir(cfg, id_guion, n, eleccion_previa, teorias=()):
    """Escribe guion\\<id_guion>.json para el EP n. Devuelve la ruta o None si la IA no lo consigue."""
    historia = leer(HISTORIA, [])
    contado = "\n".join(f"EP {h['ep']}: {h.get('resumen') or h.get('narracion', '')[:400]} (El público eligió: {h.get('eligieron', '¿?')})"
                        for h in historia[-6:]) or "Es el primer episodio de una nueva miniserie."
    escenas = "; ".join(f"{k} = {v[0]}" for k, v in CATALOGO.items() if not k.startswith("comp_"))
    voces = "; ".join(f"{k} = {v}" for k, v in VOCES.items())
    sistema = REGLAS.format(max=MAX_PALABRAS, escenas=escenas, voces=voces,
                            fondos=", ".join(f"{k} ({v[1]})" for k, v in compositor.FONDOS.items()),
                            tipos="; ".join(f"{k} = {v}" for k, v in compositor.TIPOS.items()))
    try:                                           # lo aprendido con los datos del público (mejora.py)
        import mejora
        sistema += chr(10) + mejora.para_el_guionista()
    except Exception:
        pass
    usuario = (f"LO CONTADO HASTA AHORA:\n{contado}\n\nEL PÚBLICO ACABA DE ELEGIR: {eleccion_previa}\n"
               + (f"TEORÍAS DEL PÚBLICO EN LOS COMENTARIOS (úsalas como inspiración, sin confirmarlas del todo):\n- "
                  + "\n- ".join(teorias) + "\n" if teorias else "")
               + f"\nEscribe el EPISODIO {n}: empieza con la consecuencia directa de lo que eligió el público, sube la tensión, "
                 f"revela UNA cosa nueva del misterio y termina en una decisión A/B difícil. Responde solo con el JSON.")
    mensajes = [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}]
    for intento in range(3):
        try:
            crudo = _ollama(cfg, mensajes)
        except ErrorAPI as err:
            print(f"escritor: Ollama no responde ({err}). ¿Está instalado y encendido?")
            return None
        try:
            propuesta = json.loads(crudo[crudo.index("{"): crudo.rindex("}") + 1])
        except ValueError:
            propuesta = None
        propuesta = reparar(propuesta)
        propuesta = alargar(cfg, propuesta)
        fallos = comprobar(propuesta)
        if not fallos:
            g = a_guion(propuesta, n, eleccion_previa)
            ruta = GUION / f"{id_guion}.json"
            ruta.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"escritor: EP {n} escrito en {ruta.name} (intento {intento + 1})")
            return ruta
        print(f"escritor: intento {intento + 1} con fallos: {fallos}")
        # se vuelve a empezar desde cero (la IA pequeña se lía si se le acumula la conversación)
        mensajes = [mensajes[0], {"role": "user", "content": usuario + "\nOJO, la vez anterior fallaste en esto, evítalo:\n- "
                                  + "\n- ".join(fallos[:5]) + "\nRecuerda: SOLO 6 planos; el narrador dice de 8 a 20 palabras en cada uno."}]
    return None


if __name__ == "__main__":
    if "prueba" in sys.argv:
        t0 = time.time()
        cfg = cargar_config()
        GUION_ORIG = GUION
        r = escribir(cfg, "_escritor_prueba", 4, "Bajas con Ramiro a la cota −40",
                     ["creo que Ramiro es el que mandó la alerta", "Nerea ya sabía todo desde el principio"])
        print("resultado:", r, f"({time.time() - t0:.0f} s)")
