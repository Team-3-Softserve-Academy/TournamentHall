"""Home page, styled error pages and the request size limit."""
import io

import pytest

from tests.builders import MB


@pytest.mark.parametrize("role, button", [
    (None, "Join the hall"),
    ("Knight", "Find a tournament"),
    ("Lord", "Proclaim a tournament"),
    ("Admin", "Admin dashboard"),
    ("CommonFolk", "Watch the tournaments"),
])
def test_home_page_buttons_depend_on_role(client, login_as, role, button):
    c = login_as(role) if role else client

    assert button in c.get("/").get_data(as_text=True)


def test_unknown_url_shows_styled_404(client):
    resp = client.get("/no-such-page")

    assert resp.status_code == 404
    assert "Page not found" in resp.get_data(as_text=True)


def test_logout_by_get_shows_styled_405(client):
    resp = client.get("/logout")

    assert resp.status_code == 405
    assert "Action not allowed" in resp.get_data(as_text=True)


def test_request_over_3mb_gets_a_message_instead_of_a_server_page(client, flashed):
    resp = client.post(
        "/register",
        data={"photo": (io.BytesIO(b"0" * int(3.5 * MB)), "big.png")},
        content_type="multipart/form-data",
    )

    assert resp.status_code == 302
    assert ("error", "Photo is too large (max 2 MB).") in flashed()
