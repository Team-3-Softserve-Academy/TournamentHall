from flask import Flask, render_template, redirect, url_for
from flask_jwt_extended import JWTManager, verify_jwt_in_request, get_jwt, unset_jwt_cookies
from werkzeug.middleware.proxy_fix import ProxyFix
from app.config import Config
from app.blueprints.auth import auth_bp
from app.blueprints.knight_key import knight_key_bp
from app.blueprints.books import books_bp
from app.blueprints.photo import photo_bp
from app.blueprints.cabinet import cabinet_bp
import logging


jwt = JWTManager()

def _check_secrets(app):
    for name in ("SECRET_KEY", "JWT_SECRET_KEY"):
        value = app.config.get(name)
        if not value or len(value) < 32:
            raise RuntimeError(f"{name} must be at least 32 characters long.")

def create_app():
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.from_object(Config)
    _check_secrets(app)

    jwt.init_app(app)

    def _auth_failed(message):
        response = redirect(url_for('auth.login'))
        unset_jwt_cookies(response)
        return response

    @jwt.unauthorized_loader
    def handle_missing_token(reason):
        return _auth_failed(reason)

    @jwt.expired_token_loader
    def handle_expired_token(jwt_header, jwt_payload):
        return _auth_failed("Token has expired")

    @jwt.invalid_token_loader
    def handle_invalid_token(reason):
        return _auth_failed(reason)

    app.register_blueprint(auth_bp)
    app.register_blueprint(knight_key_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(photo_bp)
    app.register_blueprint(cabinet_bp)

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)

    @app.context_processor
    def inject_current_user():
        try:
            verify_jwt_in_request(optional=True)
            claims = get_jwt()
        except Exception:
            claims = {}

        if not claims:
            return {"current_user": None}

        return {"current_user": {
            "id": claims.get("profile_id"),
            "login": claims.get("login"),
            "role": claims.get("role"),
            }
        }

    @app.route('/')
    def index():
        return render_template("index.html")

    @app.route('/health')
    def health():
        return {'status': 'ok'}, 200

    return app