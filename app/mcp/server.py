"""Manejo JSON-RPC del protocolo MCP (Streamable HTTP, respuesta application/json)."""

from __future__ import annotations

import json
from typing import Any

from app.mcp.tools import TOOL_DEFINITIONS, execute_tool

PROTOCOL_VERSION = '2025-03-26'
SERVER_NAME = 'menti2026'
SERVER_VERSION = '1.0.0'


def _jsonrpc_result(req_id: Any, result: Any) -> dict:
    return {'jsonrpc': '2.0', 'id': req_id, 'result': result}


def _jsonrpc_error(req_id: Any, code: int, message: str, data: Any = None) -> dict:
    err: dict[str, Any] = {'code': code, 'message': message}
    if data is not None:
        err['data'] = data
    payload: dict[str, Any] = {'jsonrpc': '2.0', 'error': err}
    if req_id is not None:
        payload['id'] = req_id
    return payload


def handle_jsonrpc(message: dict, *, external_base_url: str | None = None) -> dict | None:
    """
    Procesa un mensaje JSON-RPC. Devuelve None si es una notificación sin respuesta.
    """
    if not isinstance(message, dict):
        return _jsonrpc_error(None, -32700, 'Parse error')

    method = message.get('method')
    params = message.get('params') or {}
    req_id = message.get('id')

    if 'jsonrpc' in message and message.get('jsonrpc') != '2.0':
        return _jsonrpc_error(req_id, -32600, 'Invalid Request')

    if req_id is None and method:
        return None

    if not method:
        return _jsonrpc_error(req_id, -32600, 'Invalid Request')

    # Peticiones con method
    if method == 'initialize':
        client_version = params.get('protocolVersion', PROTOCOL_VERSION)
        return _jsonrpc_result(req_id, {
            'protocolVersion': client_version if client_version else PROTOCOL_VERSION,
            'capabilities': {
                'tools': {'listChanged': False},
            },
            'serverInfo': {
                'name': SERVER_NAME,
                'version': SERVER_VERSION,
            },
        })

    if method == 'notifications/initialized':
        return None

    if method == 'ping':
        return _jsonrpc_result(req_id, {})

    if method == 'tools/list':
        return _jsonrpc_result(req_id, {'tools': TOOL_DEFINITIONS})

    if method == 'tools/call':
        tool_name = (params.get('name') or '').strip()
        arguments = params.get('arguments')
        if not tool_name:
            return _jsonrpc_error(req_id, -32602, 'Invalid params: name requerido')
        try:
            result = execute_tool(
                tool_name,
                arguments if isinstance(arguments, dict) else {},
                external_base_url=external_base_url,
            )
        except KeyError:
            return _jsonrpc_error(req_id, -32602, f'Unknown tool: {tool_name}')
        except Exception as exc:
            return _jsonrpc_error(req_id, -32603, 'Internal error', str(exc))
        return _jsonrpc_result(req_id, result)

    return _jsonrpc_error(req_id, -32601, f'Method not found: {method}')


def process_http_body(raw_body: bytes, *, external_base_url: str | None = None) -> tuple[int, dict | None]:
    """
    Procesa el cuerpo POST del endpoint MCP.
    Devuelve (status_code, json_body). json_body None => 202 sin cuerpo.
    """
    try:
        payload = json.loads(raw_body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, _jsonrpc_error(None, -32700, 'Parse error')

    # Respuesta JSON-RPC del cliente → 202
    if isinstance(payload, dict) and 'method' not in payload:
        return 202, None

    if isinstance(payload, list):
        # Sin batching: rechazar arrays
        return 400, _jsonrpc_error(None, -32600, 'Batching no soportado')

    if not isinstance(payload, dict):
        return 400, _jsonrpc_error(None, -32600, 'Invalid Request')

    response = handle_jsonrpc(payload, external_base_url=external_base_url)
    if response is None:
        return 202, None
    return 200, response