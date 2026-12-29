# COTA −40 · mini relatos de terror en inglés para YouTube Shorts

Desde el 29 de diciembre de 2026. La serie antigua en español, sus guías y sus programas están en `archivo/serie_es/` (y en la rama `archivo-serie-es`). No se borró nada.

## Qué hace solo
- **Un vídeo al día** en GitHub Actions (workflow "COTA-40"), sin PC. Solo YouTube.
- Las horas de arranque van adelantadas porque GitHub se retrasa: el vídeo se monta, espera a las **19:30 de España** y sale. Después de las **22:55 no publica**: lo deja para el día siguiente.
- Los guiones están **escritos a mano**: `guion/en/relatos.txt` (se convierten con `python motor/compilar_relatos.py`). Cuando queden 7 o menos, llega un aviso al móvil. Gemini solo escribe si se acaban todos.
- Cada vídeo termina con una pregunta (COMMENT OPEN or BURN). El siguiente es un relato que arranca con la palabra más votada, mientras quede alguno; sin votos, sigue el orden de la lista.

## Interruptores
| Qué | Cómo |
|---|---|
| **Publicar** | Existe el archivo `NUBE_EPISODIOS` en la raíz. Si no está, no publica nada |
| Instagram y Facebook | Apagados en el código. `PAUSA_INSTAGRAM` y `PAUSA_FACEBOOK` se quedan |
| Probar sin publicar | Actions → COTA-40 → Run workflow → `ensayo` (guion de reserva) o `ensayo-ia` (guion nuevo). El enlace sale en el resumen |

## Piezas
| Archivo | Qué hace |
|---|---|
| `motor/antologia.py` | Turno del día: votos, guion, montaje, hora y publicación |
| `motor/compilar_relatos.py` | Pasa los relatos a guiones montables |
| `motor/medir_relatos.py` | Mide con la voz real si cada relato cabe en 25-35 s (tarea `duraciones`) |
| `motor/guionista_en.py` | Revisa cada guion; Gemini, de último recurso |
| `motor/voz_en.py` | Voces Kokoro (Apache 2.0), de fábrica: no se clona a nadie |
| `motor/capas.py` | Separa cada escena en fondo y siluetas para el parallax |
| `motor/corto.py` | Monta el vídeo: 1080x1920, 25-35 s |
| `motor/publicar.py` | Sube a YouTube |
| `analista/` | Métricas, votos y respuestas a comentarios |

## Reglas de montaje
- Las figuras se mueven (`move`): rise, appear, vanish, approach, recede, enter, cross, sway, twitch, flicker, blackout.
- Un corte cada 1-2 s; ningún plano quieto más de 2 s. Gancho escrito desde el primer fotograma, sin intro.
- La cámara llega rápido y frena largo. Los rótulos aterrizan y se quedan quietos.
- Subtítulos de 1-3 palabras que se encienden con la voz; lo importante, entre 288 y 1250 px de alto.
- Sin destellos: los sustos oscurecen. Brillo medio por fotograma por debajo de 120/255.
- Sonido a −16 LUFS. No repetir el mismo golpe en todos los cortes.
- Antes de dar un vídeo por bueno: mirar entera la hoja de contactos (`_hoja.jpg`, 2 por segundo).
