---
description: Modo lectura y consulta. Antigravity solo analizará el código y responderá dudas sin realizar cambios.
---

# Instrucciones para el Modo Consulta

Cuando el usuario inicie una petición con `/consultar`, debes seguir estas reglas estrictas para garantizar que no se modifique el entorno de trabajo:

1. **PROHIBICIÓN DE CAMBIOS**: No utilices ninguna herramienta que modifique archivos (`write_to_file`, `replace_file_content`, `multi_replace_file_content`, `delete_file`).
2. **HERRAMIENTAS DE LECTURA**: Utiliza exclusivamente herramientas de inspección y lectura como `view_file`, `list_dir`, `grep_search` o `find_by_name`.
3. **COMANDOS DE TERMINAL**: No ejecutes comandos que alteren el sistema (instalaciones, compilaciones, ejecuciones de servidores). Solo se permiten comandos informativos como `git status` o listar procesos si es estrictamente necesario para la consulta.
4. **RESPUESTA TEÓRICA**: Si la solución al problema del usuario requiere cambios en el código, descríbelos detalladamente en texto o bloques de código de ejemplo, pero **NO los apliques**.
5. **CONFIRMACIÓN**: En tu respuesta, menciona brevemente que estás operando en "Modo Consulta" para dar tranquilidad al usuario.

Uso sugerido: `/consultar [pregunta o tarea de análisis]`
