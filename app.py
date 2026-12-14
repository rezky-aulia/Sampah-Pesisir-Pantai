"""Titik masuk aplikasi Flask: Coastal Waste AI (YOLOv8s)."""
import logging

from flask import Flask, jsonify, request
from PIL import Image

import config
from routes import api, pages
from services.detector import WasteDetector


def create_app() -> Flask:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD_BYTES + 1024 * 1024
    Image.MAX_IMAGE_PIXELS = config.MAX_IMAGE_PIXELS

    for directory in (config.UPLOAD_DIR, config.RESULT_DIR, config.CLASS_IMAGE_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    app.detector = WasteDetector(config.MODEL_PATH, config.CLASS_NAMES, config.IMAGE_SIZE)

    app.register_blueprint(pages.bp)
    app.register_blueprint(api.bp)

    @app.context_processor
    def inject_banner():
        # Foto banner bersifat opsional: static/img/banner.jpg
        banner = config.BASE_DIR / "static" / "img" / "banner.jpg"
        return {"banner_style": "--banner-img:url('/static/img/banner.jpg')" if banner.is_file() else ""}

    @app.errorhandler(413)
    def too_large(_):
        return jsonify({"ok": False, "error": f"Ukuran file maksimal {config.MAX_UPLOAD_MB} MB."}), 413

    @app.errorhandler(404)
    def not_found(_):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Endpoint tidak ditemukan."}), 404
        return "Halaman tidak ditemukan.", 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
