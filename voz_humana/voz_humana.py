"""Voz humana para COTA −40 con Chatterbox Multilingual (versión española de España, licencia MIT).
Funciona en local, sin internet una vez descargado el modelo.

  env\\Scripts\\python.exe voz_humana.py guion.json carpeta_salida [--rehacer]
guion.json = [{"id": "01", "texto": "...", "voz": "narrador", "intensidad": 0.6}, ...]  → carpeta_salida\\01.wav

Voces de referencia (voces\\): muestras oficiales que Resemble AI publica para su demo.
  narrador → es_m1.flac (hombre)   ·   mujer → es_es_f1.wav
Para usar tu voz: graba 10–15 s leyendo con calma, guárdala como voces\\mia.wav y pon "voz": "mia".
"""
import json
import re
import os
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
os.environ.setdefault("HF_HOME", str(AQUI / "hf"))
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
sys.path.insert(0, str(AQUI / "space"))

VOCES = {
    "narrador": AQUI / "voces" / "es_m1.flac",                 # 8 dic 2026: LA VOZ DEL EP 1 (el dueño la quiere siempre)
    "narrador_viejo": AQUI / "voces" / "es_narrador_viejo.wav", # LibriVox «voz 3» (EP 2-8): al dueño le gusta menos
    "viejo": AQUI / "voces" / "es_viejo_temblor.wav",          # LibriVox (dominio público) · voz mayor con temblor
    "narrador_antiguo": AQUI / "voces" / "es_m1.flac",
    "hombre": AQUI / "voces" / "es_m1.flac",
    "mujer": AQUI / "voces" / "es_es_f1.wav",
    "narrador_oscuro": AQUI / "voces" / "es_m1_oscuro.wav",
    "mia": AQUI / "voces" / "mia.wav",
}


def recortar(a, sr):
    """Quita el silencio del principio y del final de un trozo (deja 60 ms)."""
    import numpy as np
    umbral = max(np.abs(a).max() * 0.02, 1e-4)
    voz = np.where(np.abs(a) > umbral)[0]
    if len(voz) == 0:
        return a
    m = int(0.06 * sr)
    return a[max(voz[0] - m, 0): voz[-1] + m]


INTENTOS = int(os.environ.get("VOZ_INTENTOS", 3))   # 8 dic 2026: como en el EP 1 (3 tomas, frases enteras)
PLAN_B = os.environ.get("VOZ_PLAN_B") == "1"         # decir frase a frase la deja entrecortada: apagado
_oido = None


def _normal(t):
    import unicodedata
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    numeros = {"cero", "uno", "una", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once",
               "doce", "trece", "catorce", "quince", "veinte", "treinta", "cuarenta", "cincuenta", "cien", "mil", "y"}
    # los números se ignoran: Whisper escribe «3:12» donde el guion dice «tres y doce»
    return [p for p in re.sub(r"[^a-z0-9ñ ]+", " ", t).split() if not p.isdigit() and p not in numeros]


def calidad(audio, sr, texto):
    """0–1: parecido entre lo que dice la toma (según Whisper) y el texto, penalizando ritmos imposibles."""
    global _oido
    import difflib
    import numpy as np
    if _oido is None:
        from faster_whisper import WhisperModel
        carpeta = AQUI / "whisper_small"             # carpeta normal (Windows no deja crear accesos directos)
        if not (carpeta / "model.bin").exists():
            from huggingface_hub import snapshot_download
            snapshot_download("Systran/faster-whisper-small", local_dir=str(carpeta))
        _oido = WhisperModel(str(carpeta), device="cpu", compute_type="int8")
    import librosa
    a16 = librosa.resample(audio.astype(np.float32), orig_sr=sr, target_sr=16000)
    segs, _ = _oido.transcribe(a16, language="es", beam_size=1, vad_filter=False, word_timestamps=True,
                               condition_on_previous_text=False)
    segs = list(segs)
    oido = " ".join(s.text for s in segs)
    esperado, escuchado = _normal(texto), _normal(oido)
    nota = difflib.SequenceMatcher(None, esperado, escuchado).ratio()
    # palabra a palabra: cada palabra del guion tiene que oírse casi igual («odeo» en vez de «oído» suspende)
    for p in esperado:
        if len(p) >= 3 and escuchado:
            parecido = max(difflib.SequenceMatcher(None, p, q).ratio() for q in escuchado)
            if parecido < 0.75:
                nota *= 0.8
    # pronunciación dudosa: Whisper duda de alguna palabra
    probs = [w.probability for s in segs for w in (s.words or [])]
    if probs and min(probs) < 0.35:
        nota *= 0.85
    dur = len(audio) / sr
    letras = max(1, len(re.sub(r"\s", "", texto)))
    ritmo = letras / max(dur, 0.1)                   # letras por segundo: el habla normal va de ~8 a ~20
    if ritmo < 6 or ritmo > 24:
        nota *= 0.6
    return nota


