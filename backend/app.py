import os

from flask import Flask
from flask_cors import CORS

from api.routes import api


def _parse_origins(value):
    if isinstance(value, str):
        value = value.split(",")
    return [origin.strip().strip('"').strip("'").rstrip("/") for origin in value if origin.strip()]


def create_app(test_config=None):
    # API-only Flask app; production static files are served by backend/wsgi.py.
    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(
        DATA_SOURCE=os.getenv("DATA_SOURCE", "mock"),
        CORS_ORIGINS=os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,"
            "http://localhost:5174,http://127.0.0.1:5174",
        ),
    )
    if test_config:
        app.config.update(test_config)

    origins = _parse_origins(app.config["CORS_ORIGINS"])
    CORS(app, resources={r"/api/*": {"origins": origins}})
    app.logger.info("API CORS allowed origins: %s", ", ".join(origins))
    app.register_blueprint(api, url_prefix="/api/v1")

    @app.errorhandler(404)
    def not_found(_error):
        return {"error": {"code": "NOT_FOUND", "message": "接口不存在"}}, 404

    @app.errorhandler(500)
    def internal_error(_error):
        return {"error": {"code": "INTERNAL_ERROR", "message": "服务暂时不可用"}}, 500

    return app


app = create_app()
