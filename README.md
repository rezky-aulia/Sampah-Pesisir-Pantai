# Coastal Waste AI — Dashboard Deteksi Sampah Pesisir Pantai (YOLOv8s + Flask)

Aplikasi web lokal untuk mendeteksi 11 kelas sampah pesisir memakai **bobot hasil training Anda (`best.pt`)**.
Tidak ada model baru yang dilatih, tidak ada data dummy, dan angka metrik dibaca dari file hasil pengujian.

## Struktur folder

```
dashboard-sampah/
├── app.py                    # titik masuk Flask
├── config.py                 # path, kelas, threshold (bisa diubah via .env)
├── requirements.txt
├── .env.example
├── models/best.pt            # ← ANDA TARUH (dari Google Drive)
├── metrics/metrics.json      # ← DIBUAT dari hasil evaluasi TEST (lihat langkah 3)
├── routes/                   # pages.py (halaman) & api.py (endpoint JSON)
├── services/                 # detector.py, metrics.py, images.py, storage.py
├── scripts/
│   ├── export_metrics.py         # buat metrics.json dari best.pt + data test
│   └── prepare_class_images.py   # buat gambar halaman Informasi Kelas dari dataset
├── templates/                # base, dashboard, classes
└── static/                   # css, js, vendor (Bootstrap, Chart.js, ikon: offline), uploads, results
```

## 1. Instalasi

Butuh Python 3.9–3.12 (disarankan 3.11).

```bash
cd dashboard-sampah
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

GPU NVIDIA bersifat opsional. Aplikasi berjalan di CPU (±0,1–0,5 detik per gambar). Untuk GPU, pasang PyTorch CUDA lebih dulu mengikuti https://pytorch.org/get-started/locally/ lalu jalankan `pip install -r requirements.txt`.

## 2. Ambil `best.pt` dari Google Drive

Dokumentasi Colab menyimpan hasil di folder `HASIL`, yaitu `MyDrive/Project Individu Final ComVis/Hasil_Yolov8_tanpa hyperparameter…`.
Model yang dievaluasi pada data test (Tahap 7) adalah model **bawaan**:

```
<HASIL>/yolov8s_bawaan/weights/best.pt
```

1. Buka Google Drive di browser, masuk ke folder di atas, lalu unduh **`best.pt`**.
2. Letakkan di `dashboard-sampah/models/best.pt` (atau atur `MODEL_PATH` di `.env`).

> Aplikasi tidak memakai `drive.mount("/content/drive")`. Semua file diambil manual ke komputer lokal.
> Model hasil *hyperparameter tuning* (`Hasil_Yolov8/yolov8s_sampah/...`) **tidak** dipakai, karena metrik test yang Anda laporkan berasal dari model bawaan.

Saat dimuat, aplikasi memeriksa bahwa nama 11 kelas di `best.pt` sama persis dengan konfigurasi dataset
(`Glass, Metal, Net, PET_Bottle, Plastic_Buoy, Plastic_Buoy_China, Plastic_ETC, Rope, Styrofoam_Box, Styrofoam_Buoy, Styrofoam_Piece`).
Jika berbeda, aplikasi menolak menjalankan deteksi dan menampilkan pesan yang jelas.

## 3. Siapkan metrik evaluasi (Precision, Recall, mAP50, mAP50-95)

Dashboard membaca `metrics/metrics.json`. File ini **tidak berisi angka tetap dari kode**; ia dihasilkan dari evaluasi nyata pada **data test**.
Pilih salah satu cara:

### Cara A — Dari Colab yang sudah Anda jalankan (paling cepat)

Setelah sel Tahap 7 selesai (variabel `m` dari `model.val(split="test")` masih ada), jalankan sel ini, lalu unduh `metrics.json` dari folder `HASIL` di Drive:

```python
import json
from datetime import datetime, timezone

