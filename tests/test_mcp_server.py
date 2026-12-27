import json

from app.models.mcp_api_key import McpApiKey
from app.models.survey import Question, Survey


def _rpc(method, params=None, req_id=1):
    payload = {'jsonrpc': '2.0', 'id': req_id, 'method': method}
    if params is not None:
        payload['params'] = params
    return json.dumps(payload)


def _auth_headers(raw_key):
    return {'Authorization': f'Bearer {raw_key}', 'Content-Type': 'application/json'}


def test_mcp_missing_key_returns_401(client):
    resp = client.post(
        '/mcp',
        data=_rpc('initialize'),
        content_type='application/json',
    )
    assert resp.status_code == 401


def test_mcp_invalid_key_returns_401(client, app):
    with app.app_context():
        McpApiKey.create('Valida')
    resp = client.post(
        '/mcp',
        data=_rpc('initialize'),
        headers=_auth_headers('menti_invalida'),
        content_type='application/json',
    )
    assert resp.status_code == 401


def test_mcp_x_api_key_header(client, app):
    with app.app_context():
        _, raw = McpApiKey.create('Header X')
    resp = client.post(
        '/mcp',
        data=_rpc('initialize'),
        headers={'X-API-Key': raw, 'Content-Type': 'application/json'},
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['result']['serverInfo']['name'] == 'menti2026'


def test_mcp_initialize_and_tools_list(client, app):
    with app.app_context():
        _, raw = McpApiKey.create('MCP')
    headers = _auth_headers(raw)

    init = client.post('/mcp', data=_rpc('initialize', {
        'protocolVersion': '2025-03-26',
        'capabilities': {},
        'clientInfo': {'name': 'test', 'version': '0'},
    }), headers=headers)
    assert init.status_code == 200
    assert 'result' in init.get_json()

    tools = client.post('/mcp', data=_rpc('tools/list', {}, req_id=2), headers=headers)
    data = tools.get_json()['result']
    names = {t['name'] for t in data['tools']}
    assert 'listar_encuestas' in names
    assert 'crear_encuesta' in names


def test_mcp_revoked_key_rejected(client, app):
    with app.app_context():
        meta, raw = McpApiKey.create('Revocar')
        McpApiKey.revoke(meta['id'])
    resp = client.post(
        '/mcp',
        data=_rpc('ping'),
        headers=_auth_headers(raw),
    )
    assert resp.status_code == 401


def test_mcp_tool_flow(client, app):
    with app.app_context():
        _, raw = McpApiKey.create('Tools')
    headers = _auth_headers(raw)

    call_create = client.post(
        '/mcp',
        data=_rpc('tools/call', {
            'name': 'crear_encuesta',
            'arguments': {'title': 'MCP Test', 'access_code': '1234'},
        }, req_id=10),
        headers=headers,
    )
    assert call_create.status_code == 200
    result = call_create.get_json()['result']
    assert result['isError'] is False
    survey_payload = json.loads(result['content'][0]['text'])
    survey_id = survey_payload['survey']['id']

    with app.app_context():
        Question.add(survey_id, '¿Color?', 'single_choice', 'pie', ['Rojo', 'Azul'], 0)

    activate = client.post(
        '/mcp',
        data=_rpc('tools/call', {
            'name': 'activar_presentacion',
            'arguments': {'survey_id': survey_id},
        }, req_id=11),
        headers=headers,
    )
    assert activate.status_code == 200

    live = client.post(
        '/mcp',
        data=_rpc('tools/call', {
            'name': 'resultados_en_vivo',
            'arguments': {'survey_id': survey_id},
        }, req_id=12),
        headers=headers,
    )
    live_body = json.loads(live.get_json()['result']['content'][0]['text'])
    assert live_body['status'] == 'active'
    assert live_body['active_question_index'] == 0

    link = client.post(
        '/mcp',
        data=_rpc('tools/call', {
            'name': 'enlace_participacion',
            'arguments': {'survey_id': survey_id},
        }, req_id=13),
        headers=headers,
    )
    link_data = json.loads(link.get_json()['result']['content'][0]['text'])
    assert link_data['access_code'] == '1234'

    with app.app_context():
        assert Survey.get_by_id(survey_id) is not None