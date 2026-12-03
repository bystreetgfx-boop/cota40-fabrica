"""Piezas comunes del analista: rutas, configuración, base de datos y peticiones HTTP.
Solo usa la biblioteca estándar de Python (no hay que instalar nada)."""
import json
import shutil
import sqlite3
import time
import urllib.parse
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

RAIZ = Path(__file__).resolve().parents[1]          # F:\BUNKER_IA
CONFIG = RAIZ / "config.json"
CONFIG_EJEMPLO = RAIZ / "config.ejemplo.json"
DATOS = RAIZ / "datos"
INFORMES = RAIZ / "informes"
ENTRADA = RAIZ / "entrada"
LOGS = RAIZ / "logs"

for d in (DATOS, INFORMES, ENTRADA / "comentarios", LOGS):
    d.mkdir(parents=True, exist_ok=True)


class ErrorAPI(RuntimeError):
    pass


# ---------- configuración ----------
# Las votaciones de cada episodio viven en el repositorio (trabajo/votaciones.json), no solo en config.json:
# en la nube config.json se crea de nuevo en cada ejecución y lo que se añadiera ahí se perdería.
VOTACIONES = Path(__file__).resolve().parents[1] / "trabajo" / "votaciones.json"


def cargar_config():
    if not CONFIG.exists():
        shutil.copy(CONFIG_EJEMPLO, CONFIG)
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    if VOTACIONES.exists():
        guardadas = json.loads(VOTACIONES.read_text(encoding="utf-8"))
        nombres = {v.get("nombre") for v in guardadas}
        cfg["votaciones"] = [v for v in cfg.get("votaciones", []) if v.get("nombre") not in nombres] + guardadas
    return cfg


def guardar_config(cfg):
    """Se usa cuando una plataforma renueva su token: lo deja guardado para mañana."""
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    if cfg.get("votaciones"):
        VOTACIONES.parent.mkdir(parents=True, exist_ok=True)
        VOTACIONES.write_text(json.dumps(cfg["votaciones"], ensure_ascii=False, indent=2), encoding="utf-8")


def rellenado(valor):
    return bool(valor) and not str(valor).startswith("PEGA_")


# ---------- HTTP ----------
def pedir(url, metodo="GET", params=None, form=None, json_body=None, cabeceras=None, intentos=3, espera=40):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    cab = {"User-Agent": "analista-bunker/1.0", **(cabeceras or {})}
    cuerpo = None
    if json_body is not None:
        cuerpo = json.dumps(json_body).encode()
        cab["Content-Type"] = "application/json"
    elif form is not None:
        cuerpo = urllib.parse.urlencode(form).encode()
        cab["Content-Type"] = "application/x-www-form-urlencoded"
    ultimo = ""
    for i in range(intentos):
        try:
            with urlopen(Request(url, data=cuerpo, headers=cab, method=metodo), timeout=espera) as r:
                texto = r.read().decode("utf-8", "ignore")
                return json.loads(texto) if texto else {}
        except HTTPError as e:
            ultimo = f"HTTP {e.code}: {e.read().decode('utf-8', 'ignore')[:300]}"
            if e.code in (400, 401, 403, 404):
                raise ErrorAPI(ultimo) from None
        except (URLError, TimeoutError, OSError) as e:
            ultimo = f"sin conexión: {e}"
        time.sleep(3 * (i + 1))
    raise ErrorAPI(ultimo)


# ---------- base de datos ----------
ESQUEMA = """
CREATE TABLE IF NOT EXISTS metricas (
  fecha TEXT, plataforma TEXT, video_id TEXT, titulo TEXT, publicado TEXT, enlace TEXT,
  vistas INTEGER, likes INTEGER, comentarios INTEGER, compartidos INTEGER, guardados INTEGER,
  alcance INTEGER, retencion REAL, duracion_media REAL, subs_ganados INTEGER,
  PRIMARY KEY (fecha, plataforma, video_id));
CREATE TABLE IF NOT EXISTS cuenta (
  fecha TEXT, plataforma TEXT, usuario TEXT, seguidores INTEGER, PRIMARY KEY (fecha, plataforma));
CREATE TABLE IF NOT EXISTS comentarios (
  plataforma TEXT, video_id TEXT, comentario_id TEXT, autor TEXT, texto TEXT, publicado TEXT,
  likes INTEGER, visto_el TEXT, voto TEXT, categoria TEXT, PRIMARY KEY (plataforma, comentario_id));
CREATE TABLE IF NOT EXISTS conclusiones (fecha TEXT PRIMARY KEY, texto TEXT, origen TEXT);
"""

