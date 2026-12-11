@echo off
chcp 65001 >nul
setlocal
REM Arranca la aplicacion completa en Windows: setup si falta, build del frontend y Uvicorn.
REM Idempotente: se puede relanzar sin romper nada.
cd /d "%~dp0"
set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"
set "VENV_PY=%BACKEND%\.venv\Scripts\python.exe"

echo === Arranque de la aplicacion (run_win.bat) ===

REM 1. Setup automatico si faltan .env o el entorno virtual
if not exist "%ROOT%.env" goto :necesita_setup
if not exist "%VENV_PY%" goto :necesita_setup
goto :setup_ok
:necesita_setup
echo Faltan .env o backend\.venv. Ejecutando setup_win.bat primero...
call "%ROOT%setup_win.bat"
if errorlevel 1 goto :error
:setup_ok

REM 2. Dependencias de Node si faltan
if exist "%FRONTEND%\node_modules" goto :npm_ok
echo Instalando dependencias del frontend (npm install)...
pushd "%FRONTEND%"
call npm install
set "NPM_RC=%ERRORLEVEL%"
popd
if not "%NPM_RC%"=="0" goto :error
echo [OK] Dependencias del frontend instaladas.
:npm_ok

REM 3. Build del frontend hacia backend/static (emptyOutDir lo regenera siempre;
REM    puede tardar alrededor de un minuto)
echo Compilando el frontend (npm run build, puede tardar un minuto)...
pushd "%FRONTEND%"
call npm run build
set "BUILD_RC=%ERRORLEVEL%"
popd
if not "%BUILD_RC%"=="0" goto :error
echo [OK] Frontend compilado en backend\static.

REM 4. Uvicorn en una ventana aparte (se queda en primer plano ahi) y navegador
echo Arrancando el servidor en http://127.0.0.1:8000 ...
where uv >nul 2>nul
if errorlevel 1 goto :uvicorn_venv
start "FastAPI-Uvicorn" /D "%BACKEND%" cmd /k "uv run uvicorn app.main:app --port 8000"
goto :navegador
:uvicorn_venv
start "FastAPI-Uvicorn" /D "%BACKEND%" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --port 8000"
:navegador
echo Esperando a que el servidor este listo...
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:8000"

echo.
echo === Servidor arrancado ===
echo El backend corre en la ventana "FastAPI-Uvicorn" (segundo plano de esta).
echo Para PARAR el servidor: cierra esa ventana o pulsa Ctrl+C en ella.
echo Esta ventana se puede cerrar; el servidor sigue mientras la otra este abierta.
exit /b 0

:error
echo.
echo [ERROR] El arranque ha fallado. Revisa los mensajes anteriores.
exit /b 1