def main():
    import numpy as np
    import soundfile as sf
    import torch
    # el PC se dedica a esto: prioridad alta y todos los hilos del procesador
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00000080)  # HIGH
    torch.set_num_threads(os.cpu_count() or 4)
    torch.set_num_interop_threads(1)
    from chatterbox.src.chatterbox.tts import ChatterboxTTS

    guion = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    salida = Path(sys.argv[2])
    salida.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    modelo = ChatterboxTTS.from_pretrained("cpu")
    print(f"modelo cargado en {time.time() - t0:.0f} s", flush=True)
    for linea in guion:
        destino = salida / f"{linea['id']}.wav"
        if destino.exists() and "--rehacer" not in sys.argv:
            continue
        voz = VOCES.get(linea.get("voz", "narrador"), Path(linea.get("voz", "")))
        if not voz.exists():
            voz = VOCES["narrador"]
        if "semilla" in linea:
            torch.manual_seed(int(linea["semilla"]))
        t = time.time()
        # suspense: cada frase se dice por separado y se deja un silencio entre ellas
        if linea.get("trocear", False):
            trozos = [x.strip() for x in re.split(r"(?<=[.?!…:])\s+", linea["texto"]) if x.strip()]
        else:
            trozos = [linea["texto"]]
        hueco = np.zeros(int(modelo.sr * linea.get("silencio", 0.55)), np.float32)
        def decir(trozo, tomas):
            # control de calidad: Whisper escucha cada toma; si no dice lo que debe (o el ritmo es raro), se repite
            mejor, nota_mejor = None, -1.0
            for intento in range(tomas):
                if intento:
                    torch.manual_seed(int(linea.get("semilla", 7)) + 101 * intento)
                wav = modelo.generate(trozo, language_id="es", audio_prompt_path=str(voz),
                                      exaggeration=linea.get("intensidad", 0.55), cfg_weight=linea.get("ritmo", 0.45),
                                      temperature=linea.get("temperatura", 0.8))
                a_t = recortar(wav.squeeze(0).cpu().numpy().astype(np.float32), modelo.sr)
                nota = calidad(a_t, modelo.sr, trozo)
                if nota > nota_mejor:
                    mejor, nota_mejor = a_t, nota
                if nota >= 0.8:
                    break
                print(f"   toma {intento + 1} floja ({nota:.2f}), repito…", flush=True)
            return mejor, nota_mejor

        partes = []
        for k, trozo in enumerate(trozos):
            mejor, nota = decir(trozo, INTENTOS)
            frases = [x.strip() for x in re.split(r"(?<=[.?!…:;])\s+", trozo) if x.strip()]
            if PLAN_B and nota < 0.8 and len(frases) > 1:     # plan B: frase por frase, que salen mucho más limpias
                print(f"   ninguna toma pasó ({nota:.2f}): la digo frase a frase", flush=True)
                trozos_b = [decir(f, INTENTOS) for f in frases]
                if min(n for _, n in trozos_b) > nota:
                    pausa = np.zeros(int(modelo.sr * 0.3), np.float32)
                    mejor = np.concatenate([x for a, _ in trozos_b for x in (a, pausa)][:-1])
            partes.append(mejor)
            if k < len(trozos) - 1:
                partes.append(hueco)
        borde = np.zeros(int(modelo.sr * 0.25), np.float32)
        a = np.concatenate([borde, *partes, borde])
        a = a / max(1.0, float(np.abs(a).max()) / 0.95)
        sf.write(str(destino), a, modelo.sr)
        print(f"ok {destino.name}: {len(a) / modelo.sr:.1f} s de voz en {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
