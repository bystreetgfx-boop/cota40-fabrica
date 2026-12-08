"""Fábrica de COTA −40: de un guion JSON a un vídeo terminado, con un solo comando y sin servicios externos.

  python montar.py ..\\guion\\ms01_p1.json            → vídeo final 1080x1920 (24 fps)
  python montar.py ..\\guion\\ms01_p1.json --previa   → vista rápida 540x960 (12 fps) para revisar ritmo

Hace, en orden y reutilizando lo que ya esté hecho (caché):
  1. Escenas: las dibuja con el motor de grabado (solo si cambió el código o no existen).
  2. Voz: Chatterbox local en español de España (voz humana) + efectos (cinta de 1986, voz tras la puerta).
     MeloTTS queda de reserva: "motor_voz": "melo" en el guion.
  3. Sonido: drone, golpes, alerta, ceniza… sintetizados con numpy; el drone se aparta cuando hay voz.
  4. Imagen: cámara, temblores, parpadeos, ceniza, subtítulos palabra a palabra, marcador y rótulo.
  5. Salida: MP4 con volumen normalizado (-14 LUFS), SRT, hoja de contactos, portada y textos para publicar.
"""
import hashlib
import inspect
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import escenas_p1  # noqa: E402
import grafismo  # noqa: E402
import compositor  # noqa: E402
import sonido  # noqa: E402
from grafismo import C_PAPEL, C_TINTA, C_VERDE, fuente  # noqa: E402

# todas las escenas dibujables: escenas_p1.py, escenas_ms01.py, … (cada archivo trae su diccionario ESCENAS)
ESCENAS = {}
for _f in sorted(AQUI.glob("escenas_*.py")):
    ESCENAS.update(getattr(__import__(_f.stem), "ESCENAS", {}))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PY_VOZ = Path(r"F:\PZF_MEDIA\04_MODELOS\voz_personal\env\Scripts\python.exe")          # MeloTTS (reserva)
VOZ_HUMANA = Path(__file__).resolve().parents[1] / "voz_humana"                                            # Chatterbox es-ES
import shutil  # noqa: E402
PY_HUMANA = next((x for x in (Path(shutil.which(os.environ["PY_VOZ"]) or os.environ["PY_VOZ"]) if os.environ.get("PY_VOZ") else None,
                               VOZ_HUMANA / "env" / "Scripts" / "python.exe", VOZ_HUMANA / "env" / "bin" / "python")
                  if x and x.exists()), VOZ_HUMANA / "env" / "Scripts" / "python.exe")   # Windows, Linux o la nube (PY_VOZ)
# qué voz de referencia usa cada personaje con Chatterbox
VOZ_DE = {"narrador": "narrador", "cinta": "narrador", "dani": "hombre", "linea": "hombre",
          "ramiro": "viejo", "nerea": "mujer"}          # narrador = voz 3 de LibriVox; Ramiro (el viejo) = voz 4
SR = sonido.SR
SOBRE = 1.3   # escenas un 30 % más grandes que la salida, para acercar sin perder calidad

