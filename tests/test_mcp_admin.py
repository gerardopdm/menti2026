from app.models.mcp_api_key import McpApiKey


def test_mcp_keys_page_requires_login(client):
    resp = client.get('/admin/mcp-keys', follow_redirects=False)
    assert resp.status_code == 302
    assert '/admin/login' in resp.headers['Location']


def test_mcp_keys_list_admin(admin_client, app):
    with app.app_context():
        McpApiKey.create('Listable')
    resp = admin_client.get('/admin/mcp-keys')
    assert resp.status_code == 200
    assert b'API keys MCP' in resp.data
    assert b'Listable' in resp.data


def test_create_shows_key_once(admin_client, app):
    resp = admin_client.post(
        '/admin/mcp-keys/create',
        data={'name': 'Una vez'},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b'No se volver' in resp.data or b'no se volver' in resp.data.lower()
    assert b'menti_' in resp.data

    # Segunda visita sin sesión redirige y no muestra el bloque de copia
    resp2 = admin_client.get('/admin/mcp-keys/created', follow_redirects=True)
    assert b'id="full-key"' not in resp2.data


def test_revoke_and_delete(admin_client, app):
    with app.app_context():
        meta, _ = McpApiKey.create('Revocable')

    admin_client.post(f'/admin/mcp-keys/{meta["id"]}/revoke')
    with app.app_context():
        keys = McpApiKey.list_all()
        assert keys[0]['is_active'] is False

    admin_client.post(f'/admin/mcp-keys/{meta["id"]}/delete')
    with app.app_context():
        assert McpApiKey.list_all() == []