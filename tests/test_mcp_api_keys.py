import hashlib

import pytest

from app.models.mcp_api_key import McpApiKey, hash_api_key


def test_hash_api_key_deterministic():
    assert hash_api_key('menti_test') == hashlib.sha256(b'menti_test').hexdigest()


def test_create_lists_and_revoke(app):
    with app.app_context():
        meta, raw = McpApiKey.create('Agente prueba')
        assert raw.startswith('menti_')
        assert meta['name'] == 'Agente prueba'
        assert meta['is_active'] is True
        assert McpApiKey.authenticate(raw) is not None

        listed = McpApiKey.list_all()
        assert len(listed) == 1
        assert listed[0]['key_prefix'] == raw[:16]

        McpApiKey.revoke(meta['id'])
        assert McpApiKey.authenticate(raw) is None


def test_delete_key(app):
    with app.app_context():
        meta, raw = McpApiKey.create('Temporal')
        assert McpApiKey.authenticate(raw)
        McpApiKey.delete(meta['id'])
        assert McpApiKey.list_all() == []
        assert McpApiKey.authenticate(raw) is None


def test_create_requires_name(app):
    with app.app_context():
        with pytest.raises(ValueError):
            McpApiKey.create('  ')