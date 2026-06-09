---
name: Google Cloud Deployment
description: Gestión estandarizada de despliegues y actualizaciones en Google Cloud Run para el proyecto menti2026.
---

# Google Cloud Run Deployment Manager

Esta skill define el procedimiento para actualizar y gestionar el servicio `menti2026` en Google Cloud Run. Asegura que los despliegues sean consistentes y utilicen la configuración correcta del SDK de Google Cloud.

## Configuración Base
- **Ruta del SDK (Windows):** `C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd`
- **Proyecto ID:** `encuestas-491118`
- **Servicio:** `menti2026`
- **Región:** `us-central1`

## Procedimientos

### 1. Preparar Sesión y Proyecto
Antes de cualquier operación, se debe asegurar que el proyecto activo sea el correcto:
```powershell
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" config set project encuestas-491118
```

### 2. Despliegue de Actualizaciones (Build & Deploy)
Para subir los cambios actuales del código a Cloud Run:
```powershell
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run deploy menti2026 --source . --region=us-central1 --project=encuestas-491118 --quiet --allow-unauthenticated
```
*Este comando realiza el build en la nube (Cloud Build) usando el Dockerfile y actualiza el tráfico al nuevo servicio.*

### 3. Monitoreo de Logs
Para ver los logs en tiempo real (útil durante el debug):
```powershell
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run services logs tail menti2026 --region=us-central1
```

### 4. Consultar URL del Servicio
Si se requiere obtener el link público actual:
```powershell
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run services describe menti2026 --region=us-central1 --format="value(status.url)"
```

## Reglas Críticas
- **Dockerfile:** Siempre verificar que el `Dockerfile` esté presente y configurado para exponer el puerto indicado por la variable `$PORT`.
- **.gcloudignore:** Nunca subir archivos sensibles (como `.env` si tiene secrets locales) o la carpeta del entorno virtual. Verificar que el archivo `.gcloudignore` incluya la ruta de los `.venvs` si aplica.
- **Rutas Absolutas:** Debido a que el SDK puede no estar en el PATH global en este sistema, **SIEMPRE** se debe usar la ruta absoluta al ejecutable del SDK en los comandos: `& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"`.
- **Autenticación:** Si los comandos fallan, solicitar al usuario que ejecute `gcloud auth login` en una terminal interactiva.