# Niveles de la mezcla (la voz siempre por encima). Para subir o bajar todos los efectos, toca "efectos".
NIVEL = {
    "voz_rms": 0.14,        # nivel fijo de la voz
    "efectos": 0.22,        # golpes, alerta, pasos… respecto a la voz
    "aparta_efectos": 0.6,  # cuánto bajan los efectos mientras alguien habla
    "drone": 0.094,        # zumbido de fondo (cama continua, que no se quede en silencio entre frases)
    "aparta_drone": 0.45,
    "alerta": 0.55,        # la alarma, un poco por debajo del resto de efectos
    "techo": 0.62,          # limitador: nada pasa de aquí (la voz se queda por debajo)
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def suave(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def firma(*partes):
    return hashlib.sha1("|".join(map(str, partes)).encode()).hexdigest()[:10]


# ======================= 1. ESCENAS =======================
PARECIDAS = {"coche": "mano_volante", "calle": "balcon_calle", "plaza": "balcon_calle", "campan": "balcon_calle",
             "amanec": "balcon_calle", "iglesia": "tunel", "pozo": "tunel", "tunel": "tunel", "sala": "sala_filtros",
             "multitud": "tres_siluetas", "gente": "tres_siluetas", "huella": "pasillo_apagado", "pared": "cuaderno_1986",
             "nombre": "cuaderno_1986", "puerta": "puerta_dentro", "telefono": "telefono", "dibujo": "dibujo_nerea"}


def escenas(g, W, H, carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    codigo = firma(*(p.read_text(encoding="utf-8") for p in
                     [AQUI / "grabado.py", AQUI / "grafismo.py", AQUI / "compositor.py", *sorted(AQUI.glob("escenas_*.py"))]))
    ew, eh = int(W * SOBRE), int(H * SOBRE)

    def dibuja(nombre, plano=None):
        archivo = f"{nombre}_{plano['id']}" if nombre in ("tarjetas", "eco") else nombre
        f = carpeta / f"{archivo}.png"
        meta = carpeta / f"{archivo}.firma"
        clave = codigo + json.dumps([plano.get("tarjetas"), plano.get("eco")] if plano else None, ensure_ascii=False)
        if f.exists() and meta.exists() and meta.read_bytes().decode("utf-8", "replace") == clave:
            return Image.open(f).convert("RGB")
        t0 = time.time()
        if nombre in ESCENAS:
            img = ESCENAS[nombre](ew, eh)
        elif nombre.startswith("comp_"):                     # escena compuesta (decorado + personajes + objetos)
            img = compositor.dibujar(compos[nombre], ew, eh)
        elif nombre == "eco":
            img = grafismo.eco(plano["eco"]["autor"], plano["eco"]["texto"]).resize((ew, eh), Image.LANCZOS)
        elif nombre == "pasillo_apagado":
            img = escenas_p1.pasillo(ew, eh, lamparas=False)
        elif nombre == "pantalla_alerta":
            img = grafismo.pantalla_alerta().resize((ew, eh), Image.LANCZOS)
        elif nombre == "tarjetas":
            tj = plano["tarjetas"]
            mini = []
            for clave_m in ("mini_a", "mini_b"):
                origen, caja = tj[clave_m]
                base = dibuja(origen).resize((1080, 1920), Image.LANCZOS)
                mini.append(base.crop(tuple(caja)))
            img = grafismo.tarjetas(tj["A"], tj["B"], mini[0], mini[1], pie=tj.get("pie", "")).resize((ew, eh), Image.LANCZOS)
        else:   # escena desconocida: nunca se para el episodio; se usa la más parecida y queda apuntado
            parecida = next((v for k, v in PARECIDAS.items() if k in nombre), "pasillo")
            log(f"  AVISO: no sé dibujar «{nombre}»: uso «{parecida}»")
            img = ESCENAS[parecida](ew, eh)
        img.save(f)
        meta.write_text(clave, encoding="utf-8")
        log(f"  escena {archivo}: {time.time() - t0:.1f} s")
        return img

    compos = {p["imagen"]: p["compone"] for p in g["planos"] if p.get("compone")}
    compos.update(g.get("composiciones", {}))
    imgs = {}
    for p in g["planos"]:
        imgs[p["id"]] = dibuja(p["imagen"], p)
        if p.get("parpadeo"):
            imgs[p["id"] + "_alt"] = dibuja(p["parpadeo"])
    return imgs


# ======================= 2. VOZ =======================
# Con la voz humana casi no se toca: solo se limpia y se le da un poco de sala.
FILTROS_HUMANA = {
    "narrador": "highpass=f=70,aecho=0.8:0.5:30:0.06,volume=1.2",
    "cinta": "highpass=f=380,lowpass=f=3300,vibrato=f=0.7:d=0.03,acompressor=threshold=0.1:ratio=4,volume=1.6",
    "dani": "lowpass=f=900,aecho=0.8:0.8:70:0.30,volume=2.0",
    "linea": "highpass=f=450,lowpass=f=2600,acrusher=bits=10:mode=log:aa=1,volume=2.0",
    "ramiro": "highpass=f=60,aecho=0.8:0.6:45:0.15,volume=1.3",
    "nerea": "asetrate={sr}*1.08,aresample=48000,atempo=0.93,aecho=0.8:0.7:90:0.3,volume=1.3",
}

FILTROS = {
    "narrador": "asetrate={sr}*0.93,aresample=48000,atempo=1.075,highpass=f=70,aecho=0.8:0.55:35:0.10,volume=1.3",
    "cinta": "highpass=f=380,lowpass=f=3300,vibrato=f=0.7:d=0.04,acompressor=threshold=0.1:ratio=4,volume=1.6",
    "dani": "asetrate={sr}*1.04,aresample=48000,atempo=0.96,lowpass=f=650,aecho=0.8:0.8:70:0.35,volume=2.2",
    # Dani al teléfono: banda estrecha de línea antigua y algo de crujido
    "linea": "asetrate={sr}*1.04,aresample=48000,atempo=0.96,highpass=f=450,lowpass=f=2600,acrusher=bits=10:mode=log:aa=1,volume=2.0",
    # Ramiro: más grave, más lento, sala de hormigón
    "ramiro": "asetrate={sr}*0.84,aresample=48000,atempo=1.12,highpass=f=60,aecho=0.8:0.6:45:0.18,volume=1.4",
    # Nerea: aguda y con eco, como un susurro en el sótano
    "nerea": "asetrate={sr}*1.28,aresample=48000,atempo=0.82,aecho=0.8:0.75:90:0.4,volume=1.3",
}


PRONUNCIA = {r"\bGeiger\b": "Gáiguer", r"\bwalkie\b": "guoqui", r"\bwalkies\b": "guoquis"}   # solo para la voz


def limpio(texto):
    t = re.sub(r"[*«»]", "", texto)
    for patron, dicho in PRONUNCIA.items():
        t = re.sub(patron, dicho, t, flags=re.I)
    return t


def voces(g, trabajo):
    crudo, hecho = trabajo / "voz_cruda", trabajo / "voz"
    crudo.mkdir(parents=True, exist_ok=True)
    hecho.mkdir(parents=True, exist_ok=True)
    humana = g.get("motor_voz", "humana") == "humana" and PY_HUMANA.exists()
    lista = []
    for p in g["planos"]:
        for v in p["voces"]:
            hablado = limpio(v.get("voz") or v["texto"])
            if humana:
                ajustes = {"voz": v.get("referencia", VOZ_DE.get(v["tipo"], "narrador")),
                           "intensidad": v.get("intensidad", 0.85 if v["tipo"] in ("dani", "linea") else 0.55),
                           "ritmo": v.get("ritmo", 0.45), "temperatura": v.get("temperatura", 0.8),
                           "semilla": v.get("semilla", 7)}  # los ajustes del EP 1 (la voz que más gustó al dueño)
                v["_archivo"] = f"{v['id']}_h{firma(hablado, json.dumps(ajustes, sort_keys=True))}"
                lista.append({"id": v["_archivo"], "texto": hablado, **ajustes})
            else:
                v["_archivo"] = f"{v['id']}_{firma(hablado, v.get('velocidad', g.get('velocidad_voz', 0.9)))}"
                lista.append({"id": v["_archivo"], "texto": hablado, "velocidad": v.get("velocidad", g.get("velocidad_voz", 0.9))})
    faltan = []
    for x in lista:
        f = crudo / f"{x['id']}.wav"
        fallos = voz_rota(f) if f.exists() else ["no existe"]
        if fallos:
            if f.exists():
                log(f"  {f.name} está mal ({', '.join(fallos)}): se repite")
                for viejo in hecho.glob(f"{x['id']}_*.f32"):
                    viejo.unlink()
            faltan.append(x)
    if faltan:
        (crudo / "pendientes.json").write_text(json.dumps(faltan, ensure_ascii=False), encoding="utf-8")
        if humana:
            log(f"Voz: generando {len(faltan)} frases con Chatterbox (voz humana; ~25 s por cada segundo de voz)…")
            # sin internet solo si los modelos ya están descargados (en la nube, la primera vez hay que bajarlos)
            hub = Path(os.environ.get("HF_HOME", VOZ_HUMANA / "hf")) / "hub"
            offline = "1" if hub.exists() and any(hub.glob("models--ResembleAI*")) else "0"
            errores = crudo / "voz_errores.txt"
            with errores.open("w", encoding="utf-8") as fe:
                r = subprocess.run([str(PY_HUMANA), str(VOZ_HUMANA / "voz_humana.py"), str(crudo / "pendientes.json"),
                                    str(crudo), "--rehacer"], stderr=fe,
                                   env={**os.environ, "HF_HUB_OFFLINE": offline, "PYTHONIOENCODING": "utf-8"})
            if r.returncode != 0:
                cola = "\n".join(l for l in errores.read_text(encoding="utf-8", errors="replace").splitlines()
                                 if "Sampling" not in l)[-1500:]
                raise SystemExit(f"la voz falló:\n{cola}")
        else:
            log(f"Voz: generando {len(faltan)} frases con MeloTTS (la carga del modelo tarda ~2 min)…")
            subprocess.run([str(PY_VOZ), str(AQUI / "voz.py"), str(crudo / "pendientes.json"), str(crudo), "--rehacer"],
                           check=True, stderr=subprocess.DEVNULL)
    audio = {}
    for p in g["planos"]:
        for v in p["voces"]:
            src, dst = crudo / f"{v['_archivo']}.wav", hecho / f"{v['_archivo']}_{v['tipo']}.f32"
            if not dst.exists():
                sr = int(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate", "-of", "csv=p=0",
                                         str(src)], capture_output=True, text=True).stdout.strip() or 44100)
                filtro = (FILTROS_HUMANA if humana else FILTROS)[v["tipo"]].format(sr=sr)
                raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-af", filtro, "-ac", "1", "-ar", str(SR),
                                      "-f", "f32le", "-"], capture_output=True, check=True).stdout
                dst.write_bytes(raw)
            a = np.nan_to_num(np.frombuffer(dst.read_bytes(), np.float32), nan=0.0, posinf=0.0, neginf=0.0)  # 8 dic 2026: un filtro metía NaN y ensuciaba toda la mezcla
            # recorta solo el silencio de verdad (envolvente suave, umbral muy bajo) y deja margen generoso
            k = int(0.02 * SR)
            env = np.convolve(np.abs(a), np.ones(k, np.float32) / k, mode="same")
            idx = np.where(env > np.max(env) * 0.004)[0]
            if len(idx):
                a = a[max(0, idx[0] - int(0.08 * SR)): idx[-1] + int(0.30 * SR)]
            # entrada y salida suaves + 0,2 s de silencio: nunca termina en seco
            ent, sal = int(0.01 * SR), int(0.08 * SR)
            a[:ent] *= np.linspace(0, 1, ent)
            a[-sal:] *= np.linspace(1, 0, sal)
            audio[v["id"]] = np.concatenate([a, np.zeros(int(0.2 * SR), np.float32)])
    return audio


