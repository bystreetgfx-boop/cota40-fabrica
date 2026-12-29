"""Voz de COTA −40 generada en local con MeloTTS español (voz base genérica, sin clonar a nadie).
Usa el entorno ya instalado en F:\\PZF_MEDIA\\04_MODELOS\\voz_personal (solo lo lee, no toca nada de PZF).

  <python del entorno> voz.py guion.json carpeta_salida [--rehacer]
guion.json = [{"id": "01", "texto": "...", "velocidad": 0.9}, ...]  → carpeta_salida\\01.wav …

Control de calidad: MeloTTS a veces devuelve una frase rota (empieza con un chasquido saturado o se corta
antes de terminar). Cada frase se comprueba y, si falla, se regenera con una velocidad un poco distinta.
Los efectos (voz grave, cinta de 1986, voz tras la puerta) se aplican después con ffmpeg en montar.py.
"""
import json
import os
import sys
from pathlib import Path

VOZ = Path(r"F:\PZF_MEDIA\04_MODELOS\voz_personal")
HF = Path(r"F:\PZF_MEDIA\04_MODELOS\huggingface")
os.environ.update({"HF_HOME": str(HF), "HF_HUB_CACHE": str(HF / "hub"), "HF_HUB_OFFLINE": "1",
                   "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1", "OMP_NUM_THREADS": "2"})
sys.path.insert(0, str(VOZ / "src" / "MeloTTS"))


def problemas(ruta):
    """Devuelve una lista de fallos de la frase (vacía si está bien)."""
    import numpy as np
    import soundfile as sf
    a, sr = sf.read(str(ruta), dtype="float32")
    if a.ndim > 1:
        a = a.mean(axis=1)
    if len(a) < sr * 0.4:
        return ["demasiado corta"]
    db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    pico = float(np.max(np.abs(a)))
    malos = []
    if pico >= 0.99:
        malos.append("saturada")
    if db(a[: int(0.03 * sr)]) > -35:
        malos.append("empieza de golpe")
    if db(a[-int(0.12 * sr):]) > -45:
        malos.append("se corta al final")
    return malos


def main():
    import torch
    from melo.api import TTS
    torch.set_num_threads(2)
    guion = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    salida = Path(sys.argv[2])
    salida.mkdir(parents=True, exist_ok=True)
    pesos = VOZ / "pesos" / "MeloTTS-Spanish"
    modelo = TTS(language="ES", device="cpu", use_hf=False,
                 config_path=str(pesos / "config.json"), ckpt_path=str(pesos / "checkpoint.pth"))
    hablante = modelo.hps.data.spk2id["ES"]
    for linea in guion:
        destino = salida / f"{linea['id']}.wav"
        if destino.exists() and "--rehacer" not in sys.argv and not problemas(destino):
            continue
        base = linea.get("velocidad", 1.0)
        for intento, ajuste in enumerate((1.0, 0.97, 1.03, 0.94)):
            texto = linea["texto"] if intento < 2 else linea["texto"].rstrip(".!?…") + "…"
            modelo.tts_to_file(texto, speaker_id=hablante, output_path=str(destino), speed=base * ajuste, quiet=True)
            fallos = problemas(destino)
            if not fallos:
                break
            print(f"  repito {destino.name}: {', '.join(fallos)}", flush=True)
        print("ok" if not fallos else "AVISO (se queda la última)", destino.name, flush=True)


if __name__ == "__main__":
    main()
