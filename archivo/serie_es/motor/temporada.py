"""TEMPORADA: junta los episodios publicados en un vídeo largo horizontal (16:9) y lo sube a YouTube como vídeo normal.
Lo lanza el piloto solo cada 15 episodios publicados (EPISODIOS_POR_TEMPORADA).

  python temporada.py 1            → monta y sube la temporada 1 (EP 1–15)
  python temporada.py 1 --prueba   → monta con los episodios que haya, en PRUEBAS\\, sin subir

Cada episodio va con un cartel «EPISODIO n» y, al final, qué votó el público. La descripción lleva capítulos
(marcas de tiempo) para que YouTube los muestre en la barra.
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "analista"))

EPISODIOS_POR_TEMPORADA = 15
from tipografia import ruta_ffmpeg  # noqa: E402
FUENTE = ruta_ffmpeg()
PAPEL, TINTA, VERDE = "0xECE4CF", "0x141210", "0xB6FF3B"
ESTADO = RAIZ / "trabajo" / "piloto_estado.json"
HISTORIA = RAIZ / "trabajo" / "historia.json"


def leer(ruta, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True)


def duracion(video):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                                capture_output=True, text=True).stdout or 0)


def _txt(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def cartel(destino, linea1, linea2="", seg=2.5):
    """Cartel negro con texto crema (y verde abajo), mismo formato que los episodios convertidos."""
    filtro = (f"drawtext=fontfile='{FUENTE}':text='{_txt(linea1)}':fontcolor={PAPEL}:fontsize=110:x=(w-text_w)/2:y=(h-text_h)/2-50")
    if linea2:
        filtro += (f",drawtext=fontfile='{FUENTE}':text='{_txt(linea2)}':fontcolor={VERDE}:fontsize=54:x=(w-text_w)/2:y=(h/2)+70")
    ff("-f", "lavfi", "-i", f"color=c={TINTA}:s=1920x1080:d={seg}:r=24", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
       "-vf", filtro + ",format=yuv420p", "-t", str(seg), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(destino))


def horizontal(origen, destino):
    """Vídeo vertical 9:16 → 16:9: el vídeo en el centro y, detrás, él mismo ampliado, desenfocado y oscurecido."""
    ff("-i", str(origen), "-filter_complex",
       "[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=28:4,eq=brightness=-0.28[f];"
       "[0:v]scale=-2:1080[c];[f][c]overlay=(W-w)/2:0,fps=24,format=yuv420p[v]",
       "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(destino))


def episodios_de(temporada, prueba=False):
    """[(n, video, texto del resultado)] de la temporada, en orden."""
    estado, historia = leer(ESTADO, {"historial": []}), leer(HISTORIA, [])
    eligieron = {h["ep"]: h.get("eligieron", "") for h in historia}
    ini, fin = (temporada - 1) * EPISODIOS_POR_TEMPORADA + 1, temporada * EPISODIOS_POR_TEMPORADA
    out = []
    for h in estado.get("historial", []):
        n = h["ep"]
        if ini <= n <= fin:
            nombre = f"ep{n:02d}_{h['guion']}"
            v = RAIZ / "salida" / nombre / f"{nombre}.mp4"
            if not v.exists():                     # en la nube: se baja del almacén de GitHub
                try:
                    import almacen
                    almacen.traer(v.name, v)
                except Exception:
                    pass
            if v.exists():
                out.append((n, v, eligieron.get(n, "")))
    if prueba and not out:                                   # sin historial: usa el EP 1 ya montado
        v = RAIZ / "salida" / "ms01_p1" / "ms01_p1.mp4"
        if v.exists():
            out.append((1, v, "A (Abres a Dani) con 63 votos A y 37 votos B — ejemplo"))
    return sorted(out)


def montar_temporada(temporada, prueba=False):
    eps = episodios_de(temporada, prueba)
    if not eps:
        raise SystemExit("No hay episodios con vídeo para esta temporada")
    carpeta = (RAIZ / "PRUEBAS" if prueba else RAIZ / "salida") / f"temporada_{temporada:02d}"
    tmp = carpeta / "piezas"
    tmp.mkdir(parents=True, exist_ok=True)
    piezas, capitulos, t = [], [], 0.0
    p = tmp / "00_portada.mp4"
    cartel(p, f"COTA −40 · TEMPORADA {temporada}", f"Episodios {eps[0][0]}–{eps[-1][0]} · la historia que decidisteis", 4)
    piezas.append(p); t += duracion(p)
    for n, video, eligieron in eps:
        print(f"  EP {n}…", flush=True)
        c = tmp / f"{n:02d}_a_cartel.mp4"
        cartel(c, f"EPISODIO {n}")
        h = tmp / f"{n:02d}_b_episodio.mp4"
        horizontal(video, h)
        capitulos.append((t, f"Episodio {n}"))
        piezas += [c, h]
        t += duracion(c) + duracion(h)
        if eligieron:
            r = tmp / f"{n:02d}_c_voto.mp4"
            cartel(r, "VOTASTEIS", eligieron.split(" con ")[0][:60], 2.5)
            piezas.append(r); t += duracion(r)
    p = tmp / "99_final.mp4"
    cartel(p, "CONTINUARÁ…", "Vota en los Shorts diarios · cota40.web.app", 4)
    piezas.append(p)
    lista = tmp / "lista.txt"
    lista.write_text("".join(f"file '{x.as_posix()}'\n" for x in piezas), encoding="utf-8")
    final = carpeta / f"COTA40_temporada_{temporada:02d}.mp4"
    ff("-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", "-movflags", "+faststart", str(final))
    marcas = "\n".join(f"{int(s // 60):02d}:{int(s % 60):02d} {nombre}" for s, nombre in capitulos)
    texto = (f"COTA −40 · Temporada {temporada} completa: todos los episodios seguidos, tal y como los decidió el público.\n\n"
             f"Cada día sale un episodio nuevo en Shorts y vosotros votáis A o B en los comentarios.\n\n"
             f"00:00 Inicio\n{marcas}\n\n#historiasdeterror #terror #tudecides #historiasinteractivas #cota40")
    (carpeta / "PUBLICAR.txt").write_text(f"COTA −40 · Temporada {temporada} completa (película)\n\n{texto}\n", encoding="utf-8")
    print(f"Temporada montada: {final} ({duracion(final) / 60:.1f} min)")
    return final, texto


def subir(temporada, final, texto):
    import comun
    import publicar
    cfg = comun.cargar_config()
    vid = publicar.youtube(cfg, final, f"COTA −40 · TEMPORADA {temporada} COMPLETA (película de terror interactiva)", texto,
                           cfg.get("publicar", {}).get("youtube_privacidad", "public"), largo=True)
    estado = leer(ESTADO, {"historial": []})
    estado.setdefault("temporadas", {})[str(temporada)] = {"youtube": vid, "fecha": dt.datetime.now().isoformat(timespec="minutes")}
    for h in estado.get("historial", []):                    # ya pueden borrarse los vídeos de esos episodios
        if (temporada - 1) * EPISODIOS_POR_TEMPORADA < h["ep"] <= temporada * EPISODIOS_POR_TEMPORADA:
            h["en_temporada"] = temporada
    ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Temporada {temporada} subida a YouTube: https://youtu.be/{vid}")
    return vid


if __name__ == "__main__":
    tp = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
    prueba = "--prueba" in sys.argv
    final, texto = montar_temporada(tp, prueba)
    if not prueba:
        subir(tp, final, texto)
