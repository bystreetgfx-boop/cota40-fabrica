"""GUIONISTA SIN CLAUDE: escribe el siguiente guion con la API gratuita de Gemini (Google AI Studio).
Clave en config.json → escritor.gemini_key (o variable de entorno GEMINI_API_KEY). Modelo gratis: gemini-2.5-flash.
  python guionista_nube.py <id_guion> <n_episodio> "<lo que eligió el público>"
Valida el guion igual que los de reserva (escenas que existen, 135–150 palabras, 10–11 planos, tarjetas A/B) y lo reintenta 3 veces.
"""
import json
import os
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "analista"))
import comun  # noqa: E402

MODELOS = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-flash-latest", "gemini-3.5-flash", "gemini-flash-lite-latest"]


def _contexto():
    g = RAIZ / "guion"
    biblia = (g / "BIBLIA.md").read_text(encoding="utf-8")[:6000]
    ejemplo = (g / "ms02_p2.json").read_text(encoding="utf-8")
    historia = comun.json.loads((RAIZ / "trabajo" / "historia.json").read_text(encoding="utf-8")) \
        if (RAIZ / "trabajo" / "historia.json").exists() else []
    resumen = "\n".join(f"EP {h['ep']}: {h.get('narracion', '')[:400]} → eligieron: {h.get('eligieron', '?')}" for h in historia[-6:])
    import montar
    import compositor
    return biblia, ejemplo, resumen, sorted(montar.ESCENAS), sorted(compositor.FONDOS), sorted(compositor.TIPOS)


def _prompt(id_guion, n, eleccion):
    biblia, ejemplo, resumen, escenas, fondos, tipos = _contexto()
    return f"""Eres el guionista de la serie de terror interactiva COTA −40. Escribe SOLO un JSON válido (sin texto alrededor)
con el guion del EP {n} (id «{id_guion}»), en español de España, siguiendo EXACTAMENTE el formato del ejemplo.

BIBLIA DE LA SERIE:
{biblia}

LO QUE HA PASADO (últimos episodios):
{resumen}

EL PÚBLICO ACABA DE ELEGIR: {eleccion}. El episodio empieza mostrando la consecuencia de esa decisión.

REGLAS:
- DURACIÓN: el episodio debe durar casi 60 segundos de voz (la promo va aparte, después). Por eso: 10 u 11 planos + el plano final de tarjetas
  (id "99", imagen "tarjetas") y ENTRE 135 Y 150 PALABRAS habladas en total (cuéntalas). Nunca menos de 135.
- CALIDAD (es lo más importante):
  · Plano 1: gancho brutal en la primera frase (consecuencia directa de lo que eligió el público).
  · Escalada: cada plano añade una pista, una amenaza o un detalle sensorial concreto (olor, sonido, frío, luz).
  · Al menos 2 personajes hablan con su propia voz (ramiro, nerea, dani, cinta o linea), no solo el narrador.
  · Un giro inesperado hacia el final que cambia lo que creíamos. Nada de relleno ni frases genéricas.
  · Cada plano usa una imagen DISTINTA (no repitas escenas).
- Narrador en segunda persona, frases cortas, suspense. Marca 1 palabra clave por frase con *asteriscos*.
- El plano 1 lleva "sonidos": [{{"s": "golpe_metal", "en": 0.0, "vol": 0.8}}].
- La pregunta final con dos opciones A/B igual de tentadoras (máx. 6 palabras cada una). Pie: "VOTA A O B EN LOS COMENTARIOS".
- "tipo" de voz: narrador, ramiro (el viejo), nerea (niña), dani, cinta, linea. Si el texto tiene números, añade "voz" con los números escritos en letra.
- "imagen" SOLO puede ser una de estas escenas: {escenas}
  o un nombre nuevo que empiece por "nueva_" con un campo "compone": {{"fondo": uno de {fondos}, "elementos": [{{"tipo": uno de {tipos}, "x": 0-1, "y": 0-1, "tam": 0-1}}], "ceniza": true/false}} (máx. 5 elementos).
- "mini_a"/"mini_b" de las tarjetas usan escenas de la lista o de tus "nueva_".
- No incluyas "aperturas". "duracion_max": 60.

{_lecciones()}

EJEMPLO DE FORMATO:
{ejemplo}
"""


