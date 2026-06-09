from flask import Flask
from config import Config
from google.cloud import firestore

db = None

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    global db
    # Initialize Firestore client
    try:
        if app.config['FIRESTORE_PROJECT_ID']:
            db = firestore.Client(project=app.config['FIRESTORE_PROJECT_ID'])
        else:
            # Fallback for local development
            db = firestore.Client()
    except Exception as e:
        print(f"Warning: Could not initialize Firestore: {e}")
        db = None # Ensure db is None if initialization fails

    from app.main import bp as main_bp
    app.register_blueprint(main_bp)

    from app.admin import bp as admin_bp
    app.register_blueprint(admin_bp)

    return app
