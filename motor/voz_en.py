"""VOZ EN INGLÉS (29 dic 2026): Kokoro-82M (licencia Apache 2.0), gratis y en CPU. Voces de fábrica: no se clona a nadie.
Da el instante exacto de cada palabra, y con eso los subtítulos van clavados a la voz.

Cada personaje tiene su voz y su sala; cada frase puede llevar un tono ("mood"): normal, slow, tense o whisper.
"""
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np

SR = 48000
REPO = "hexgrad/Kokoro-82M"
# personaje: (voz de fábrica, velocidad, filtro de ffmpeg)
PERSONAJES = {
    "narrator": ("af_heart", 1.0, "highpass=f=70,equalizer=f=180:t=q:w=1:g=2,aecho=0.8:0.5:28:0.06"),
    "tape": ("bm_george", 0.92, "highpass=f=380,lowpass=f=3300,vibrato=f=0.7:d=0.03,acompressor=threshold=0.1:ratio=4,volume=1.5"),
    "dani": ("am_puck", 0.95, "lowpass=f=1900,aecho=0.8:0.7:70:0.28,volume=1.6"),
    "ramiro": ("bm_lewis", 0.90, "asetrate=24000*0.94,aresample=48000,atempo=1.03,aecho=0.8:0.6:45:0.14"),
    "nerea": ("af_sky", 0.90, "asetrate=24000*1.12,aresample=48000,atempo=0.92,aecho=0.8:0.7:90:0.25"),
    "lucia": ("af_bella", 1.0, "highpass=f=80,aecho=0.8:0.5:35:0.10"),
    "line": ("am_michael", 0.95, "highpass=f=450,lowpass=f=2800,acrusher=bits=10:mode=log:aa=1,volume=1.6"),
}
MOOD = {"normal": 1.0, "slow": 0.86, "tense": 1.12, "whisper": 0.95}
SUSURRO = "af_nicole"          # voz de fábrica que habla en susurros
_tuberias = {}


def _tuberia(voz):
    from kokoro import KPipeline
    idioma = "b" if voz.startswith("b") else "a"
    if idioma not in _tuberias:
        modelo = next(iter(_tuberias.values())).model if _tuberias else True
        _tuberias[idioma] = KPipeline(lang_code=idioma, repo_id=REPO, model=modelo)
    return _tuberias[idioma]


def _ajustes(linea):
    voz, vel, filtro = PERSONAJES[linea["who"]]
    mood = linea.get("mood", "normal")
    if mood == "whisper" and voz.startswith("af"):
        voz = SUSURRO
    return linea.get("voice", voz), round(vel * MOOD[mood] * linea.get("speed", 1.0), 3), filtro


def hablar(linea, cache):
    """→ (audio 48 kHz mono float32, [(palabra, inicio, fin)])"""
    cache.mkdir(parents=True, exist_ok=True)
    texto = re.sub(r"[*]", "", linea["text"]).replace("−", "minus ").strip()
    voz, vel, filtro = _ajustes(linea)
    clave = hashlib.sha1(json.dumps([texto, voz, vel, filtro, 3]).encode()).hexdigest()[:14]
    fa, fp = cache / f"{clave}.npy", cache / f"{clave}.json"
    if fa.exists() and fp.exists():
        return np.load(fa), [tuple(x) for x in json.loads(fp.read_text(encoding="utf-8"))]
    trozos, palabras, t0 = [], [], 0.0
    for r in _tuberia(voz)(texto, voice=voz, speed=vel):
        a = np.asarray(r.audio, np.float32)
        for tk in r.tokens or []:
            if tk.start_ts is None or tk.end_ts is None:
                if palabras and tk.text and not re.search(r"\w", tk.text):
                    palabras[-1][0] += tk.text
                continue
            if palabras and (not re.search(r"\w", tk.text) or palabras[-1][3] == ""):   # puntuación o contracción: va pegada
                palabras[-1][0] += tk.text
                palabras[-1][2] = t0 + tk.end_ts if re.search(r"\w", tk.text) else palabras[-1][2]
                palabras[-1][3] = tk.whitespace or ""
            else:
                palabras.append([tk.text, t0 + tk.start_ts, t0 + tk.end_ts, tk.whitespace or ""])
        trozos.append(a)
        t0 += len(a) / 24000
    if not trozos:
        raise RuntimeError(f"la voz no generó nada para: {texto!r}")
    a = np.concatenate(trozos)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", "24000", "-ac", "1", "-i", "-", "-af", filtro,
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], input=a.tobytes(), capture_output=True, check=True).stdout
    b = np.nan_to_num(np.frombuffer(raw, np.float32)).copy()
    # algunos filtros cambian un pelo la duración: las palabras se escalan igual
    k = (len(b) / SR) / (len(a) / 24000)
    k = k if abs(k - 1) > 0.03 and "asetrate" in filtro else 1.0
    pal = [(w, round(i * k, 3), round(f * k, 3)) for w, i, f, _ in palabras]
    # fuera el silencio de los extremos
    env = np.convolve(np.abs(b), np.ones(960, np.float32) / 960, mode="same")
    idx = np.where(env > env.max() * 0.02)[0]
    ini = max(0, idx[0] - int(0.03 * SR))
    fin = min(len(b), idx[-1] + int(0.12 * SR))
    b = b[ini:fin]
    b[:240] *= np.linspace(0, 1, 240)
    b[-2400:] *= np.linspace(1, 0, 2400)
    sonando = np.abs(b) > 0.01
    b *= 0.13 / max(1e-6, float(np.sqrt(np.mean(b[sonando] ** 2))))
    pal = [(w, max(0.0, i - ini / SR), max(0.05, f - ini / SR)) for w, i, f in pal]
    np.save(fa, b.astype(np.float32))
    fp.write_text(json.dumps(pal), encoding="utf-8")
    return b.astype(np.float32), pal


if __name__ == "__main__":     # muestras: python voz_en.py <carpeta>
    import sys

    import soundfile as sf
    destino = Path(sys.argv[1])
    frase = "My brother is knocking on the bunker door. The problem is... he's asleep right behind me."
    for v in ("af_heart", "af_bella", "am_michael", "am_fenrir", "am_onyx", "bm_george"):
        PERSONAJES["x"] = (v, 1.0, "highpass=f=70,aecho=0.8:0.5:28:0.06")
        a, p = hablar({"who": "x", "text": frase}, destino / "cache")
        sf.write(destino / f"voz_{v}.wav", a, SR)
        print(v, round(len(a) / SR, 2), p[:4])
