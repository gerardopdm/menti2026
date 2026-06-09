---
name: look_and_feel_menti
description: Guía de estilo visual y experiencia de usuario (Look & Feel) para la plataforma menti2026.
---

# Guía de Look & Feel - menti2026

Esta skill define la identidad visual y los estándares de diseño para asegurar una experiencia de usuario premium, moderna e interactiva en la plataforma de encuestas en vivo.

## 🎨 Identidad Visual (Colores)

La paleta se basa en tonos azules profesionales y grises limpios, con un enfoque en el contraste y la legibilidad.

| Color | Hex | Uso Principal |
| :--- | :--- | :--- |
| **Sky Blue (Primary)** | `#0ea5e9` | Botones principales, acentos activos, bordes de selección. |
| **Navy / Deep Slate** | `#0f172a` | Encabezados de "En Vivo", fondos potentes, texto de títulos. |
| **Slate Gray (Text)** | `#334155` | Texto de cuerpo, etiquetas, iconos secundarios. |
| **Light Blue / Sky 50** | `#f8fafc` | Fondo principal de la aplicación. |
| **Border / Slate 200** | `#e2e8f0` | Divisores, bordes de inputs y tarjetas. |
| **Success / Green** | `#10b981` | Mensajes de éxito, confirmaciones. |
| **Danger / Red** | `#dc2626` | Badges de "EN VIVO", errores, acciones destructivas. |

## ✍️ Tipografía

- **Familia**: `Inter`, sans-serif (Google Fonts).
- **Pesos**:
  - `400`: Texto de cuerpo.
  - `500`: Etiquetas y navegación.
  - `600`: Títulos secundarios y botones.
  - `700/800`: Títulos de preguntas y marca.
- **Espaciado**: Uso de `tracking-[-0.01em]` en títulos grandes para un look más moderno.

## 🏗️ Componentes Estándar

### 1. Tarjetas (Cards - App General)
- **Borde**: `1px solid #e2e8f0` y `border-radius: 1.25rem`.
- **Sombra**: `box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1)`.
- **Efecto Hover**: Elevación ligera (`translateY(-2px)`) y aumento de sombra.

### 2. Tarjetas de Dashboard (Admin)
- **Acento Superior**: Borde superior de 4px con gradiente `linear-gradient(90deg, #0ea5e9, #06b6d4)`.
- **Code Box**: Caja de código con fuente mono (`JetBrains Mono`), fondo `#f8fafc` y `letter-spacing: 0.15em`.
- **Badges de Estado**: 
  - *Activa*: Fondo verde suave, texto verde, punto con brillo (`box-shadow`).
  - *Cerrada*: Fondo rojo suave, texto rojo.
  - *Borrador*: Fondo azul cielo, texto azul.

### 3. Botones (Buttons)
- **Primarios (Acción)**: `linear-gradient(135deg, #0ea5e9 0%, #0284c7 100%)`, sombra azulada.
- **Resultados/Edit**: Botones con fondos suaves (`#f0f9ff` / `#f8fafc`) y bordes sutiles.
- **Efecto Hover**: Elevación y sombra más profunda.

## ✨ Micro-Interacciones y Animaciones

- **Transiciones**: Siempre usar `transition: all 250ms cubic-bezier(0.4, 0, 0.2, 1)`.
- **Blinking Dot**: Un punto parpadeante para el badge "EN VIVO" o estados activos.
- **Pulse Once**: Animación de entrada para mensajes flash (`animate-pulse-once`).
- **Loading States**: Uso de `fa-spinner fa-spin` en botones durante el envío.

## 📱 Filosofía "Mobile-First"

Dado que los participantes usan sus teléfonos:
- Áreas de clic grandes (mínimo 44px de altura).
- Texto legible (mínimo 16px para inputs).
- Layouts centrados verticalmente para evitar scroll innecesario.
- Uso de `inputmode="numeric"` para códigos de acceso.

## 🛠️ Implementación en Código

Uso preferente de variables CSS para consistencia:

```css
:root {
    --primary: #0ea5e9;
    --primary-dark: #0284c7;
    --navy: #0f172a;
    --slate-800: #1e293b;
    --bg-main: #f8fafc;
    --text-main: #334155;
    --radius-xl: 1.25rem;
    --shadow-md: 0 4px 14px rgba(14, 165, 233, 0.35);
}
```

---
> [!TIP]
> Al crear nuevas vistas, mantén el espacio en blanco (whitespace) amplio para que la interfaz se sienta aireada y profesional.
