# Servidor MCP de menti2026

El protocolo [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) permite que agentes de IA gestionen encuestas en vivo: crear sesiones, preguntas, activar la presentación y consultar resultados.

## Crear una API key

1. Inicia sesión en el panel de administración (`/admin/login`).
2. Abre **API keys MCP** desde el dashboard o el menú superior.
3. Asigna un nombre descriptivo (por ejemplo, *Cursor producción*) y pulsa **Generar key**.
4. **Copia la clave completa** en la pantalla de confirmación. Solo se muestra una vez.
5. Guarda la clave en un gestor de secretos. En base de datos solo se almacena su hash SHA-256 y un prefijo visible.

Puedes **revocar** una key (deja de autenticarse) o **eliminarla** definitivamente desde el listado.

## Endpoint y autenticación

| Concepto | Valor |
|----------|--------|
| URL MCP | `https://<tu-dominio>/mcp` |
| Método | `POST` (JSON-RPC 2.0, Streamable HTTP con respuesta `application/json`) |
| Cabeceras | `Authorization: Bearer menti_…` **o** `X-API-Key: menti_…` |
| Errores auth | HTTP `401` si falta la key, es inválida o está revocada |

Cada petición autenticada actualiza la fecha de **último uso** de la key.

## Conectar un cliente MCP (Cursor u otro)

Ejemplo de configuración en Cursor (`.cursor/mcp.json` o ajustes de MCP):

```json
{
  "mcpServers": {
    "menti2026": {
      "url": "https://tu-instancia.ejemplo.com/mcp",
      "headers": {
        "Authorization": "Bearer menti_TU_CLAVE_COMPLETA"
      }
    }
  }
}
```

Tras guardar, el cliente puede llamar a `tools/list` y ejecutar herramientas como:

- `listar_encuestas`, `obtener_encuesta`, `crear_encuesta`, `actualizar_encuesta`, `eliminar_encuesta`
- `listar_preguntas`, `agregar_pregunta`, `actualizar_pregunta`, `eliminar_pregunta`
- `activar_presentacion`, `avanzar_pregunta`, `retroceder_pregunta`, `saltar_pregunta`, `cerrar_encuesta`
- `resultados_pregunta`, `resultados_encuesta`, `resultados_en_vivo`
- `enlace_participacion`, `listar_participantes`, `limpiar_respuestas`

Los argumentos de cada herramienta siguen el esquema JSON expuesto en `tools/list`.

## Despliegue

El servidor MCP corre en el mismo proceso Gunicorn/Flask que la aplicación web; no requiere puertos adicionales en Docker, Coolify ni Cloud Run.

## Pruebas automatizadas

```bash
pip install -r requirements.txt
pytest -q
```