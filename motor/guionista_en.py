"""GUIONISTA EN INGLÉS (29 dic 2026): un mini relato de terror del búnker que se entiende solo, en 25-35 s.
Escribe con la API gratuita de Gemini. Si falla, antologia.py usa la reserva escrita a mano (guion/en/*.json).

  python guionista_en.py --comprobar      → valida toda la reserva
"""
import json
import os
import re
import time
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "analista"))
import comun  # noqa: E402

RESERVA = RAIZ / "guion" / "en"
MODELOS = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-flash-latest", "gemini-3.5-flash", "gemini-flash-lite-latest"]
QUIEN = {"narrator", "tape", "dani", "ramiro", "nerea", "lucia", "line"}
MOVIMIENTOS = {"rise", "appear", "vanish", "approach", "recede", "enter", "cross", "sway", "twitch", "flicker", "blackout"}
MOODS = {"normal", "slow", "tense", "whisper"}
PALABRAS = (52, 92)

# lo que se ve en cada escena dibujada, para que imagen y texto cuenten lo mismo
VISTAS = {
    "balcon_calle": "village street at night seen from a balcony", "puerta_ayuntamiento": "the stone entrance that hides the bunker",
    "pasillo": "concrete corridor with lamps", "pasillo_apagado": "the same corridor, lights out", "radiocasete": "the 1986 cassette player",
    "tres_siluetas": "three people standing against the light", "puerta_dentro": "the sealed steel blast door, from inside",
    "puerta_pies": "shadow of feet under the door", "dibujo_nerea": "a child's crayon drawing", "mano_volante": "a hand on the door wheel",
    "puerta_abierta": "the door wide open, a figure standing in green light", "geiger": "a Geiger counter",
    "geiger_loco": "the Geiger counter going crazy", "dani_litera": "someone lying in a bunk bed", "bidones": "blue water barrels",
    "palanca": "a big lever", "espalda_puerta": "someone with their back against the door", "telefono": "an old wall telephone",
    "telefono_colgando": "the phone off the hook, hanging", "rejilla": "a floor grate with something below",
    "sala_filtros": "the filter room with a huge fan", "tunel": "a tunnel going down", "dibujo_trampilla": "a child's drawing of the hatch",
    "movil_mesilla": "a phone glowing on a night table",
}

BIBLIA = """COTA -40 is a nuclear shelter forty metres under a forgotten village in Spain. Built in 1986. Never officially used.
It was not built for a war: they dug too deep, found something, and the shelter is the LID.
Rules, read by a calm voice on a 1986 cassette tape: the door seals after forty minutes; never open to anyone who knows your name;
the water is for the living; if the tape stops, do not turn it over.
People: the narrator (first person, tonight's victim), Dani (a young man, usually on the wrong side of the door), Ramiro (old builder who knows too much),
Nerea (8, silent, draws what is about to happen), Lucia (nurse), the Tape. The Geiger counter reacts to certain PEOPLE, not to radiation.
Look: black and cream linocut with one acid green light."""


def _ejemplo():
    f = sorted(RESERVA.glob("*.json"))
    return f[0].read_text(encoding="utf-8") if f else "{}"


