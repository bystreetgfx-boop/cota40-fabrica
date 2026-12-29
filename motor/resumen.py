"""RESUMEN DE MEDIODÍA (15 s): un segundo vídeo al día que recuerda que la votación sigue abierta.
  python resumen.py            → monta y publica el resumen del último episodio (YouTube Shorts + Facebook Reels)
  python resumen.py --prueba   → solo lo monta (PRUEBAS\\resumen_prueba.mp4)
Lo lanza GitHub Actions a las 13:00 UTC (tarea «resumen»).

Montaje: los últimos 15 s del episodio antes del PayPal, de un tirón (el giro final + la pregunta A/B), con un rótulo arriba: «¿YA HAS VOTADO? · QUEDAN N H». El título lleva «COTA -40 · EP n ·», así que los votos
que lleguen en sus comentarios cuentan para ese episodio."""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "analista"))
import comun  # noqa: E402
from tipografia import letra  # noqa: E402

ESTADO = RAIZ / "trabajo" / "piloto_estado.json"
HECHOS = RAIZ / "trabajo" / "resumenes.json"
VERDE, NEGRO = (182, 255, 59), (14, 14, 12)
TRAMO, CTA = 15.0, 4.6        # segundos (el PayPal del final dura 4,5 s)


def leer(p, defecto):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return defecto


def duracion(video):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(video)], capture_output=True, text=True).stdout or 0)


def horas_que_quedan(cfg, ahora=None):
    ahora = ahora or dt.datetime.now()
    hh, mm = (int(x) for x in cfg.get("publicar", {}).get("hora_fija", "00:35").split(":"))
    sale = dt.datetime.combine(ahora.date(), dt.time(hh, mm))
    if sale <= ahora:
        sale += dt.timedelta(days=1)
    return max(1, round((sale - ahora).total_seconds() / 3600))


def rotulo(destino, horas):
    """Franja de arriba (1080x260, transparente) con el aviso."""
    im = Image.new("RGBA", (1080, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((70, 40, 1010, 230), radius=26, fill=NEGRO + (235,), outline=VERDE + (255,), width=6)
    for texto, tam, y, color in (("¿YA HAS VOTADO?", 86, 52, VERDE), (f"QUEDAN {horas} H · COMENTA A O B", 56, 150, (240, 236, 220))):
        f = letra(tam)
        while d.textlength(texto, font=f) > 880 and tam > 30:
            tam -= 4
            f = letra(tam)
        d.text(((1080 - d.textlength(texto, font=f)) / 2, y), texto, font=f, fill=color)
    im.save(destino)
    return destino


def montar(video, salida, horas):
    D = duracion(video)
    if D < TRAMO + CTA + 5:
        raise SystemExit(f"el episodio dura {D:.1f} s: demasiado corto para el resumen")
    ini = D - CTA - TRAMO
    png = rotulo(salida.with_suffix(".png"), horas)
    filtro = (f"[0:v]trim={ini:.2f}:{D - CTA:.2f},setpts=PTS-STARTPTS[v];"
              f"[0:a]atrim={ini:.2f}:{D - CTA:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.25[a];"
              f"[v][1:v]overlay=0:70[vo]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(png), "-filter_complex", filtro,
                    "-map", "[vo]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(salida)],
                   check=True)
    return salida


def video_del_episodio(h):
    """En el PC está en salida/; en la nube se baja del almacén (release «videos»)."""
    nombre = Path(h.get("ruta_guion") or "").stem or f"ep{h['ep']:02d}_{h['guion']}"
    local = RAIZ / "salida" / nombre / f"{nombre}.mp4"
    if local.exists():
        return local, nombre
    destino = RAIZ / "trabajo" / f"{nombre}.mp4"
    if not destino.exists():
        import almacen
        almacen.traer(f"{nombre}.mp4", destino)
    return (destino if destino.exists() else None), nombre


def main(prueba=False):
    if not prueba and not (RAIZ / "NUBE_EPISODIOS").exists():   # 29 dic 2026: publicación en pausa (giro a Shorts en inglés)
        print("publicación en pausa (falta NUBE_EPISODIOS): no se hace resumen")
        return
    cfg = comun.cargar_config()
    estado = leer(ESTADO, {})
    if not estado.get("historial"):
        print("aún no hay episodios")
        return
    h = estado["historial"][-1]
    n = h["ep"]
    hechos = leer(HECHOS, {})
    if str(n) in hechos and not prueba:
        print(f"el resumen del EP {n} ya se publicó")
        return
    if (dt.datetime.now() - dt.datetime.fromisoformat(h["fecha"])).total_seconds() > 22 * 3600 and not prueba:
        print(f"el EP {n} tiene más de 22 h: su votación ya está cerrando, no hago resumen")
        return
    video, nombre = video_del_episodio(h)
    if not video:
        print(f"no encuentro el vídeo de {nombre}")
        return
    horas = horas_que_quedan(cfg)
    salida = (RAIZ / "PRUEBAS" / "resumen_prueba.mp4") if prueba else (RAIZ / "trabajo" / f"resumen_ep{n:02d}.mp4")
    salida.parent.mkdir(parents=True, exist_ok=True)
    montar(video, salida, horas)
    print(f"resumen montado: {salida} ({duracion(salida):.1f} s)")
    if prueba:
        return

    g = leer(h.get("ruta_guion") and (RAIZ / "trabajo" / "auto" / f"{nombre}.json"), {})
    tj = next((p["tarjetas"] for p in g.get("planos", []) if p.get("tarjetas")), {})
    titulo = f"COTA -40 · EP {n} · ¿A o B? Quedan {horas} h para votar"
    yt_ep = (h.get("ids") or {}).get("youtube")
    texto = (f"⏳ La votación del EP {n} cierra en {horas} horas. Sin votos, la historia se para.\n"
             f"A = {tj.get('A', 'opción A')}  ·  B = {tj.get('B', 'opción B')}\n"
             f"Comenta A o B 👇" + (f"\n\n▶️ Episodio completo: https://youtu.be/{yt_ep}" if yt_ep else "") +
             "\n\n#historiasdeterror #terror #shorts")
    comentario = f"🗳️ ¿A o B? Quedan {horas} h. Lo más votado decide el EP {n + 1}."
    import publicar
    ids = {}
    try:
        ids["youtube"] = publicar.youtube(cfg, salida, titulo, texto)
        publicar.youtube_extras(cfg, ids["youtube"], comentario, lista=False)
    except Exception as e:
        print("youtube: ERROR", e)
    if (RAIZ / "PAUSA_FACEBOOK").exists():  # 3 dic 2026: Facebook de COTA a mano → el recordatorio no se sube solo
        print("facebook: en pausa (PAUSA_FACEBOOK)")
    else:
        try:
            ids["facebook"] = publicar.facebook(cfg, salida, f"{titulo}\n\n{texto}")
            publicar.facebook_comentar(cfg, ids["facebook"], comentario)
        except Exception as e:
            print("facebook: ERROR", e)
    hechos[str(n)] = {"fecha": dt.datetime.now().isoformat(timespec="minutes"), "ids": ids, "titulo": titulo}
    HECHOS.write_text(json.dumps(hechos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"resumen del EP {n} publicado: {ids}")


if __name__ == "__main__":
    main(prueba="--prueba" in sys.argv)
