@echo off
setlocal
set "FIRESTORE_PROJECT_ID=encuestas-491118"
set "VENV_PATH=%USERPROFILE%\.venvs\menti2026"

:: Verificar si existe el entorno virtual
if not exist "%VENV_PATH%\Scripts\python.exe" (
    echo [ERROR] No se encontró el entorno virtual en: %VENV_PATH%
    echo Asegúrate de haber inicializado el entorno virtual del proyecto.
    pause
    exit /b 1
)

echo ==================================================
echo   Iniciando Menti2026 Localmente
echo ==================================================
echo.
echo NOTA: Para que la aplicación pueda conectarse a Firestore en la nube,
echo debes haber autenticado tus credenciales locales ejecutando:
echo     gcloud auth application-default login
echo.
echo Iniciando servidor Flask...
"%VENV_PATH%\Scripts\python.exe" run.py
echo.
pause
