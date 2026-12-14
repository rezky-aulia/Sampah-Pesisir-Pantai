"""Buat gambar contoh per kelas untuk halaman Informasi Kelas.

Skrip memotong (crop) satu objek nyata tiap kelas dari data TRAIN dataset Anda
dan menyimpannya ke static/img/classes/<NamaKelas>.jpg. Tidak ada gambar buatan.

Contoh:
    python scripts/prepare_class_images.py --dataset-dir "D:/dataset/Sampah_Pesisir_Pantai"
"""
import argparse
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402

OUT_SIZE = (320, 224)
MIN_FRAC, MAX_FRAC = 0.04, 0.45  # luas objek terhadap luas gambar


def collect_candidates(label_dir: Path):
    best = {}  # id_kelas -> (skor, file_label, bbox)
    for label_file in sorted(label_dir.glob("*.txt")):
        for line in label_file.read_text().splitlines():
            parts = line.split()
            if len(parts) != 5:
                continue
            cid = int(parts[0])
            _, _, w, h = (float(v) for v in parts[1:])
            area = w * h
            if not MIN_FRAC <= area <= MAX_FRAC:
                continue
            # Pilih objek yang cukup besar dan tidak terlalu lonjong.
            ratio = min(w, h) / max(w, h)
            score = area * ratio
            if cid not in best or score > best[cid][0]:
                best[cid] = (score, label_file, tuple(float(v) for v in parts[1:]))
    return best


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--dataset-dir", required=True, type=Path)
    args = parser.parse_args()

    base = args.dataset_dir.expanduser().resolve() / "train"
    label_dir, image_dir = base / "labels", base / "images"
    if not label_dir.is_dir() or not image_dir.is_dir():
        sys.exit(f"Struktur dataset tidak ditemukan di {base}")

    best = collect_candidates(label_dir)
    config.CLASS_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    missing = []
    for cid, name in enumerate(config.CLASS_NAMES):
        if cid not in best:
            missing.append(name)
            continue
        _, label_file, (xc, yc, w, h) = best[cid]
        image_path = next(
            (p for p in image_dir.glob(label_file.stem + ".*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"}),
            None,
        )
        if image_path is None:
            missing.append(name)
            continue
        with Image.open(image_path) as im:
            im = im.convert("RGB")
            W, H = im.size
            pad = 0.25  # margin agar objek tidak terpotong ketat
            x1 = max(0, (xc - w / 2 * (1 + pad)) * W)
            y1 = max(0, (yc - h / 2 * (1 + pad)) * H)
            x2 = min(W, (xc + w / 2 * (1 + pad)) * W)
            y2 = min(H, (yc + h / 2 * (1 + pad)) * H)
            crop = im.crop((int(x1), int(y1), int(x2), int(y2)))
            # isi bingkai dengan rasio tetap, potong tengah
            target = OUT_SIZE[0] / OUT_SIZE[1]
            cw, ch = crop.size
            if cw / ch > target:
                nw = int(ch * target)
                crop = crop.crop(((cw - nw) // 2, 0, (cw - nw) // 2 + nw, ch))
            else:
                nh = int(cw / target)
                crop = crop.crop((0, (ch - nh) // 2, cw, (ch - nh) // 2 + nh))
            crop = crop.resize(OUT_SIZE, Image.LANCZOS)
            crop.save(config.CLASS_IMAGE_DIR / f"{name}.jpg", "JPEG", quality=90)
        print(f"OK  {name}  <- {image_path.name}")

    if missing:
        print("\nTidak ditemukan objek yang cocok untuk:", ", ".join(missing))
        print("Letakkan manual file <NamaKelas>.jpg di", config.CLASS_IMAGE_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
