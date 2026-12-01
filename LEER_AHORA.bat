@echo off
rem Doble clic: hace la lectura ahora mismo y abre el informe.
cd /d %~dp0analista
python analista.py
start "" "%~dp0informes\ULTIMO.html"
