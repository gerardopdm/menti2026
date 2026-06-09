---
description: Protocolo de depuración científica mediante hipótesis e instrumentación.
---

# 🔍 Protocolo de Depuración Científica (Antigravity)

Sigue estos pasos estrictamente para resolver el problema detectado:

1.  **🔍 Análisis Inicial**: Lee cuidadosamente los archivos involucrados y el mensaje de error completo. Identifica el flujo de datos y el estado de las variables en el punto de fallo.
2.  **🧠 Generación de Hipótesis**: Genera al menos 3 hipótesis distintas de por qué está fallando el código. Clasifícalas por probabilidad (Alta, Media, Baja). Describe brevemente el porqué de cada una.
3.  **🏗️ Instrumentación de Código**:
    *   Inserta `print()` (Python), `console.log()` (JS) o logs formateados en puntos críticos relacionados con las hipótesis.
    *   Asegúrate de capturar el estado interno de las variables relevantes en esos puntos.
    *   Si es posible, redirige estos logs a un archivo llamado `debug_execution.log`.
// turbo
4.  **🧪 Ejecución y Recolección**: Ejecuta el comando necesario para reproducir el error (ej. `npm run test`, `python script.py`, etc.). Asegúrate de capturar la salida o copiarla al log de ejecución.
5.  **✅ Validación de Hipótesis**: Compara los datos recolectados en el log con tus hipótesis iniciales. Identifica cuál es la correcta o genera nuevas basadas en los datos obtenidos.
6.  **🔨 Corrección Definitiva**: Basado en la evidencia (no en suposiciones), propón y aplica la corrección.
7.  **🧹 Limpieza Post-Debug**: Remueve toda la instrumentación (logs temporales) y elimina el archivo `debug_execution.log` antes de finalizar.
