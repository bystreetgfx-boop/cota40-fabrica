# COTA −40 · Biblia de la serie

> Historias de terror que decides tú. Un refugio antinuclear olvidado bajo un pueblo de Castilla, una alerta que nadie debía recibir y una cinta de 1986 con normas que no se pueden romper.

**Nombre provisional:** COTA −40. La cota es la profundidad: el refugio está a 40 metros bajo tierra.
**Cuenta:** `@cota.menos40` o similar. Comprueba antes que el nombre esté libre en las tres plataformas.
**Formato:** miniseries cerradas de 3 partes, de **máximo 60 segundos** cada una. La audiencia vota A o B en comentarios y su elección pasa factura en la siguiente parte.

> **Reglas fijas de vídeo:**
> - Máximo **60 s**.
> - El **primer fotograma ya es la escena**: sin rótulo, título, texto ni fundido desde negro.
> - Lo único fijo en pantalla es el número de episodio, pequeño, arriba a la izquierda (`EP 1`).
>
> Unas 120 palabras de narración por parte. `montar.py` se niega a montar si pasa de 60 s.

---

## 1. Por qué es distinta (frente a las referencias)

| Ellos | Nosotros |
|---|---|
| 2D plano o monigotes de plantilla | **Linograbado:** negro y papel crema con **un solo color, verde ácido**. Se reconoce en un segundo de scroll |
| Lugar genérico | **España reconocible:** alerta ES-Alert en el móvil, ayuntamiento de pueblo, teléfono de baquelita, casete de Protección Civil de 1986 |
| El voto solo cambia la escena siguiente | **Recursos que se arrastran** (agua, pilas, personas) en un marcador en pantalla y **consecuencias visibles** ("como abristeis, ahora sois cinco… y el agua baja más rápido") |
| "Elegisteis A" | **Porcentaje real combinado** de YouTube, Instagram y TikTok, estampado como un sello en una ficha de registro |
| Sagas sin fin | **Miniseries de 3 partes con título propio.** Cada Parte 1 sirve para atraer gente nueva |

**No copiar nunca** (es de @paralisisaldormir): el sargento, "el hombre del búnker", los 7 móviles, las fotos numeradas y tachadas, los papelitos con números, las linternas en el campo.

---

## 2. El mundo

- **Valdecruces:** pueblo inventado de unos 900 habitantes en la meseta castellana. Tiene iglesia, ayuntamiento de piedra, un bar con persiana verde y un pozo municipal sellado.
- **El refugio:** construido en 1986 bajo el ayuntamiento, "por si la central". Oficialmente nunca se usó. Tiene puerta de hierro con volante, pasillo de hormigón, sala común con literas, almacén de agua en bidones azules, sala de filtros con un ventilador enorme y una trampilla con la inscripción **COTA −40**.
- **La verdad (no se revela entera nunca):** el refugio no se construyó para una guerra. En 1986, al ampliar el pozo, encontraron algo a 40 metros. El refugio es una **tapa**. Las normas de la cinta no protegen a los de dentro de lo de fuera: **protegen lo de fuera de lo de dentro**.
- **La ceniza gris:** cae del cielo desde la alerta. No huele a nada, no quema y no es radiactiva. El contador Geiger solo se dispara con *algunas personas*.
- **La alerta:** a las 3:12 llega al móvil un ES-Alert: "ALERTA NUCLEAR · Diríjase al refugio municipal". Nadie más en el pueblo parece haberla recibido.

### Las normas de la cinta (casete de Protección Civil, 1986)

Se oyen con voz de locutor de radio antigua, con siseo de cinta.

1. La puerta se sella a los cuarenta minutos.
2. No abras nunca a quien te llame por tu nombre.
3. El agua es para los vivos.
4. *(Se descubre en la parte 2.)* Lo que entra después del minuto treinta y nueve no se queda.
5. *(Cara B, más adelante.)* Si la cinta se para, no le des la vuelta.

Cada miniserie puede añadir una norma nueva. Las normas son el gancho principal: el público sabe que alguien las va a romper.

---

## 3. Personajes

**Regla de producción:** las caras casi nunca se ven en primer plano. Se usan siluetas, contraluces, manos, espaldas y la mascarilla. Así ninguna imagen generada desentona y nunca "se nota la IA".

