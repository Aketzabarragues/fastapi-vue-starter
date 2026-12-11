@echo off
chcp 65001 >nul
setlocal
REM Prepara el entorno de desarrollo en Windows: .env, venv, dependencias y migraciones.
REM Idempotente: se puede relanzar sin romper nada.
cd /d "%~dp0"
set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "VENV_PY=%BACKEND%\.venv\Scripts\python.exe"
set "ALEMBIC_LOG=%TEMP%\fastapi_vue_starter_alembic.log"
set "ALEMBIC_STAMP_LOG=%ALEMBIC_LOG%.stamp"

echo === Configuracion del entorno (setup_win.bat) ===

REM 1. .env a partir de .env.example (solo si no existe)
if exist "%ROOT%.env" (
    echo [OK] .env ya existe, no se copia .env.example.
) else (
    if not exist "%ROOT%.env.example" (
        echo [ERROR] Falta .env.example en la raiz del proyecto.
        goto :error
    )
    copy "%ROOT%.env.example" "%ROOT%.env" >nul
    if errorlevel 1 goto :error
    echo [OK] Creado .env a partir de .env.example. Ajusta SECRET_KEY si lo necesitas.
)

REM 2. Detectar uv; si no existe, crear venv con python y usar pip
where uv >nul 2>nul
if errorlevel 1 goto :sin_uv

echo [OK] uv detectado. Sincronizando dependencias del backend (extra dev)...
uv --directory "%BACKEND%" sync --extra dev
if errorlevel 1 goto :error
goto :migrar

:sin_uv
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] No se encontro ni uv ni python en el PATH.
    echo         Instala Python 3.12+ desde https://www.python.org/downloads/
    echo         y marca "Add Python to PATH" durante la instalacion.
    goto :error
)
if exist "%VENV_PY%" (
    echo [OK] backend\.venv ya existe.
) else (
    echo Creando entorno virtual en backend\.venv ...
    python -m venv "%BACKEND%\.venv"
    if errorlevel 1 goto :error
    echo [OK] Entorno virtual creado.
)
echo Actualizando pip e instalando dependencias del backend (extra dev)...
pushd "%BACKEND%"
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 (
    popd
    goto :error
)
"%VENV_PY%" -m pip install -e ".[dev]"
set "PIP_RC=%ERRORLEVEL%"
popd
if not "%PIP_RC%"=="0" goto :error
echo [OK] Dependencias instaladas.

REM 3. Migraciones con Alembic desde backend/ (script_location es relativo al cwd).
REM    Si la BD ya tiene las tablas (creadas por un arranque previo), "upgrade head"
REM    falla con "already exists" y deja alembic_version vacia; en ese caso se
REM    ejecuta "stamp head" para marcar la revision inicial como aplicada sin
REM    tocar el esquema.
:migrar
echo Aplicando migraciones (alembic upgrade head)...
pushd "%BACKEND%"
"%VENV_PY%" -m alembic upgrade head > "%ALEMBIC_LOG%" 2>&1
set "ALEMBIC_RC=%ERRORLEVEL%"
popd
if "%ALEMBIC_RC%"=="0" goto :migrar_ok
findstr /i /c:"already exists" "%ALEMBIC_LOG%" >nul
if not errorlevel 1 goto :migrar_stamp
echo [ERROR] Fallo la migracion:
type "%ALEMBIC_LOG%"
del /q "%ALEMBIC_LOG%" >nul 2>nul
goto :error

:migrar_stamp
echo [AVISO] La base de datos ya tenia las tablas creadas ^(por un arranque previo^).
echo         Se marca la migracion inicial como aplicada ^(alembic stamp head^)
echo         sin volver a crear las tablas, para no dejar el historial de
echo         revisiones vacio.
pushd "%BACKEND%"
"%VENV_PY%" -m alembic stamp head > "%ALEMBIC_STAMP_LOG%" 2>&1
set "STAMP_RC=%ERRORLEVEL%"
popd
if not "%STAMP_RC%"=="0" (
    echo [ERROR] Fallo al marcar la migracion como aplicada ^(alembic stamp head^):
    type "%ALEMBIC_STAMP_LOG%"
    del /q "%ALEMBIC_STAMP_LOG%" >nul 2>nul
    del /q "%ALEMBIC_LOG%" >nul 2>nul
    goto :error
)
del /q "%ALEMBIC_STAMP_LOG%" >nul 2>nul
goto :migrar_ok

:migrar_ok
del /q "%ALEMBIC_LOG%" >nul 2>nul
echo [OK] Migraciones al dia.

echo.
echo === Setup completado. Ya puedes ejecutar run_win.bat ===
exit /b 0

:error
echo.
echo [ERROR] El setup ha fallado. Revisa los mensajes anteriores.
exit /b 1