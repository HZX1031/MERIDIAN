"""Production WSGI entry point: serve the Vue build and Flask API together."""

from pathlib import Path

from flask import Flask, send_from_directory
from werkzeug.utils import safe_join

from app import create_app


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIST_DIR = PROJECT_ROOT / "frontend" / "dist"


def create_deployment_app(dist_dir: str | Path | None = None) -> Flask:
    app = create_app()
    frontend_dist = Path(dist_dir).resolve() if dist_dir else DEFAULT_DIST_DIR

    def frontend_not_built():
        app.logger.error("Vue production build is missing: %s", frontend_dist / "index.html")
        return {
            "error": {
                "code": "FRONTEND_NOT_BUILT",
                "message": "前端生产文件不存在，请先构建 frontend/dist",
            }
        }, 503

    @app.get("/")
    def frontend_index():
        if not (frontend_dist / "index.html").is_file():
            return frontend_not_built()
        return send_from_directory(frontend_dist, "index.html")

    @app.get("/<path:resource_path>")
    def frontend_resource(resource_path: str):
        if resource_path == "api" or resource_path.startswith("api/"):
            return {"error": {"code": "NOT_FOUND", "message": "接口不存在"}}, 404

        safe_path = safe_join(str(frontend_dist), resource_path)
        if safe_path is not None and Path(safe_path).is_file():
            return send_from_directory(frontend_dist, resource_path)

        # Missing files should remain real 404s (never return index.html as a JS/CSS file).
        if resource_path.startswith("assets/") or Path(resource_path).suffix:
            if not (frontend_dist / "index.html").is_file():
                return frontend_not_built()
            return {"error": {"code": "STATIC_NOT_FOUND", "message": "静态资源不存在"}}, 404

        # Client-side route fallback for extension-less Vue routes.
        if not (frontend_dist / "index.html").is_file():
            return frontend_not_built()
        return send_from_directory(frontend_dist, "index.html")

    return app


# Run from backend/: gunicorn --bind 0.0.0.0:${PORT} wsgi:app
app = create_deployment_app()
