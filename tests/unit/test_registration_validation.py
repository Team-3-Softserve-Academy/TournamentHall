"""register_user rejects bad input before touching the database."""
import pytest

from app.services.auth_service import register_user

VALID = {"role": "Knight", "login": "ser_duncan", "password": "password1", "full_name": "Duncan the Tall"}


@pytest.mark.parametrize("change, error", [
    ({"login": ""}, "Login and password are required."),
    ({"password": ""}, "Login and password are required."),
    ({"role": "King"}, "Role must be Lord or Knight or CommonFolk."),
    ({"login": "duncan;drop"}, "Forbidden chars in login."),
    ({"password": "short1"}, "Password must be at least 8 characters long and contain a digit."),
    ({"full_name": "  "}, "Full name cannot be empty."),
    ({"full_name": "<Duncan>"}, "Forbidden chars in full name."),
])
def test_invalid_registration_is_rejected(change, error):
    assert register_user({**VALID, **change}) == (None, error)
