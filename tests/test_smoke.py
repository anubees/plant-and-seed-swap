def test_health(client):
    assert client.get("/healthz").status_code == 200


def test_board_lists_open_listings(client):
    r = client.get("/")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Mint seeds" in html
    assert '"apiKey": "AIzaTEST"' in html


def test_bad_kind_filter_is_rejected(client):
    assert client.get("/?kind=tree").status_code == 400


def test_api_needs_sign_in(client):
    assert client.post("/api/me").status_code == 401
    assert client.post("/api/me", headers={"Authorization": "Bearer junk"}).status_code == 401
    assert client.post("/api/listings", json={"kind": "seed", "title": "x"}).status_code == 401


def test_ai_and_photos_are_off_without_settings(client, main):
    assert main._gemini is None and main._bucket is None
    html = client.get("/").get_data(as_text=True)
    assert 'id="identify"' not in html
