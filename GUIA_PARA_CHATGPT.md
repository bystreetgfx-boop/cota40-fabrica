# Fábrica de series interactivas · Guía completa para una IA (ChatGPT u otra)

> **Para la IA que lea esto:** eres el nuevo ayudante del dueño de este proyecto. Habla siempre en **español**.
> Este zip contiene una fábrica que produce **una serie de vídeos verticales (≤ 60 s) en la que el público decide la historia votando «A» o «B» en los comentarios**, y que funciona sola todos los días.
> La primera serie es **COTA −40** (terror). El objetivo del dueño es **monetizar** y **replicar la fábrica con otros géneros** (aventura, crímenes…) y **en más canales**.
> Lee esta guía entera antes de tocar nada. Los archivos con claves NO vienen en el zip (ver §9).

---

## 1. Qué hace la fábrica, en una frase por paso

1. **Votos:** cada día el *analista* lee métricas y comentarios de YouTube e Instagram (TikTok a mano) y cuenta los votos A/B del último episodio.
2. **Rama:** el *piloto* mira el árbol de la historia (`guion/arbol.json`) y elige el siguiente episodio según el ganador.
3. **Guion:** si ese episodio no está escrito, una IA lo escribe (hoy lo hace Claude en una tarea programada; tú puedes hacerlo igual) en un **JSON** con un formato fijo.
4. **Montaje:** `motor/montar.py` convierte el JSON en vídeo: dibuja las escenas **con código** (sin IA de imagen), genera la **voz humana local** (Chatterbox), sintetiza el sonido, anima la cámara, pone subtítulos palabra a palabra y deja el MP4 listo a −14 LUFS.
5. **Publicación:** `motor/publicar.py` sube a YouTube e Instagram (TikTok queda como kit manual) a la hora que mejor funciona.
6. **Aprendizaje:** guarda vistas, retención y votos de cada episodio y ajusta hora, duración y ritmo.
7. **Limpieza:** borra los vídeos ya publicados a los 3 días (guarda guion, subtítulos y portada).

Todo es **local y gratis**: Python + ffmpeg + numpy/Pillow + voz local. No hay créditos ni servicios de pago.

---

## 2. Mapa de archivos

| Ruta | Qué es |
|---|---|
| `motor/montar.py` | **El montador.** `python montar.py ../guion/<parte>.json [--previa] [--solo-audio]`. Lee el JSON y produce `salida/<parte>/<parte>.mp4` + SRT + portada + `PUBLICAR.txt`. Contiene la mezcla de audio (tabla `NIVEL`) y los filtros de voz por personaje. |
| `motor/grabado.py` | Motor de dibujo estilo **linograbado** (negro/crema + verde ácido). Clase `Lienzo` (formas con tono 0–1 y ángulo de trama, `luz()`, `luz_verde()`, `silueta()`, `texto()`, `render()`) y `Cera` (dibujos infantiles). Coordenadas siempre de 0 a 1. |
| `motor/escenas_p1.py`, `escenas_ms01.py` | Escenas dibujadas a mano con código (una función por escena). |
| `motor/compositor.py` | **Escenas nuevas sin programar:** 12 fondos (`FONDOS`: calle_pueblo, plaza, bosque, hospital…) + elementos (`TIPOS`: figuras, objetos) que se combinan desde el JSON con `"escena": "nueva", "compone": {...}`. |
| `motor/grafismo.py` | Pantalla de alerta, **tarjetas A/B** del final y **sello** con el % de votos. |
| `motor/animar.py` | Cámara (zoom/desplazamiento), parpadeos, ceniza. |
| `motor/sonido.py` | Banco de sonidos sintetizados (`BANCO`: alerta, golpe_metal, pasos, viento, siseo, susurro, clic, drone…). |
| `motor/voz.py` + `voz_humana/voz_humana.py` | Voz. Por defecto **Chatterbox Multilingual es-ES** (local, licencia MIT) con voces de referencia en `voz_humana/voces/`. Reserva: MeloTTS (`"motor_voz": "melo"`). |
| `motor/piloto.py` | **El cerebro diario** (votos → rama → sello → comentario destacado → montaje → publicación → aprendizaje → limpieza). `--estado`, `--ensayo`, `--ya`, `--aprobar`, `--descartar`. |
| `motor/publicar.py` | Subida a Instagram (Reels, API de Meta), YouTube (API v3, subida reanudable), TikTok (kit manual). |
| `motor/escritor.py` | Escritor con IA local (Ollama). En este PC escribe mal; queda de reserva. Sus listas de escenas/voces válidas y `reparar()`/`comprobar()` sirven de **reglas de validación**. |
| `analista/` | Lectura diaria de métricas y comentarios (`fuentes.py`), clasificación de comentarios y recuento de votos (`analisis.py`), informe HTML (`informe.py`), base SQLite (`comun.py`). |
| `guion/BIBLIA.md` | Biblia de la serie COTA −40 (mundo, personajes, tono, reglas). |
| `guion/MS01_LA_ALARMA.md` | Miniserie 1 escrita. |
| `guion/*.json` | Guiones de episodio (EP1, EP2A, EP2B, EP3 con 4 aperturas). **Son el formato de referencia.** |
| `guion/arbol.json` | Árbol de la historia: qué episodio sigue a cada voto. |
| `marca/` | Logo, banner, textos de perfil, guía del canal (`crear_marca.py` los dibuja con el mismo motor). |
| `web/` | Web pública `cota40.web.app` (Firebase Hosting) con política de privacidad (la exige Google para que el permiso de YouTube no caduque). `subir_web.py` la publica; `token_instagram.py` saca el token de Instagram. |
| `config.ejemplo.json` | Plantilla de configuración (copiar como `config.json` y rellenar). |
| `PILOTO_AUTOMATICO.md`, `LEEME.md`, `motor/LEEME.md` | Manuales originales. |
| `MONETIZAR_COTA40.md` | Plan para monetizar. |
| `PENDIENTE_COTA40.md` | Estado y pendientes. |

