# Canal de YouTube de COTA −40

Todo lo del canal, en un solo sitio. La cuenta (correo y contraseña) está en `F:\BUNKER_IA\CUENTAS_COTA40_privado.txt`.

## 1. Imágenes (en esta carpeta)
| Archivo | Para qué | Dónde se sube |
|---|---|---|
| `logo_800.png` | Foto de perfil (800×800) | YouTube Studio → Personalización → Marca → Imagen |
| `banner_2560x1440.png` | Banner (lo importante está en el centro, lo que se ve en el móvil) | Personalización → Marca → Imagen del banner |
| `previa_logo_circulo.png` / `previa_banner_movil.png` | Solo para ver cómo quedan | — |

Las mismas valen para Instagram y TikTok (foto de perfil = `logo_800.png`).
Se rehacen con `python marca\crear_marca.py` (mismo motor de grabado que los vídeos).

## 2. Textos del canal
**Nombre:** COTA −40
**Identificador (@):** @cota40 (si está cogido: @cota_40, @cotamenos40 o @cota40serie)

**Descripción:**
> 3:12 de la madrugada. Suena una alerta que nunca habías oído. Bajo el ayuntamiento hay un refugio que nadie recuerda haber construido.
>
> COTA −40 es una serie de terror que decides tú. Cada episodio acaba con una pregunta: comenta A o B y la opción más votada es la que pasa en el siguiente capítulo. Un episodio nuevo cada día.
>
> Tú votas. Ellos sobreviven… o no.

**Palabras clave:** terror, serie de terror, historia interactiva, búnker, refugio nuclear, creepypasta, terror en español, tú decides, elige tu aventura, cota 40

## 3. Conexión para subir vídeos solos (lo haces tú en casa, ~15 min)
Se hace con una **app de Google propia para COTA −40**, separada de la de PZF. Así un canal nunca puede estropear al otro y, si un día cambias algo en uno, el otro sigue igual.

1. Entra en https://console.cloud.google.com con la cuenta **nueva** de COTA −40.
2. Crea un proyecto llamado `COTA40`.
3. Menú → «APIs y servicios» → «Biblioteca» → activa **YouTube Data API v3** y **YouTube Analytics API**.
4. «Pantalla de consentimiento de OAuth» → tipo **Externo** → nombre `COTA40`, tu correo de la cuenta nueva → guarda. En «Usuarios de prueba» añade el correo de la cuenta nueva. Luego pulsa **«Publicar aplicación»** (si se queda en «prueba», el permiso caduca cada 7 días).
5. «Credenciales» → «Crear credenciales» → «ID de cliente de OAuth» → tipo **Aplicación de escritorio** → nombre `piloto`.
6. Copia el **ID de cliente** y el **secreto** en `F:\BUNKER_IA\config.json`, dentro de `"youtube"`: `client_id` y `client_secret` (puedes pedírmelo y lo pego yo si me los pasas).
7. En una terminal: `python F:\BUNKER_IA\analista\autorizar_youtube.py` → se abre Google → entra con la cuenta nueva → «Avanzado» → «Ir a COTA40» → acepta. Listo: queda guardado y no se vuelve a pedir.

**Ojo, norma de YouTube:** los vídeos que sube una app nueva por la API se quedan en **privado** hasta que Google revisa la app (es un formulario gratuito, «YouTube API Services – Audit», tarda unas semanas). Mientras tanto el piloto los sube en privado y tú solo tienes que pasarlos a «Público» desde la app de YouTube Studio en el móvil (un toque). Cuando aprueben la revisión, se publican solos.
