import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'you-will-never-guess'
    # Firestore configuration
    # If running locally, you can use GOOGLE_APPLICATION_CREDENTIALS environment variable
    # pointing to your service account JSON file.
    FIRESTORE_PROJECT_ID = os.environ.get('FIRESTORE_PROJECT_ID')
    
    # Admin credentials
    ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME') or 'admin'
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD') or 'admin2026'

