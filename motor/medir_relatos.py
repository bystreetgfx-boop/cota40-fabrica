"""Mide con la voz de verdad cuánto dura cada relato escrito (no monta ni publica nada).
Tarea "duraciones" del flujo COTA-40. Sale en rojo si alguno no se puede dejar entre 25 y 35 s."""
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent


def mide(nombres):
    import torch
    torch.set_num_threads(2)
    import corto
    for n in nombres:
        g = json.loads((RAIZ / "guion" / "en" / n).read_text(encoding="utf-8"))
        _, t = corto.linea_de_tiempo(g, RAIZ / "trabajo" / "voz_medida")
        # el montador alarga las pausas (0,45 s por plano) o acelera la voz (12 %)
        bien = t + 0.45 * len(g["shots"]) >= corto.MIN_S + 0.3 and t / 1.1 <= corto.MAX_S
        print("OK  " if bien else "MAL ", n, f"{t:.1f} s", "" if corto.MIN_S <= t <= corto.MAX_S else "(el montador lo ajusta)" if bien else "", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        mide(sys.argv[1:])
        sys.exit()
    todos = sorted(p.name for p in (RAIZ / "guion" / "en").glob("en_*.json"))
    partes = [subprocess.Popen([sys.executable, __file__, *todos[i::2]], stdout=subprocess.PIPE, text=True, encoding="utf-8") for i in (0, 1)]
    salida = "".join(p.communicate()[0] for p in partes)
    print(salida)
    medidos = salida.count(".json")
    print(f"medidos {medidos} de {len(todos)}")
    sys.exit(1 if "MAL " in salida or medidos != len(todos) or any(p.returncode for p in partes) else 0)
