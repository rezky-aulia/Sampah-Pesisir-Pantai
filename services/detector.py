"""Inferensi YOLOv8s menggunakan bobot hasil training (best.pt)."""
import logging
import threading
from collections import Counter
from pathlib import Path

import cv2

log = logging.getLogger(__name__)


class ModelNotReady(RuntimeError):
    """Model belum tersedia atau tidak sesuai konfigurasi dataset."""


class WasteDetector:
    def __init__(self, model_path: Path, class_names: list, imgsz: int = 640):
        self.model_path = Path(model_path)
        self.class_names = list(class_names)
        self.imgsz = imgsz
        self._model = None
        self._load_lock = threading.Lock()
        self._predict_lock = threading.Lock()

    # ------------------------------------------------------------------ status
    @property
    def file_exists(self) -> bool:
        return self.model_path.is_file()

    def status(self) -> dict:
        if not self.file_exists:
            return {
                "ready": False,
                "message": f"File model tidak ditemukan: {self.model_path}. "
                "Salin best.pt dari Google Drive ke lokasi tersebut.",
            }
        return {"ready": True, "message": "Model siap digunakan."}

    # ------------------------------------------------------------------ memuat
    def _load(self):
        if self._model is not None:
            return self._model
        with self._load_lock:
            if self._model is not None:
                return self._model
            if not self.file_exists:
                raise ModelNotReady(self.status()["message"])

            from ultralytics import YOLO  # import tertunda agar start-up cepat

            model = YOLO(str(self.model_path))
            names = [model.names[i] for i in sorted(model.names)]
            if names != self.class_names:
                raise ModelNotReady(
                    "Nama kelas pada best.pt tidak sama dengan konfigurasi dataset.\n"
                    f"best.pt : {names}\nkonfigurasi: {self.class_names}"
                )
            log.info("Model dimuat: %s (%d kelas)", self.model_path, len(names))
            self._model = model
            return model

    # --------------------------------------------------------------- deteksi
    def detect(self, image_path: Path, conf: float, output_path: Path) -> dict:
        model = self._load()
        with self._predict_lock:
            result = model.predict(
                source=str(image_path), conf=conf, imgsz=self.imgsz, verbose=False
            )[0]

        annotated = result.plot()  # BGR, berisi bounding box + label + confidence
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output_path), annotated, [cv2.IMWRITE_JPEG_QUALITY, 92])

        detections = []
        for box in result.boxes:
            class_id = int(box.cls[0])
            x1, y1, x2, y2 = (int(round(v)) for v in box.xyxy[0].tolist())
            detections.append(
                {
                    "class_id": class_id,
                    "class_name": self.class_names[class_id],
                    "confidence": round(float(box.conf[0]), 4),
                    "bbox": [x1, y1, x2, y2],
                }
            )
        detections.sort(key=lambda d: d["confidence"], reverse=True)
        for number, det in enumerate(detections, start=1):
            det["no"] = number

        counts = Counter(d["class_name"] for d in detections)
        distribution = [
            {"class_name": name, "count": count}
            for name, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        ]
        return {
            "detections": detections,
            "distribution": distribution,
            "total": len(detections),
            "inference_ms": round(float(result.speed.get("inference", 0.0)), 1),
        }
