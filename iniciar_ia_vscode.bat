@echo off
setlocal EnableExtensions

cd /d "%~dp0"

title IA - SmolLM3

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo [ERROR] No existe el entorno virtual .venv
    echo Ejecuta primero la preparacion del sistema.
    echo.
    pause
    exit /b 1
)

set "PYTHON=%CD%\.venv\Scripts\python.exe"
set IA_NO_THINK=1


REM ============================================================
REM AGREGAR LLAMA INSTALADO POR WINGET AL PATH
REM ============================================================

if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links" (
    set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Links;%PATH%"
)


echo ============================================================
echo                     IA - SmolLM3
echo ============================================================
echo.

echo Comprobando si la IA ya esta activa...

"%PYTHON%" -c "import urllib.request,sys; exec('try:\n urllib.request.urlopen(\"http://127.0.0.1:8080/health\",timeout=2)\n sys.exit(0)\nexcept Exception:\n sys.exit(1)')" >nul 2>&1

if not errorlevel 1 (
    echo.
    echo La IA ya esta ejecutandose en:
    echo http://127.0.0.1:8080
    echo.
    goto FIN
)

echo IA no detectada.
echo.


REM ============================================================
REM INICIAR LLAMA
REM ============================================================

if exist ".venv\Scripts\llama.exe" (

    echo Iniciando SmolLM3 con llama de .venv...
    echo.

    ".venv\Scripts\llama.exe" serve ^
        -hf ggml-org/SmolLM3-3B-GGUF:Q4_K_M ^
        -c 2048 ^
        -np 1 ^
        -ngl 0 ^
        -dev none ^
        -t 2 ^
        -tb 2 ^
        --cache-prompt

    goto FIN
)


if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\llama.exe" (

    echo Iniciando SmolLM3 con llama.cpp...
    echo.

    "%LOCALAPPDATA%\Microsoft\WinGet\Links\llama.exe" serve ^
        -hf ggml-org/SmolLM3-3B-GGUF:Q4_K_M ^
        -c 2048 ^
        -np 1 ^
        -ngl 0 ^
        -dev none ^
        -t 2 ^
        -tb 2 ^
        --cache-prompt

    goto FIN
)


where llama >nul 2>&1

if errorlevel 1 (
    echo.
    echo [ERROR] No se encontro llama.cpp.
    echo Ejecuta nuevamente la preparacion del sistema.
    echo.
    pause
    exit /b 1
)

echo Iniciando SmolLM3...
echo.

llama serve ^
    -hf ggml-org/SmolLM3-3B-GGUF:Q4_K_M ^
    -c 2048 ^
    -np 1 ^
    -ngl 0 ^
    -dev none ^
    -t 2 ^
    -tb 2 ^
    --cache-prompt


:FIN

endlocal