@echo off
chcp 65001 >nul
setlocal
REM Genera el ejecutable portable con PyInstaller: setup + build del frontend + build_exe.py.
REM Idempotente: se puede relanzar sin romper nada.
cd /d "%~dp0"
set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"
set "VENV_PY=%BACKEND%\.venv\Scripts\python.exe"

echo === Generacion del ejecutable (build_exe_win.bat) ===

REM 1. Setup completo (.env, venv, dependencias con PyInstaller del extra dev, migraciones)
call "%ROOT%setup_win.bat"
if errorlevel 1 goto :error

REM 2. Frontend: npm install si falta y build siempre (emptyOutDir regenera backend/static)
if exist "%FRONTEND%\node_modules" goto :npm_ok
echo Instalando dependencias del frontend (npm install)...
pushd "%FRONTEND%"
call npm install
set "NPM_RC=%ERRORLEVEL%"
popd
if not "%NPM_RC%"=="0" goto :error
echo [OK] Dependencias del frontend instaladas.
:npm_ok
echo Compilando el frontend (npm run build, puede tardar un minuto)...
pushd "%FRONTEND%"
call npm run build
set "BUILD_RC=%ERRORLEVEL%"
popd
if not "%BUILD_RC%"=="0" goto :error
echo [OK] Frontend compilado en backend\static.

REM 3. Limpieza de salidas anteriores. Las rutas son subcarpetas literales de backend\
REM    (nunca la raiz ni backend misma), seguro para rmdir /s /q.
if exist "%BACKEND%\dist" rmdir /s /q "%BACKEND%\dist"
if exist "%BACKEND%\build" rmdir /s /q "%BACKEND%\build"
echo [OK] Salidas anteriores de compilacion limpiadas.

REM 4. PyInstaller desde backend/
echo Generando el ejecutable con PyInstaller (puede tardar varios minutos)...
where uv >nul 2>nul
if errorlevel 1 goto :exe_venv
uv --directory "%BACKEND%" run python build_exe.py
if errorlevel 1 goto :error
goto :exe_ok
:exe_venv
pushd "%BACKEND%"
"%VENV_PY%" build_exe.py
set "EXE_RC=%ERRORLEVEL%"
popd
if not "%EXE_RC%"=="0" goto :error
:exe_ok

REM 5. Resultado
if not exist "%BACKEND%\dist\fastapi-vue-starter.exe" (
    echo [ERROR] No se encontro backend\dist\fastapi-vue-starter.exe tras compilar.
    goto :error
)
echo.
echo === Ejecutable generado ===
echo Ruta: %BACKEND%dist\fastapi-vue-starter.exe
echo La carpeta backend\dist es la que se distribuye: copia ahi el .exe
echo y ejecutalo en la maquina destino sin necesidad de Python ni Node.
exit /b 0

:error
echo.
echo [ERROR] La generacion del ejecutable ha fallado. Revisa los mensajes anteriores.
exit /b 1