payload = {
    "model": "YOLOv8s",
    "weights": "best.pt",
    "split": "test",
    "imgsz": 640,
    "precision": float(m.box.mp),
    "recall": float(m.box.mr),
    "map50": float(m.box.map50),
    "map50_95": float(m.box.map),
    "num_images": int(m.seen),
    "evaluated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
}
(HASIL / "metrics.json").write_text(json.dumps(payload, indent=2))
print(payload)
```

Letakkan hasilnya di `dashboard-sampah/metrics/metrics.json`.

### Cara B — Evaluasi ulang secara lokal

Perlu dataset di komputer (folder berisi `train/`, `valid/`, `test/` dengan `images/` dan `labels/`):

```bash
python scripts/export_metrics.py --dataset-dir "D:/dataset/Sampah_Pesisir_Pantai"
```

Skrip membuat konfigurasi dataset dengan path lengkap (sama seperti Tahap 5), menjalankan `model.val(split="test", imgsz=640)`, dan menulis `metrics/metrics.json`.
Tambahkan `--device cpu` bila tidak ada GPU.

**Pemeriksaan:** pada log Colab Anda, hasil test adalah Precision 0.931, Recall 0.859, mAP50 0.915, mAP50-95 0.726.
Angka di dashboard harus sama (kemungkinan selisih di digit ke-3 bila dijalankan di perangkat berbeda). Jika jauh berbeda, ada yang salah dengan model atau dataset.

## 4. Gambar halaman Informasi Kelas (opsional tapi disarankan)

Halaman ini memerlukan satu foto contoh per kelas. Buat otomatis dari objek nyata di data train Anda:

```bash
python scripts/prepare_class_images.py --dataset-dir "D:/dataset/Sampah_Pesisir_Pantai"
```

Hasilnya `static/img/classes/<NamaKelas>.jpg`. Anda juga boleh menaruh foto sendiri dengan nama yang sama.
Kelas tanpa gambar menampilkan kotak "Belum ada gambar" (tidak diganti gambar palsu).

Opsional: taruh foto pantai di `static/img/banner.jpg` untuk dijadikan latar banner. Tanpa file itu, banner memakai gradien laut.

## 5. Jalankan

```bash
python app.py
```

Buka http://127.0.0.1:5000.

1. Seret atau pilih gambar JPG/JPEG/PNG (maks. 10 MB).
2. Atur *Confidence Threshold* (default 0.25, sama dengan Tahap 8 dokumentasi).
3. Klik **Mulai Deteksi**. Setelah deteksi pertama, menggeser slider otomatis menjalankan ulang deteksi dengan threshold baru.

## Sumber data tiap bagian dashboard

| Bagian | Sumber |
|---|---|
| Metrik Evaluasi | `metrics/metrics.json` (evaluasi data test dari `best.pt`) |
| Distribusi Deteksi (donat) | Jumlah objek per kelas dari **gambar yang sedang diproses** |
| Tabel Detail Hasil Deteksi | Kelas, confidence, dan bounding box (x1, y1, x2, y2 dalam piksel) hasil inferensi aktual |
| Gambar hasil | Gambar anotasi dari Ultralytics (kotak + label + confidence) |

Sesuai permintaan, aplikasi tidak menampilkan kurva Precision-Recall/mAP, grafik training, confusion matrix, maupun grafik jumlah objek per kelas dataset.

## API singkat

| Endpoint | Fungsi |
|---|---|
| `POST /api/detect` | form-data: `image`, `conf` → JSON deteksi + URL gambar hasil |
| `GET /api/metrics` | metrik evaluasi dari `metrics.json` |
| `GET /api/health` | status ketersediaan model dan metrik |

## Pemecahan masalah

| Gejala | Penyebab / solusi |
|---|---|
| Banner kuning "File model tidak ditemukan" | `models/best.pt` belum ada (langkah 2) |
| Metrik tampil `–` | `metrics/metrics.json` belum ada atau tidak valid (langkah 3) |
| "Nama kelas pada best.pt tidak sama…" | `best.pt` berasal dari training lain; gunakan bobot dari run `yolov8s_bawaan` |
| `ModuleNotFoundError: ultralytics` | virtualenv belum aktif atau `pip install -r requirements.txt` belum dijalankan |
| Deteksi pertama lambat | model dimuat saat permintaan pertama; berikutnya cepat |
| Port 5000 dipakai | ubah `PORT` di `.env` |

Gambar unggahan dan hasil disimpan di `static/uploads` dan `static/results`, dan dihapus otomatis setelah 24 jam (atur `FILE_RETENTION_HOURS`).

## Lisensi data

Dataset penelitian menggabungkan data publik Roboflow Universe (project_hawk-ai_10, CC BY 4.0) dan foto mandiri. Cantumkan sumber tersebut pada laporan Anda.