def _prompt(id_, ganadora, anteriores, datos):
    import capas
    import compositor
    import sonido
    vistas = "\n".join(f"  {k}: {v}" for k, v in VISTAS.items() if k in capas.ESCENAS and k not in capas.CON_TEXTO)
    fondos = "\n".join(f"  {k}: {v[1]}" for k, v in compositor.FONDOS.items())
    tipos = ", ".join(k for k in compositor.TIPOS if k != "letrero")
    voto = (f"THE AUDIENCE VOTED. The winning word is {ganadora}. This new story must be built around that word: it appears in hook_text or in the "
            f"first two lines, and the character does it and pays for it. Someone who never saw the vote must still understand everything."
            if ganadora else "Nobody voted this time: you decide what the story is about.")
    return f"""You write ultra-short horror for YouTube Shorts. Native American English, simple words, spoken rhythm. Return ONLY one valid JSON object, same format as the example.

WORLD (an anthology: same bunker, new self-contained nightmare every time):
{BIBLIA}

{voto}

THE STORY
- It must be 100% understandable by someone who has never seen this channel. Never mention episodes, parts, previous videos or "last time".
- Total spoken words: 66 to 82, question included. 8 or 9 shots plus the final question shot.
- Shot 1 is the hook: at most 9 spoken words, an impossible or terrifying situation, already happening. No scene setting, no greeting.
- hook_text: 2 to 5 words on screen from frame zero. It must raise a question, not explain.
- Shot 2 makes it worse with one simple contradiction. Then escalate: every shot adds ONE new concrete, physical detail (a sound, a smell, a count that is wrong).
- One shot has "twist": true, around 70% of the story. It changes the meaning of everything before it. No dream, no "it was me all along" unless it is earned by a clue.
- The last line before the question must leave the door open. Do not explain the monster.
- At least two different voices speak. Tape lines sound like calm official instructions.
- Question shot: one real dilemma answered with ONE WORD each. Two short verbs or nouns (3 to 6 letters), both dangerous. Spoken in ONE short line that explains both choices, max 10 words: "Comment *open* the door... or *burn* the bed." Do not ask the question twice.
- Mark one key word per line with *asterisks*. Write numbers as words.

FIELDS
- id: "{id_}"
- title: 25 to 55 characters, curiosity plus fear, sentence case, no numbers of episode, no hashtags, no emojis, does not reveal the twist.
- description: one or two short sentences, then the question. pinned: the question again, max 120 characters, ending with both words.
- cover: {{"shot": index of the scariest image, "text": 2 to 4 words}}
- who: one of {sorted(QUIEN)}. mood: normal, slow, tense or whisper (whisper only for narrator, nerea or lucia).
- sounds: any of {sorted(sonido.BANCO)}, "at" seconds from the start of the shot (negative = from its end), "vol" 0.2 to 1. Use golpe_metal or golpe_grave (they shake the camera) 2 to 4 times in total.
- image: one of these drawn scenes, never repeated:
{vistas}
  or instead of image, "compose": {{"fondo": one of the backgrounds, "elementos": up to 4 of {{"tipo", "x", "y", "tam"}}, "ceniza": true}}
  backgrounds:
{fondos}
  element types: {tipos}  (figura_alta is the thing: very tall, thin, green eyes; x and y from 0 to 1, y is where the feet touch the floor, tam is height)
- What we see must match what we hear in that shot.
- optional "move" (animates the figure in 4 or 5 shots): approach, recede, appear, vanish, rise, enter, cross, sway, twitch, or for the light: flicker, blackout (only green eyes remain). "at": 0 to 1, when it happens.

ALREADY USED, DO NOT REPEAT the idea, the title or the two words:
{anteriores or "  (nothing yet)"}
{datos}
EXAMPLE OF FORMAT AND QUALITY (do not copy its story):
{_ejemplo()}
"""


def palabras(g):
    return sum(len(re.sub(r"[*]", "", v.get("text", "")).split()) for s in g.get("shots", []) for v in s.get("voice", []))


