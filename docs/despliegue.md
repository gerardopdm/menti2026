# Guía de Despliegue y Actualización - Menti2026

Este documento contiene los comandos y la configuración necesaria para gestionar la aplicación en Google Cloud Run.

## Información del Proyecto
- **Proyecto ID:** `encuestas-491118`
- **Región:** `us-central1`
- **Servicio:** `menti2026`
- **Base de Datos:** Firestore (Modo Nativo)

## Link de Acceso
Como el despliegue se realiza en una URL generada automáticamente, puedes obtener el link actual ejecutando:
```powershell
gcloud run services describe menti2026 --region=us-central1 --project=encuestas-491118 --format="value(status.url)"
```

## Comandos de Gestión

### 1. Desplegar Nuevos Cambios (Actualizar)
Cada vez que realices cambios en el código y quieras verlos en la nube, ejecuta:
```powershell
gcloud run deploy menti2026 --source . --region=us-central1 --project=encuestas-491118 --quiet --allow-unauthenticated
```
*Este comando reconstruirá la imagen del contenedor y actualizará el servicio automáticamente.*

### 2. Ver Logs de la Aplicación
Para ver qué está pasando internamente (útil para debug):
```powershell
gcloud run services logs tail menti2026 --region=us-central1
```

### 3. Configuración de Variables de Entorno
Si necesitas cambiar el ID del proyecto de Firestore u otras variables:
```powershell
gcloud run services update menti2026 --set-env-vars="FIRESTORE_PROJECT_ID=encuestas-491118" --region=us-central1
```

---
*Documento generado automáticamente por Antigravity.*
