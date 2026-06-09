# Plan de Desarrollo - menti2026 (MVP)

Este documento detalla las fases de desarrollo para la aplicación de encuestas en vivo **menti2026**, basada en el PRD.

## Estructura de Fases

### Fase 1: Cimientos y Configuración Inicial
**Objetivo:** Establecer el entorno de desarrollo y la arquitectura base.
1.  **Entorno Virtual:** Configuración de Python con `pyenv` y `venv` (fuera de OneDrive).
2.  **Estructura Flask:** Creación de carpetas (`app/`, `templates/`, `static/`, `models/`).
3.  **Conexión Firestore:** Configuración del SDK de Google Cloud y conexión a la base de datos NoSQL.
4.  **Rutas Base:** Definición de la página de inicio (Join) y el esqueleto del Admin.

### Fase 2: Panel de Administración (Presenter Experience)
**Objetivo:** Permitir al presentador crear y gestionar el contenido.
1.  **CRUD de Encuestas:** Listado, creación y edición de encuestas (Título, código de 4 dígitos, info de participante).
2.  **Gestión de Preguntas:** Añadir/Editar preguntas por encuesta (Opción única/múltiple, tipo de gráfica).
3.  **Control de Sesión:** Botones para activar/desactivar encuestas y navegar entre preguntas.

### Fase 3: Experiencia del Participante (Mobile First)
**Objetivo:** Interfaz ágil para que la audiencia vote en tiempo real.
1.  **Lógica de Acceso:** Validación del código de 4 dígitos.
2.  **Formulario de Datos:** Captura de Nombre y Empresa (si aplica).
3.  **Interfaz de Votación:** Diseño 100% responsivo con Alpine.js para reactividad.
4.  **Sincronización:** Implementación de polling u SSE para que el participante vea la pregunta activa automáticamente.

### Fase 4: Resultados en Vivo y Visualización
**Objetivo:** Proyectar las respuestas en tiempo real con gráficas premium.
1.  **Vista de Presentación:** Dashboard optimizado para proyector.
2.  **Motor de Gráficas:** Integración de Chart.js o ECharts con estilos de ITBlue CRM.
3.  **Actualización Dinámica:** Lógica para refrescar la data de la gráfica sin recargar la página conforme entran los votos.

### Fase 5: Despliegue y Pulido Técnico
**Objetivo:** Producción en Google Cloud Platform.
1.  **Containerización:** Creación del `Dockerfile` optimizado para Flask.
2.  **Cloud Run Deployment:** Configuración de CI/CD para despliegue automático en Google Cloud.
3.  **SEO y UX:** Implementación de meta tags, micro-animaciones y optimización de carga.

## Roadmap de Implementación (Sprint 1)
| Tarea | Prioridad | Estado |
| :--- | :--- | :--- |
| Configuración de Pyenv & Flask | Alta | Pendiente |
| Integración Firestore (Mock / Real) | Alta | Pendiente |
| CRUD Básico de Encuestas | Media | Pendiente |
| Interfaz de Join para Participantes | Media | Pendiente |

---
> [!IMPORTANT]
> Se priorizará el diseño visual "premium" desde las primeras etapas, siguiendo los lineamientos de estética moderna y responsiva.
