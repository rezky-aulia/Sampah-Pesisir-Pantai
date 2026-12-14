"""Konfigurasi aplikasi Coastal Waste AI.

Semua path dapat diubah lewat file `.env` atau environment variable, sehingga
aplikasi berjalan lokal tanpa bergantung pada `/content/drive` milik Google Colab.
"""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv bersifat opsional
    pass

BASE_DIR = Path(__file__).resolve().parent


def _path_from_env(name: str, default: str) -> Path:
    value = os.getenv(name, default)
    path = Path(value).expanduser()
    return path if path.is_absolute() else (BASE_DIR / path)


# --- File hasil eksperimen (diunduh manual dari Google Drive) -----------------
MODEL_PATH = _path_from_env("MODEL_PATH", "models/best.pt")
METRICS_PATH = _path_from_env("METRICS_PATH", "metrics/metrics.json")

# --- Parameter model sesuai dokumentasi pemodelan -----------------------------
IMAGE_SIZE = int(os.getenv("IMAGE_SIZE", "640"))

# Urutan kelas sama persis dengan `names` pada konfigurasi dataset (id 0-10).
CLASS_NAMES = [
    "Glass",
    "Metal",
    "Net",
    "PET_Bottle",
    "Plastic_Buoy",
    "Plastic_Buoy_China",
    "Plastic_ETC",
    "Rope",
    "Styrofoam_Box",
    "Styrofoam_Buoy",
    "Styrofoam_Piece",
]

# Label tampilan (tanpa underscore + terjemahan bahasa Indonesia dalam kurung).
CLASS_LABELS = {
    "Glass": "Glass (Sampah Kaca)",
    "Metal": "Metal (Sampah Logam)",
    "Net": "Net (Jaring Bekas)",
    "PET_Bottle": "PET Bottle (Botol Plastik PET)",
    "Plastic_Buoy": "Plastic Buoy (Pelampung Plastik)",
    "Plastic_Buoy_China": "Plastic Buoy China (Pelampung Plastik Khusus)",
    "Plastic_ETC": "Plastic ETC (Sampah Plastik Lainnya)",
    "Rope": "Rope (Tali Bekas)",
    "Styrofoam_Box": "Styrofoam Box (Kotak Styrofoam)",
    "Styrofoam_Buoy": "Styrofoam Buoy (Pelampung Styrofoam)",
    "Styrofoam_Piece": "Styrofoam Piece (Potongan Styrofoam)",
}

# Deskripsi halaman Informasi Kelas.
CLASS_DESCRIPTIONS = {
    "Glass": "Sampah berbahan kaca, seperti botol atau pecahan kaca yang ditemukan di kawasan pantai.",
    "Metal": "Sampah berbahan logam, seperti kaleng dan benda logam lainnya yang terbuang di pantai.",
    "Net": "Sampah berupa jaring bekas yang umumnya berasal dari aktivitas penangkapan ikan.",
    "PET_Bottle": "Sampah berupa botol plastik berbahan PET yang ditemukan di kawasan pantai.",
    "Plastic_Buoy": "Sampah berupa pelampung berbahan plastik yang digunakan dalam aktivitas perikanan atau kelautan.",
    "Plastic_Buoy_China": "Sampah berupa pelampung plastik dengan karakteristik khusus (berbahan plastik keras, umumnya berbentuk bulat atau lonjong, berwarna mencolok) yang berasal dari produk berlabel China.",
    "Plastic_ETC": "Sampah berbahan plastik selain botol, pelampung, atau jenis plastik yang memiliki kategori khusus.",
    "Rope": "Sampah berupa tali bekas yang umumnya berasal dari aktivitas perikanan dan kegiatan di laut.",
    "Styrofoam_Box": "Sampah berupa kotak atau wadah berbahan styrofoam yang dibuang di kawasan pantai.",
    "Styrofoam_Buoy": "Sampah berupa pelampung berbahan styrofoam yang digunakan dalam aktivitas perikanan atau kelautan.",
    "Styrofoam_Piece": "Sampah berupa potongan atau serpihan styrofoam yang ditemukan di kawasan pantai.",
}

# --- Unggahan -----------------------------------------------------------------
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
RESULT_DIR = BASE_DIR / "static" / "results"
CLASS_IMAGE_DIR = BASE_DIR / "static" / "img" / "classes"

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
MAX_UPLOAD_MB = 10
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
MAX_IMAGE_PIXELS = 50_000_000
FILE_RETENTION_HOURS = int(os.getenv("FILE_RETENTION_HOURS", "24"))

# --- Confidence threshold -----------------------------------------------------
CONF_DEFAULT = 0.25  # sama dengan conf=0.25 pada Tahap 8 dokumentasi
CONF_MIN = 0.05
CONF_MAX = 0.95
CONF_STEP = 0.05

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"