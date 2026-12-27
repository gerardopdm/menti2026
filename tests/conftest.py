import os
import tempfile

import pytest

from app import create_app, db
from config import Config


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SECRET_KEY = 'test-secret'
    ADMIN_USERNAME = 'admin'
    ADMIN_PASSWORD = 'admin2026'


@pytest.fixture()
def app():
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)
    config = TestConfig()
    config.SQLALCHEMY_DATABASE_URI = f'sqlite:///{db_path}'

    application = create_app(config)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()
    os.unlink(db_path)


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def admin_client(client):
    with client.session_transaction() as sess:
        sess['is_admin'] = True
    return client