def voz_rota(ruta):
    """Mismo control que voz.py: frase saturada, que empieza con chasquido o que se corta al final."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-f", "f32le", "-ac", "1", "-ar", "44100", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.float32)
    if len(a) < 0.4 * 44100:
        return ["demasiado corta"]
    db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    n30, n120 = int(0.03 * 44100), int(0.12 * 44100)
    fallos = []
    if np.max(np.abs(a)) >= 0.99:
        fallos.append("saturada")
    if db(a[:n30]) > -35:
        fallos.append("empieza de golpe")
    if db(a[-n120:]) > -45:
        fallos.append("se corta al final")
    return fallos


# ======================= LÍNEA DE TIEMPO =======================
def _tempo(a, f):
    """Acelera una frase (f > 1) sin cambiar el tono, con el filtro atempo de ffmpeg."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", f"atempo={f:.3f}", "-f", "f32le", "-"], input=a.astype(np.float32).tobytes(),
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def linea_de_tiempo(g, audio):
    t, plan = 0.0, []
    for p in g["planos"]:
        cursor, clips = p.get("voz_en", 0.25), []
        for v in p["voces"]:
            clips.append((cursor, v, audio[v["id"]]))
            cursor += len(audio[v["id"]]) / SR       # cada frase ya trae su cola de silencio (0,2 s + 0,3 s de margen)
        dur = max(p.get("min", 0.0), cursor - 0.3 + p.get("pausa", 0.3))
        plan.append({"p": p, "ini": t, "dur": dur, "clips": clips})
        t += dur
    return plan, t


