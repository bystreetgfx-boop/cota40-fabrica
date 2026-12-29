# EMPIEZA AQUÍ · Fábrica de series para otro PC y otras cuentas

Este paquete es la fábrica completa de **COTA −40** lista para montarla en **otro ordenador con otras cuentas** (otro canal de YouTube, otro Instagram, otro TikTok) y hacer series nuevas: aventura, crímenes, lo que quieras.

**No lleva ninguna clave ni cuenta de COTA −40.** Todo lo que se conecte será de las cuentas nuevas.

## Pasos (en el PC nuevo)
1. Descomprime la carpeta `FABRICA_SERIES` donde quieras (p. ej. `D:\FABRICA_SERIES`).
2. Clic derecho en **`INSTALAR.ps1` → Ejecutar con PowerShell**. Instala Python, ffmpeg, la voz humana y los modelos (~8 GB, una vez), y hace una prueba.
3. Abre **`GUIA_PARA_CHATGPT.md`** con ChatGPT/Claude (o léela): explica todo y tiene los pasos para:
   - crear las cuentas nuevas y conectarlas para siempre (§5),
   - crear una serie nueva de otro género (§4),
   - el formato de los guiones (§3).
4. Rellena `config.json` con las claves de las cuentas nuevas.
5. Programa las tareas diarias: `instalar_tarea.ps1` (analista 09:00) e `instalar_piloto.ps1` (piloto 12:00).
6. Enciende el piloto: en `config.json` → `publicar.activo: true` (y `aprobacion: false` si quieres que publique solo).

## Qué es de ejemplo
La carpeta `guion/` trae COTA −40 (EP 1–3) como **ejemplo** del formato. Para una serie nueva: escribe su biblia y sus guiones, cambia el árbol (`guion/arbol.json`) y la marca (`marca/`). Si no vas a usar COTA −40 en ese PC, borra esos guiones cuando tengas los tuyos.
