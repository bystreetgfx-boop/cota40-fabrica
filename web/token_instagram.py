"""Consigue el token de Instagram de @cota40oficial (configuración de Meta con token de sistema que no caduca)
y lo guarda en config.json → instagram.token.
  python token_instagram.py        (antes: guarda la clave secreta de la app en config.json → instagram.app_secret)
Se queda escuchando en http://127.0.0.1:8767; la página https://cota40.web.app/ok.html le pasa el código.
"""
import http.server
import json
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analista"))
from comun import cargar_config, guardar_config, pedir  # noqa: E402

_ig = cargar_config().get("instagram", {})
APP_ID = str(_ig.get("app_id", ""))          # app de Meta de ESTA serie (developers.facebook.com)
CONFIG_ID = str(_ig.get("config_id", ""))    # configuración «token de usuario del sistema» del caso de uso de Instagram
REDIR = str(_ig.get("redirect_uri", ""))     # p. ej. https://<tu-proyecto>.web.app/ok.html (registrada en la app)
V = "v25.0"


def main():
    cfg = cargar_config()
    secreto = cfg.get("instagram", {}).get("app_secret", "")
    if not secreto or secreto.startswith("PEGA"):
        raise SystemExit("Falta instagram.app_secret en config.json")
    url = (f"https://www.facebook.com/{V}/dialog/oauth?client_id={APP_ID}&redirect_uri={urllib.parse.quote(REDIR, safe='')}"
           f"&config_id={CONFIG_ID}&response_type=code&override_default_response_type=true")
    print("URL_PERMISO", url, flush=True)
    codigo = {}

    class R(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            codigo["c"] = (q.get("code") or [""])[0]
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.end_headers()
            self.wfile.write(b"ok")

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.end_headers()

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 8767), R)
    while not codigo.get("c"):
        srv.handle_request()
    t = pedir(f"https://graph.facebook.com/{V}/oauth/access_token", params={
        "client_id": APP_ID, "client_secret": secreto, "redirect_uri": REDIR, "code": codigo["c"]})
    tok = t["access_token"]
    # cuenta de Instagram vinculada y comprobación
    yo = pedir(f"https://graph.facebook.com/{V}/me", params={"fields": "id,name", "access_token": tok})
    cfg = cargar_config()
    cfg["instagram"]["token"] = tok
    cfg["instagram"]["_app"] = f"Meta app COTA40 Subidas {APP_ID}, config SUAT {CONFIG_ID}, porfolio Cota40"
    guardar_config(cfg)
    print("TOKEN GUARDADO para:", yo.get("name"), "· caduca:", t.get("expires_in", "nunca"))


if __name__ == "__main__":
    main()
