import os
import secrets


def _env_bool(name, default):
    value = os.environ.get(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in ('1', 'true', 'yes', 'on'):
        return True
    if normalized in ('0', 'false', 'no', 'off'):
        return False
    raise ValueError(f'{name} must be a boolean value')


def configure_app(app):
    environment = os.environ.get(
        'APP_ENV',
        os.environ.get('FLASK_ENV', 'development')
    ).strip().lower()
    is_production = environment in ('production', 'prod')
    secret_key = os.environ.get('SECRET_KEY')
    if not secret_key:
        if is_production:
            raise RuntimeError('SECRET_KEY must be configured outside development')
        secret_key = secrets.token_hex(32)

    same_site = os.environ.get(
        'SESSION_COOKIE_SAMESITE',
        'None' if is_production else 'Lax'
    ).strip().lower()
    same_site_values = {'lax': 'Lax', 'strict': 'Strict', 'none': 'None'}
    if same_site not in same_site_values:
        raise ValueError('SESSION_COOKIE_SAMESITE must be Lax, Strict, or None')
    secure_cookie = _env_bool('SESSION_COOKIE_SECURE', is_production)
    if same_site == 'none' and not secure_cookie:
        raise ValueError('SESSION_COOKIE_SECURE must be true when SameSite=None')

    app.secret_key = secret_key
    app.config["SESSION_COOKIE_SAMESITE"] = same_site_values[same_site]
    app.config["SESSION_COOKIE_SECURE"] = secure_cookie
    app.config["SESSION_COOKIE_HTTPONLY"] = True

    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        'DATABASE_URL',
        'sqlite:///mydatabase.db'
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