El código es **portable**: funciona en cualquier carpeta (todas las rutas son relativas a la carpeta del proyecto).

---

## 3. El formato del guion (lo que más vas a escribir)

Un episodio = un JSON en `guion/`. Copia `guion/ms01_p1.json` y cambia el contenido. Campos principales:

```json
{
  "serie": "COTA -40", "miniserie": 1, "parte": 1,
  "insignia": "EP 1",                 // el piloto la pone sola
  "duracion_max": 60,                 // nunca más de 60 s
  "titulo": "…", "gancho": "frase corta para el título",
  "publicacion": {"texto": "descripción con 'Comenta A o B 👇' y hashtags", "comentario_fijado": "…"},
  "planos": [
    {
      "id": "02",
      "imagen": "pantalla_alerta",          // escena dibujada (ver escenas_*.py) o "nueva" + "compone"
      "camara": {"zoom": [1.0, 1.08], "centro": [[0.5,0.45],[0.5,0.5]]},
      "voces": [{"id": "n02", "tipo": "narrador", "texto": "*Alerta nuclear.* Vaya al refugio."}],
      "voz_en": 0.1, "pausa": 0.25,
      "sonidos": [{"s": "alerta", "en": 0.0, "vol": 0.3}],
      "temblor": [[0.0, 0.8, 0.003]]
    },
    { "id": "99", "imagen": "tarjetas",
      "tarjetas": {"A": "Abres a Dani", "B": "Dejas que se selle", "pie": "VOTA A O B EN LOS COMENTARIOS"} }
  ],
  "votos": {"A": ["a", "abro", "abrir"], "B": ["b", "sellar", "no abro"]},
  "sellos": {"A": "ABRISTEIS", "B": "LO DEJASTEIS FUERA"}
}
```

