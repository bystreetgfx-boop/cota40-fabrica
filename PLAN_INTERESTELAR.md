# Plan interestelar · optimizar la fábrica y ganar dinero

PC actual: AMD FX-8350 (8 hilos), 7,9 GB de RAM, GT 1030 (no sirve para la IA de voz). **El cuello de botella es la voz**: ~25 s de cálculo por cada segundo de voz → un episodio de 50 s tarda ~30 min solo en voces. La imagen tarda ~4 min.

## A. Velocidad y uso del PC
| # | Idea | Ganancia | Estado |
|---|---|---|---|
| 1 | **Prioridad alta + los 8 hilos** para la voz y el montaje (el PC se vuelca en el vídeo) | 10–20 % | ✅ aplicado |
| 2 | **Un solo montaje a la vez** (cerrojo). Dos modelos de voz a la vez agotan la RAM y se caen (pasó con el EP 1) | evita fallos | ✅ aplicado |
| 3 | **Adelantar el trabajo de noche:** el árbol ya dice qué dos episodios pueden tocar mañana (A o B) → generar las voces de los dos de madrugada; a las 12:00 solo se monta la imagen (4 min) | de 35 min a 5 min al publicar | siguiente |
| 4 | **Voces por lotes de frases parecidas** y modelo cargado una sola vez por noche (hoy carga 110 s cada montaje) | −2 min/episodio | siguiente |
| 5 | **Fotogramas en paralelo** (4 procesos dibujando a la vez) y ffmpeg con todos los hilos | imagen de 4 a ~1,5 min | siguiente |
| 6 | **Escenas cacheadas:** las escenas que se repiten (pasillo, puerta…) se dibujan una vez y se reutilizan | ya existe (caché por firma) | ✅ |
| 7 | **Ampliar RAM a 16 GB** (~30–40 € de segunda mano, DDR3) → el modelo de voz no tira de disco | 20–40 % | compra del dueño |
| 8 | **Gráfica con CUDA moderna** (una RTX 3060 de 12 GB usada, ~180 €) → la voz pasa de 30 min a 1–2 min por episodio | ×15 | cuando haya ingresos |
| 9 | **Alquilar GPU solo cuando haga falta** (lotes semanales en la nube) | ×15 sin comprar | opcional, de pago |
| 10 | Apagar programas pesados a la hora del montaje (navegador con muchas pestañas, juegos, otros procesos de PZF) | libera RAM | hábito |

## B. Ganar dinero (de lo más rápido a lo más grande)
1. **Crecer primero (sin seguidores no hay dinero).** Lo que ya empuja: votos en comentarios (alcance), el comentario más votado sale en el siguiente episodio, gancho sonoro en el segundo 0, bucle final, hora óptima aprendida.
2. **Multiplicar sin trabajo extra:** el mismo vídeo en YouTube Shorts, Instagram Reels, TikTok y Facebook Reels (Facebook paga por Reels con el programa de contenido de Meta).
3. **TikTok Creator Rewards (paga vídeos de +1 min):** recopilatorio semanal de 3–5 episodios (~3 min). Se monta solo con los episodios ya hechos.
4. **YouTube:** capítulos largos al cerrar cada miniserie (todos los episodios seguidos + escenas extra) → cuentan para las 4.000 horas y dan más RPM que los Shorts.
5. **Fan funding (desde 500 subs):** miembros del canal con «el final que no ganó», votos dobles para miembros, episodios un día antes.
6. **Producto propio:** «Expediente COTA −40» en PDF (mapa del refugio, normas de la cinta, dibujos de Nerea) por 3–5 € en Ko-fi/Gumroad. Se genera con el mismo motor de dibujo. Enlace en la web cota40.web.app.
7. **Patrocinios (desde ~10 k):** kits de supervivencia, linternas, juegos de terror, apps de audio-relatos. Una mención de 5 s dentro del episodio.
8. **Licencias:** vender la serie terminada (guion + vídeos) a canales grandes de terror o adaptar a pódcast de audio-ficción (la voz ya está hecha).
9. **Fábrica de series:** con el zip, montar 2–3 series más en otros géneros y cuentas (aventura, crímenes). Más series = más oportunidades de que una explote; los costes son casi cero.
10. **Datos del público:** el analista ya sabe qué ganchos retienen más → usarlo para decidir qué serie nueva lanzar.

## C. Orden recomendado
1. Ahora: publicar a diario 2–3 semanas sin tocar nada y medir.
2. Semana 2: recopilatorio semanal para TikTok + subir también a Facebook Reels.
3. Al tener ingresos o 1.000 subs: RAM 16 GB → luego GPU → 2.ª serie.
