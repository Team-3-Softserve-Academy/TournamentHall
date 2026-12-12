"""Who can open what: login redirect and role checks on the server."""
import pytest


@pytest.mark.parametrize("url", ["/cabinet", "/tournaments", "/shop", "/admin"])
def test_protected_page_redirects_guest_to_login(client, url):
    resp = client.get(url)

    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")


@pytest.mark.parametrize("role", ["Knight", "Lord", "CommonFolk"])
def test_only_admin_opens_admin_page(login_as, flashed, role):
    resp = login_as(role).get("/admin")

    assert resp.status_code == 302
    assert ("error", "Only admins can open this page.") in flashed()


@pytest.mark.parametrize("role", ["Knight", "CommonFolk", "Admin"])
def test_only_lord_proclaims_tournament(login_as, flashed, mocker, role):
    create = mocker.patch("app.blueprints.tournaments.create_tournament")

    resp = login_as(role).post("/tournaments", data={"name": "Cup"})

    assert resp.status_code == 302
    assert ("error", "Only lords can proclaim tournaments.") in flashed()
    create.assert_not_called()


@pytest.mark.parametrize("role", ["Lord", "CommonFolk", "Admin"])
def test_only_knight_buys_in_shop(login_as, flashed, mocker, role):
    buy = mocker.patch("app.blueprints.shop.buy_item")

    resp = login_as(role).post("/shop/1/buy")

    assert resp.status_code == 302
    assert ("error", "Only knights can use the shop.") in flashed()
    buy.assert_not_called()
