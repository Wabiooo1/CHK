@echo off
title CHK PIRATAS - Panel de Control
color 0A

echo.
echo  ============================================
echo   🏴‍☠️ CHK PIRATAS - Panel de Control
echo  ============================================
echo.
echo  Iniciando panel de administración...
echo.

REM Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  ❌ Error: Python no está instalado
    echo.
    echo  Por favor instala Python 3.10 o superior desde:
    echo  https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

REM Ejecutar GUI
echo  ✅ Python detectado
echo  🚀 Lanzando GUI...
echo.

python gui_main.py

if errorlevel 1 (
    echo.
    echo  ❌ Error al ejecutar el panel
    echo.
    echo  Posibles soluciones:
    echo  1. Instala las dependencias: pip install -r requirements.txt
    echo  2. Verifica que estás en el directorio correcto
    echo  3. Revisa el archivo GUI_README.md para más ayuda
    echo.
    pause
)
