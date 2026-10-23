@echo off
setlocal EnableDelayedExpansion

cd /d "%~dp0"

title Chatbot - J^&P Perifericos

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo [ERROR] No existe el entorno virtual .venv
    echo Ejecuta primero instalar_windows.bat
    echo.
    pause
    exit /b 1
)

set "PYTHON=%CD%\.venv\Scripts\python.exe"
set IA_NO_THINK=1

echo ============================================================
echo                         CHATBOT
echo ============================================================
echo.

echo Esperando a que SmolLM3 termine de cargar...
echo.

set /a INTENTOS=0

:esperar_ia

set /a INTENTOS+=1

"%PYTHON%" -c "import urllib.request,sys; exec('try:\n urllib.request.urlopen(\"http://127.0.0.1:8080/health\",timeout=2)\n sys.exit(0)\nexcept Exception:\n sys.exit(1)')" >nul 2>&1

if not errorlevel 1 goto ia_lista

if !INTENTOS! GEQ 120 (
    echo.
    echo [ERROR] SmolLM3 no respondio despues de 4 minutos.
    echo Revisa el terminal IA - SmolLM3.
    echo.
    pause
    exit /b 1
)

echo Esperando IA... !INTENTOS!/120

timeout /t 2 /nobreak >nul

goto esperar_ia


:ia_lista

echo.
echo IA lista.
echo.
echo Ahora se iniciara el RAG y el chatbot.
echo.

timeout /t 1 /nobreak >nul

"%PYTHON%" main.py

echo.
echo Chatbot finalizado.
echo.

pause

endlocal