def momento(valor, dur):
    if isinstance(valor, str) and valor.startswith("fin"):
        return dur + float(valor[3:] or 0)
    return float(valor)


# ======================= 3. SONIDO =======================
def mezcla(plan, total, salida):
    n = int((total + 1) * SR)
    voz, efectos = np.zeros(n, np.float32), np.zeros(n, np.float32)

    def pon(pista, ini, a, vol=1.0):
        i = int(ini * SR)
        a = a[: max(0, n - i)]
        pista[i:i + len(a)] += a * vol

    for b in plan:
        for ini, v, a in b["clips"]:
            # cada frase al mismo nivel que las demás (máx. ±6 dB), para que ninguna suene más alta o más baja
            sonando = np.abs(a) > 0.01
            if sonando.any():
                r = float(np.sqrt(np.mean(a[sonando] ** 2)))
                a = a * float(np.clip(0.12 / max(r, 1e-6), 0.5, 2.0))
            pon(voz, b["ini"] + ini, a)
        for s in b["p"].get("sonidos", []):
            fn = sonido.BANCO.get(s["s"])
            if fn is None:                      # sonido que no existe: se avisa y se sigue (nunca se para el episodio)
                log(f"  AVISO: no existe el sonido «{s['s']}»: lo salto")
                continue
            dur = s.get("dur")
            if dur == "plano":
                dur = b["dur"]
            args = {}
            parametros = inspect.signature(fn).parameters
            if "seg" in parametros and (dur or parametros["seg"].default is inspect.Parameter.empty):
                args["seg"] = float(dur or b["dur"])          # sin duración: lo que dura el plano
            try:
                a = fn(**args)
            except Exception as e:
                log(f"  AVISO: el sonido «{s['s']}» falló ({e}): lo salto")
                continue
            ini = b["dur"] + s["fin"] if "fin" in s else s.get("en", 0.0)
            pon(efectos, b["ini"] + ini, a, s.get("vol", 1.0) * (NIVEL["alerta"] if s["s"] == "alerta" else 1.0))
    # 1) la voz manda: se lleva a un nivel fijo (RMS de los tramos con voz)
    hay_voz = np.abs(voz) > 0.01
    rms = float(np.sqrt(np.mean(voz[hay_voz] ** 2))) if hay_voz.any() else 1.0
    voz *= NIVEL["voz_rms"] / max(rms, 1e-6)
    # 2) cuándo está hablando alguien (envolvente suave) para apartar lo demás
    env = np.abs(voz)
    k = int(0.3 * SR)
    env = np.convolve(env, np.ones(k, np.float32) / k, mode="same")
    hablando = np.clip(env / (NIVEL["voz_rms"] * 0.5), 0, 1)
    efectos *= NIVEL["efectos"] * (1 - NIVEL["aparta_efectos"] * hablando)
    # drone de fondo: más bajo aún, se aparta con la voz y se calla donde lo pida el guion
    fondo = sonido.drone(total + 1)[:n] * NIVEL["drone"]
    fondo *= 1 - NIVEL["aparta_drone"] * hablando
    for b in plan:
        if "silencio_drone" in b["p"]:
            a, z = (int((b["ini"] + x) * SR) for x in b["p"]["silencio_drone"])
            rampa = int(0.15 * SR)
            fondo[a:z] *= 0.0
            fondo[max(0, a - rampa):a] *= np.linspace(1, 0, min(rampa, a))
    fondo[:int(0.5 * SR)] *= np.linspace(0, 1, int(0.5 * SR))
    fondo[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))
    total_a = np.nan_to_num(voz + efectos + fondo, nan=0.0, posinf=0.0, neginf=0.0)
    total_a -= float(total_a.mean())          # sin componente continua (se comía el margen y retumbaba)
    # 3) limitador suave: los golpes no pueden saltar por encima de la voz
    techo = NIVEL["techo"]
    total_a = np.where(np.abs(total_a) > techo, np.sign(total_a) * (techo + np.tanh((np.abs(total_a) - techo) * 4) * 0.08),
                       total_a).astype(np.float32)
    bruto = salida.with_name("mezcla_bruta.wav")
    # compresor suave: acerca lo flojo a lo fuerte para que voz, efectos y fondo suenen al mismo nivel
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-af", "highpass=f=35:poles=2,acompressor=threshold=-26dB:ratio=3:attack=15:release=300:makeup=1", str(bruto)],
                   input=total_a.astype(np.float32).tobytes(), check=True)
    # volumen en dos pasadas: se mide y luego se corrige exacto a -14 LUFS (lo que piden YouTube, Instagram y TikTok)
    medida = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(bruto), "-af",
                             "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    m = json.loads(medida[medida.rindex("{"):medida.rindex("}") + 1])
    filtro = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(bruto), "-af", filtro, "-ar", str(SR), str(salida)], check=True)
    return salida


