# Motor de COTA −40 (sin IA, solo código)

Python con numpy y Pillow, más ffmpeg. Nada de servicios externos ni créditos.

| Archivo | Qué hace |
|---|---|
| `grabado.py` | El motor. `Lienzo` dibuja linograbado: formas con tono y ángulo de trama, contornos de gubia, papel crema, verde ácido como tinta aparte, focos de luz y `silueta()` para el negro macizo que la luz no aclara. `Cera` dibuja los dibujos infantiles de Nerea |
| `escenas_p1.py` | Las escenas de la parte 1, cada una como una función. `python escenas_p1.py [nombre] [--escala 1.3]` |
| `grafismo.py` | Pantalla de la alerta, tarjetas A/B (`tarjetas()`), sello con el porcentaje (`sello()`) |
| `animar.py` | Cámara (acercar o desplazar), parpadeo de luces, ceniza, salida directa a ffmpeg. `python animar.py prueba` |

## Orden de planos de la parte 1

P1 `movil_mesilla` · P2 `pantalla_alerta` · P3 `balcon_calle` · P4 `puerta_ayuntamiento` · P5 `pasillo` · P6 `radiocasete` · P7 `tres_siluetas` · P8 `puerta_dentro` · P9 `puerta_pies` · P10 `dibujo_nerea` · P11 `mano_volante` · P12 `tarjetas_p1`

Salen en `assets\ms01_p1\codigo\`. La hoja con todos los planos es `HOJA_PLANOS_P1_CODIGO.png`.

## Para una escena nueva

Copia una función parecida de `escenas_p1.py`:
- coordenadas de 0 a 1;
- tono de 0 (negro) a 1 (papel);
- ángulo 0 = líneas horizontales, 90 = verticales.

Primero el fondo, después lo de delante. Usa `luz()` para iluminar, `luz_verde()` para lo que brilla y `silueta()` para personas a contraluz.

**Tiempos en este PC:** unos 5 s por escena a 1080x1920 y unos 10 s de cálculo por cada segundo de vídeo animado.
