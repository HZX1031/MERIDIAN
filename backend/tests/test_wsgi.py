import pytest

from wsgi import create_deployment_app


@pytest.fixture()
def deployment_client(tmp_path):
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text(
        '<!doctype html><html><body><div id="app">MERIDIAN TEST</div></body></html>',
        encoding="utf-8",
    )
    (assets / "app.js").write_text("console.log('built asset')", encoding="utf-8")
    app = create_deployment_app(dist)
    app.config.update(TESTING=True)
    return app.test_client()


def test_wsgi_serves_vue_index_and_assets(deployment_client):
    index = deployment_client.get("/")
    asset = deployment_client.get("/assets/app.js")
    assert index.status_code == 200
    assert b"MERIDIAN TEST" in index.data
    assert asset.status_code == 200
    assert asset.mimetype == "text/javascript"


def test_wsgi_supports_spa_routes_and_keeps_api_json(deployment_client):
    route = deployment_client.get("/watch/SZ399001")
    health = deployment_client.get("/api/v1/health")
    missing_api = deployment_client.get("/api/v1/unknown")
    assert route.status_code == 200
    assert b"MERIDIAN TEST" in route.data
    assert health.status_code == 200
    assert health.json["data_source"] == "mock"
    assert missing_api.status_code == 404
    assert missing_api.is_json
    assert missing_api.json["error"]["code"] == "NOT_FOUND"


def test_wsgi_does_not_return_index_for_missing_assets(deployment_client):
    response = deployment_client.get("/assets/missing.js")
    assert response.status_code == 404
    assert response.is_json
    assert response.json["error"]["code"] == "STATIC_NOT_FOUND"


def test_wsgi_reports_missing_production_build(tmp_path):
    app = create_deployment_app(tmp_path / "not-built")
    app.config.update(TESTING=True)
    response = app.test_client().get("/")
    assert response.status_code == 503
    assert response.json["error"]["code"] == "FRONTEND_NOT_BUILT"


def test_wsgi_keeps_quote_and_history_routes(deployment_client):
    quote = deployment_client.get("/api/v1/stocks/SZ399001/quote")
    history = deployment_client.get("/api/v1/stocks/SZ399001/history?range=1M")
    search = deployment_client.get("/api/v1/stocks/search")
    assert quote.status_code == history.status_code == search.status_code == 200
    assert len(search.json["items"]) == 6
    assert quote.json["price"] == history.json["points"][-1]["close"]