def validar(g):
    import capas
    import sonido
    mal = []
    for k in ("id", "title", "hook_text", "description", "pinned", "shots"):
        if not g.get(k):
            mal.append(f"missing {k}")
    if mal:
        return mal
    sh = g["shots"]
    n = palabras(g)
    if not PALABRAS[0] <= n <= PALABRAS[1]:
        mal.append(f"{n} spoken words, need 66 to 82")
    if not 7 <= len(sh) <= 12:
        mal.append(f"{len(sh)} shots, need 9 or 10 including the question")
    if len(g["title"]) > 60 or re.search(r"(\bpart\b|\bep\b|episode|#|\d)", g["title"], re.I):
        mal.append("title too long, numbered or with hashtags")
    if len(g["hook_text"].split()) > 6:
        mal.append("hook_text has more than 6 words")
    q = [s for s in sh if s.get("question")]
    if len(q) != 1 or not sh[-1].get("question"):
        mal.append("the question must be exactly one shot and the last one")
    else:
        q = q[0]["question"]
        for k in ("a", "b"):
            if not re.fullmatch(r"[A-Z]{2,9}", str(q.get(k, ""))):
                mal.append(f"question.{k} must be ONE uppercase word")
        if q.get("a") == q.get("b") or not q.get("text"):
            mal.append("the question needs text and two different words")
        elif len(q["text"]) > 34:
            mal.append("question.text longer than 34 characters")
        elif not all(re.search(rf"\b{q[k]}\b", g["pinned"], re.I) for k in ("a", "b")):
            mal.append("pinned must contain both words")
    if sum(bool(s.get("twist")) for s in sh) != 1:
        mal.append('exactly one shot needs "twist": true')
    primera = " ".join(v["text"] for v in sh[0].get("voice", []))
    if not primera or len(primera.split()) > 12:
        mal.append("shot 1 needs a hook of at most 9 words")
    vistas = [json.dumps(s.get("compose") or s.get("image"), sort_keys=True) for s in sh]
    if len(vistas) - len(set(vistas)) > 1:
        mal.append("images repeated")
    for i, s in enumerate(sh):
        mal += [f"shot {i}: {x}" for x in capas.validar(s)]
        if not isinstance(s.get("at", 0.5), (int, float)) or not 0 <= s.get("at", 0.5) <= 1:
            mal.append(f"shot {i}: at must go from 0 to 1")
        if s.get("move") and s["move"] not in MOVIMIENTOS:
            mal.append(f"shot {i}: move '{s['move']}' does not exist")
        for x in s.get("sounds", []):
            if x.get("s") not in sonido.BANCO:
                mal.append(f"shot {i}: sound '{x.get('s')}' does not exist")
        for v in s.get("voice", []):
            if v.get("who") not in QUIEN:
                mal.append(f"shot {i}: who '{v.get('who')}' does not exist")
            if v.get("mood", "normal") not in MOODS:
                mal.append(f"shot {i}: mood '{v.get('mood')}' does not exist")
            if len(v.get("text", "").split()) > 20:
                mal.append(f"shot {i}: line longer than 20 words")
    if len({v.get("who") for s in sh for v in s.get("voice", [])}) < 2:
        mal.append("only one voice speaks")
    todo = json.dumps([g["title"], g["description"], g["pinned"], [v.get("text") for s in sh for v in s.get("voice", [])]], ensure_ascii=False)
    if re.search(r"[áéíóúñ¿¡]|\b(el|los|las|una|que|puerta|búnker)\b", todo, re.I):
        mal.append("there is Spanish text")
    if re.search(r"\b(last time|previous(ly)? (video|episode)|next episode|part (one|two|\d))\b", todo, re.I):
        mal.append("it refers to other videos")
    return mal


def escribir(id_, ganadora=None, anteriores="", datos=""):
    """→ guion válido (dict) o None. Nunca lanza: si Gemini falla, sigue la reserva."""
    clave = os.environ.get("GEMINI_API_KEY") or comun.cargar_config().get("escritor", {}).get("gemini_key", "")
    if not clave or clave.startswith("PEGA"):
        print("guionista: sin clave de Gemini")
        return None
    prompt = _prompt(id_, ganadora, anteriores, datos)
    limite = time.time() + 480                    # Gemini saturado no puede comerse la tarde: 8 min y a la reserva
    for intento in range(5):
        if time.time() > limite:
            print("guionista: se acabó el tiempo")
            break
        r = None
        for modelo in MODELOS:
            try:
                r = comun.pedir(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent", "POST",
                                json_body={"contents": [{"parts": [{"text": prompt}]}],
                                           "generationConfig": {"temperature": 1.0, "responseMimeType": "application/json"}},
                                cabeceras={"x-goog-api-key": clave}, espera=90, intentos=1)
                break
            except Exception as e:  # noqa: BLE001
                print(f"guionista: {modelo}: {str(e)[:90]}")
        if r is None:
            continue
        try:
            t = r["candidates"][0]["content"]["parts"][0]["text"]
            g = json.loads(t[t.index("{"):t.rindex("}") + 1])
            g["id"] = id_
            mal = validar(g)
        except Exception as e:  # noqa: BLE001
            mal = [f"invalid JSON or structure: {type(e).__name__}: {e}"]
        if not mal and ganadora and not re.search(rf"\b{ganadora}", json.dumps([g["hook_text"], [s.get("voice") for s in g["shots"][:4]]]), re.I):
            mal = [f"the winning word {ganadora} must be in hook_text or in the first lines"]
        if not mal:
            print(f"guionista: escrito con {modelo} (intento {intento + 1}): {g['title']}")
            g["source"] = "gemini"
            return g
        print(f"guionista: intento {intento + 1} con fallos: {mal}")
        prompt += f"\n\nYour previous attempt had these problems, fix them all: {mal}"
    return None


if __name__ == "__main__":
    ok = True
    for f in sorted(RESERVA.glob("*.json")):
        g = json.loads(f.read_text(encoding="utf-8"))
        m = validar(g)
        ok &= not m
        print("OK   " if not m else "FALLA", f.name, palabras(g), "palabras", m or "")
    sys.exit(0 if ok else 1)