# ======================= SUBTÍTULOS =======================
def trocear(texto):
    """[(palabra, verde)] en grupos de hasta 3 palabras, cortando tras la puntuación."""
    palabras, verde = [], False
    for tok in limpio_comillas(texto).split():
        empieza = tok.startswith("*")
        if empieza:
            verde = True
        termina = tok.rstrip(".,:;!?…»").endswith("*")
        palabras.append((tok.replace("*", ""), verde))
        if termina:
            verde = False
    grupos, actual = [], []
    for w, v in palabras:
        actual.append((w, v))
        if len(actual) == 3 or re.search(r"[.,:;!?…]$", w) or sum(len(x) for x, _ in actual) > 16:
            grupos.append(actual)
            actual = []
    if actual:
        grupos.append(actual)
    return grupos


def limpio_comillas(t):
    return t.replace("«", "").replace("»", "")


def subtitulos(plan):
    ev = []
    for b in plan:
        if b["p"].get("sin_subtitulos"):
            continue
        for ini, v, a in b["clips"]:
            dur = len(a) / SR
            grupos = trocear(v["texto"])
            pesos = [sum(len(w) + 1 for w, _ in gr) + (4 if re.search(r"[.,:;!?…]$", gr[-1][0]) else 0) for gr in grupos]
            t0 = b["ini"] + ini
            for gr, pz in zip(grupos, pesos):
                d = dur * pz / sum(pesos)
                ev.append((t0, t0 + d, gr, v["tipo"]))
                t0 += d
    return ev


def srt(ev, destino):
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    lineas = []
    for i, (a, z, gr, _) in enumerate(ev, 1):
        lineas += [str(i), f"{ts(a)} --> {ts(min(z, ev[i][0]) if i < len(ev) else z)}", " ".join(w for w, _ in gr), ""]
    destino.write_text("\n".join(lineas), encoding="utf-8")


