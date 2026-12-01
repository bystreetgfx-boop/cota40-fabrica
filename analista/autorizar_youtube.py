"""Autoriza una sola vez al analista a leer YouTube Analytics (retención y suscriptores por vídeo).
Antes: en Google Cloud crea un "ID de cliente OAuth" de tipo *Aplicación de escritorio* y pega
client_id y client_secret en config.json → youtube. Luego:  python analista\\autorizar_youtube.py
Se abre el navegador, entras con la cuenta del canal, aceptas, y el refresh_token queda guardado."""
import http.server
import urllib.parse
import webbrowser

from comun import cargar_config, guardar_config, pedir, rellenado

PUERTO = 8765
REDIR = f"http://127.0.0.1:{PUERTO}"


def main():
    cfg = cargar_config()
    c = cfg["youtube"]
    if not (rellenado(c.get("client_id")) and rellenado(c.get("client_secret"))):
        print("Falta client_id / client_secret en config.json → youtube.")
        return
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": c["client_id"], "redirect_uri": REDIR, "response_type": "code", "access_type": "offline", "prompt": "consent",
        # lectura de estadísticas + subida de vídeos (para que el piloto diario publique solo)
        "scope": "https://www.googleapis.com/auth/yt-analytics.readonly https://www.googleapis.com/auth/youtube.readonly "
                 "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl"})
    codigo = {}

    class Recibir(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            codigo["c"] = q.get("code", [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("Listo. Ya puedes cerrar esta pestaña.".encode())

        def log_message(self, *a):
            pass

    print("Abriendo el navegador para autorizar…")
    webbrowser.open(url)
    srv = http.server.HTTPServer(("127.0.0.1", PUERTO), Recibir)
    while not codigo:
        srv.handle_request()
    if not codigo["c"]:
        print("No se recibió autorización.")
        return
    tok = pedir("https://oauth2.googleapis.com/token", "POST", form={
        "code": codigo["c"], "client_id": c["client_id"], "client_secret": c["client_secret"],
        "redirect_uri": REDIR, "grant_type": "authorization_code"})
    c["refresh_token"] = tok["refresh_token"]
    guardar_config(cfg)
    print("Autorizado. Desde mañana el informe incluye retención y suscriptores por vídeo.")


if __name__ == "__main__":
    main()
