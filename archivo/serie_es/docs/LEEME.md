# Analista del búnker

Lee cada día las métricas y los comentarios de **YouTube, Instagram y TikTok**, cuenta los votos A/B, saca conclusiones y deja un informe.
Funciona solo: Windows lo lanza **todos los días a las 09:00** (o al encender el PC si estaba apagado). No necesita a Claude.

- **Informe del día:** `informes\ULTIMO.html` (doble clic). Los anteriores quedan como `informe_AAAA-MM-DD.html`.
- **Leer ahora mismo:** doble clic en `LEER_AHORA.bat`.
- **Ver un ejemplo con datos inventados:** `informes\demo.html`.
- **Configuración:** `config.json`. Lo que siga con `PEGA_...` se ignora.
- **Errores:** `logs\errores.log`.

---

## 1. Cuentas nuevas (hazlas tú)

Usa el mismo nombre en las tres plataformas, por ejemplo `@bunker_dia_cero`. Comprueba antes que esté libre en todas.

| Plataforma | Qué crear | Para que el analista pueda leerla |
|---|---|---|
| **YouTube** | Un canal nuevo (mejor como canal de marca, para poder separarlo de tu cuenta personal) | Clave API de Google (paso 2) |
| **Instagram** | Una cuenta nueva y luego **pasarla a profesional → Creador** (Configuración → Tipo de cuenta) | Token de la API de Instagram (paso 3) |
| **TikTok** | Una cuenta nueva (puedes pasarla a "Cuenta de empresa" o dejarla personal) | Al principio, a mano (paso 4) |

**Las primeras 2–3 semanas sube todo a mano desde la app oficial.** Las cuentas nuevas que publican desde herramientas externas desde el primer día pueden perder alcance o ser bloqueadas. Leer métricas sí se puede desde el primer día: no publica nada.

---

## 2. YouTube (gratis, unos 10 minutos)

1. Entra en <https://console.cloud.google.com> con la cuenta del canal → crea un proyecto llamado `bunker`.
2. **APIs y servicios → Biblioteca** → activa **YouTube Data API v3**. Si quieres retención, activa también **YouTube Analytics API**.
3. **Credenciales → Crear credenciales → Clave de API** → cópiala en `config.json` → `youtube.api_key`.
4. ID del canal: YouTube → tu foto → Configuración → Configuración avanzada → **ID del canal** (empieza por `UC`) → en `youtube.canal_id`.

Con eso ya entran vistas, likes, comentarios y suscriptores.

**Retención y suscriptores por vídeo (opcional):** en Credenciales → **ID de cliente de OAuth** → tipo *Aplicación de escritorio*. Pega `client_id` y `client_secret` en `config.json` y ejecuta:

```
python F:\BUNKER_IA\analista\autorizar_youtube.py
```

Si Google te pide "pantalla de consentimiento", ponla en modo *Prueba* y añade tu correo como usuario de prueba.

---

## 3. Instagram

Igual que hiciste con PZF: en <https://developers.facebook.com> → tu app → **Instagram → API con inicio de sesión de Instagram** → añade la cuenta nueva y genera el token (empieza por `IG...`).
Permisos: `instagram_business_basic`, `instagram_business_manage_insights` y `instagram_business_manage_comments`.
Pégalo en `config.json` → `instagram.token`. El analista lo **renueva solo cada semana**, así que no caduca.

Sin `manage_insights` solo entran likes y comentarios (no vistas, alcance ni guardados).

---

## 4. TikTok (a mano al principio)

La API de TikTok exige crear una app y pasar una revisión, y **no da los comentarios**. Mientras tanto:

**Métricas:** apúntalas en `entrada\metricas_manual.csv` (se abre con Excel). Una fila por vídeo y día; puedes repetir el vídeo, manda la última fila:

```
fecha,plataforma,video,titulo,vistas,likes,comentarios,compartidos,guardados,retencion
2026-11-20,tiktok,EP01,DÍA 1 · La puerta sella,1200,95,30,12,8,48
```

