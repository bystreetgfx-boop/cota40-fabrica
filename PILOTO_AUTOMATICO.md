# COTA −40 · Piloto automático

## Tú mandas (así está configurado ahora)

- **Apagado** (`publicar → activo: false`) hasta que las cuentas y las métricas estén conectadas. Mientras, no hace nada.
- **Nada se publica sin tu OK** (`publicar → aprobacion: true`). Cuando hay votos, monta el episodio, te lo manda al móvil y se para. Tú decides:

  ```
  python F:\BUNKER_IA\motor\piloto.py --aprobar
  ```

  publica el episodio, y

  ```
  python F:\BUNKER_IA\motor\piloto.py --descartar
  ```

  lo tira.
- **La IA no escribe sola** (`escritor → automatico: false`). Si falta un guion, te avisa y se para. Si quieres que lo escriba ella:

  ```
  python F:\BUNKER_IA\motor\piloto.py --escribir
  ```

  y después lo apruebas o lo descartas igual.
- **La historia real empieza en el EP 1** el día que tú lo apruebes. Todo lo que hay en `F:\BUNKER_IA\PRUEBAS\` son ensayos con votos inventados.
- Para ver en qué punto está:

  ```
  python F:\BUNKER_IA\motor\piloto.py --estado
  ```

Un episodio al día, solo. Cada día a las **12:00** Windows lanza `motor\piloto.py`, que:

1. **Lee** métricas y comentarios de Instagram, YouTube y TikTok (el analista).
2. **Cuenta los votos** del último episodio, elige la rama ganadora del árbol (`guion\arbol.json`) y prepara el siguiente:
   - `EP n` pequeño en la esquina;
   - el **sello con el % real** estampado sobre la primera escena;
   - el **mejor comentario** del público en «El búnker te ha leído», sin insultos ni enlaces.
3. **Monta** el vídeo (máximo 60 s; si no cabe con el comentario, lo quita).
4. **Espera** a la mejor hora aprendida (13:00, 19:00 o 21:00) y **publica**.
5. **Aprende** de cada episodio:
   - prueba las 3 horas y luego se queda con la que da más vistas, explorando 1 día de cada 5;
   - si la retención media cae por debajo del 45 %, hace los vídeos más cortos (50 s) y la voz más ágil.
6. **Te avisa** por Telegram de lo publicado, de lo que tienes que subir tú y de cualquier fallo.

El registro de lo que hace queda en `logs\piloto.log`. Para ver en qué episodio va:

```
python F:\BUNKER_IA\motor\piloto.py --estado
```

---

## Lo que tienes que hacer tú (una sola vez)

### 1. Crear las 3 cuentas nuevas

Mismo nombre en todas (comprueba antes que esté libre en las tres): `@cota.menos40` o el que elijas. Necesitarás un correo y un móvil para verificarlas.

- **Instagram:** créala en la app y después: Configuración → Tipo de cuenta → **Cuenta profesional → Creador**.
- **YouTube:** con tu cuenta de Google → crear canal (mejor **canal de marca**).
- **TikTok:** créala en la app. En los ajustes de publicación, activa la etiqueta de contenido generado con IA.

**Las 2–3 primeras semanas, sube a mano** (el piloto te lo manda todo al móvil). A las cuentas nuevas que publican por API desde el primer día les puede bajar el alcance.

### 2. Telegram (para recibir los vídeos en el móvil)

Telegram → **@BotFather** → `/newbot` → copia el token en `config.json` → `telegram.bot_token`. Escribe "hola" a tu bot y abre `https://api.telegram.org/bot<TOKEN>/getUpdates`: el número de `"chat":{"id":…}` va en `telegram.chat_id`.

### 3. Instagram automático (sí publica de verdad)

Igual que en PZF: en <https://developers.facebook.com> → tu app → **Instagram → API con inicio de sesión de Instagram** → añade la cuenta nueva como evaluadora y genera su token (`IG…`).
- **Permisos:** `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_comments` y `instagram_business_manage_insights`.
- **Dónde va:** en `config.json` → `instagram.token`, y pon `publicar.instagram` en `"auto"`.

### 4. YouTube

Sigue `LEEME.md` (clave API y canal) y después autoriza la subida:

```
python F:\BUNKER_IA\analista\autorizar_youtube.py
```

Hasta que Google apruebe tu app, lo que se sube por API queda **privado**: déjalo en `"manual"`. Cuando quieras que sea automático, pide la verificación en Google Cloud (*Pantalla de consentimiento → Publicar app*, más el formulario de auditoría de la YouTube API). Después pon `youtube: "auto"` y `youtube_privacidad: "public"`.

### 5. TikTok

Déjalo en `"manual"`: el piloto te manda el vídeo y el texto y lo subes en 1 minuto. Para automatizarlo hay que crear una app en <https://developers.tiktok.com> con **Content Posting API** y pasar su auditoría (pide una web con política de privacidad). Sin auditoría solo publica como "solo yo".

### 6. Encender el piloto

En `config.json` → `publicar` → `"activo": true`. La tarea "Piloto COTA -40" ya está programada; no hay que instalar nada más.

Para lanzar el primer episodio sin esperar a las 12:00:

```
python F:\BUNKER_IA\motor\piloto.py --ya
```

---

## Cómo funcionan los votos

- Votan comentando **A** o **B**, o con las palabras de cada opción ("ábrele", "que se selle"…). Cada persona cuenta un voto (vale el último).
- La votación dura un mínimo de **20 h** y se cierra en la siguiente vuelta del piloto.
- Con menos de 3 votos gana la rama por defecto del árbol. Si hay empate, se decide al azar.
- **Los títulos llevan siempre `COTA -40 · EP n ·`.** Así el analista sabe a qué episodio pertenece cada comentario. Si subes a mano, **no cambies el título**.
- Comentarios de TikTok mientras sea manual: pégalos en `entrada\comentarios\tiktok__c40-ep2.txt` (ver `LEEME.md`), o espera a conectar su API.

## Guiones disponibles

Miniserie 1 «LA ALARMA» completa: EP 1, EP 2 (dos versiones según el voto) y EP 3 (con 4 arranques según el camino). Son **3 días de emisión**.

**Después del EP 3 el piloto se para y avisa:** hay que escribir la miniserie 2 (`ms02a_p1` o `ms02b_p1`, según gane A o B). Ver la decisión pendiente en el chat (quién escribe los guiones a partir de ahí).

## Seguridad

- El piloto **nunca inventa ni publica un guion que no exista**. Si falta, se para y te avisa.
- Si una plataforma falla, las demás siguen, y la que falla pasa a "súbelo tú".
- Para apagarlo todo: `publicar → activo: false`, o borra la tarea con:

```
Unregister-ScheduledTask -TaskName "Piloto COTA -40" -Confirm:$false
```
