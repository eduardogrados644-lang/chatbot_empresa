@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo ================================================
    echo             CHATBOT NO INSTALADO
    echo ================================================
    echo.
    echo Ejecuta primero:
    echo instalar_windows.bat
    echo.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" main_empleado.py

echo.
pause