| Personaje | Quién es | Rasgo visual fijo (va siempre en el prompt) | Función |
|---|---|---|---|
| **TÚ** | El espectador. Nunca se ve la cara | Manos con **pulsera fina de hilo verde ácido** (la única pieza de color del protagonista); linterna de petaca; sudadera gris | Protagonista en segunda persona |
| **Lucía** (34) | Enfermera del centro de salud. Llegó en pijama de hospital verde | Pijama sanitario, coleta, botiquín naranja | La que quiere salvar a todos |
| **Ramiro** (78) | Albañil jubilado. Dice que él construyó el refugio | Boina, chaqueta de pana, bastón, manos enormes | Sabe más de lo que dice |
| **Nerea** (8) | Niña que no habla. Dibuja lo que va a pasar | Chubasquero claro con capucha, cuaderno de espiral, ceras | Oráculo: sus dibujos son las pistas |
| **Dani** (19) | Tu hermano pequeño. Esa noche estaba en una fiesta a 50 km | Cazadora vaquera, ceniza gris por encima | La primera prueba de la norma 2 |
| **La cinta** | Locutor de 1986 | Radiocasete plateado con pilotos verdes | Voz de las normas |

---

## 4. Estilo visual

### Prompt maestro (se pega al principio de **todas** las imágenes)

