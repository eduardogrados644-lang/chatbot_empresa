@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0"

title Preparacion del sistema - Chatbot

echo.
echo ============================================================
echo              PREPARACION DEL SISTEMA
echo ============================================================
echo.
echo Este proceso se ejecuta de forma SECUENCIAL.
echo No se instalaran varios componentes pesados al mismo tiempo.
echo.

REM ============================================================
REM 0. COMPROBAR ARCHIVOS DEL PROYECTO
REM ============================================================

if not exist "requirements.txt" (
    echo [ERROR] No se encontro requirements.txt
    echo.
    pause
    exit /b 1
)

if not exist "main.py" (
    echo [ERROR] No se encontro main.py
    echo.
    pause
    exit /b 1
)

echo [OK] Archivos principales encontrados.
echo.


REM ============================================================
REM 1. COMPROBAR SI YA EXISTE EL ENTORNO VIRTUAL
REM ============================================================

echo [1/5] Comprobando entorno virtual...

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" --version >nul 2>&1

    if not errorlevel 1 (
        echo       [OK] .venv ya existe y funciona.
        goto VENV_LISTA
    )

    echo.
    echo [ERROR] Existe .venv pero parece estar danado.
    echo No se eliminara automaticamente por seguridad.
    echo.
    echo Elimina manualmente la carpeta .venv y vuelve a ejecutar.
    echo.
    pause
    exit /b 1
)

echo       No existe .venv.
echo       Buscando Python 3.13...


REM ============================================================
REM 2. LOCALIZAR PYTHON 3.13
REM ============================================================

set "PYTHON_BASE="

REM --- Intentar con py launcher ---

where py >nul 2>&1

if not errorlevel 1 (
    py -3.13 -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 13) else 1)" >nul 2>&1

    if not errorlevel 1 (
        set "PYTHON_BASE=py -3.13"
    )
)


REM --- Intentar con python normal ---

if not defined PYTHON_BASE (
    where python >nul 2>&1

    if not errorlevel 1 (
        python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 13) else 1)" >nul 2>&1

        if not errorlevel 1 (
            set "PYTHON_BASE=python"
        )
    )
)


REM --- Buscar ruta comun de Python 3.13 ---

if not defined PYTHON_BASE (
    if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" (
        set "PYTHON_BASE="%LOCALAPPDATA%\Programs\Python\Python313\python.exe""
    )
)


REM ============================================================
REM 3. INSTALAR PYTHON SI NO EXISTE
REM ============================================================

if not defined PYTHON_BASE (

    echo.
    echo       Python 3.13 no encontrado.
    echo       Se intentara instalar ahora.
    echo.

    where winget >nul 2>&1

    if errorlevel 1 (
        echo [ERROR] Winget no esta disponible.
        echo.
        echo Instala Python 3.13 manualmente y vuelve a ejecutar.
        echo.
        pause
        exit /b 1
    )

    echo       Instalando Python 3.13...
    echo       Espera a que finalice antes de continuar.
    echo.

    winget install ^
        --id Python.Python.3.13 ^
        --exact ^
        --scope user ^
        --accept-package-agreements ^
        --accept-source-agreements

    if errorlevel 1 (
        echo.
        echo [ERROR] No se pudo instalar Python 3.13.
        echo.
        pause
        exit /b 1
    )

    echo.
    echo       Python instalado.
    echo.

    REM Buscar Python despues de la instalacion.

    if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" (
        set "PYTHON_BASE="%LOCALAPPDATA%\Programs\Python\Python313\python.exe""
    )

    if not defined PYTHON_BASE (
        if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" (
            set "PYTHON_BASE="%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" -3.13"
        )
    )

    if not defined PYTHON_BASE (
        echo [ERROR] Python fue instalado pero no se encontro su ejecutable.
        echo.
        echo Cierra VS Code, vuelve a abrirlo y ejecuta nuevamente.
        echo.
        pause
        exit /b 1
    )
)


REM ============================================================
REM CREAR ENTORNO VIRTUAL
REM ============================================================

echo.
echo       Creando entorno virtual .venv...
echo.

%PYTHON_BASE% -m venv .venv

if errorlevel 1 (
    echo.
    echo [ERROR] No se pudo crear .venv.
    echo.
    pause
    exit /b 1
)

echo       [OK] Entorno virtual creado.


:VENV_LISTA

set "PYTHON_VENV=%CD%\.venv\Scripts\python.exe"

echo.


REM ============================================================
REM 4. INSTALAR DEPENDENCIAS DEL PROYECTO
REM ============================================================