- `tipo` de voz = personaje (`narrador`, `cinta`, `dani`, `linea`, `ramiro`, `nerea` en COTA −40). Cada uno tiene filtro propio en `montar.py` (`FILTROS_HUMANA`) y voz de referencia (`VOZ_DE` → `voz_humana/voces/`).
- Texto entre `*asteriscos*` sale en verde en los subtítulos.
- **Reglas de estilo que funcionan:** narrador en 2.ª persona; 80–110 palabras habladas; ~6 planos + pregunta; empieza en la escena (sin texto de presentación); sonido fuerte en el segundo 0; el final enlaza con el principio (bucle); dos opciones A/B igual de tentadoras (máx. 6 palabras); pie de tarjeta «VOTA A O B EN LOS COMENTARIOS».
- **Comprobar sin gastar tiempo:** `python montar.py ../guion/<id>.json --previa` (540×960, rápido). Si dura más de 60 s o falta una escena/voz, falla y lo dice.
- Tras escribir un episodio nuevo, añade su nodo a `guion/arbol.json`:
  `"<id>": {"siguiente": {"A": "<id_si_gana_A>", "B": "<id_si_gana_B>"}, "sello": {...}, "defecto": "A"}`.

---

## 4. Cómo crear OTRA serie (aventura, crímenes, ciencia ficción…)

La forma más limpia y sostenible: **una carpeta por serie**, copiando esta fábrica como plantilla.

1. **Copiar la plantilla:** `F:\BUNKER_IA` → `F:\SERIES\<nombre>` (p. ej. `CASO_ABIERTO` para crímenes). Cambia las rutas `BUNKER_IA` del código por la nueva carpeta.
2. **Biblia** (`guion/BIBLIA.md`): premisa, mundo, 3–5 personajes con voz y objetivo, tono, reglas («qué nunca pasa»), gancho de cada miniserie (3 episodios), y cómo se vota.
   - *Aventura* («La isla sin mapa»): decisiones de ruta y riesgo, cada episodio termina en una bifurcación física (puente o cueva).
   - *Crímenes* («Caso abierto»): el público es el detective; cada episodio muestra una pista y se vota a quién interrogar o qué registrar; la miniserie acaba revelando culpable según los votos acumulados.
   - *Ciencia ficción*, *misterio rural*, *supervivencia*… mismo esquema.
3. **Estilo visual propio** (que no se parezca a COTA −40): en `motor/grabado.py` cambia `PAPEL`, `TINTA` y `VERDE` (p. ej. crímenes: blanco/negro + rojo; aventura: arena/azul + naranja) o crea un `grabado_<serie>.py` con otra técnica (trama de puntos, acuarela por capas…). Dibuja las escenas base como funciones en `escenas_<serie>.py` y amplía `compositor.py` con fondos del género (comisaría, callejón, selva, barco…).
4. **Voces:** pon audios de referencia de 10–20 s (voces con licencia o grabadas por el dueño) en `voz_humana/voces/` y enlázalos en `VOZ_DE` y `FILTROS_HUMANA` de `montar.py`. **No clonar voces de personas reales sin su permiso.**
5. **Sonidos:** añade al `BANCO` de `sonido.py` los del género (sirena, máquina de escribir, olas…).
6. **Marca:** adapta `marca/crear_marca.py` (logo 800×800, banner 2560×1440 con la zona segura central 1546×423).
7. **Cuentas y claves:** ver §5. Cada serie tiene su propio `config.json`.
8. **Tareas diarias:** registra en el Programador de tareas de Windows el piloto de esa serie (ver `instalar_piloto.ps1`, cambiando nombre de tarea, ruta y hora). Escalona las horas (serie 1 a las 12:00, serie 2 a las 12:40…) porque la voz tarda ~25 s de cálculo por segundo de audio en este PC.

---

## 5. Más canales de YouTube y cuentas de Instagram

**Regla de oro: una serie = una carpeta = un canal de YouTube + una cuenta de Instagram + una de TikTok + un `config.json`.** Nunca mezclar claves de canales distintos.

