"""Sube COTA −40 a GitHub y guarda las claves como secretos cifrados. Se usa UNA vez.
  python subir_a_github.py <usuario_github> <token_github>
El token se crea en github.com → Settings → Developer settings → Personal access tokens → Tokens (classic)
con los permisos «repo» y «workflow». No se guarda en ningún archivo.
"""
import base64
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
REPO = "cota40-fabrica"


def api(metodo, ruta, token, datos=None):
    r = urllib.request.Request(f"https://api.github.com{ruta}", method=metodo,
                               data=json.dumps(datos).encode() if datos is not None else None,
                               headers={"Authorization": f"token {token}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(r) as f:
            t = f.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        return {"_error": e.code, "_msg": e.read().decode()[:300]}


def secreto(usuario, token, nombre, valor):
    from nacl import encoding, public
    clave = api("GET", f"/repos/{usuario}/{REPO}/actions/secrets/public-key", token)
    caja = public.SealedBox(public.PublicKey(clave["key"].encode(), encoding.Base64Encoder()))
    cifrado = base64.b64encode(caja.encrypt(valor.encode())).decode()
    r = api("PUT", f"/repos/{usuario}/{REPO}/actions/secrets/{nombre}", token,
            {"encrypted_value": cifrado, "key_id": clave["key_id"]})
    print(f"secreto {nombre}: {'ok' if '_error' not in r else r}")


def main(usuario, token):
    # 2 dic 2026: el repo ya existe y el robot de la nube guarda ahí su estado. Un push --force lo BORRARÍA todo.
    hay_origin = subprocess.run(["git", "remote", "get-url", "origin"], cwd=RAIZ, capture_output=True).returncode == 0
    if hay_origin:
        print("PARADO: esta carpeta ya está conectada a GitHub. Para subir cambios usa "
              "F:\\CLAUDE_CONFIG_NUBE\\actualizar_todo.ps1 (hace pull y push normal, sin borrar nada de la nube).")
        return
    r = api("POST", "/user/repos", token, {"name": REPO, "private": False, "description": "COTA −40 · fábrica automática"})
    print("repositorio:", r.get("html_url") or r)
    url = f"https://{usuario}:{token}@github.com/{usuario}/{REPO}.git"
    def git(*a):
        subprocess.run(["git", *a], cwd=RAIZ, check=False)
    if not (RAIZ / ".git").exists():
        git("init", "-b", "main")
    git("config", "user.name", "cota40-bot")
    git("config", "user.email", "cota40-bot@users.noreply.github.com")
    git("add", "-A")
    git("commit", "-m", "COTA -40: fábrica en la nube")
    subprocess.run(["git", "push", url, "main", "--force"], cwd=RAIZ)
    secreto(usuario, token, "CONFIG_JSON", (RAIZ / "config.json").read_text(encoding="utf-8"))
    secreto(usuario, token, "TOKEN_WEB", (RAIZ / "web" / ".token_hosting.json").read_text(encoding="utf-8"))
    cfg = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
    if not str(cfg.get("escritor", {}).get("gemini_key", "PEGA")).startswith("PEGA"):
        secreto(usuario, token, "GEMINI_API_KEY", cfg["escritor"]["gemini_key"])
    print(f"Listo: https://github.com/{usuario}/{REPO}/actions")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
