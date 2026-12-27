import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

from config import Config

db = SQLAlchemy()


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)

    with app.app_context():
        from app.models import survey as _survey_models  # noqa: F401
        from app.models import mcp_api_key as _mcp_key_models  # noqa: F401
        db.create_all()

    from app.main import bp as main_bp
    app.register_blueprint(main_bp)

    from app.admin import bp as admin_bp
    app.register_blueprint(admin_bp)

    from app.mcp import bp as mcp_bp
    app.register_blueprint(mcp_bp)

    return app