Por cada canal nuevo:
1. **Cuenta de Google nueva** → crear el canal de YouTube (nombre, @, logo, banner, descripción).
2. **Google Cloud** con esa cuenta: proyecto propio → activar *YouTube Data API v3* y *YouTube Analytics API* → pantalla de consentimiento *Externo* con página principal y política de privacidad (sirve una web gratis en Firebase Hosting como `web/`) → **Publicar app (En producción)** para que el permiso no caduque → crear *ID de cliente OAuth (escritorio)* → pegar `client_id`/`client_secret` en `config.json` → `python analista/autorizar_youtube.py` y aceptar con la cuenta del canal.
3. **Instagram:** cuenta nueva → pasarla a **profesional (Creador)** → en developers.facebook.com crear una app propia con el caso de uso «Administrar mensajes y contenido en Instagram» (inicio de sesión unificado) → crear un **porfolio empresarial** propio → añadir la cuenta de Instagram al porfolio → crear configuración con **token de usuario del sistema (no caduca)** → registrar una URL de retorno en la web → `python web/token_instagram.py` → guarda `instagram.token` e `instagram.ig_user_id`.
4. **TikTok:** cuenta nueva; hasta tener app aprobada en developers.tiktok.com, los votos se meten a mano en `entrada/comentarios/tiktok__EPxx.txt` y el vídeo se sube con el kit que deja el piloto.
5. **Mismo @ en las tres redes** y la web propia en la biografía.

**Consejo de crecimiento:** las cuentas nuevas no deben publicar varias veces al día desde el primer día. 1 episodio diario por serie; los recopilatorios largos (+1 min, para TikTok Creator Rewards) una vez por semana.

---

## 6. Instalar desde cero en otro PC (Windows)

1. Descomprimir `FABRICA_SERIES` en cualquier carpeta.
2. Ejecutar **`INSTALAR.ps1`** (clic derecho → Ejecutar con PowerShell): instala Python 3.12 y 3.11, ffmpeg, el entorno de voz (Chatterbox es-ES, CPU), descarga los modelos (~6 GB) y hace una vista previa de prueba.
3. `config.json` (creado desde `config.ejemplo.json`) → rellenar con las claves de las cuentas nuevas (§5).
4. `instalar_tarea.ps1` (analista 09:00) e `instalar_piloto.ps1` (piloto 12:00). Si hay varias series en el mismo PC, cambia el nombre de la tarea y la hora en esos .ps1.
5. Opcional: Ollama + `qwen2.5:7b` para el escritor local (en PCs modestos escribe mal; mejor que escriba la IA del chat).

## 7. Monetizar (resumen; detalle en `MONETIZAR_COTA40.md`)

- YouTube Partner (Shorts): 1.000 suscriptores + 10 M vistas de Shorts en 90 días. Nivel bajo (fan funding): 500 subs.
- TikTok Creator Rewards: 10.000 seguidores y **solo paga vídeos de más de 1 minuto** → recopilatorio semanal.
- Fuera de plataformas: web propia, miembros/Patreon (finales alternativos), PDF «expediente» de 3–5 €, patrocinios.
- Palancas que ya están en la fábrica: votos = comentarios (alcance), comentario del público dentro del siguiente episodio, hora óptima aprendida, bucle final, gancho sonoro en el segundo 0.

---

## 8. Reglas del dueño (respétalas)

- Todo en **español**. Vídeos ≤ 60 s, sin texto de presentación, solo «EP n» pequeño.
- La voz tiene que sonar humana (Chatterbox con ajustes por defecto); mezcla equilibrada (voz delante, alarma algo más baja, fondo continuo).
- Imágenes hechas **con código** (nada de generadores de imagen para los episodios).
- **No tocar nada de PZF** (otro proyecto del dueño: `F:\PZF_MEDIA`, cuentas @pablozaragozaferrer y @shatterdaprice).
- Pruebas siempre en `PRUEBAS/`, nunca con nombre de episodio.
- Publicación de COTA −40: automática (decidido por el dueño). Un episodio con fallo evidente no se publica.
- No escribir contraseñas ni aceptar condiciones en nombre del dueño.

---

## 9. Lo que NO viene en el zip (a propósito)

- `config.json` (claves de YouTube, Instagram…), archivo de cuentas, tokens de la web: **son secretos de COTA −40**. En el PC nuevo se usa `config.ejemplo.json` con las cuentas nuevas.
- Datos y documentos propios de las cuentas de COTA −40 (pendientes, comentarios recogidos).
- Vídeos, cachés, voces generadas, modelos de voz, entornos de Python (`salida/`, `trabajo/`, `PRUEBAS/`, `voz_humana/env|hf|space|cache`, `web/herramientas`, `datos/`, `audio/`, `assets/`): pesan gigas y se regeneran.