# ======================= 4. IMAGEN =======================
class Capas:
    def __init__(self, W, H):
        self.W, self.H, self.k = W, H, W / 1080
        self.f_sub = fuente(int(96 * self.k))
        self.f_marc = fuente(int(34 * self.k), b"SemiBold Condensed")
        self.f_rot = fuente(int(64 * self.k))
        self.f_ins = fuente(int(40 * self.k))
        r = np.random.default_rng(1)
        n = 120
        self.cx, self.cy = r.random(n), r.random(n)
        self.cv, self.ct = r.uniform(0.03, 0.09, n), r.uniform(2, 6, n) * self.k
        self.cf, self.cverde = r.random(n) * 6.28, r.random(n) < 0.12

    def ceniza(self, arr, t):
        W, H = self.W, self.H
        for i in range(len(self.cx)):
            x = (self.cx[i] + 0.015 * math.sin(t * 1.3 + self.cf[i])) % 1 * W
            y = (self.cy[i] + self.cv[i] * t) % 1 * H
            r = self.ct[i]
            x0, x1, y0, y1 = int(max(x - r, 0)), int(min(x + r, W)), int(max(y - r, 0)), int(min(y + r, H))
            if x1 > x0 and y1 > y0:
                arr[y0:y1, x0:x1] = C_VERDE if self.cverde[i] else (205, 200, 188)

    def texto(self, img, t, ev, marcador, rotulo, t_plano, sub_y=300, insignia=None):
        d = ImageDraw.Draw(img)
        k = self.k
        rotulo = (rotulo or "").replace("−", "–")
        for a, z, gr, tipo in ev:
            if a <= t < z:
                trozos = [(w, v) for w, v in gr]
                anchos = [d.textlength(w + " ", font=self.f_sub) for w, _ in trozos]
                x = (self.W - sum(anchos) + d.textlength(" ", font=self.f_sub)) / 2
                y = sub_y * k + (1 - min(1, (t - a) / 0.08)) * 14 * k
                for (w, v), aw in zip(trozos, anchos):
                    color = C_VERDE if v else ((222, 214, 190) if tipo == "cinta" else C_PAPEL)
                    d.text((x, y), w, font=self.f_sub, fill=color, stroke_width=int(9 * k), stroke_fill=C_TINTA)
                    x += aw
                break
        y_marc = 70
        if insignia:   # número de episodio, pequeño, arriba a la izquierda
            d.text((44 * k, 52 * k), insignia, font=self.f_ins, fill=C_VERDE, stroke_width=max(2, int(4 * k)), stroke_fill=C_TINTA)
            y_marc = 112
        if marcador:
            caja = d.textbbox((0, 0), marcador, font=self.f_marc)
            pad = 14 * k
            d.rectangle([40 * k, y_marc * k, 40 * k + caja[2] + 2 * pad, y_marc * k + caja[3] + 2 * pad], fill=C_TINTA, outline=C_VERDE,
                        width=max(2, int(3 * k)))
            d.text((40 * k + pad, y_marc * k + pad - caja[1] / 2), marcador, font=self.f_marc, fill=C_VERDE)
        if rotulo and t_plano < 1.6:
            alfa = 1.0 if t_plano < 1.2 else 1 - (t_plano - 1.2) / 0.4
            capa = Image.new("RGBA", img.size, C_TINTA + (int(255 * alfa),))
            dc = ImageDraw.Draw(capa)
            caja = dc.textbbox((0, 0), rotulo, font=self.f_rot)
            dc.text(((self.W - caja[2]) / 2, (self.H - caja[3]) / 2), rotulo, font=self.f_rot, fill=C_VERDE + (int(255 * alfa),))
            img.paste(capa, (0, 0), capa)
        return img


def camara(img, W, H, zoom, cx, cy, dx=0.0, dy=0.0):
    iw, ih = img.size
    # zoom 1 = escena entera visible (la escena es SOBRE veces mayor que la salida, así que acercar no pixela)
    cw, ch = iw / zoom, ih / zoom
    x0 = min(max(cx * iw - cw / 2 + dx * iw, 0), iw - cw)
    y0 = min(max(cy * ih - ch / 2 + dy * ih, 0), ih - ch)
    # LANCZOS: al reducir la trama de líneas no aparecen dibujos de interferencia (moiré)
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch), reducing_gap=2.0)


def fotograma_de(plan, imgs, ev, capas, W, H, insignia=None, sello=None):
    def hacer(t, k_frame):
        b = next((x for x in plan if x["ini"] <= t < x["ini"] + x["dur"]), plan[-1])
        p, lt, dur = b["p"], t - b["ini"], b["dur"]
        f = suave(lt / dur)
        c = p.get("camara", {})
        z0, z1 = c.get("zoom", [1.0, 1.0])
        (ax, ay), (bx, by) = c.get("centro", [[0.5, 0.5], [0.5, 0.5]])
        base = imgs[p["id"]]
        if p.get("parpadeo"):
            for t0, d in ((0.32, 0.03), (0.36, 0.015), (0.72, 0.05)):
                if t0 * dur <= lt < (t0 + d) * dur:
                    base = imgs[p["id"] + "_alt"]
        dx = dy = 0.0
        for s, d, amp in p.get("temblor", []):
            s = momento(s, dur)
            if s <= lt < s + d:
                caida = 1 - (lt - s) / d
                r = np.random.default_rng(k_frame)
                dx, dy = (r.random() - 0.5) * 2 * amp * caida, (r.random() - 0.5) * 2 * amp * caida
        img = camara(base, W, H, z0 + (z1 - z0) * f, ax + (bx - ax) * f, ay + (by - ay) * f, dx, dy)
        if p.get("ceniza"):
            arr = np.array(img)
            capas.ceniza(arr, t)
            img = Image.fromarray(arr)
        # sin fundido ni rótulo: el primer fotograma ya es la escena
        # sello con el % de votos, estampado encima de la primera escena (del episodio 2 en adelante)
        if sello is not None and b is plan[0] and 0.15 <= lt < 1.9:
            e = 1.0 + 0.35 * max(0.0, 1 - (lt - 0.15) / 0.12)            # golpe de tampón: entra grande y asienta
            alfa = 1.0 if lt < 1.6 else 1 - (lt - 1.6) / 0.3
            s = sello if e == 1.0 else sello.resize((int(W * e), int(H * e)), Image.BILINEAR).crop(
                (int(W * (e - 1) / 2), int(H * (e - 1) / 2), int(W * (e - 1) / 2) + W, int(H * (e - 1) / 2) + H))
            if alfa < 1:
                s = s.copy()
                s.putalpha(s.getchannel("A").point(lambda v: int(v * alfa)))
            img = img.convert("RGB")
            img.paste(s, (0, 0), s)
        img = capas.texto(img, t, ev, p.get("marcador"), None, lt, p.get("sub_y", 300), insignia)
        return np.asarray(img)
    return hacer


