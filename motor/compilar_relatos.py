"""Convierte guion/en/relatos.txt (relatos escritos a mano) en los guiones guion/en/en_XX.json que monta corto.py.

  python compilar_relatos.py            → escribe los json y los revisa todos
"""
import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import guionista_en  # noqa: E402

VOZ = {"n": "narrator", "t": "tape", "d": "dani", "r": "ramiro", "k": "nerea", "l": "lucia", "p": "line"}
TEXTO_PREGUNTA = "WHAT WOULD YOU DO?"


def _escena(txt):
    trozos = txt.split("+")
    import capas
    if len(trozos) == 1 and trozos[0] in capas.ESCENAS:
        return {"image": trozos[0]}
    els = []
    for t in trozos[1:]:
        tipo, x, y, tam = re.fullmatch(r"(\w+)\(([\d.]+),([\d.]+),([\d.]+)\)", t).groups()
        els.append({"tipo": tipo, "x": float(x), "y": float(y), "tam": float(tam)})
    return {"compose": {"fondo": trozos[0], "elementos": els, "ceniza": True}}


def _plano(linea):
    cab, resto = linea.split(" > ", 1)
    p = cab.split()
    s = _escena(p[0])
    for x in p[1:]:
        if x == "TWIST":
            s["twist"] = True
        else:
            m, _, at = x.partition(":")
            s["move"] = m
            if at:
                s["at"] = float(at)
    dicho, _, sonidos = resto.partition(" ; ")
    s["voice"] = []
    for v in dicho.split(" || "):
        quien, texto = v.split(": ", 1)
        q, _, tono = quien.strip().partition(".")
        s["voice"].append({"who": VOZ[q], "text": texto.strip(), "mood": tono or "normal"})
    if sonidos.strip():
        s["sounds"] = []
        for x in sonidos.split(","):
            n, at, vol = re.fullmatch(r"(\w+)@(-?[\d.]+):([\d.]+)", x.strip()).groups()
            s["sounds"].append({"s": n, "at": float(at), "vol": float(vol)})
    return s


def compilar():
    bloques = re.split(r"^= ", guionista_en.RESERVA.joinpath("relatos.txt").read_text(encoding="utf-8"), flags=re.M)[1:]
    for b in bloques:
        ls = [x.strip() for x in b.strip().splitlines() if x.strip()]
        num, titulo, gancho, par, sirve, portada = [x.strip() for x in ls[0].split(" | ")]
        a, z = par.split("/")
        shots = [_plano(x) for x in ls[2:]]
        shots[-1].update(question={"text": TEXTO_PREGUNTA, "a": a, "b": z}, pause=1.0)
        n, texto = portada.split(", ", 1)
        g = {"id": f"en_{num}", "title": titulo, "hook_text": gancho, "description": ls[1].lstrip("~ "),
             "pinned": f"Be honest: {a} or {z}? The most voted word starts the next story 👇", "serves": [x.strip() for x in sirve.split(",")],
             "cover": {"shot": int(n), "text": texto}, "source": "a mano", "shots": shots}
        guionista_en.RESERVA.joinpath(f"en_{num}.json").write_text(json.dumps(g, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    compilar()
    mal = 0
    for f in sorted(guionista_en.RESERVA.glob("*.json")):
        g = json.loads(f.read_text(encoding="utf-8"))
        x = guionista_en.validar(g)
        mal += bool(x)
        print("MAL " if x else "OK  ", f.stem, guionista_en.palabras(g), g.get("serves"), x or "")
    sys.exit(bool(mal))
