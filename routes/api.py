"""Endpoint JSON: deteksi gambar, metrik evaluasi, dan status sistem."""
import logging

from flask import Blueprint, current_app, jsonify, request, url_for

import config
from services.detector import ModelNotReady
from services.images import InvalidImage, save_upload
from services.metrics import load_metrics
from services.storage import cleanup_old_files

log = logging.getLogger(__name__)
bp = Blueprint("api", __name__, url_prefix="/api")


def _error(message: str, status: int):
    return jsonify({"ok": False, "error": message}), status


@bp.get("/health")
def health():
    model = current_app.detector.status()
    metrics = load_metrics(config.METRICS_PATH)
    return jsonify(
        {
            "model_ready": model["ready"],
            "model_message": model["message"],
            "metrics_ready": metrics["available"],
            "metrics_message": None if metrics["available"] else metrics["message"],
        }
    )


@bp.get("/metrics")
def metrics():
    return jsonify(load_metrics(config.METRICS_PATH))


@bp.post("/detect")
def detect():
    file = request.files.get("image")
    if file is None or not file.filename:
        return _error("Pilih gambar terlebih dahulu.", 400)

    try:
        conf = float(request.form.get("conf", config.CONF_DEFAULT))
    except ValueError:
        return _error("Nilai confidence threshold tidak valid.", 400)
    if not config.CONF_MIN <= conf <= config.CONF_MAX:
        return _error(
            f"Confidence threshold harus antara {config.CONF_MIN} dan {config.CONF_MAX}.", 400
        )

    detector = current_app.detector
    if not detector.file_exists:
        return _error(detector.status()["message"], 503)

    cleanup_old_files([config.UPLOAD_DIR, config.RESULT_DIR], config.FILE_RETENTION_HOURS)

    try:
        src_path, (width, height), name = save_upload(
            file, config.UPLOAD_DIR, config.ALLOWED_EXTENSIONS, config.MAX_IMAGE_PIXELS
        )
    except InvalidImage as exc:
        return _error(str(exc), 400)

    try:
        result = detector.detect(src_path, conf, config.RESULT_DIR / name)
    except ModelNotReady as exc:
        return _error(str(exc), 503)
    except Exception:  # noqa: BLE001 - kesalahan inferensi dilaporkan ke klien
        log.exception("Inferensi gagal")
        return _error("Terjadi kesalahan saat menjalankan deteksi. Periksa log server.", 500)

    return jsonify(
        {
            "ok": True,
            "conf": conf,
            "image_size": [width, height],
            "original_url": url_for("static", filename=f"uploads/{name}"),
            "result_url": url_for("static", filename=f"results/{name}"),
            **result,
        }
    )