# ======================= 5. SALIDA =======================
def proceso_vivo(pid):
    if os.name == "nt":
        return str(pid) in subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _cerrojo():
    """Un solo montaje a la vez (dos modelos de voz a la vez agotan la RAM y se caen) y prioridad alta."""
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00000080)  # HIGH
    cerrojo = RAIZ / "trabajo" / "montando.lock"
    cerrojo.parent.mkdir(exist_ok=True)
    if cerrojo.exists():
        try:
            pid = int(cerrojo.read_text().strip())
            if proceso_vivo(pid) and pid != os.getpid():
                raise SystemExit(f"Ya hay un montaje en marcha (PID {pid}). Espera a que termine.")
        except ValueError:
            pass
    cerrojo.write_text(str(os.getpid()))
    import atexit
    atexit.register(lambda: cerrojo.unlink(missing_ok=True))


def montar(ruta_guion, previa=False, solo_audio=False):
    _cerrojo()
    g = json.loads(Path(ruta_guion).read_text(encoding="utf-8"))
    nombre = Path(ruta_guion).stem
    W, H, FPS = (540, 960, 12) if previa else (1080, 1920, 24)
    if g.get("sello"):   # el tampón suena al caer
        g["planos"][0].setdefault("sonidos", []).append({"s": "golpe_grave", "en": 0.15, "vol": 0.45})
    if g.get("eco"):     # comentario destacado del episodio anterior, justo antes de las tarjetas
        g["planos"].insert(len(g["planos"]) - 1, {
            "id": "eco", "imagen": "eco", "eco": g["eco"], "voces": [], "min": 2.8, "pausa": 0, "sin_subtitulos": True,
            "camara": {"zoom": [1.0, 1.05], "centro": [[0.5, 0.5], [0.5, 0.48]]},
            "sonidos": [{"s": "clac_casete", "en": 0.05, "vol": 0.6}, {"s": "siseo", "en": 0.0, "dur": 2.8, "vol": 0.4}]})
    trabajo = RAIZ / "trabajo" / nombre
    salida = RAIZ / "salida" / nombre
    salida.mkdir(parents=True, exist_ok=True)
    t_ini = time.time()

    log("1/5 Escenas")
    imgs = escenas(g, W, H, trabajo / f"escenas_{W}")
    log("2/5 Voz")
    audio = voces(g, trabajo)
    plan, total = linea_de_tiempo(g, audio)
    tope = g.get("duracion_max", 60)
    objetivo = tope                                  # el episodio dura hasta 60 s; el cierre de PayPal va DESPUÉS
    if total > objetivo:                             # 1) pausas más cortas
        for p in g["planos"]:
            p["pausa"] = min(p.get("pausa", 0.3), g.get("pausa_max", 0.12))
            p["voz_en"] = min(p.get("voz_en", 0.25), min(0.08, g.get("pausa_max", 0.08)))
        plan, total = linea_de_tiempo(g, audio)
        log(f"     pausas recortadas: {total:.1f} s")
    if total > objetivo:                             # 2) voz un poco más rápida (sin cambiar el tono), como mucho +12 %
        f = min(g.get("acelerar_max", 1.04), total / objetivo * 1.01)   # 8 dic 2026: casi nada (la voz del EP 1 no se aceleraba)
        audio = {k: _tempo(a, f) for k, a in audio.items()}
        plan, total = linea_de_tiempo(g, audio)
        log(f"     voz acelerada ×{f:.2f}: {total:.1f} s")
    if tope < total <= tope + 5 and not g.get("acelerar_max"):
        log(f"     dura {total:.1f} s: lo dejo así antes que acelerar la voz")
        tope = total
    if total > tope:
        detalle = " · ".join(f"plano {b['p']['id']}: {b['dur']:.1f} s" for b in plan)
        raise SystemExit(f"El vídeo dura {total:.1f} s y el máximo es {tope} s. Acorta el texto de algún plano. {detalle}")
    log(f"     duración: {total:.1f} s")
    log("3/5 Sonido")
    wav = mezcla(plan, total, trabajo / "mezcla.wav")
    ev = subtitulos(plan)
    srt(ev, salida / f"{nombre}.srt")

    destino = salida / (f"{nombre}_PREVIA.mp4" if previa else f"{nombre}.mp4")
    if solo_audio and destino.exists():
        # cambia solo la pista de sonido del vídeo ya hecho, sin volver a dibujar ni un fotograma
        tmp = destino.with_name(destino.stem + "_tmp.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(destino), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(tmp)],
                       check=True)
        tmp.replace(destino)
        log(f"Sonido cambiado en {(time.time() - t_ini):.0f} s → {destino}")
        return destino

    log("4/5 Imagen y codificación")
    capas = Capas(W, H)
    sello = grafismo.sello_capa(g["sello"], W, H) if g.get("sello") else None
    hacer = fotograma_de(plan, imgs, ev, capas, W, H, g.get("insignia"), sello)
    destino = salida / (f"{nombre}_PREVIA.mp4" if previa else f"{nombre}.mp4")
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-i", str(wav), "-map", "0:v", "-map", "1:a",
                             "-c:v", "libx264", "-preset", "veryfast" if previa else "medium", "-crf", "26" if previa else "21",
                             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                             "-shortest", "-movflags", "+faststart", str(destino)], stdin=subprocess.PIPE)
    nf = int(total * FPS)
    for k in range(nf):
        proc.stdin.write(np.ascontiguousarray(hacer(k / FPS, k)).tobytes())
        if k % (FPS * 10) == 0:
            log(f"     {k / FPS:5.1f} / {total:.1f} s")
    proc.stdin.close()
    proc.wait()

    # cierre: me gusta · sígueme · PayPal (marca\cta_final.mp4), SIEMPRE después del minuto de episodio
    cta = RAIZ / "marca" / "cta_final.mp4"
    if not previa and g.get("cta", True) and cta.exists():
        log("     añadiendo el cierre (me gusta · sígueme · PayPal)")
        tmp = destino.with_name(destino.stem + "_cta.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(destino), "-i", str(cta), "-filter_complex",
                        "[0:v]fps=24,format=yuv420p[v0];[1:v]fps=24,format=yuv420p[v1];"
                        "[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];"
                        "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]",
                        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tmp)], check=True)
        tmp.replace(destino)

    log("5/5 Revisión y textos")
    hoja = salida / f"{nombre}{'_PREVIA' if previa else ''}_hoja.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(destino), "-vf", "fps=1/2,scale=216:384,tile=10x6",
                    "-frames:v", "1", str(hoja)], check=True)
    if not previa:
        textos(g, plan, imgs, salida, nombre, total)
    log(f"Hecho en {(time.time() - t_ini) / 60:.1f} min → {destino}")
    return destino