La retención sale en TikTok Studio → vídeo → *Tiempo medio de visualización / vídeo completo*. Ese mismo CSV sirve para apuntar la retención de YouTube o Instagram si no tienes Analytics: de esas plataformas solo se toma la columna `retencion`, y en `video` va su ID.

**Comentarios:** copia los comentarios del vídeo y pégalos en un `.txt` dentro de `entrada\comentarios\` con este nombre:
`tiktok__EP01.txt` (plataforma, dos guiones bajos, vídeo). Un comentario por línea; si quieres, con el usuario delante: `pepe_88: la B sin dudar`.
Puedes volver a pegar el archivo entero cada día: los comentarios repetidos no se cuentan dos veces.

**Fase 2:** cuando tengas la app aprobada en <https://developers.tiktok.com> (Login Kit + permisos `user.info.stats` y `video.list`), rellena `tiktok` en `config.json` y las métricas entrarán solas.

---

## 5. Votaciones A/B

En `config.json` → `votaciones` hay un bloque por episodio:

```json
{ "nombre": "EP01", "videos": ["DÍA 1", "EP01"], "A": ["abrir", "puerta"], "B": ["esperar"] }
```

- `videos`: un trozo del título (o el ID) de los vídeos de ese episodio en cualquier plataforma. Pon el mismo texto, por ejemplo `DÍA 1`, en el título de las tres.
- Cuenta como voto: `A`, `la B`, `opción A`, `voto B`, `me quedo con la A`, `🅰️` y las palabras que pongas en `A` y `B`.
- No cuenta como voto: `a por todas`, `A y B`…
- **Cada persona cuenta un voto por episodio** (vale el último que dejó).

---

## 6. Conclusiones con IA local (opcional, recomendado)

Sin nada instalado, las conclusiones se sacan **por reglas** (ya funcionan). Para que las escriba una IA que corre en tu PC, gratis y sin depender de ningún servicio:

1. Instala Ollama desde <https://ollama.com/download>.
2. En una terminal: `ollama pull qwen2.5:7b` (descarga de unos 4,7 GB).

A partir de ese momento el informe dirá "IA local (qwen2.5:7b)". Si tu PC va justo, usa `qwen2.5:3b` y cámbialo en `config.json` → `ia_local.modelo`.

## 7. Aviso al móvil (opcional)

Telegram → habla con **@BotFather** → `/newbot` → copia el token en `telegram.bot_token`. Escribe cualquier cosa a tu bot y abre `https://api.telegram.org/bot<TOKEN>/getUpdates`: el número que aparece en `"chat":{"id":...}` va en `telegram.chat_id`. Cada mañana te llegarán las alertas, los votos y las conclusiones.

---

## Qué mira y qué alertas da

- **Por plataforma:** seguidores y su cambio, vistas totales y las ganadas desde ayer.
- **Por vídeo:** vistas, ganadas hoy, retención, interacción (likes + comentarios + compartidos + guardados ÷ vistas) y gráfica de 14 días.
- **Comentarios:** voto, positivo, negativo, teoría, petición, «se nota la IA»; palabras más repetidas de la semana.
- **Alertas:** vídeo que despega (el doble de lo normal), retención por debajo del 40%, pérdida de seguidores, votación empatada, pico de negativos, varias quejas de «se nota la IA», gente pidiendo más, día sin datos.
  Los umbrales se cambian en `config.json` → `alertas`.

## Mantenimiento

- Cambiar la hora: abre el *Programador de tareas* de Windows → "Analista del bunker", o edita `instalar_tarea.ps1` y ejecútalo otra vez.
- Quitarlo: `Unregister-ScheduledTask -TaskName "Analista del bunker" -Confirm:$false`
- Todo el historial está en `datos\bunker.db` (SQLite). Si lo borras, empieza de cero.
