import re

import pytest

from app import create_app
from services.mock_market import MockMarketService


@pytest.fixture()
def client():
    app = create_app({"TESTING": True, "CORS_ORIGINS": ["http://localhost:5173"]})
    return app.test_client()


def test_health_and_cors(client):
    response = client.get("/api/v1/health", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 200
    assert response.json["status"] == "ok"
    assert response.json["data_source"] == "mock"
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"


def test_vite_fallback_port_has_cors_access():
    app = create_app({"TESTING": True})
    response = app.test_client().options(
        "/api/v1/stocks/SZ399001/quote",
        headers={
            "Origin": "http://127.0.0.1:5174",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.headers["Access-Control-Allow-Origin"] == "http://127.0.0.1:5174"


@pytest.mark.parametrize("path", [
    "/api/v1/stocks/search",
    "/api/v1/stocks/SZ399001/quote",
    "/api/v1/stocks/SZ399001/history?range=1M",
])
def test_comma_separated_cors_environment_covers_all_api_routes(monkeypatch, path):
    monkeypatch.setenv(
        "CORS_ORIGINS",
        ' http://127.0.0.1:5174/ , "http://localhost:5174" ',
    )
    app = create_app({"TESTING": True})
    response = app.test_client().options(
        path,
        headers={
            "Origin": "http://127.0.0.1:5174",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == "http://127.0.0.1:5174"


def test_cors_does_not_reflect_unconfigured_external_origin(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "http://127.0.0.1:5174")
    app = create_app({"TESTING": True})
    response = app.test_client().get(
        "/api/v1/health",
        headers={"Origin": "https://unconfigured.example"},
    )
    assert response.status_code == 200
    assert "Access-Control-Allow-Origin" not in response.headers


def test_search_presets_and_filter(client):
    assert len(client.get("/api/v1/stocks/search").json["items"]) == 6
    assert [row["symbol"] for row in client.get("/api/v1/stocks/search?q=NV").json["items"]] == ["NVDA"]
    assert client.get("/api/v1/stocks/search?q=missing").json == {"items": []}


@pytest.mark.parametrize(
    "query,symbol",
    [
        ("shenzhengchengzhi", "SZ399001"),
        ("SZCZ", "SZ399001"),
        ("shang zheng zhi shu", "SH000001"),
        ("pggs", "AAPL"),
        ("yingweida", "NVDA"),
        ("TSL", "TSLA"),
        ("teng-xun-kong-gu", "00700.HK"),
    ],
)
def test_search_matches_pinyin_full_names_and_initials(client, query, symbol):
    response = client.get("/api/v1/stocks/search", query_string={"q": query})
    assert response.status_code == 200
    assert [item["symbol"] for item in response.json["items"]] == [symbol]


@pytest.mark.parametrize("symbol", ["AAPL", "NVDA", "SZ399001"])
def test_quote_and_history_are_consistent(client, symbol):
    quote = client.get(f"/api/v1/stocks/{symbol}/quote").json
    history = client.get(f"/api/v1/stocks/{symbol}/history?range=1M").json
    assert quote["symbol"] == symbol
    assert quote["is_mock"] is True
    assert quote["price"] == history["points"][-1]["close"]
    assert quote["change"] == round(quote["price"] - quote["prev_close"], 2)
    assert quote["change_pct"] == round(quote["change"] / quote["prev_close"] * 100, 2)


def test_unknown_symbol_is_explicitly_mock(client):
    response = client.get("/api/v1/stocks/ZZ999/quote")
    assert response.status_code == 200
    assert response.json["name"] == "模拟标的 · ZZ999"
    assert response.json["market"] == "UNKNOWN"
    assert response.json["currency"] is None


@pytest.mark.parametrize("path", [
    "/api/v1/stocks/%20/quote",
    "/api/v1/stocks/TOO_LONG_SYMBOL_CODE_123/quote",
])
def test_invalid_symbol_is_a_400(client, path):
    assert client.get(path).status_code == 400


def test_invalid_range_is_a_400(client):
    response = client.get("/api/v1/stocks/AAPL/history?range=2W")
    assert response.status_code == 400
    assert response.json["error"]["code"] == "INVALID_RANGE"


@pytest.mark.parametrize("range_name,count", [("1D", 78), ("5D", 5), ("1M", 22), ("1Y", 252)])
def test_history_shapes_sorting_and_ohlcv(range_name, count):
    result = MockMarketService().history("NVDA", range_name)
    points = result["points"]
    assert len(points) == count
    times = [point["time"] for point in points]
    assert times == sorted(times)
    assert len(set(times)) == len(times)
    for point in points:
        assert point["low"] <= min(point["open"], point["close"])
        assert point["high"] >= max(point["open"], point["close"])
        assert point["low"] <= point["high"]
        assert isinstance(point["volume"], int) and point["volume"] >= 0
    if range_name == "1D":
        assert all(isinstance(value, int) for value in times)
    else:
        assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) for value in times)


def test_determinism_and_intraday_daily_aggregation():
    market = MockMarketService()
    first = market.history("00700.HK", "1D")
    assert first == market.history("00700.HK", "1D")
    daily = market.history("00700.HK", "1M")["points"][-1]
    bars = first["points"]
    assert daily["open"] == bars[0]["open"]
    assert daily["close"] == bars[-1]["close"]
    assert daily["high"] == max(point["high"] for point in bars)
    assert daily["low"] == min(point["low"] for point in bars)
    assert daily["volume"] == sum(point["volume"] for point in bars)
