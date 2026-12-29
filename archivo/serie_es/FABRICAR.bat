@echo off
rem Doble clic: monta la parte indicada. Por defecto la parte 1.
rem   FABRICAR.bat                  -> vídeo final de ms01_p1
rem   FABRICAR.bat ms01_p1 previa   -> vista rápida
set PARTE=%1
if "%PARTE%"=="" set PARTE=ms01_p1
cd /d %~dp0motor
if /i "%2"=="previa" (
  python montar.py ..\guion\%PARTE%.json --previa
) else (
  python montar.py ..\guion\%PARTE%.json
)
start "" "%~dp0salida\%PARTE%"
pause
