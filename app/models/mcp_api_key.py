import hashlib
import secrets
import uuid
from datetime import datetime

from app import db

KEY_PREFIX_LABEL = 'menti_'
VISIBLE_PREFIX_LEN = 16


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode('utf-8')).hexdigest()


class McpApiKeyRecord(db.Model):
    __tablename__ = 'mcp_api_keys'

    id = db.Column(db.String(36), primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    key_prefix = db.Column(db.String(32), nullable=False, index=True)
    key_hash = db.Column(db.String(64), nullable=False, unique=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    last_used_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'key_prefix': self.key_prefix,
            'is_active': self.is_active,
            'created_at': self.created_at,
            'last_used_at': self.last_used_at,
        }


class McpApiKey:
    @staticmethod
    def generate_token() -> str:
        return f'{KEY_PREFIX_LABEL}{secrets.token_urlsafe(32)}'

    @staticmethod
    def visible_prefix(full_key: str) -> str:
        return full_key[:VISIBLE_PREFIX_LEN]

    @staticmethod
    def create(name: str) -> tuple[dict, str]:
        """Crea una key. Devuelve (metadatos públicos, token completo una sola vez)."""
        label = (name or '').strip()
        if not label:
            raise ValueError('El nombre de la key es obligatorio.')

        raw_key = McpApiKey.generate_token()
        record = McpApiKeyRecord(
            id=str(uuid.uuid4()),
            name=label,
            key_prefix=McpApiKey.visible_prefix(raw_key),
            key_hash=hash_api_key(raw_key),
            is_active=True,
            created_at=datetime.utcnow(),
        )
        db.session.add(record)
        db.session.commit()
        return record.to_dict(), raw_key

    @staticmethod
    def list_all():
        records = (
            McpApiKeyRecord.query
            .order_by(McpApiKeyRecord.created_at.desc())
            .all()
        )
        return [r.to_dict() for r in records]

    @staticmethod
    def revoke(key_id: str):
        record = db.session.get(McpApiKeyRecord, key_id)
        if not record:
            return False
        record.is_active = False
        db.session.commit()
        return True

    @staticmethod
    def delete(key_id: str):
        record = db.session.get(McpApiKeyRecord, key_id)
        if not record:
            return False
        db.session.delete(record)
        db.session.commit()
        return True

    @staticmethod
    def authenticate(raw_key: str) -> McpApiKeyRecord | None:
        if not raw_key or not raw_key.startswith(KEY_PREFIX_LABEL):
            return None

        prefix = McpApiKey.visible_prefix(raw_key)
        key_digest = hash_api_key(raw_key)
        record = (
            McpApiKeyRecord.query
            .filter_by(key_prefix=prefix, key_hash=key_digest, is_active=True)
            .first()
        )
        if not record:
            # Respaldo por hash por si el prefijo visible cambiara en versiones futuras
            record = (
                McpApiKeyRecord.query
                .filter_by(key_hash=key_digest, is_active=True)
                .first()
            )
        if not record:
            return None

        record.last_used_at = datetime.utcnow()
        db.session.commit()
        return record