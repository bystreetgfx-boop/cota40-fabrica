# COTA −40 — estado y pendientes (30/11/2026, 20:45)

## Hecho
- EP 1 terminado (voz humana, mezcla aprobada, tarjeta «VOTA A O B EN LOS COMENTARIOS»). Sin publicar.
- Canal YouTube creado: COTA −40 · @cota40oficial · ID UC0kx5wXR2jZGfkqOe3oz3QA, con banner, logo y descripción.
- Google Cloud: proyecto COTA40 (cuenta pzaragoza565), YouTube Data API v3 + Analytics API activas,
  cliente OAuth «piloto» (escritorio). client_id, client_secret y refresh_token guardados en config.json → youtube.
  Comprobado: el token apunta al canal COTA −40.
- Instagram @cota40oficial creada por el dueño (conectada, ver punto 2). Textos en marca\PERFILES_REDES.md.
- Tarea diaria «cota40-guionista-diario» (12:30) escribe guiones desde el EP 4. Borrado automático de vídeos publicados (3 días).

## Pendiente (en orden)
1. HECHO (1/12/2026): web https://cota40.web.app (Firebase Hosting del proyecto COTA40; fuente en web\public, se sube con
   `python web\subir_web.py`) con política de privacidad y condiciones. App OAuth COTA40 «En producción» → el permiso de
   YouTube YA NO CADUCA. Permiso renovado y comprobado. Tarea de renovación borrada.
2. Instagram @cota40oficial: HECHO (1/12/2026). Foto, bio, cuenta de creador. App Meta «COTA40 Subidas» (1504654221538005),
   porfolio «Cota40», token de USUARIO DEL SISTEMA que NO CADUCA guardado en config.json → instagram.token, con
   ig_user_id 17841459445383327. publicar.py y analista/fuentes.py adaptados y probados (lee la cuenta).
   Si algún día hay que repetirlo: python web/token_instagram.py + abrir la URL que imprime y elegir SOLO cota40oficial.
   Falta (opcional): nombre visible «COTA −40 · Serie de terror».
3. TeamViewer (ID 1996150883) funciona y está en línea, pero sin cuenta ni contraseña fija: desde fuera solo se entra
   con la contraseña temporal que sale en la pantalla del PC. Para entrar desde la calle, el dueño (en casa) debe poner
   una «contraseña personal» en TeamViewer → Extras → Opciones → Seguridad, o iniciar sesión con su cuenta de TeamViewer
   y activar «Acceso fácil». Claude no pone contraseñas.
3. TikTok @cota40oficial (lo crea el dueño) — votos por entrada manual hasta tener app aprobada.
4. Telegram DESCARTADO por el dueño. Aprobación por el chat de Claude: la tarea diaria (13:15) manda el vídeo;
   el dueño responde «publica» → Claude ejecuta `python motor\piloto.py --aprobar` (YouTube e Instagram en auto).
5. Con el OK del dueño: `publicar.activo = true` en config.json (aprobacion sigue true) y publicar el EP 1.

Reglas: nada se publica sin el OK del dueño; Claude no ejecuta `piloto.py --aprobar`; Claude no escribe contraseñas.