CAMPOS_METRICA = ["titulo", "publicado", "enlace", "vistas", "likes", "comentarios", "compartidos",
                  "guardados", "alcance", "retencion", "duracion_media", "subs_ganados"]


def abrir_db(ruta=None):
    db = sqlite3.connect(ruta or DATOS / "bunker.db")
    db.row_factory = sqlite3.Row
    db.executescript(ESQUEMA)
    return db


def guardar_video(db, fecha, plataforma, video_id, **m):
    """Guarda la foto del día de un vídeo. Si ya había datos de hoy, solo sobrescribe lo que llega."""
    previo = db.execute("SELECT * FROM metricas WHERE fecha=? AND plataforma=? AND video_id=?",
                        (fecha, plataforma, video_id)).fetchone()
    datos = {k: (previo[k] if previo else None) for k in CAMPOS_METRICA}
    datos.update({k: v for k, v in m.items() if k in CAMPOS_METRICA and v is not None})
    db.execute(f"INSERT OR REPLACE INTO metricas (fecha, plataforma, video_id, {', '.join(CAMPOS_METRICA)}) "
               f"VALUES (?, ?, ?, {', '.join('?' * len(CAMPOS_METRICA))})",
               (fecha, plataforma, video_id, *[datos[k] for k in CAMPOS_METRICA]))


def guardar_cuenta(db, fecha, plataforma, usuario, seguidores):
    db.execute("INSERT OR REPLACE INTO cuenta VALUES (?, ?, ?, ?)", (fecha, plataforma, usuario, seguidores))


def guardar_comentario(db, fecha, plataforma, video_id, comentario_id, autor, texto, publicado="", likes=0):
    """Solo añade comentarios nuevos (los ya vistos se quedan con su fecha de primera lectura)."""
    db.execute("INSERT OR IGNORE INTO comentarios (plataforma, video_id, comentario_id, autor, texto, publicado, likes, visto_el) "
               "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (plataforma, video_id, comentario_id, autor or "", texto or "",
                                                  publicado or "", likes or 0, fecha))
    db.execute("UPDATE comentarios SET likes=? WHERE plataforma=? AND comentario_id=?", (likes or 0, plataforma, comentario_id))


# ---------------- avisos al móvil por ntfy (2 dic 2026: sustituye al bot de Telegram, que murió) ----------------
def ntfy_tema(cfg=None):
    """Canal de ntfy: secreto NTFY_TEMA (nube) → config ntfy.tema → archivo del PC. Nunca se imprime."""
    import os
    tema = (os.environ.get("NTFY_TEMA") or ((cfg or {}).get("ntfy") or {}).get("tema") or "").strip()
    if not tema:
        f = Path("F:/PZF_MEDIA/00_CONTROL/ntfy_tema.txt")
        if f.exists():
            tema = f.read_text(encoding="utf-8").strip()
    return tema


def avisar_ntfy(cfg, texto, titulo="COTA −40", etiqueta="radioactive", prioridad=3):
    """Manda un aviso de texto al móvil. Devuelve True si salió."""
    import json as _json
    import urllib.request
    tema = ntfy_tema(cfg)
    if not tema:
        return False
    try:
        cuerpo = _json.dumps({"topic": tema, "title": titulo, "message": texto[:3900], "tags": [etiqueta],
                             "priority": prioridad}).encode()
        urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/", cuerpo, {"Content-Type": "application/json"}), timeout=30)
        return True
    except Exception as e:  # noqa: BLE001
        print("ntfy: error", str(e)[:150])
        return False
