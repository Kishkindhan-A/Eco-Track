import os
import secrets
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration."""
    PRODUCTION = os.environ.get('APP_ENV') == 'production'
    SECRET_KEY = os.environ.get('SECRET_KEY')
    if not SECRET_KEY and PRODUCTION:
        raise RuntimeError('Set SECRET_KEY in production')
    if not SECRET_KEY:
        secret_file = Path(__file__).with_name('.local-secret')
        if not secret_file.exists():
            secret_file.write_text(secrets.token_hex(32))
        SECRET_KEY = secret_file.read_text().strip()
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = PRODUCTION
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_SECURE = PRODUCTION
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    MAX_CONTENT_LENGTH = 1024 * 1024
    ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', '').strip().lower()
    ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME', 'admin')
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD')
    ALLOW_LOCAL_VERIFICATION = os.environ.get('ALLOW_LOCAL_VERIFICATION') == 'true'
    MAIL_TIMEOUT = 10

    # Database — supports PostgreSQL (Render) and SQLite (local dev)
    database_url = os.environ.get('DATABASE_URL', '')
    # Render uses postgres://, but SQLAlchemy needs postgresql://
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)

    SQLALCHEMY_DATABASE_URI = database_url or ('sqlite:///' + os.path.join(basedir, 'carbon_tracker.db'))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True

    # ─── Gmail SMTP Configuration ────────────────────────────────────────
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USE_SSL = os.environ.get('MAIL_USE_SSL', 'false').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', os.environ.get('MAIL_USERNAME', ('EcoTrack', 'noreply@ecotrack.com')))
    MAIL_MAX_EMAILS = None

    # ─── Admin Access Control ─────────────────────────────────────────────
    # List of email addresses explicitly granted Admin Portal access
