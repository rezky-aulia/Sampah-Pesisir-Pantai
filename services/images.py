"""Validasi dan penyimpanan gambar unggahan."""
import uuid
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError


class InvalidImage(ValueError):
    """Gambar tidak valid atau format tidak didukung."""


def save_upload(file_storage, upload_dir: Path, allowed_ext: set, max_pixels: int):
    """Validasi gambar, perbaiki orientasi EXIF (setara Auto-Orient Roboflow),
    lalu simpan sebagai JPEG. Mengembalikan (path, (lebar, tinggi), nama_file)."""
    filename = (file_storage.filename or "").strip()
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in allowed_ext:
        raise InvalidImage("Format file tidak didukung. Gunakan JPG, JPEG, atau PNG.")

    try:
        probe = Image.open(file_storage.stream)
        probe.verify()  # memeriksa integritas file
        file_storage.stream.seek(0)
        image = Image.open(file_storage.stream)
        if image.width * image.height > max_pixels:
            raise InvalidImage("Resolusi gambar terlalu besar.")
        image = ImageOps.exif_transpose(image).convert("RGB")
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise InvalidImage("File bukan gambar yang valid atau rusak.")

    upload_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    path = upload_dir / name
    image.save(path, "JPEG", quality=95)
    return path, image.size, name
