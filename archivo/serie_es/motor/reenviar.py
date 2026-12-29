"""Tras la tarea «muestra»: los guion/muestra_*.json con "enviar_ntfy": [...] se mandan al móvil por ntfy
(vídeo + texto para subir a mano). No publica nada en ninguna red."""
import glob
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "analista"))
import comun  # noqa: E402
import publicar  # noqa: E402

cfg = comun.cargar_config()
for f in sorted(glob.glob(str(RAIZ / "guion" / "muestra_*.json"))):
    g = json.loads(Path(f).read_text(encoding="utf-8"))
    redes = g.get("enviar_ntfy")
    if not redes:
        continue
    nombre = Path(f).stem
    video = RAIZ / "salida" / nombre / f"{nombre}.mp4"
    if not video.exists():
        print("no está el vídeo", video)
        continue
    texto = (g.get("publicacion") or {}).get("texto") or ""
    titulo = g.get("titulo") or nombre
    ligero = publicar.kit_manual(video.parent, video, titulo, texto, redes)   # igual que el aviso automático
    en = cfg.get("enlaces", {})
    lineas = [f"{v} {en[k]}" for k, v in (("youtube", "▶️ YouTube"), ("facebook", "📘 Facebook"))
              if publicar.rellenado(en.get(k))]
    try:
        lista = json.loads(publicar.LISTA_YT.read_text(encoding="utf-8")).get("id")
        lineas.insert(0, f"📺 La serie entera, en orden: https://www.youtube.com/playlist?list={lista}")
    except Exception:
        pass
    if publicar.rellenado(en.get("paypal")):
        lineas.append(f"☕ Apoya al creador: {en['paypal']}")
    pie = ("\n\n" + "\n".join(lineas)) if lineas else ""
    texto_mano = f"{titulo}\n\n{texto}{pie}"
    ok = publicar.ntfy_manual(cfg, video.parent, ligero, titulo, texto_mano, redes)
    print("ntfy", nombre, ok)
