# COTA −40 sin ordenador, sin Claude y a 0 €

Objetivo: que la serie siga publicando sola cada día aunque el PC esté apagado, el dueño esté en otro país y no haya tokens de Claude. Coste: 0 €.

## La idea clave
**Mover la fábrica entera a GitHub Actions.** GitHub da ordenadores en la nube gratis que se encienden solos a una hora (cron), hacen el trabajo y se apagan. En un repositorio **público** los minutos son ilimitados y gratis (2 núcleos, 7 GB de RAM, hasta 6 h por tarea). Ahí cabe todo: voz, dibujo, montaje y publicación.

| Pieza | Hoy (PC) | En la nube (gratis) |
|---|---|---|
| Ordenador | Tu PC encendido | GitHub Actions (Linux, cron diario) |
| Voz humana | Chatterbox en tu PC | Chatterbox en el runner (CPU, ~40 min/episodio) |
| Guiones | Reserva + Claude + Ollama | Reserva + **Gemini API gratis** (o Groq gratis) como guionista |
| Votos y comentarios | Analista en el PC | Mismo analista en el runner |
| Publicar | YouTube/Instagram/Facebook API | Igual, con las claves guardadas como *secretos* de GitHub |
| Vídeo para Instagram | Web cota40.web.app (Firebase) | Igual (se sube desde el runner) |
| Estado (qué episodio va, votos…) | Archivos en F:\ | Se guarda en el propio repositorio tras cada vuelta |
| Avisos al dueño | — | Correo de GitHub si algo falla + informe en la web |

## Lluvia de ideas (lo bueno, lo gratis)
1. **Cron en GitHub Actions** — 21:45 votos+montaje, 00:35 publicación, cada 2 h respuestas, 20:00 historia.
2. **Guionista sin Claude:** API de Gemini (gratis, clave de Google AI Studio) o Groq (Llama 3.3 70B, gratis). Escribe el JSON con las mismas reglas; si falla dos veces, usa la reserva o repite «capítulo especial» (recopilatorio).
3. **Banco de reserva grande:** escribir YA 2–3 semanas de guiones con ramas que convergen (hechos EP 4–9).
4. **Episodios de relleno automáticos** cuando no haya guion: «Expediente» (resumen de lo votado + teorías del público), «Votación en directo», «Lo que no visteis» (escenas extra). Se montan con lo que ya existe.
5. **Temporadas largas** cada 15 episodios (ya hecho) → monetiza en YouTube largo.
6. **Facebook Reels** (en curso) → paga por reproducciones.
7. **Recopilatorio semanal de +1 min** para TikTok (Creator Rewards solo paga vídeos de más de 1 min).
8. **Panel en la web** (cota40.web.app/estado): último episodio, votos, errores. Lo miras desde el móvil en cualquier país.
9. **Alarma por correo** si un día no se publica (GitHub lo manda gratis).
10. **Todo reproducible:** si GitHub falla, el mismo código corre en otro servicio gratis (Oracle Cloud Free Tier — VM ARM 4 núcleos 24 GB gratis para siempre; o Google Colab).
11. **Seguridad:** el repositorio público NO lleva claves; las claves van en *Secrets* de GitHub (cifradas).
12. **Spoilers:** los guiones de reserva en el repo público se pueden ver; si molesta, se cifran con una clave guardada en Secrets.

## Lo único que tiene que hacer el dueño (una vez, ~10 min, desde el móvil o el PC)
1. Crear una cuenta de GitHub (gratis) — mejor con el correo de COTA −40.
2. Crear una clave gratis de Gemini en https://aistudio.google.com (botón «Get API key»).
3. Antes de irse: dejar que Claude suba el proyecto y guarde las claves en GitHub.

## Riesgos honestos
- La voz en la nube va con CPU de 2 núcleos: ~30–60 min por episodio (cabe de sobra en las 6 h).
- Si Google/Meta piden volver a dar permiso (raro: tokens permanentes ya puestos), habría que hacerlo desde un navegador.
- GitHub puede cambiar sus condiciones gratuitas; plan B: Oracle Cloud gratis.
