"""Ensayo del árbol entero: prepara cada episodio como lo haría el piloto (sello + comentario de prueba)
y lo monta en vista previa para comprobar que no pasa de 60 s ni falla. No publica nada.
  python ensayo_arbol.py
"""
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import montar  # noqa: E402
import piloto  # noqa: E402

AP = {"ajustes": {"duracion_max": 60, "velocidad_voz": 1.0}}
ECO = {"autor": "@prueba_99", "texto": "creo que Ramiro sabe mucho más de lo que dice, fijaos en su cara"}
CASOS = [("ms01_p2a", 2, "EL 63 %\nABRISTEIS", None), ("ms01_p2b", 2, "EL 58 %\nCERRASTEIS", None),
         ("ms01_p3", 3, "EL 71 %\nLO ECHASTEIS", "2A-A"), ("ms01_p3", 3, "EL 52 %\nLO ENCERRASTEIS", "2A-B"),
         ("ms01_p3", 3, "EL 66 %\nTAPASTEIS LA REJILLA", "2B-A"), ("ms01_p3", 3, "EL 60 %\nBAJASTEIS AL TÚNEL", "2B-B")]

resultados = []
for guion, n, sello, camino in CASOS:
    ruta = piloto.preparar(None, guion, n, sello, ECO, camino, AP)
    ruta = ruta.replace(ruta.with_name(f"ensayo_{ruta.stem}_{camino or 'x'}.json"))
    t0 = time.time()
    try:
        video = montar.montar(str(ruta), previa=True)
        resultados.append(f"OK   {ruta.stem}: {video}")
    except SystemExit as e:
        g = piloto.leer(ruta, {})
        g.pop("eco", None)
        piloto.escribir(ruta, g)
        try:
            video = montar.montar(str(ruta), previa=True)
            resultados.append(f"OK sin comentario  {ruta.stem}: {e}")
        except SystemExit as e2:
            resultados.append(f"LARGO {ruta.stem}: {e2}")
    except Exception as e:
        resultados.append(f"FALLO {ruta.stem}: {e!r}")
    print(f"--- {ruta.stem}: {time.time() - t0:.0f} s", flush=True)
print("\n".join(resultados))
