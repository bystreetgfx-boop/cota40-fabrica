"""Analista diario del búnker. Lo lanza Windows cada mañana (ejecutar_diario.bat); no necesita a Claude.
  python analista.py          → lectura real del día + informe en informes\\
  python analista.py --demo   → informe de ejemplo con datos inventados (datos\\demo.db), para ver cómo queda
"""
import datetime as dt
import random
import shutil
import sys
import traceback

from comun import INFORMES, LOGS, DATOS, ErrorAPI, abrir_db, avisar_ntfy, cargar_config, pedir, rellenado
import analisis
import conclusiones
import fuentes
import informe

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


FALLOS = []          # plataformas que hoy no se han podido leer (el piloto no para la historia por falta de votos)


def ejecutar(demo=False):
    FALLOS.clear()
    cfg = cargar_config()
    hoy = dt.date.today().isoformat()
    registro = [f"{dt.datetime.now():%Y-%m-%d %H:%M} · lectura {'DEMO' if demo else 'real'}"]
    if demo:
        (DATOS / "demo.db").unlink(missing_ok=True)
        db = abrir_db(DATOS / "demo.db")
        rellenar_demo(db, cfg)
        registro.append("datos inventados para la demostración")
    else:
        db = abrir_db()
        for nombre, fn in [("YouTube", fuentes.youtube)]:   # 29 dic 2026: solo YouTube; las demás redes, desactivadas
            try:
                registro.append(f"{nombre}: {fn(cfg, db, hoy)}")
            except Exception as ex:  # una plataforma caída no para las demás
                registro.append(f"{nombre}: ERROR {ex}")
                FALLOS.append(nombre)
                (LOGS / "errores.log").open("a", encoding="utf-8").write(
                    f"\n--- {dt.datetime.now():%Y-%m-%d %H:%M} {nombre}\n{traceback.format_exc()}")
            db.commit()

    analisis.clasificar_pendientes(db, cfg)
    db.commit()
    r = analisis.resumen(db, hoy, cfg)
    texto, origen = conclusiones.concluir(r, cfg)
    if not demo:
        db.execute("INSERT OR REPLACE INTO conclusiones VALUES (?, ?, ?)", (hoy, texto, origen))
        db.commit()

    destino = INFORMES / ("demo.html" if demo else f"informe_{hoy}.html")
    informe.generar(r, texto, origen, registro, destino)
    if not demo:
        shutil.copy(destino, INFORMES / "ULTIMO.html")
        avisar_telegram(cfg, r, texto)
    (LOGS / "lecturas.log").open("a", encoding="utf-8").write(" | ".join(registro) + "\n")
    print("\n".join(registro))
    print(f"Informe: {destino}")
    return destino


def votos_antologia():
    """Votos por palabra de los últimos vídeos en inglés (motor/antologia.py)."""
    sys.path.insert(0, str(INFORMES.parent / "motor"))
    import antologia
    db, lineas = abrir_db(), []
    for h in antologia.estado()["history"][-3:]:
        a, b = antologia.recuento(db, h)
        lineas.append(f"🗳 {h['title']}: {h['words'][0]} {a} · {h['words'][1]} {b}")
    return "\n".join(lineas)


def avisar_telegram(cfg, r, texto):
    t = cfg.get("telegram", {})
    alertas = "\n".join(f"{'🔴' if n == 'roja' else '🟡' if n == 'amarilla' else '🟢'} {a}" for n, a in r["alertas"])
    votos = votos_antologia()
    msg = f"☢️ Búnker · {r['hoy']}\n\n{alertas}\n{votos}\n\n{texto}"[:4000]
    if not t.get("activo"):  # 2 dic 2026: Telegram muerto → el informe diario llega por ntfy
        avisar_ntfy(cfg, msg, titulo=f"COTA −40 · analista {r['hoy']}", etiqueta="bar_chart", prioridad=2)
        return
    if not (rellenado(t.get("bot_token")) and rellenado(t.get("chat_id"))):
        return
    try:
        pedir(f"https://api.telegram.org/bot{t['bot_token']}/sendMessage", "POST", form={"chat_id": t["chat_id"], "text": msg}, intentos=2)
    except ErrorAPI:
        pass


# ---------------- datos de demostración ----------------
def rellenar_demo(db, cfg):
    from comun import guardar_comentario, guardar_cuenta, guardar_video
    random.seed(7)
    hoy = dt.date.today()
    eps = [("DÍA 1 · La puerta sella", 0), ("DÍA 2 · Golpes en la escotilla", 4), ("DÍA 3 · El niño no tose", 8)]
    seg = {"youtube": 40, "instagram": 90, "tiktok": 150}
    for d in range(13, -1, -1):
        f = (hoy - dt.timedelta(days=d)).isoformat()
        for plat, base in seg.items():
            seg[plat] = int(seg[plat] * random.uniform(1.03, 1.12))
            guardar_cuenta(db, f, plat, "@bunker_dia_cero", seg[plat])
            for n, (tit, inicio) in enumerate(eps):
                edad = 13 - d - inicio
                if edad < 0:
                    continue
                factor = {"youtube": 1, "instagram": 2.2, "tiktok": 4}[plat] * (1.8 if n == 2 else 1)
                vistas = int(factor * 300 * (1 - 0.8 ** (edad + 1)) * (1 + edad * 0.15))
                guardar_video(db, f, plat, f"{plat[:2]}{n}", titulo=tit, publicado=(hoy - dt.timedelta(days=13 - inicio)).isoformat(),
                              vistas=vistas, likes=vistas // 14, comentarios=vistas // 60, compartidos=vistas // 90,
                              guardados=vistas // 120, retencion=[52, 38, 61][n] if plat != "instagram" else None)
    ejemplos = ["A", "la B", "opción A sin dudar", "B", "A!!!", "voto B", "abrid la puerta ya", "esperad, es una trampa",
                "se nota que es IA en las manos", "que miedo dios 😱", "creo que el niño es el que trae la radiación",
                "parte 2 por favor", "cuando sale el siguiente??", "brutal la ambientación 🔥", "un poco lento el principio",
                "os habéis fijado en el número de la pared? 7-4-1", "la voz suena rara", "me encanta, me he enganchado",
                "B porque fuera seguro que hay mutantes", "A", "B", "A", "esperar", "abrir"]
    for i, t in enumerate(ejemplos * 2):
        plat = random.choice(list(seg))
        guardar_comentario(db, hoy.isoformat() if i < 30 else (hoy - dt.timedelta(days=2)).isoformat(), plat,
                           f"{plat[:2]}2", f"c{i}", f"usuario{i}", t, likes=random.randint(0, 40))
    cfg["votaciones"] = [{"nombre": "DÍA 3", "videos": ["DÍA 3"], "A": ["abrir", "abrid", "puerta"], "B": ["esperar", "esperad"]}]


if __name__ == "__main__":
    ejecutar(demo="--demo" in sys.argv)
