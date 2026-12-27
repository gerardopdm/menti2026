from flask import Response, jsonify, request

from app.mcp import bp
from app.mcp.server import process_http_body
from app.models.mcp_api_key import McpApiKey


def _extract_api_key() -> str | None:
    auth = request.headers.get('Authorization', '')
    if auth.lower().startswith('bearer '):
        token = auth[7:].strip()
        if token:
            return token
    header_key = request.headers.get('X-API-Key', '').strip()
    return header_key or None


@bp.before_request
def require_mcp_api_key():
    if request.method == 'OPTIONS':
        return None
    raw_key = _extract_api_key()
    if not raw_key or not McpApiKey.authenticate(raw_key):
        return jsonify({
            'error': 'unauthorized',
            'message': 'API key MCP inválida, revocada o ausente. Use Authorization: Bearer <key>.',
        }), 401
    return None


@bp.route('/mcp', methods=['GET'])
def mcp_get():
    """Streamable HTTP: este servidor no expone SSE por GET (solo POST JSON)."""
    return Response('SSE no habilitado en este despliegue', status=405, mimetype='text/plain')


@bp.route('/mcp', methods=['POST', 'OPTIONS'])
def mcp_post():
    if request.method == 'OPTIONS':
        return Response(status=204)

    external_base = request.url_root.rstrip('/')
    status, body = process_http_body(request.get_data(), external_base_url=external_base)
    if body is None:
        return Response(status=202)
    return jsonify(body), status