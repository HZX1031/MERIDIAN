from datetime import datetime, timezone

from flask import Blueprint, current_app, request

from services.mock_market import MockMarketService, MockMarketError

api = Blueprint("api", __name__)


def service():
    return MockMarketService()


@api.get("/health")
def health():
    return {
        "status": "ok",
        "data_source": current_app.config["DATA_SOURCE"],
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


@api.get("/stocks/search")
def search_stocks():
    try:
        return {"items": service().search(request.args.get("q", ""))}
    except MockMarketError as exc:
        return {"error": {"code": exc.code, "message": str(exc)}}, 400


@api.get("/stocks/<path:symbol>/quote")
def get_quote(symbol):
    try:
        return service().quote(symbol)
    except MockMarketError as exc:
        return {"error": {"code": exc.code, "message": str(exc)}}, 400


@api.get("/stocks/<path:symbol>/history")
def get_history(symbol):
    try:
        return service().history(symbol, request.args.get("range", "1M"))
    except MockMarketError as exc:
        return {"error": {"code": exc.code, "message": str(exc)}}, 400
