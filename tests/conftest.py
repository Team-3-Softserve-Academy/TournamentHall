import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-" + "x" * 32)
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-" + "y" * 32)

import pytest
from flask_jwt_extended import create_access_token

from app import create_app


@pytest.fixture
def app(mocker):
    mocker.patch("app.is_ip_banned", return_value=False)
    mocker.patch("app.enforce_wall", return_value=False)
    mocker.patch("app.get_home_stats", return_value=(None, None))
    application = create_app()
    application.config["TESTING"] = True
    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login_as(app, client):
    def _login(role, profile_id=1):
        with app.app_context():
            token = create_access_token(
                identity="1",
                additional_claims={"role": role, "login": "tester", "profile_id": profile_id},
            )
        client.set_cookie("access_token_cookie", token)
        return client
    return _login


@pytest.fixture
def flashed(client):
    def _read():
        with client.session_transaction() as session:
            return session.get("_flashes", [])
    return _read