# Modos de Ejecución en Google Cloud Run

Este documento explica cómo cambiar la configuración del servicio `menti2026` para alternar entre el modo de alto rendimiento (para eventos) y el modo de ahorro de recursos (capa gratuita).

## Herramientas y Ubicación
Los comandos a continuación de gcloud se deben correr en una terminal de PowerShell. Dado el entorno del proyecto, utilizan la ruta absoluta de instalación del CLI en Windows:
`"C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"`

Detalles del proyecto Cloud Run:
- **Proyecto ID:** `encuestas-491118`
- **Servicio:** `menti2026`
- **Región:** `us-central1`

---

## Modo 1: Siempre Activo (Modo Evento)

**Propósito:** Mantener la aplicación siempre encendida para el día del evento. Evita pausas (cold starts) cuando los usuarios entran a la aplicación tras minutos de inactividad, asegurando respuestas instantáneas. 

> **Advertencia de Costos:** Al usar este modo la instancia y su CPU operarán de manera ininterrumpida y pueden generar un cargo que sale un poco de la capa gratuita de Cloud Run. Usa este modo exclusivamente el día en que presentes y revierte al Modo 2 al terminar.

Ajusta dos valores cruciales con este comando:
1. `--min-instances=1`: Deja siempre una máquina virtual cálida.
2. `--no-cpu-throttling`: Garantiza que al CPU no se le quite la energía (throttle) entre peticiones, previniendo caídas de comunicación.

**Comando en PowerShell:**
```powershell
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run services update menti2026 --min-instances=1 --no-cpu-throttling --region=us-central1 --project=encuestas-491118
```

---

## Modo 2: Ahorro de Energía (Capa Gratuita y Uso Normal)

**Propósito:** Vuelve la aplicación al modelo "Serverless" natural. El sistema vuelve a apagar el servidor si no hay tráfico (escalado a 0) y congela la CPU después de despachar una respuesta, lo cual entra perfectamente en la cota de la capa gratuita para cuidar tus costos. El sacrificio es una demora de unos segundos al primer acceso cuando despierta.

Revierte a sus escenarios nativos:
1. `--min-instances=0`: Al faltar peticiones, se apaga por completo.
2. `--cpu-throttling`: Pone a dormir el CPU en instantes muertos.

**Comando en PowerShell:**
```powershell
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run services update menti2026 --min-instances=0 --cpu-throttling --region=us-central1 --project=encuestas-491118
```

---

## 🔍 Revisar Estado Actual

Para saber en qué modo está, puedes preguntarle a Google por la configuración actual con el sub-comando `describe`.

**Comando:**
```powershell
& "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" run services describe menti2026 --region=us-central1 --project=encuestas-491118
```

Al desplegarse el texto, ubica si aparecen las siguientes dos propiedades:
- **`Min instances:`** (Si no aparece o dice "0", significa que se apagará; si dice "1" está siempre pre-calentada).
- **`CPU Allocation:`** (Si dice "CPU is always allocated" el CPU siempre está corriendo; si dice "CPU is only allocated during request processing" la aplicación duerme su CPU tras dar respuestas).
