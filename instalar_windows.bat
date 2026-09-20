@echo off
cd /d "%~dp0"

echo ================================================
echo        INSTALACION DEL CHATBOT
echo ================================================
echo.

where py >nul 2>&1
if not errorlevel 1 goto usar_py

where python >nul 2>&1
if not errorlevel 1 goto usar_python

echo [ERROR] Python no esta instalado.
echo.
echo Instala Python y vuelve a ejecutar este archivo.
echo.
pause
exit /b 1


:usar_py
set "PYTHON=py"
goto iniciar


:usar_python
set "PYTHON=python"
goto iniciar


:iniciar
echo [OK] Python encontrado.
echo.

if exist ".venv\Scripts\python.exe" (
    echo [OK] El entorno virtual ya existe.
) else (
    echo Creando entorno virtual...

    %PYTHON% -m venv .venv

    if errorlevel 1 (
        echo.
        echo [ERROR] No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )

    echo [OK] Entorno virtual creado.
)

echo.
echo Activando entorno virtual...

call ".venv\Scripts\activate.bat"

if errorlevel 1 (
    echo.
    echo [ERROR] No se pudo activar el entorno virtual.
    pause
    exit /b 1
)

echo.
echo Actualizando pip...

python -m pip install --upgrade pip

if errorlevel 1 (
    echo.
    echo [ADVERTENCIA] No se pudo actualizar pip.
)

if exist "requirements.txt" (
    echo.
    echo Instalando dependencias...

    python -m pip install -r requirements.txt

    if errorlevel 1 (
        echo.
        echo [ERROR] Fallo la instalacion de dependencias.
        pause
        exit /b 1
    )
)

echo.
echo ================================================
echo       VERIFICANDO EL SISTEMA
echo ================================================
echo.

python -m pruebas.verificar_sistema

if errorlevel 1 (
    echo.
    echo Revisa los resultados anteriores.
)

echo.
python -m pruebas.verificar_integracion

echo.
echo ================================================
echo          INSTALACION TERMINADA
echo ================================================
echo.
echo Ya puedes usar iniciar_chatbot.bat
echo.

pause