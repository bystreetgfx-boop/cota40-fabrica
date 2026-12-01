"""Sube F:\\BUNKER_IA\\web\\public a Firebase Hosting (https://cota40.web.app) con la API de Google.
Usa el mismo cliente OAuth de config.json (proyecto COTA40). La primera vez abre el permiso de Google.
  python subir_web.py
"""
import gzip
import hashlib
import http.server
import json
import sys
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "analista"))
from comun import cargar_config, pedir  # noqa: E402

PROYECTO = cargar_config().get("web", {}).get("proyecto", "cota40")   # id del proyecto de Google Cloud/Firebase
PUERTO = 8766
REDIR = f"http://127.0.0.1:{PUERTO}"
TOKEN = AQUI / ".token_hosting.json"
ALCANCE = "https://www.googleapis.com/auth/firebase.hosting https://www.googleapis.com/auth/cloud-platform"


def acceso():
    c = cargar_config()["youtube"]
    if TOKEN.exists():
        rt = json.loads(TOKEN.read_text())["refresh_token"]
    else:
        url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
            "client_id": c["client_id"], "redirect_uri": REDIR, "response_type": "code", "access_type": "offline",
            "prompt": "consent", "scope": ALCANCE})
        print("URL_PERMISO", url, flush=True)
        codigo = {}

        class R(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                codigo["c"] = (q.get("code") or [""])[0]
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write("Listo. Ya puedes cerrar esta pestaña.".encode())

            def log_message(self, *a):
                pass

        if "--abrir" in sys.argv:
            webbrowser.open(url)
        srv = http.server.HTTPServer(("127.0.0.1", PUERTO), R)
        while not codigo.get("c"):
            srv.handle_request()
        t = pedir("https://oauth2.googleapis.com/token", "POST", form={
            "client_id": c["client_id"], "client_secret": c["client_secret"], "code": codigo["c"],
            "redirect_uri": REDIR, "grant_type": "authorization_code"})
        rt = t["refresh_token"]
        TOKEN.write_text(json.dumps({"refresh_token": rt}))
    return pedir("https://oauth2.googleapis.com/token", "POST", form={
        "client_id": c["client_id"], "client_secret": c["client_secret"], "refresh_token": rt,
        "grant_type": "refresh_token"})["access_token"]


def api(tok, metodo, url, datos=None, crudo=None, tipo="application/json"):
    cuerpo = crudo if crudo is not None else (json.dumps(datos).encode() if datos is not None else None)
    r = urllib.request.Request(url, data=cuerpo, method=metodo,
                               headers={"Authorization": f"Bearer {tok}", "Content-Type": tipo,
                                        "x-goog-user-project": PROYECTO})
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            t = f.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{metodo} {url} → HTTP {e.code}: {e.read().decode()[:600]}")


def main():
    tok = acceso()
    base = "https://firebasehosting.googleapis.com/v1beta1"
    sitios = api(tok, "GET", f"{base}/projects/{PROYECTO}/sites").get("sites", [])
    if not sitios:
        raise SystemExit("El proyecto no tiene sitio de Hosting todavía")
    sitio = sitios[0]["name"]                      # projects/cota40/sites/<id>
    print("sitio:", sitio, sitios[0].get("defaultUrl"))
    version = api(tok, "POST", f"{base}/{sitio}/versions", {"config": {}})["name"]
    archivos, gz = {}, {}
    for p in (AQUI / "public").rglob("*"):
        if p.is_file():
            datos = gzip.compress(p.read_bytes(), mtime=0)
            h = hashlib.sha256(datos).hexdigest()
            archivos["/" + p.relative_to(AQUI / "public").as_posix()] = h
            gz[h] = datos
    r = api(tok, "POST", f"{base}/{version}:populateFiles", {"files": archivos})
    for h in r.get("uploadRequiredHashes", []):
        api(tok, "POST", f"{r['uploadUrl']}/{h}", crudo=gz[h], tipo="application/octet-stream")
    api(tok, "PATCH", f"{base}/{version}?update_mask=status", {"status": "FINALIZED"})
    api(tok, "POST", f"{base}/{sitio}/releases?versionName={urllib.parse.quote(version)}", {})
    print("PUBLICADA:", sitios[0].get("defaultUrl"))


if __name__ == "__main__":
    main()
