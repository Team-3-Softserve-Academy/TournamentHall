"""/health reports database availability and is never sent to the Wall."""


def test_health_is_ok_when_db_answers(client, mocker):
    session = mocker.patch("app.Session")

    resp = client.get("/health")

    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "db": "ok"}
    session.return_value.__enter__.return_value.execute.assert_called_once()


def test_health_fails_with_503_when_db_is_down(client, mocker):
    mocker.patch("app.Session", side_effect=RuntimeError("db down"))

    resp = client.get("/health")

    assert resp.status_code == 503
    assert resp.get_json() == {"status": "fail", "db": "fail"}


def test_health_is_not_sent_to_the_wall_from_a_banned_ip(client, mocker):
    mocker.patch("app.is_ip_banned", return_value=True)
    mocker.patch("app.Session")

    assert client.get("/health").status_code == 200

    resp = client.get("/tournaments")
    assert resp.status_code == 302 and "the-wall" in resp.headers["Location"]