> Ilustración vertical 9:16 en estilo linograbado: trazos negros gruesos tallados a gubia, sombras con trama de líneas paralelas, textura de papel crema envejecido con fibras, tinta ligeramente irregular. Paleta solo negro y crema, con un único color de acento verde ácido (#B6FF3B) reservado a luces, pantallas, pilotos y ceniza brillante. Atmósfera opresiva, mucho espacio negro, sin texto, sin letras, sin caras detalladas.

**Negativo:** fotorrealista, 3D, anime, colores saturados, caras en primer plano, texto, letras, marcas de agua, manos deformes.

### Lo aprendido en las primeras pruebas (19/11/2026, `assets/pruebas/`)

- **Modelo:** Z Image (Higgsfield) funciona con el plan gratuito, cuesta unos 0,25 créditos por imagen y genera de una en una. GPT Image necesita plan de pago.
- **Los prompts funcionan mejor en inglés.** Versión que ha dado buen resultado:
  > Vertical linocut print illustration: thick black gouge-carved lines, parallel line hatching shadows, aged cream paper texture with fibers, slightly uneven ink. Palette only black and cream with a single acid green accent (#B6FF3B) for {qué brilla}. Scene: {escena}. Lots of black space, oppressive mood. No text, no letters, no detailed faces, not photorealistic, not 3D.
- **Siluetas de verdad:** si no se pide, dibuja a los personajes iluminados y con algo de cara. Hay que añadir *"strong backlight, figures rendered as solid black silhouettes"*.
- **Colores de ropa:** con la paleta cerrada, el chubasquero amarillo de Nerea sale oscuro. Se cambia a **chubasquero claro (crema)** con capucha. Lucía: pedir *"two-piece V-neck medical scrubs"* para que no parezca una bata de paciente.
- **Objetos:** a veces se inventa letras en las etiquetas (en el radiocasete). Añadir *"blank labels"* o recortar en edición.
- **Puertas:** pide *"riveted steel blast door"* para que no salga de madera.
- **Dibujos de Nerea:** no usar el estilo linograbado. Funciona *"flat scan of cheap cream drawing paper, naive drawing by a 7-year-old with wax crayons, wobbly scribbled lines… only black and acid green crayon… no hands, no crayons, no table"*. Los ojos verdes dan muy buen resultado.

- **Generación:** imagen fija con el mismo modelo y la misma semilla para cada escenario. Guarda en `assets/` cada escenario aprobado y reutilízalo.
- **Movimiento:** casi todo se hace en el editor, sin vídeo IA:
  - zoom lento (3–5 %);
  - parallax de 2 o 3 capas (fondo, personaje, partículas de ceniza);
  - parpadeo de la luz verde;
  - sacudida de cámara en los golpes;
  - un fotograma de "tinta corrida" en los sustos.
  
  Vídeo IA (Kling o similar) solo para bucles cortos de 2–4 s: ceniza cayendo, ventilador girando, cinta rodando.
- **Escenarios base que se reutilizan:**
  1. Calle del pueblo de noche.
  2. Fachada del ayuntamiento.
  3. Puerta de hierro (por fuera y por dentro).
  4. Pasillo de hormigón.
  5. Sala común con literas.
  6. Almacén de bidones.
  7. Sala de filtros con trampilla.
  8. Primer plano del radiocasete.
  9. Teléfono de baquelita.
  10. Cuaderno de Nerea.

### Grafismo

- **Subtítulos:** palabra a palabra, centrados en el tercio superior, fuente **Big Shoulders Stencil** (Google Fonts, gratis). Blanco crema con contorno negro; la palabra clave de cada frase en **verde ácido**.
- **Marcador (siempre arriba a la izquierda, en estarcido):** `💧 40 L   🔋 6   👥 4`. Cuando cambia, el número parpadea en verde y suena un clic de contador.
- **Recordatorio del voto (de la parte 2 en adelante):** el sello **"EL 63 % ABRISTEIS"** se estampa **encima de la primera escena** durante 1,5 s. Nunca sobre un fondo de texto ni en negro.
- **Tarjetas A/B finales:** dos fichas de registro de 1986 en vertical, cada una con su miniatura en linograbado, la letra en un círculo estampado y el texto en estarcido. La A lleva el borde verde; la B, crema.
- **Insignia del episodio:** `EP 1` pequeño, arriba a la izquierda, en verde. **No hay título de entrada.**

---

## 5. Sonido

- **Narrador:** voz en castellano grave, pausada y cercana, en segunda persona. Usa siempre la misma voz, con licencia comercial. La cinta lleva otra voz con filtro de radio antigua (ecualizador de teléfono y siseo).
- **Música:** drone grave constante a −18 dB bajo la voz. Sube en el último cuarto. Silencio total de un segundo justo antes del susto.
- **Banco de efectos fijo:**
  - pitido de ES-Alert (recreado, no el original);
  - clic del contador Geiger;
  - volante de la puerta de hierro;
  - casete (play, rebobinado, siseo);
  - goteo;
  - ventilador de filtros;
  - golpes metálicos;
  - teléfono de baquelita.

---

## 6. Estructura fija de cada parte (máximo 60 s)

| Tiempo | Bloque | Qué pasa |
|---|---|---|
| 0–2 s | **Gancho** | Escena desde el primer fotograma y una frase con contradicción o peligro inmediato. En la parte 2 en adelante, el sello del porcentaje se estampa encima |
| 2–8 s | **Situación** | Dónde estás y qué está en juego. Aparece el marcador |
| 8–40 s | **Escalada** | Tres pasos que suben la tensión. Uno de ellos es una pista (un dibujo de Nerea, una norma, un detalle raro) |
| 40–52 s | **Giro** | Algo cambia lo que creías |
| Últimos 5–6 s | **Decisión** | Frase final en suspense. Tarjetas A/B en pantalla. Voz: "¿A o B?" |

**Texto de la publicación (plantilla):**

```
{Gancho en una frase} {emoji}
A = {opción A}  ·  B = {opción B}
Comenta A o B 👇 Lo más votado en YouTube, Instagram y TikTok decide la parte {n+1}.
COTA −40 · {MINISERIE} · PARTE {n}
#historiasdeterror #terror #tudecides #historiasinteractivas #refugio
```

**Comentario fijado:** "🗳️ Votos hasta {día} a las 20:00. Solo cuenta tu último voto. ¿Qué ha dibujado Nerea? 👀"

**Títulos (para que el analista los reconozca):** siempre con el formato `COTA -40 · P1 · {gancho corto}`, usando un guion normal. El analista agrupa los votos por "COTA -40 · P1", "· P2"…

---

## 7. Producción de las ramas

- La parte 2 se escribe **en sus dos versiones** (2A y 2B), pero solo se produce la ganadora. La perdedora queda escrita para más adelante (contenido exclusivo o "lo que habría pasado").
- La parte 3 tiene **una apertura distinta para cada camino** (10–15 s) y un **núcleo común**. Así solo se produce una parte 3 por miniserie, con su apertura.
- El voto de la parte 3 decide **dónde empieza la miniserie 2 y quién va contigo**.

## 8. Hoja de ruta

| Miniserie | Título | Premisa | Norma nueva |
|---|---|---|---|
| 1 | **LA ALARMA** | Llegas al refugio, la puerta se sella y alguien llama con la voz de tu hermano | 1–4 |
| 2a | **COTA −40** *(si bajáis)* | Bajáis por la trampilla al pozo de 1986 | 5: si la cinta se para, no le des la vuelta |
| 2b | **CENIZA** *(si huis)* | Salís al pueblo cubierto de ceniza: todos están en sus casas, de pie, mirando a la pared | 6: no mires por las ventanas que tengan luz |
| 3 | **EL RELEVO** | Llega por radio un mensaje de otro refugio de España (Cuenca) que sigue las mismas normas | 7: el refugio necesita cuatro |
| 4 | **1986** | Ramiro cuenta, desde su recuerdo, la noche en que se cavó el pozo | — |

Si una miniserie no funciona (lo dirá el analista), se cierra en la parte 3 y se prueba otra premisa sin perder nada.
