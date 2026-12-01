"""Token de la PÁGINA de Facebook (COTA -40) que no caduca, con el inicio de sesión clásico de Facebook.
Recibe el código en http://127.0.0.1:8767 (lo pasa https://cota40.web.app/ok.html), saca un token largo de usuario y,
de él, el token de la página (los tokens de página sacados de un token largo no caducan). Lo guarda en
config.json → facebook.token y activa Facebook en la publicación."""
import http.server
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analista"))
from comun import cargar_config, guardar_config, pedir  # noqa: E402

V = "v25.0"
REDIR = "https://cota40.web.app/ok.html"


def main():
    cfg = cargar_config()
    app, secreto, pagina = cfg["instagram"]["app_id"], cfg["instagram"]["app_secret"], cfg["facebook"]["page_id"]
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
    corto = pedir(f"https://graph.facebook.com/{V}/oauth/access_token", params={
        "client_id": app, "client_secret": secreto, "redirect_uri": REDIR, "code": codigo["c"]})["access_token"]
    largo = pedir(f"https://graph.facebook.com/{V}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": app, "client_secret": secreto, "fb_exchange_token": corto})["access_token"]
    pg = pedir(f"https://graph.facebook.com/{V}/{pagina}", params={"fields": "name,access_token,instagram_business_account",
                                                                    "access_token": largo})
    print("Instagram de la página:", pg.get("instagram_business_account"))
    cfg = cargar_config()
    cfg["facebook"]["token"] = pg["access_token"]
    cfg["facebook"]["_ayuda"] = "Token de la página COTA -40 (sacado de un token largo de usuario: no caduca)."
    cfg["publicar"]["facebook"] = "auto"
    ig = (pg.get("instagram_business_account") or {}).get("id")
    if ig == str(cfg["instagram"]["ig_user_id"]):       # el token de página también publica en Instagram
        cfg["instagram"]["token"] = pg["access_token"]
        print("Instagram también actualizado.")
    guardar_config(cfg)
    print("PÁGINA CONECTADA:", pg.get("name"))


if __name__ == "__main__":
    main()
