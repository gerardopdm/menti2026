@echo off
setlocal enabledelayedexpansion

:: Configuracion
set "GCLOUD_PATH=C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
set "PROJECT_ID=encuestas-491118"
set "SERVICE_NAME=menti2026"
set "SERVICE_REGION=us-central1"

echo ==================================================
echo   Verificador de Estado de Menti2026 en la Nube
echo ==================================================
echo Consultando configuracion en Google Cloud...
echo (Esto puede tardar unos segundos)
echo.

:: Limpiar temporales previos
set "TEMP_CPU=%TEMP%\menti_cpu.txt"
set "TEMP_MIN=%TEMP%\menti_min.txt"
if exist "!TEMP_CPU!" del "!TEMP_CPU!" 
if exist "!TEMP_MIN!" del "!TEMP_MIN!"

:: 1. Verificar Throttling (Liberacion de CPU)
echo 1. Verificando asignacion de CPU...
call "%GCLOUD_PATH%" run services describe %SERVICE_NAME% --region=%SERVICE_REGION% --project=%PROJECT_ID% --format="value(spec.template.metadata.annotations['run.googleapis.com/cpu-throttling'])" --quiet > "!TEMP_CPU!"

:: Leer resultado 1
set THROTTLING=
if exist "!TEMP_CPU!" set /p THROTTLING=<"!TEMP_CPU!"

:: 2. Verificar Escalamiento Minimo (Instancias 0)
echo 2. Verificando instancias minimas...
call "%GCLOUD_PATH%" run services describe %SERVICE_NAME% --region=%SERVICE_REGION% --project=%PROJECT_ID% --format="value(spec.template.metadata.annotations['autoscaling.knative.dev/minScale'])" --quiet > "!TEMP_MIN!"

:: Leer resultado 2
set MINSCALE=
if exist "!TEMP_MIN!" set /p MINSCALE=<"!TEMP_MIN!"

if "%MINSCALE%"=="" set MINSCALE=0

:: 3. Verificar ultima actividad registrada
echo 3. Verificando ultima visita (Logs)...
set "TEMP_LOG=%TEMP%\menti_log.txt"
if exist "!TEMP_LOG!" del "!TEMP_LOG!"
call "%GCLOUD_PATH%" logging read "resource.type=cloud_run_revision AND resource.labels.service_name=%SERVICE_NAME%" --limit=1 --format="value(timestamp)" --quiet > "!TEMP_LOG!"

set LAST_ACTIVE=Desconocido
if exist "!TEMP_LOG!" set /p LAST_ACTIVE=<"!TEMP_LOG!"

:: Mostrar Resultados
echo.
echo --------------------------------------------------
echo RESULTADO:
echo.

if "%THROTTLING%"=="true" (
    echo [AHORRO ACTIVO] - La CPU se libera cuando no hay visitas.
) else (
    if "%THROTTLING%"=="" (
        echo [ERROR] - No se pudo obtener informacion del servidor.
        echo Asegurate de haber iniciado sesion con: gcloud auth login
    ) else (
        echo [ALERTA] - La CPU esta configurada como "Siempre asignada" ^(Mas costoso^).
    )
)

if "%MINSCALE%"=="0" (
    echo [ESCALA A CERO] - La aplicacion se apaga si no hay trafico.
) else (
    if not "%MINSCALE%"=="" (
        echo [ADVERTENCIA] - Hay %MINSCALE% instancias fijas encendidas.
    )
)

echo.
echo [ACTIVIDAD RECIENTE] - Ultimo movimiento registrado: %LAST_ACTIVE%
if "%LAST_ACTIVE%"=="Desconocido" echo (No hay registros recientes o hubo un error al consultar)

echo.
echo RECORDATORIO: Si tienes pestañas del navegador abiertas con la encuesta,
echo la app detectara trafico y se mantendra encendida. Cierra el navegador
echo para que escale a 0 y no gaste recursos.
echo --------------------------------------------------
echo.

:: Limpiar temporales
if exist "!TEMP_CPU!" del "!TEMP_CPU!"
if exist "!TEMP_MIN!" del "!TEMP_MIN!"

pause
