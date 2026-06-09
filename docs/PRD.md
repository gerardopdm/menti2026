# Documento de Requisitos del Producto (PRD)

## 1. Resumen del Proyecto
El proyecto consiste en desarrollar un Producto Mínimo Viable (MVP) para una aplicación web de encuestas en vivo, similar a Mentimeter. Su principal propósito es permitir que presentadores o encuestadores interactúen con su audiencia en tiempo real durante eventos esporádicos. Los participantes podrán unirse a la encuesta mediante un código corto de 4 dígitos desde sus dispositivos móviles y enviar sus respuestas, las cuales se actualizarán y visualizarán al instante en una pantalla de presentación.

## 2. Objetivos del Sistema
*   Ofrecer una plataforma interactiva, rápida y sin fricción para recibir retroalimentación del público.
*   Proveer herramientas de administración sencillas para crear y gestionar encuestas.
*   Garantizar la estabilidad y visualización de resultados en tiempo real.
*   Minimizar costos de infraestructura aprovechando capas gratuitas (free-tier), dado que la aplicación tendrá un uso esporádico (no estará activa o con alto tráfico todo el tiempo).

## 3. Roles de Usuario
1.  **Administrador / Encuestador (Presentador):** Crea las encuestas, gestiona las preguntas y controla el paso de una pregunta a otra durante el evento, ya sea desde su teléfono o computadora.
2.  **Participante (Audiencia):** Usuario que ingresa a la plataforma mediante un enlace web, introduce un código de 4 dígitos y responde la pregunta activa desde su dispositivo móvil.
3.  **Visualizador (Pantalla de Resultados):** Vista proyectada en vivo que muestra la pregunta actual y actualiza dinámicamente la gráfica a medida que se reciben respuestas.

## 4. Requisitos Funcionales

### 4.1. Panel de Administración (Encuestador)
*   **Gestión de Encuestas:** Capacidad para crear, editar, listar y eliminar encuestas. Al crear o editar una encuesta, el administrador podrá definir mediante una opción (checkbox) si se requerirá que los participantes ingresen su **Nombre** y **Empresa** antes de empezar a responder.
*   **Gestión de Preguntas:** Para cada encuesta, el administrador podrá crear preguntas de opción múltiple.
    *   Soporte para selección de **única opción** o **múltiples opciones** simultáneas.
    *   Definición de las opciones de respuesta para cada pregunta.
    *   Configuración de la visualización predeterminada para la pregunta (Gráfico de Pie, Barras Verticales o Barras Horizontales).
*   **Código de Acceso:** Generación automática de un código numérico o alfanumérico simple de 4 dígitos por cada sesión/encuesta.
*   **Control Acivo de la Presentación:** El encuestador debe tener controles para "Iniciar Encuesta", "Siguiente Pregunta", "Pregunta Anterior" y "Finalizar Encuesta". Solo la pregunta que el encuestador marque como activa será visible para los participantes que hayan ingresado el código.

### 4.2. Experiencia del Participante
*   **Ingreso Sencillo:** Interfaz inicial donde el usuario ingresa el código de 4 dígitos para unirse a la sala. No requiere registro formal, pero si la encuesta fue configurada para solicitar datos, aparecerá un formulario pidiendo **Nombre** y **Empresa** de forma previa a la visualización de preguntas.
*   **Respuesta de Preguntas:** Interfaz amigable para pantallas de dispositivos móviles (100% responsive). Muestra las opciones y permite votar (dependiendo de si es única o múltiple).
*   **Sincronización:** Si el encuestador cambia a la siguiente pregunta, la pantalla del participante debe actualizarse automáticamente para mostrar la nueva pregunta.

### 4.3. Visualización de Resultados en Vivo
*   **Pantalla de Proyección:** Vista diseñada para mostrarse en una pantalla grande (computadora/proyector).
*   **Actualización en Tiempo Real:** Las gráficas deben actualizarse automáticamente sin necesidad de recargar la página conforme entran los votos (usando WebSockets, Server-Sent Events o Polling).
*   **Tipos de Gráficas Soportadas:**
    *   Gráfico de Pastel (Pie Chart).
    *   Gráfico de Barras Verticales.
    *   Gráfico de Barras Horizontales.

## 5. Requisitos No Funcionales y Arquitectura Técnica

### 5.1. Stack Tecnológico
*   **Backend:** Python 3.x con el framework Flask.
*   **Frontend:** HTML5, CSS3, JavaScript (Vanilla JS o un micro-framework ágil como Alpine.js/Vue para la reactividad), apoyado de una librería de gráficos como Chart.js o ECharts.
*   **Comunicación en Tiempo Real:** Implementación vía lectura dinámica (polling optimizado), Server Sent Events (SSE) o Flask-SocketIO para la sincronización entre el estado de la presentación, los resultados y los participantes.

### 5.2. Infraestructura y Despliegue
*   **Plataforma de Despliegue:** Google Cloud Run.
    *   *Justificación:* Cloud Run permite el despliegue de contenedores (Docker) sin gestionar servidores y tiene la capacidad de escalar a cero instancias ("scale-to-zero") cuando no hay tráfico, asegurando que no se generen costos cuando el sistema no está en uso para eventos.

### 5.3. Persistencia de Datos (Gratuita y Eficiente)
*   **Opción Recomendada:** **Google Cloud Firestore** (modo Nativo o Datastore).
    *   *Justificación:* Pertenece al ecosistema de Google Cloud Platform (se integra perfecto con Cloud Run). Ofrece una capa gratuita muy generosa (50,000 lecturas, 20,000 escrituras al día), la cual es sobrada para eventos esporádicos. Además, al ser una base de datos NoSQL basada en la nube, es ideal para mantener estado stateless en Cloud Run sin preocuparnos de montar instancias independientes como PostgreSQL.
    *   *Alternativa:* Supabase o Firebase Realtime Database (ambos con capa gratuita escalable).

### 5.4. Rendimiento y Compatibilidad
*   **Mobile-First (Participantes):** La vista del participante y los controles del encuestador deben optimizarse con prioridad para teléfonos celulares (iOS y Android en navegadores modernos).
*   **Concurrencia:** Proveer respuesta rápida con un umbral de decenas o cientos de usuarios votando de manera simultánea durante un evento.

## 6. Modelo de Datos Simplificado (Propuesta inicial)

1.  **Encuestas (`Surveys`)**
    *   `id` (String / UUID)
    *   `title` (String)
    *   `access_code` (String - 4 dígitos)
    *   `require_participant_info` (Boolean - indica si se pedirá nombre y empresa)
    *   `active_question_index` (Integer - indica qué pregunta está activa)
    *   `status` (String - standby, active, closed)

2.  **Preguntas (`Questions`)**
    *   `id` (String)
    *   `survey_id` (Relación a Survey)
    *   `text` (String - la pregunta en sí)
    *   `type` (String - 'single_choice', 'multiple_choice')
    *   `chart_type` (String - 'pie', 'bar_vertical', 'bar_horizontal')
    *   `options` (Array de Strings / Objetos)
    *   `order` (Integer - para ordenarlas)

3.  **Respuestas (`Votes`)**
    *   `id` (String)
    *   `question_id` (Relación a Pregunta)
    *   `participant_name` (String - si la encuesta requiere la información)
    *   `participant_company` (String - si la encuesta requiere la información)
    *   `selected_options` (Array de Strings)
    *   `timestamp` (Datetime)

*(Nota: Al utilizar Firestore, las Preguntas y las Respuestas pueden estructurarse como sub-colecciones dentro de la Encuesta).*
