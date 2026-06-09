@echo off
REM Lanzador de respaldo: abre el gestor de contraseñas con doble clic.
cd /d "%~dp0"
start "" pythonw "%~dp0main.py"
