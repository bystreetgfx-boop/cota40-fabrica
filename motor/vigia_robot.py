"""VIGÍA DEL ROBOT PZF (3 dic 2026): COTA −40 corre cada hora en GitHub; aprovecha para mirar que la cadena del robot
de Instagram/YouTube (repo pzf-robot, workflow instagram.yml) siga viva. Si no hay ninguna ejecución en marcha ni en
cola, avisa a Pablo por ntfy (como mucho una vez cada 6 h). No toca nada del robot: solo mira y avisa."""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "analista"))
ESTADO = RAIZ / "trabajo" / "vigia_robot.json"
URL = "https://api.github.com/repos/bystreetgfx-boop/pzf-robot/actions/workflows/instagram.yml/runs?per_page=5"


def main():
    cab = {"Accept": "application/vnd.github+json", "User-Agent": "cota40-vigia"}
    if os.environ.get("GITHUB_TOKEN"):
        cab["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(URL, headers=cab), timeout=30) as r:
        runs = json.loads(r.read()).get("workflow_runs", [])
    vivos = [x for x in runs if x.get("status") in ("in_progress", "queued", "waiting", "pending", "requested")]
    if vivos:
        print(f"vigía: robot PZF vivo ({vivos[0]['status']} desde {vivos[0]['created_at']})")
        return
    ahora = dt.datetime.now(dt.timezone.utc)
    est = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}
    ult = est.get("ultimo_aviso")
    if ult and ahora - dt.datetime.fromisoformat(ult) < dt.timedelta(hours=6):
        print("vigía: robot PZF PARADO (ya avisado hace menos de 6 h)")
        return
    fin = runs[0]["updated_at"] if runs else "?"
    from comun import avisar_ntfy
    ok = avisar_ntfy({}, "🚨 La cadena del robot PZF (Instagram + YouTube WAXBABOSA) está PARADA: no hay ninguna "
                         f"ejecución en marcha ni en cola. La última terminó {fin} UTC.\n"
                         "Arreglo: GitHub → pzf-robot → Actions → «Robot (Instagram + YouTube…)» → Run workflow.",
                     titulo="Robot PZF parado", etiqueta="rotating_light")
    est["ultimo_aviso"] = ahora.isoformat(timespec="seconds")
    ESTADO.write_text(json.dumps(est, indent=1), encoding="utf-8")
    print("vigía: robot PZF PARADO → aviso", "enviado" if ok else "NO enviado")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001  (el vigía nunca debe romper el trabajo de COTA)
        print("vigía: no se pudo comprobar:", str(e)[:200])
