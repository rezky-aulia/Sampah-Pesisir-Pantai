"""Membaca metrik evaluasi model dari file hasil pengujian (bukan angka tetap)."""
import json
from pathlib import Path

REQUIRED_KEYS = ("precision", "recall", "map50", "map50_95")


def load_metrics(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        return {
            "available": False,
            "message": f"File metrik tidak ditemukan: {path}. "
            "Buat dengan scripts/export_metrics.py atau sel Colab pada README.",
        }
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"available": False, "message": f"File metrik tidak dapat dibaca: {exc}"}

    values = {}
    for key in REQUIRED_KEYS:
        value = data.get(key)
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0 <= value <= 1:
            return {
                "available": False,
                "message": f"Nilai '{key}' pada {path.name} tidak valid (harus angka 0-1).",
            }
        values[key] = float(value)

    return {
        "available": True,
        **values,
        "meta": {
            "model": data.get("model"),
            "split": data.get("split"),
            "num_images": data.get("num_images"),
            "num_instances": data.get("num_instances"),
            "evaluated_at": data.get("evaluated_at"),
        },
    }