def _lecciones():
    try:
        import mejora
        return mejora.para_el_guionista()
    except Exception:
        return ""


def validar(g):
    import montar
    import compositor
    fallos = []
    planos = g.get("planos") or []
    comp = {p["imagen"]: p["compone"] for p in planos if p.get("compone")}
    for p in planos:
        im = p.get("imagen")
        if im != "tarjetas" and im not in montar.ESCENAS and im not in comp:
            fallos.append(f"escena «{im}» no existe")
        if p.get("compone"):
            fallos += compositor.validar(p["compone"])
        if im == "tarjetas":
            for m in ("mini_a", "mini_b"):
                o = (p.get("tarjetas", {}).get(m) or [None])[0]
                if o not in montar.ESCENAS and o not in comp:
                    fallos.append(f"miniatura «{o}» no existe")
    palabras = sum(len(re.sub(r"\*", "", v.get("voz") or v.get("texto", "")).split()) for p in planos for v in p.get("voces", []))
    if not 130 <= palabras <= 160:
        fallos.append(f"{palabras} palabras (hacen falta 135–150)")
    escenas = [p.get("imagen") for p in planos if p.get("imagen") != "tarjetas"]
    if len(escenas) < 9:
        fallos.append(f"solo {len(escenas)} planos (hacen falta 10 u 11 más las tarjetas)")
    if len(escenas) - len(set(escenas)) > 1:
        fallos.append("se repiten escenas: cada plano debe usar una imagen distinta")
    if len({v.get("tipo") for p in planos for v in p.get("voces", [])} - {"narrador"}) < 1:
        fallos.append("solo habla el narrador: hace falta al menos otro personaje")
    if not planos or planos[-1].get("imagen") != "tarjetas":
        fallos.append("falta el plano final de tarjetas")
    if re.search(r"\b(the|and|you|with|door)\b", json.dumps(g, ensure_ascii=False), re.I):
        fallos.append("hay palabras en inglés")
    return fallos


def llamar(clave, prompt, intentos=3):
    """Una consulta a Gemini (gratis) probando los modelos de la lista; devuelve el texto o None."""
    import time
    for _ in range(intentos):
        for modelo in MODELOS:
            try:
                r = comun.pedir(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={clave}",
                                "POST", json_body={"contents": [{"parts": [{"text": prompt}]}],
                                                   "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"}},
                                espera=300, intentos=1)
                return r["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                print(f"{modelo}: {str(e)[:80]}")
        time.sleep(60)
    return None


def escribir(id_guion, n, eleccion):
    cfg = comun.cargar_config()
    clave = os.environ.get("GEMINI_API_KEY") or cfg.get("escritor", {}).get("gemini_key", "")
    if not clave or clave.startswith("PEGA"):
        print("sin clave de Gemini")
        return None
    texto = _prompt(id_guion, n, eleccion)
    import time
    for intento in range(6):
        r = None
        for modelo in MODELOS:                     # si un modelo está saturado o retirado, prueba el siguiente
            try:
                r = comun.pedir(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={clave}",
                                "POST", json_body={"contents": [{"parts": [{"text": texto}]}],
                                                   "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"}},
                                espera=300, intentos=1)
                break
            except comun.ErrorAPI as e:
                print(f"{modelo}: {str(e)[:80]}")
        if r is None:
            time.sleep(120)                          # saturado: espera 2 min y vuelve a probar
            continue
        try:
            crudo = r["candidates"][0]["content"]["parts"][0]["text"]
            g = json.loads(crudo[crudo.index("{"):crudo.rindex("}") + 1])
        except Exception as e:
            print(f"intento {intento + 1}: respuesta no válida ({e})")
            continue
        fallos = validar(g)
        if not fallos:
            g.update({"_ayuda": "Escrito por el guionista en la nube (Gemini).", "serie": "COTA −40", "duracion_max": 60})
            destino = RAIZ / "guion" / f"{id_guion}.json"
            destino.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
            print("guion escrito:", destino)
            return destino
        print(f"intento {intento + 1}: {fallos}")
        texto += f"\n\nTu guion anterior tenía estos fallos, corrígelos: {fallos}"
    return None


if __name__ == "__main__":
    escribir(sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "empieza la historia")
