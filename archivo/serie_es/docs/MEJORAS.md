# COTA −40 · Lluvia de ideas para mejorar el flujo

✅ = aplicado · ⏳ = pendiente (por orden de impacto)

## Producción

- ✅ **Un solo guion JSON por parte** (`guion\ms01_p1.json`). De él salen la voz, los subtítulos, el sonido, la cámara, el marcador, la portada y los textos. Para hacer otra parte solo se escribe otro JSON.
- ✅ **Un comando** (`FABRICAR.bat` o `montar.py`) que hace todo en orden.
- ✅ **Caché inteligente:**
  - las escenas solo se redibujan si cambia el código del motor;
  - la voz solo se regenera si cambia el texto de esa frase.

  Retocar un subtítulo o un efecto ya no obliga a esperar los 2 minutos del modelo de voz.
- ✅ **Vista previa rápida** (`--previa`: 540x960, 12 fps) para revisar ritmo y orden antes del render final.
- ✅ **Voz 100 % local:** MeloTTS con la voz base genérica, sin clonar a nadie. Tres tratamientos: narrador grave, cinta de 1986 y voz tras la puerta.
- ✅ **Sonido sintetizado con código:** drone, alerta, golpes de acero, casete, siseo, volante, pasos, viento, susurro, golpe grave y clic. Sin bancos de sonidos ni licencias.
- ✅ **El drone se aparta solo cuando hay voz** y se calla donde lo pida el guion (el silencio de antes del susto).
- ✅ **Volumen normalizado a -14 LUFS**, lo que piden YouTube, Instagram y TikTok.
- ✅ **Subtítulos automáticos** en grupos de hasta 3 palabras, con las *palabras clave* en verde, y también en archivo **SRT** para subirlo a YouTube.
- ✅ **Salida lista para publicar:**
  - MP4;
  - SRT;
  - portada;
  - hoja de contactos (un fotograma cada 2 s);
  - `PUBLICAR.txt`, con el título en el formato que reconoce el analista, el texto y el comentario fijado.
- ⏳ **Rama perdedora para miembros:** montar 2A y 2B con el mismo comando. Se publica la ganadora y la otra queda como contenido exclusivo.
- ⏳ **El porcentaje real del sello**, leído directamente del analista (`datos\bunker.db`), para que la parte 2 se monte con los votos de verdad.
- ⏳ **Versión de 15 s** (gancho y tarjetas) como anuncio de cada parte en Stories y Shorts.
- ⏳ **Música** con más cuerpo: una progresión de cuerdas sintetizadas que suba en el último cuarto.

## Imagen

- ✅ Motor de grabado propio, sin IA: papel, trama, contornos, verde como tinta aparte y siluetas.
- ✅ Cámara, temblores sincronizados con los golpes, parpadeo de fluorescente, ceniza y rótulo de entrada.
- ⏳ **Parallax por capas:** fondo y primer plano moviéndose a distinta velocidad. Da mucha profundidad.
- ⏳ **Más detalle en manos y siluetas** (pliegues y luz de recorte en los bordes).
- ⏳ **Biblioteca de piezas reutilizables** (puerta, literas, personajes en varias poses) para montar escenas nuevas más rápido.

## Publicación y análisis

- ✅ El analista diario lee los títulos `COTA -40 · P1` y cuenta los votos.
- ⏳ **Calendario fijo:** parte 1 el lunes y la siguiente 48 h después, siempre a la misma hora, para que el público aprenda cuándo votar.
- ⏳ **Avisar en Stories** 2 h antes de cerrar la votación (sticker de encuesta en Instagram).
- ⏳ **Comparar versiones de gancho:** el analista ya separa por vídeo; probar dos primeros segundos distintos en TikTok.
