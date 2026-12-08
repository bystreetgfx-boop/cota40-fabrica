"""Votos de Instagram a mano por ntfy (2 dic 2026).

Meta no deja al robot leer los comentarios de Instagram de COTA. Pablo los cuenta y escribe en su canal de ntfy:
    ig A 5 B 2          → votos del último episodio publicado
    ig ep3 A 5 B 2      → votos de un episodio concreto
Cada mensaje nuevo SUSTITUYE al anterior del mismo episodio (se manda el total, no lo que se suma).
El robot contesta en ntfy confirmando. Los mensajes se leen en cada vuelta de «respuestas» y justo antes de contar
los votos del episodio. Se guardan en trabajo/votos_ig.json (lo sube el workflow con el estado).
"""
import datetime as dt
import json
import re
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "analista"))
from comun import cargar_config, ntfy_tema  # noqa: E402

ARCHIVO = RAIZ / "trabajo" / "votos_ig.json"
ESTADO = RAIZ / "trabajo" / "piloto_estado.json"
PATRON = re.compile(r"^\s*(?:ig|insta|instagram)\b(?:\s*ep\s*(\d+))?\s*a\s*(\d+)\s*b\s*(\d+)\s*$", re.I)


def leer(p, defecto):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return defecto


def interpretar(texto):
    """'IG: A 5, B 2' → (None, 5, 2) · 'ig ep3 a5 b2' → (3, 5, 2) · lo demás → None"""
    limpio = re.sub(r"[,:;=·.\-]", " ", texto or "")
    m = PATRON.match(limpio)
    if not m:
        return None
    return (int(m.group(1)) if m.group(1) else None, int(m.group(2)), int(m.group(3)))


def ep_en(momento):
    """Último episodio publicado antes de ese momento."""
    hist = leer(ESTADO, {}).get("historial", [])
    antes = [h for h in hist if dt.datetime.fromisoformat(h["fecha"]) <= momento]
    return (antes or hist or [{}])[-1].get("ep")


def contestar(tema, texto):
    try:
        urllib.request.urlopen(urllib.request.Request(
            "https://ntfy.sh/", json.dumps({"topic": tema, "title": "COTA −40 · votos de Instagram",
                                            "message": texto, "tags": ["ballot_box"]}).encode(),
            {"Content-Type": "application/json"}), timeout=20)
    except Exception as e:  # noqa: BLE001
        print("ntfy: no se pudo contestar", str(e)[:120])


def actualizar(cfg=None):
    """Lee los mensajes de ntfy de las últimas 12 h y apunta los votos nuevos. Devuelve cuántos apuntó."""
    tema = ntfy_tema(cfg if cfg is not None else cargar_config())
    if not tema:
        print("votos IG: sin canal de ntfy")
        return 0
    datos = leer(ARCHIVO, {"vistos": [], "ep": {}})
    try:
        with urllib.request.urlopen(f"https://ntfy.sh/{tema}/json?poll=1&since=12h", timeout=30) as r:
            msgs = [json.loads(l) for l in r.read().decode("utf-8", errors="replace").splitlines() if l.strip()]
    except Exception as e:  # noqa: BLE001
        print("votos IG: no se pudo leer ntfy", str(e)[:120])
        return 0
    nuevos = 0
    for m in msgs:
        if m.get("event") != "message" or m.get("title") or m["id"] in datos["vistos"]:
            continue
        v = interpretar(m.get("message", ""))
        if not v:
            continue
        datos["vistos"].append(m["id"])
        momento = dt.datetime.fromtimestamp(m["time"])
        ep = v[0] or ep_en(momento)
        if not ep:
            contestar(tema, "No hay ningún episodio publicado todavía: no apunto nada.")
            continue
        datos["ep"][str(ep)] = {"A": v[1], "B": v[2], "cuando": momento.isoformat(timespec="minutes")}
        nuevos += 1
        print(f"votos IG: EP {ep} → A {v[1]} · B {v[2]}")
        contestar(tema, f"✅ Apuntado EP {ep}: A {v[1]} · B {v[2]} de Instagram.\n"
                        "Se suma a YouTube y Facebook al contar los votos. Si te equivocas, manda otro y lo sustituye.")
    datos["vistos"] = datos["vistos"][-200:]
    if nuevos:
        ARCHIVO.parent.mkdir(exist_ok=True)
        ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return nuevos


def recordar(cfg=None):
    """8 dic 2026: Instagram es donde más se vota y el robot no lo ve. Antes de contar (20:45 UTC), si no hay votos
    de IG apuntados para el último episodio, pide a Pablo el recuento por ntfy. Una vez por episodio."""
    ahora = dt.datetime.utcnow()
    if not (18 <= ahora.hour < 20):
        return
    ep = ep_en(dt.datetime.now())
    datos = leer(ARCHIVO, {"vistos": [], "ep": {}})
    if not ep or str(ep) in datos.get("ep", {}) or datos.get("recordado") == ep:
        return
    tema = ntfy_tema(cfg if cfg is not None else cargar_config())
    if not tema:
        return
    contestar(tema, f"🗳️ Dentro de un rato se cuentan los votos del EP {ep}.\n"
                    f"Mira los comentarios del EP {ep} en Instagram y contesta aquí: ig A 3 B 1\n"
                    "(si no hay ninguno: ig A 0 B 0)")
    datos["recordado"] = ep
    ARCHIVO.parent.mkdir(exist_ok=True)
    ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print("votos IG: recordatorio enviado para el EP", ep)


def extra(ep):
    """Votos de Instagram apuntados a mano para ese episodio: (A, B)."""
    v = leer(ARCHIVO, {}).get("ep", {}).get(str(ep))
    return (v["A"], v["B"]) if v else (0, 0)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--probar":
        for t in ("ig A 5 B 2", "IG: A 5, B 2", "ig ep3 a5 b2", "Insta a=1 b=0", "cómo va", "ig hola"):
            print(f"{t!r} → {interpretar(t)}")
    else:
        print("nuevos:", actualizar())
        recordar()
