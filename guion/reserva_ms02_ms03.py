"""Guiones de RESERVA (escritos por adelantado para no depender de Claude): miniserie 2 «LA COTA» (EP 4–6) y
miniserie 3 «EL PUEBLO» (EP 7–9). Las ramas convergen: cada voto cambia la APERTURA del siguiente episodio
(lo que pasa justo después de tu decisión) y el núcleo es común. El piloto elige la apertura con 'camino'.
  python reserva_ms02_ms03.py   → escribe los .json y añade sus nodos a arbol.json (no toca los existentes)
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
HASH = "#historiasdeterror #terror #tudecides #historiasinteractivas #refugio"


def P(id_, imagen, texto, tipo="narrador", voz=None, zoom=(1.0, 1.2), centro=((0.5, 0.5), (0.5, 0.55)),
      compone=None, sonidos=None, temblor=None, pausa=0.2):
    p = {"id": id_, "imagen": imagen, "camara": {"zoom": list(zoom), "centro": [list(centro[0]), list(centro[1])]},
         "voces": [{"id": id_, "tipo": tipo, "texto": texto, **({"voz": voz} if voz else {})}], "voz_en": 0.1, "pausa": pausa}
    if compone:
        p["compone"] = compone
    if sonidos:
        p["sonidos"] = sonidos
    if temblor:
        p["temblor"] = temblor
    return p


def C(fondo, *els, ceniza=False):
    return {"fondo": fondo, "elementos": [dict(zip(("tipo", "x", "y", "tam"), e)) for e in els], "ceniza": ceniza}


def T(a, b, mini_a, mini_b, pregunta):
    return {"id": "99", "imagen": "tarjetas",
            "tarjetas": {"A": a, "B": b, "pie": "VOTA A O B EN LOS COMENTARIOS",
                         "mini_a": [mini_a, [140, 700, 940, 1400]], "mini_b": [mini_b, [140, 700, 940, 1400]]},
            "camara": {"zoom": [1.0, 1.0], "centro": [[0.5, 0.5], [0.5, 0.5]]},
            "voces": [{"id": "q99", "tipo": "narrador", "texto": pregunta}], "voz_en": 0.1, "pausa": 1.0,
            "sin_subtitulos": True, "sonidos": [{"s": "clic", "en": 0.05, "vol": 0.6}]}


GOLPE = [{"s": "golpe_metal", "en": 0.0, "vol": 0.8}]
ALERTA = [{"s": "alerta", "en": 0.0, "vol": 0.45}]


def ep(nombre, miniserie, parte, gancho, a, b, votos, fijado, planos, aperturas=None, portada="¿Y AHORA?"):
    g = {"_ayuda": "Guion de reserva escrito por adelantado. " + ("El piloto pone delante UNA apertura según el camino." if aperturas else ""),
         "serie": "COTA −40", "miniserie": miniserie, "parte": parte, "duracion_max": 55, "velocidad_voz": 1.0,
         "gancho": gancho, "titulo": f"COTA -40 · {gancho}", "votos": votos,
         "publicacion": {"texto": f"{gancho} ☢️\nA = {a}  ·  B = {b}\nComenta A o B 👇 Lo más votado decide el siguiente episodio.\n{HASH}",
                         "comentario_fijado": fijado},
         "portada": {"plano": planos[0]["id"], "texto": portada}, "planos": planos}
    if aperturas:
        g["aperturas"] = aperturas
    (AQUI / f"{nombre}.json").write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
    return g


# ===================== MINISERIE 2 · LA COTA (EP 4–6) =====================
ep("ms02a_p1", "LA COTA", 1, "Cuarenta metros bajo el pueblo hay nombres en la pared",
   "Sigues bajando", "Vuelves a por Nerea",
   {"A": ["sigue", "sigues", "bajar", "baja", "abajo"], "B": ["vuelve", "vuelves", "nerea", "subir", "volver"]},
   "🗳️ ¿Bajarías tú? 👇", [
    P("b1", "tunel", "Bajas detrás de Ramiro. *Doscientos* escalones. El aire huele a pilas viejas.", sonidos=GOLPE,
      zoom=(1.0, 1.35), centro=((0.5, 0.5), (0.5, 0.7))),
    P("b2", "nueva_pared_nombres", "En la pared hay nombres rayados a mano. El último es *el tuyo*.",
      compone=C("pozo_dentro", ("letrero", 0.5, 0.55, 0.45), ("linterna", 0.3, 0.85, 0.25))),
    P("b3", "cuaderno_1986", "«En el ochenta y seis bajamos cuatro. Subí *yo solo*.»", tipo="ramiro",
      voz="En el ochenta y seis bajamos cuatro. Subí yo solo."),
    P("b4", "radiocasete", "Abajo suena una cinta. Es *tu voz*, pidiendo que no bajes.",
      sonidos=[{"s": "siseo", "en": 0.0, "vol": 0.5}]),
    P("b5", "rejilla", "Arriba, muy lejos, Nerea grita tu nombre. Y algo, abajo, *repite* el grito."),
    T("Sigues bajando", "Vuelves a por Nerea", "tunel", "dibujo_nerea",
      "¿Sigues bajando, o vuelves a por Nerea? *A o B.*")], portada="40 METROS")

ep("ms02b_p1", "LA COTA", 1, "Huir del refugio también tiene un precio",
   "Corréis hacia la iglesia", "Os escondéis en el coche",
   {"A": ["iglesia", "corred", "correr", "corre"], "B": ["coche", "esconde", "escondeis", "esconderse"]},
   "🗳️ ¿A dónde correrías tú? 👇", [
    P("h1", "puerta_ayuntamiento", "Salís por la puerta de acero. Lucía la cierra con el *pie*.", sonidos=GOLPE,
      zoom=(1.0, 1.25)),
    P("h2", "nueva_calle_ceniza", "El pueblo está lleno de *ceniza*. Y de gente quieta, mirando al ayuntamiento.",
      compone=C("calle_pueblo", ("multitud", 0.5, 0.82, 0.35), ("farola", 0.2, 0.85, 0.5), ceniza=True)),
    P("h3", "dibujo_nerea", "Nerea saca un dibujo nuevo: cuatro personas bajando. *Una eres tú*.", tipo="narrador"),
    P("h4", "nueva_lucia_coche", "«No miréis sus ojos», dice Lucía. «Ya no son *vecinos*.»", tipo="nerea",
      voz="No miréis sus ojos. Ya no son vecinos.",
      compone=C("carretera", ("coche", 0.5, 0.88, 0.5), ("ojos", 0.75, 0.55, 0.2), ceniza=True)),
    P("h5", "telefono", "En la cabina de la plaza suena el teléfono. Una vez. Dos. *Tres*.",
      sonidos=[{"s": "clic", "en": 0.0, "vol": 0.5}]),
    T("Corréis hacia la iglesia", "Os escondéis en el coche", "nueva_calle_ceniza", "nueva_lucia_coche",
      "¿Corréis hacia la iglesia, o os escondéis en el coche? *A o B.*")], portada="NO MIRES")

ep("ms02_p2", "LA COTA", 2, "Hay una sala con cuatro sillas y una está caliente",
   "Te sientas en la silla", "Rompes la luz verde",
   {"A": ["sienta", "sientas", "silla", "sentarse"], "B": ["rompe", "rompes", "luz", "romper"]},
   "🗳️ ¿Te sentarías? 👀", [
    P("s1", "nueva_sala_sillas", "Una sala redonda. Cuatro sillas mirando a una luz *verde*. Una está caliente.",
      compone=C("interior_casa", ("luz_verde", 0.5, 0.45, 0.3), ("figura", 0.25, 0.85, 0.3), ("figura", 0.75, 0.85, 0.3)),
      sonidos=[{"s": "drone", "en": 0.0, "vol": 0.4}] if False else None),
    P("s2", "cuaderno_1986", "«Si te sientas, el pueblo duerme otros *cuarenta años*.»", tipo="ramiro",
      voz="Si te sientas, el pueblo duerme otros cuarenta años."),
    P("s3", "geiger_loco", "El contador se vuelve loco cerca de la luz. *Late*, como un corazón."),
    P("s4", "puerta_pies", "Al otro lado de la puerta, alguien camina igual que tú. *Exactamente* igual."),
    T("Te sientas en la silla", "Rompes la luz verde", "nueva_sala_sillas", "geiger_loco",
      "¿Te sientas en la silla, o rompes la luz verde? *A o B.*")],
   aperturas={
       "4A-A": P("x1", "tunel", "Sigues bajando. Cuando llegas abajo, la cinta ya no suena. Te *esperaban*."),
       "4A-B": P("x1", "dibujo_nerea", "Vuelves a por Nerea. Ella ya te espera abajo. Nadie la ha *bajado*."),
       "4B-A": P("x1", "nueva_iglesia_suelo", "En la iglesia, bajo el altar, hay otra trampilla. Lleva al *mismo* sitio.",
                 compone=C("iglesia", ("cruz", 0.5, 0.6, 0.35), ("luz_verde", 0.5, 0.9, 0.2))),
       "4B-B": P("x1", "nueva_coche_noche", "En el coche, la radio se enciende sola: «Volved *abajo*.» Y volvéis.",
                 compone=C("coche_dentro", ("luz_verde", 0.5, 0.4, 0.15)))}, portada="SIÉNTATE")

ep("ms02_p3", "LA COTA", 3, "El pueblo de arriba lleva cuarenta años vacío",
   "Contestas al teléfono", "Subes al pueblo",
   {"A": ["contesta", "contestas", "telefono", "coger"], "B": ["sube", "subes", "pueblo", "subir"]},
   "🗳️ Final de LA COTA. ¿Quién llama? 📞", [
    P("p1", "pantalla_remitente", "La alerta vuelve a salir. Esta vez la *envías tú*.", sonidos=ALERTA),
    P("p2", "nueva_plaza_vacia", "Por la rejilla ves la plaza. Vacía. Las casas *sin tejado*. Hace años.",
      compone=C("plaza", ("farola", 0.3, 0.85, 0.5), ("arbol", 0.75, 0.85, 0.5), ceniza=True)),
    P("p3", "cuaderno_1986", "«Nunca hubo guerra. El pueblo bajó *entero*, y tú eres el último.»", tipo="ramiro",
      voz="Nunca hubo guerra. El pueblo bajó entero, y tú eres el último."),
    P("p4", "telefono_colgando", "Suena el teléfono del refugio. En la pantalla pone: *DANI*.",
      sonidos=[{"s": "clic", "en": 0.0, "vol": 0.6}]),
    T("Contestas al teléfono", "Subes al pueblo", "telefono", "nueva_plaza_vacia",
      "¿Contestas al teléfono, o subes al pueblo? *A o B.*")],
   aperturas={
       "A": P("y1", "nueva_sala_sillas", "Te sientas. La luz se apaga. Y arriba, todo el pueblo *suspira*.",
              compone=C("interior_casa", ("luz_verde", 0.5, 0.45, 0.3), ("figura", 0.25, 0.85, 0.3), ("figura", 0.75, 0.85, 0.3))),
       "B": P("y1", "geiger_loco", "Rompes la luz. El refugio se queda a oscuras… y algo *respira* aliviado.",
              sonidos=[{"s": "golpe_grave", "en": 0.2, "vol": 0.8}])}, portada="¿QUIÉN LLAMA?")

# ===================== MINISERIE 3 · EL PUEBLO (EP 7–9) =====================
ep("ms03_p1", "EL PUEBLO", 1, "Las campanas suenan y nadie las toca",
   "Entras en la iglesia", "Bajas al pozo",
   {"A": ["iglesia", "entra", "entras", "campana"], "B": ["pozo", "baja", "bajas"]},
   "🗳️ Empieza EL PUEBLO. ¿Iglesia o pozo? 👇", [
    P("q1", "nueva_campanario", "En Valdecruces suenan las campanas a las *tres y doce*. Nadie las toca.",
      compone=C("iglesia", ("cruz", 0.5, 0.35, 0.3), ("luna", 0.8, 0.15, 0.15)), sonidos=[{"s": "golpe_grave", "en": 0.0, "vol": 0.7}]),
    P("q2", "nueva_huellas", "En la ceniza hay huellas de pies descalzos. Van hacia el *pozo*.",
      compone=C("calle_pueblo", ("huellas", 0.5, 0.9, 0.4), ("figura_alta", 0.75, 0.75, 0.35), ceniza=True)),
    P("q3", "dibujo_nerea", "Nerea ha dibujado la iglesia con una puerta abajo. Escribe: «*mamá*».", tipo="narrador"),
    P("q4", "nueva_pozo", "Del pozo sale una luz verde, y una voz que conoces: «Sube a buscarme».",
      compone=C("pozo", ("luz_verde", 0.5, 0.75, 0.25), ("valla", 0.2, 0.9, 0.4))),
    T("Entras en la iglesia", "Bajas al pozo", "nueva_campanario", "nueva_pozo",
      "¿Entras en la iglesia, o bajas al pozo? *A o B.*")],
   aperturas={
       "A": P("z1", "telefono", "Contestas. «Abre», dice Dani. «Yo nunca me *fui* del pueblo.»", tipo="dani",
              voz="Abre. Yo nunca me fui del pueblo."),
       "B": P("z1", "puerta_ayuntamiento", "Subes. La puerta de acero da a un pueblo que *no recuerdas*.",
              sonidos=GOLPE)}, portada="3:12")

ep("ms03_p2", "EL PUEBLO", 2, "Dani te espera donde empezó todo",
   "Le das la mano", "Le dices su nombre",
   {"A": ["mano", "das", "dale"], "B": ["nombre", "dices", "llamale", "dani"]},
   "🗳️ ¿Confías en Dani? 👀", [
    P("w1", "espalda_puerta", "Dani está de espaldas, en mitad de la plaza. Lleva *tu* chaqueta.", sonidos=GOLPE),
    P("w2", "dani_litera", "«Te esperé cuarenta años», dice. «Solo tienes que darme la *mano*.»", tipo="dani",
      voz="Te esperé cuarenta años. Solo tienes que darme la mano."),
    P("w3", "cuaderno_1986", "«Si le llamas por su nombre de verdad, se *acuerda*. Y si se acuerda…»", tipo="ramiro",
      voz="Si le llamas por su nombre de verdad, se acuerda. Y si se acuerda..."),
    P("w4", "nueva_multitud", "Todo el pueblo se gira hacia ti. A la vez. *Sin ruido*.",
      compone=C("plaza", ("multitud", 0.5, 0.85, 0.4), ("ojos", 0.5, 0.45, 0.25), ceniza=True)),
    T("Le das la mano", "Le dices su nombre", "dani_litera", "nueva_multitud",
      "¿Le das la mano, o le dices su nombre? *A o B.*")],
   aperturas={
       "A": P("v1", "nueva_iglesia_dentro", "En la iglesia, los bancos están llenos de gente *dormida*. Respiran a la vez.",
              compone=C("iglesia", ("multitud", 0.5, 0.85, 0.35), ("cruz", 0.5, 0.35, 0.25))),
       "B": P("v1", "nueva_pozo", "Bajas al pozo. Abajo no hay agua: hay una *escalera* que sube.",
              compone=C("pozo", ("luz_verde", 0.5, 0.75, 0.25), ("valla", 0.2, 0.9, 0.4)))}, portada="DANI")

ep("ms03_p3", "EL PUEBLO", 3, "Lo que hay a cuarenta metros tiene un nombre",
   "Cerráis la tapa para siempre", "Os quedáis a escucharlo",
   {"A": ["cerrar", "cerrais", "tapa", "cierra"], "B": ["escuchar", "quedais", "quedarse", "escucha"]},
   "🗳️ Final de temporada… ¿o no? 👇", [
    P("f1", "nueva_amanecer", "Por primera vez en cuarenta años, sale el *sol* en Valdecruces.",
      compone=C("campo", ("arbol", 0.3, 0.85, 0.5), ("figura", 0.6, 0.85, 0.3))),
    P("f2", "dibujo_trampilla", "Pero Nerea sigue dibujando la trampilla. «Aún tiene *hambre*».", tipo="nerea",
      voz="Aún tiene hambre."),
    P("f3", "radiocasete", "La cinta de 1986 termina con una frase nueva: «*Gracias* por bajar».",
      sonidos=[{"s": "siseo", "en": 0.0, "vol": 0.5}]),
    P("f4", "sala_filtros", "La trampilla está abierta. Y desde abajo, algo *dice tu nombre*.",
      sonidos=[{"s": "golpe_grave", "fin": -0.6, "vol": 0.9}], temblor=[["fin-0.6", 0.5, 0.015]]),
    T("Cerráis la tapa para siempre", "Os quedáis a escucharlo", "sala_filtros", "radiocasete",
      "¿Cerráis la tapa para siempre, o os quedáis a escucharlo? *A o B.*")],
   aperturas={
       "A": P("u1", "mano_volante", "Le das la mano. Está *caliente*. Y por fin te suelta el recuerdo."),
       "B": P("u1", "dani_litera", "Dices su nombre. Dani llora: «Llevaba *cuarenta años* sin oírlo».")}, portada="¿LO ESCUCHAS?")

# ===================== ÁRBOL =====================
arbol = json.loads((AQUI / "arbol.json").read_text(encoding="utf-8"))
nuevos = {
    "ms02a_p1": {"siguiente": {"A": "ms02_p2", "B": "ms02_p2"}, "camino": {"A": "4A-A", "B": "4A-B"},
                 "sello": {"A": "SEGUISTEIS BAJANDO", "B": "VOLVISTEIS A POR NEREA"}, "defecto": "A"},
    "ms02b_p1": {"siguiente": {"A": "ms02_p2", "B": "ms02_p2"}, "camino": {"A": "4B-A", "B": "4B-B"},
                 "sello": {"A": "CORRISTEIS A LA IGLESIA", "B": "OS ESCONDISTEIS"}, "defecto": "A"},
    "ms02_p2": {"siguiente": {"A": "ms02_p3", "B": "ms02_p3"}, "camino": {"A": "A", "B": "B"},
                "sello": {"A": "OS SENTASTEIS", "B": "ROMPISTEIS LA LUZ"}, "defecto": "B"},
    "ms02_p3": {"siguiente": {"A": "ms03_p1", "B": "ms03_p1"}, "camino": {"A": "A", "B": "B"},
                "sello": {"A": "CONTESTASTEIS", "B": "SUBISTEIS"}, "defecto": "A"},
    "ms03_p1": {"siguiente": {"A": "ms03_p2", "B": "ms03_p2"}, "camino": {"A": "A", "B": "B"},
                "sello": {"A": "ENTRASTEIS", "B": "BAJASTEIS AL POZO"}, "defecto": "A"},
    "ms03_p2": {"siguiente": {"A": "ms03_p3", "B": "ms03_p3"}, "camino": {"A": "A", "B": "B"},
                "sello": {"A": "LE DISTEIS LA MANO", "B": "DIJISTEIS SU NOMBRE"}, "defecto": "B"},
    "ms03_p3": {"siguiente": {"A": "ms04a_p1", "B": "ms04b_p1"},
                "sello": {"A": "CERRASTEIS LA TAPA", "B": "OS QUEDASTEIS"}, "defecto": "B"},
}
for k, v in nuevos.items():
    arbol["episodios"].setdefault(k, v)
(AQUI / "arbol.json").write_text(json.dumps(arbol, ensure_ascii=False, indent=2), encoding="utf-8")
print("Guiones de reserva escritos:", ", ".join(nuevos))
