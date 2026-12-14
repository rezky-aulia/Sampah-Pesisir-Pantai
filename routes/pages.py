"""Halaman HTML: dashboard deteksi dan informasi kelas."""
from flask import Blueprint, current_app, render_template

import config

bp = Blueprint("pages", __name__)


@bp.get("/")
def dashboard():
    return render_template(
        "dashboard.html",
        conf_default=config.CONF_DEFAULT,
        conf_min=config.CONF_MIN,
        conf_max=config.CONF_MAX,
        conf_step=config.CONF_STEP,
        max_upload_mb=config.MAX_UPLOAD_MB,
        class_names=config.CLASS_NAMES,
        class_labels=config.CLASS_LABELS,
    )


@bp.get("/informasi-kelas")
def class_info():
    classes = []
    for index, name in enumerate(config.CLASS_NAMES, start=1):
        image_file = config.CLASS_IMAGE_DIR / f"{name}.jpg"
        classes.append(
            {
                "no": index,
                "name": name,
                "label": config.CLASS_LABELS.get(name, name.replace("_", " ")),
                "description": config.CLASS_DESCRIPTIONS[name],
                "has_image": image_file.is_file(),
            }
        )
    return render_template("classes.html", classes=classes)