def textos(g, plan, imgs, salida, nombre, total):
    pub = g.get("publicacion", {})
    (salida / "PUBLICAR.txt").write_text(
        f"TÍTULO (igual en las 3 plataformas, el analista lo usa para agrupar votos):\n{g['titulo']}\n\n"
        f"TEXTO / DESCRIPCIÓN:\n{pub.get('texto', '')}\n\nCOMENTARIO FIJADO:\n{pub.get('comentario_fijado', '')}\n\n"
        f"SUBTÍTULOS: {nombre}.srt (súbelo en YouTube para que se lean sin sonido)\n", encoding="utf-8")
    port = g.get("portada")
    if port:
        img = imgs[port["plano"]].resize((1080, 1920), Image.LANCZOS)
        d = ImageDraw.Draw(img)
        f = fuente(170)
        caja = d.textbbox((0, 0), port["texto"], font=f)
        d.text(((1080 - caja[2]) / 2, 1460), port["texto"], font=f, fill=C_VERDE, stroke_width=12, stroke_fill=C_TINTA)
        f2 = fuente(60, b"SemiBold Condensed")
        sub = (f"{g.get('serie', 'COTA −40')} · PARTE {g['parte']}" if g.get("parte") else
               f"{g.get('serie', 'COTA −40')} · {g.get('insignia', '')}").strip(" ·").replace("−", "–")
        caja = d.textbbox((0, 0), sub, font=f2)
        d.text(((1080 - caja[2]) / 2, 1660), sub, font=f2, fill=C_PAPEL, stroke_width=6, stroke_fill=C_TINTA)
        img.save(salida / f"{nombre}_portada.jpg", quality=92)
    (salida / "LEEME.md").write_text(
        f"# {g.get('serie', 'COTA −40')} · {g.get('miniserie', '')} · parte {g.get('parte', '-')}\n\n"
        f"- `{nombre}.mp4`: vídeo final 1080x1920, 24 fps, {total:.0f} s, audio normalizado a -14 LUFS\n"
        f"- `{nombre}.srt`: subtítulos\n- `{nombre}_portada.jpg`: portada\n- `{nombre}_hoja.jpg`: un fotograma cada 2 s para revisar\n"
        f"- `PUBLICAR.txt`: título, texto, comentario fijado\n\n"
        f"Todo generado con código (motor de grabado + voz Chatterbox local + sonido sintetizado). Se rehace con:\n"
        f"`python motor\\montar.py guion\\{nombre}.json`\n", encoding="utf-8")


if __name__ == "__main__":
    montar(sys.argv[1], previa="--previa" in sys.argv, solo_audio="--solo-audio" in sys.argv)
