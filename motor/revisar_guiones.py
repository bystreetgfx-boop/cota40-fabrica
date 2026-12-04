"""REVISIÓN AUTOMÁTICA DE GUIONES (4 dic 2026): cada guion nuevo o cambiado se monta de prueba
(con voz falsa, en previa, rápido) mucho antes de que le toque salir. Si algo falla, avisa al móvil
el mismo día, no a las 00:35. Recuerda lo ya probado (trabajo/guiones_revisados.json) para no repetir.
  python motor/revisar_guiones.py          → revisa lo nuevo
  python motor/revisar_guiones.py --todo   → revisa todo otra vez"""
import copy
import hashlib
import json
import sys
import traceback
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "analista"))
import numpy as np  # noqa: E402

REVISADOS = RAIZ / "trabajo" / "guiones_revisados.json"
TMP = RAIZ / "PRUEBAS" / "revision_guiones"


def voces_falsas(g, trabajo):
    import montar
    out = {}
    for p in g["planos"]:
        for v in p["voces"]:
            n = max(1, len(v["texto"].split()))
            t = np.arange(int(n * 0.38 * montar.SR)) / montar.SR
            out[v["id"]] = (0.1 * np.sin(2 * np.pi * 180 * t)).astype(np.float32)
    return out


def variantes(g0):
    caminos = list((g0.get("aperturas") or {}).keys()) or [None]
    for cam in caminos:
        g = copy.deepcopy(g0)
        if cam:
            g["planos"] = [g["aperturas"][cam]] + g["planos"]
        g.pop("aperturas", None)
        yield cam, g


def probar(ruta):
    import montar
    import piloto
    import guionista_nube
    g0 = json.loads(ruta.read_text(encoding="utf-8"))
    fallos = []
    for cam, g in variantes(g0):
        nombre = ruta.stem + (f"_{cam}" if cam else "")
        try:
            for f in guionista_nube.validar(g):
                fallos.append(f"{nombre}: {f}")
        except Exception as e:
            fallos.append(f"{nombre}: validar falló ({e})")
        g["insignia"] = "EP 9"
        g["duracion_max"] = 60
        try:
            piloto.llamada_a_votar(g, 9)
            TMP.mkdir(parents=True, exist_ok=True)
            tmp = TMP / f"{nombre}.json"
            tmp.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
            montar.montar(str(tmp), previa=True)
        except BaseException as e:
            fallos.append(f"{nombre}: el montaje falla: {type(e).__name__}: {str(e)[:200]}")
            traceback.print_exc(limit=4)
    return fallos


def main(todo=False):
    import montar
    montar.voces = voces_falsas
    try:
        hechos = json.loads(REVISADOS.read_text(encoding="utf-8"))
    except Exception:
        hechos = {}
    try:   # lo que ya salió no se revisa (solo importa lo que puede tocar mañana o más adelante)
        emitidos = {h.get("guion") for h in json.loads((RAIZ / "trabajo" / "piloto_estado.json").read_text(encoding="utf-8")).get("historial", [])}
    except Exception:
        emitidos = set()
    rutas = [r for r in sorted((RAIZ / "guion").glob("*.json"))
             if r.name != "arbol.json" and not r.stem.startswith(("especial", "muestra")) and r.stem not in emitidos]
    todos_fallos = []
    for r in rutas:
        huella = hashlib.sha1(r.read_bytes()).hexdigest()[:12]
        if not todo and hechos.get(r.name, {}).get("huella") == huella:
            continue
        print(f"probando {r.name}…", flush=True)
        fallos = probar(r)
        hechos[r.name] = {"huella": huella, "ok": not fallos, "fallos": fallos}
        print("  OK" if not fallos else "  FALLOS:\n   " + "\n   ".join(fallos), flush=True)
        todos_fallos += fallos
        REVISADOS.parent.mkdir(parents=True, exist_ok=True)
        REVISADOS.write_text(json.dumps(hechos, ensure_ascii=False, indent=2), encoding="utf-8")
    if todos_fallos:
        try:
            import comun
            comun.avisar_ntfy(comun.cargar_config(), "Guiones con fallos (se ven antes de que les toque salir):\n- "
                              + "\n- ".join(todos_fallos[:8]), titulo="COTA −40 · revisión de guiones",
                              etiqueta="warning", prioridad=4)
        except Exception as e:
            print("no pude avisar:", e)
    print(f"revisión terminada: {len(todos_fallos)} fallos")


if __name__ == "__main__":
    main(todo="--todo" in sys.argv)
