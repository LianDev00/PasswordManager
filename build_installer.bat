@echo off
rem Compila el .exe con PyInstaller y genera el instalador con Inno Setup.
rem Para publicar una actualizacion: sube AppVersion en installer.iss y ejecuta este script.
cd /d "%~dp0"

echo [1/2] Compilando ejecutable con PyInstaller...
for %%f in (*.spec) do pyinstaller "%%f" --noconfirm
if errorlevel 1 (
    echo ERROR: PyInstaller fallo.
    exit /b 1
)

echo [2/2] Generando instalador con Inno Setup...
"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" installer.iss
if errorlevel 1 (
    echo ERROR: Inno Setup fallo.
    exit /b 1
)

echo.
echo Listo. Instalador generado en la carpeta "installer".
