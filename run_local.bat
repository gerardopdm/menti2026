@echo off
setlocal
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
echo Base de datos: SQLite (instance/menti2026.db)
echo.
echo Iniciando servidor Flask...
"%VENV_PATH%\Scripts\python.exe" run.py
echo.
pause