echo [2/5] Comprobando dependencias Python...

if not exist ".estado_instalacion" (
    mkdir ".estado_instalacion"
)

for /f "delims=" %%H in ('
    "%PYTHON_VENV%" -c "import hashlib; print(hashlib.sha256(open('requirements.txt','rb').read()).hexdigest())"
') do (
    set "HASH_ACTUAL=%%H"
)

set "HASH_ANTERIOR="

if exist ".estado_instalacion\requirements.sha256" (
    set /p HASH_ANTERIOR=<".estado_instalacion\requirements.sha256"
)

if defined HASH_ACTUAL (
    if "!HASH_ACTUAL!"=="!HASH_ANTERIOR!" (
        echo       [OK] requirements.txt no ha cambiado.
        echo       Dependencias ya preparadas.
        goto DEPENDENCIAS_LISTAS
    )
)

echo.
echo       Actualizando pip...
echo.

"%PYTHON_VENV%" -m pip install --upgrade pip

if errorlevel 1 (
    echo.
    echo [ERROR] No se pudo actualizar pip.
    echo.
    pause
    exit /b 1
)

echo.
echo       Instalando requirements.txt...
echo       Este proceso puede tardar varios minutos.
echo.

"%PYTHON_VENV%" -m pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo [ERROR] Fallo la instalacion de requirements.txt.
    echo.
    pause
    exit /b 1
)

if defined HASH_ACTUAL (
    >".estado_instalacion\requirements.sha256" echo !HASH_ACTUAL!
)

echo.
echo       [OK] Dependencias Python instaladas.


:DEPENDENCIAS_LISTAS

echo.


REM ============================================================
REM 5. COMPROBAR LLAMA.CPP
REM ============================================================

echo [3/5] Comprobando llama.cpp...

REM Agregar WinGet Links al PATH de este proceso.

if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links" (
    set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Links;%PATH%"
)


REM Primero comprobar posible llama dentro del venv.

if exist ".venv\Scripts\llama.exe" (
    echo       [OK] llama encontrado dentro de .venv.
    goto LLAMA_LISTO
)


REM Despues comprobar instalacion global.

where llama >nul 2>&1

if not errorlevel 1 (
    echo       [OK] llama.cpp ya esta instalado.
    goto LLAMA_LISTO
)


REM ============================================================
REM INSTALAR LLAMA.CPP
REM ============================================================

echo.
echo       llama.cpp no encontrado.
echo       Se instalara ahora.
echo.

where winget >nul 2>&1

if errorlevel 1 (
    echo [ERROR] Winget no esta disponible.
    echo.
    echo No se pudo instalar llama.cpp automaticamente.
    echo.
    pause
    exit /b 1
)

winget install ^
    llama.cpp ^
    --accept-package-agreements ^
    --accept-source-agreements

if errorlevel 1 (
    echo.
    echo [ERROR] No se pudo instalar llama.cpp.
    echo.
    pause
    exit /b 1
)

echo.
echo       Instalacion de llama.cpp terminada.
echo.

REM Volver a agregar la ruta por si acaba de ser creada.

if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links" (
    set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Links;%PATH%"
)

where llama >nul 2>&1

if errorlevel 1 (

    if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\llama.exe" (
        echo       [OK] llama.cpp instalado.
        goto LLAMA_LISTO
    )

    echo.
    echo [ERROR] llama.cpp parece instalado pero Windows todavia
    echo no puede localizar el comando llama.
    echo.
    echo Cierra VS Code, vuelve a abrirlo y ejecuta otra vez.
    echo.
    pause
    exit /b 1
)

echo       [OK] llama.cpp instalado correctamente.


:LLAMA_LISTO

echo.


REM ============================================================
REM VERIFICACION DEL PROYECTO
REM ============================================================

echo [4/5] Verificando archivos Python...

"%PYTHON_VENV%" -m py_compile main.py

if errorlevel 1 (
    echo.
    echo [ERROR] main.py tiene un error de compilacion.
    echo.
    pause
    exit /b 1
)

echo       [OK] main.py compila correctamente.

echo.


REM ============================================================
REM TERMINAR PREPARACION
REM ============================================================

echo [5/5] Preparacion completada.
echo.

echo ============================================================
echo                  SISTEMA PREPARADO
echo ============================================================
echo.
echo Python / entorno virtual : OK
echo Dependencias Python      : OK
echo llama.cpp                : OK
echo Proyecto                 : OK
echo.
echo El siguiente proceso puede iniciar la IA.
echo.

exit /b 0