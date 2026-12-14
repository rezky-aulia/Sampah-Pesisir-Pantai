"""Ekspor metrik evaluasi asli (data TEST) dari best.pt ke metrics/metrics.json.

Ini setara dengan Tahap 7 dokumentasi Colab:
    model.val(data=CONFIG, split="test", imgsz=640)
dan membaca m.box.mp, m.box.mr, m.box.map50, m.box.map.

Contoh:
    python scripts/export_metrics.py --dataset-dir "D:/dataset/Sampah_Pesisir_Pantai"

--dataset-dir harus berisi folder train/, valid/, dan test/ (masing-masing
dengan sub-folder images/ dan labels/), seperti hasil ekspor Roboflow.
"""
import argparse
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--dataset-dir", required=True, type=Path, help="Folder dataset lokal (berisi train/valid/test)")
    parser.add_argument("--model", type=Path, default=config.MODEL_PATH, help="Path best.pt")
    parser.add_argument("--out", type=Path, default=config.METRICS_PATH, help="Path keluaran metrics.json")
    parser.add_argument("--split", default="test", choices=["test", "val"], help="Bagian data yang dievaluasi")
    parser.add_argument("--device", default=None, help="Contoh: cpu atau 0 (GPU)")
    args = parser.parse_args()

    dataset_dir = args.dataset_dir.expanduser().resolve()
    for part in ("train", "valid", "test"):
        if not (dataset_dir / part / "images").is_dir():
            sys.exit(f"Folder tidak ditemukan: {dataset_dir / part / 'images'}")
    if not args.model.is_file():
        sys.exit(f"Model tidak ditemukan: {args.model}")

    from ultralytics import YOLO

    # Konfigurasi dataset dengan path lengkap, sama seperti Tahap 5 dokumentasi.
    data_yaml = {
        "path": str(dataset_dir),
        "train": "train/images",
        "val": "valid/images",
        "test": "test/images",
        "names": dict(enumerate(config.CLASS_NAMES)),
    }
    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp) / "data_sampah.yaml"
        cfg.write_text(yaml.safe_dump(data_yaml, sort_keys=False), encoding="utf-8")

        model = YOLO(str(args.model))
        m = model.val(
            data=str(cfg),
            split=args.split,
            imgsz=config.IMAGE_SIZE,
            plots=False,
            device=args.device,
            project=tmp,
            name="eval",
            exist_ok=True,
        )

    per_class = [
        {
            "class_name": config.CLASS_NAMES[int(i)],
            "precision": float(m.box.p[k]),
            "recall": float(m.box.r[k]),
            "map50": float(m.box.ap50[k]),
            "map50_95": float(m.box.ap[k]),
        }
        for k, i in enumerate(m.box.ap_class_index)
    ]
    split_dir = dataset_dir / ("test" if args.split == "test" else "valid") / "images"
    num_images = sum(
        1 for p in split_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}
    )
    payload = {
        "model": "YOLOv8s",
        "weights": args.model.name,
        "split": args.split,
        "imgsz": config.IMAGE_SIZE,
        "precision": float(m.box.mp),
        "recall": float(m.box.mr),
        "map50": float(m.box.map50),
        "map50_95": float(m.box.map),
        "num_images": num_images,
        "evaluated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "per_class": per_class,
    }

    import json

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nPrecision : {payload['precision']:.3f}")
    print(f"Recall    : {payload['recall']:.3f}")
    print(f"mAP@0,5   : {payload['map50']:.3f}")
    print(f"mAP@0,5:0,95 : {payload['map50_95']:.3f}")
    print(f"Disimpan ke: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
