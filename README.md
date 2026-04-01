# 🎬 YT AutoClipper

**Tool open-source 100% gratis** untuk memotong video YouTube panjang menjadi clip pendek secara otomatis menggunakan AI — tanpa biaya, tanpa API berbayar.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?style=flat-square)
![Flask](https://img.shields.io/badge/Flask-3.0-green?style=flat-square)
![Whisper](https://img.shields.io/badge/Whisper-OpenAI-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)

---

## ✨ Fitur

| Fitur | Status |
|---|---|
| 🤖 Auto deteksi momen penting (AI lokal) | ✅ |
| 📝 Subtitle/caption otomatis (Whisper) | ✅ |
| 📱 Crop 9:16 otomatis (format vertikal) | ✅ |
| 🌐 Web UI modern di browser | ✅ |
| ⬇️ Download clip individual / semua | ✅ |
| ▶️ Preview clip langsung di browser | ✅ |
| 📊 Skor relevansi AI per clip | ✅ |
| 🔄 Riwayat proses | ✅ |
| 💸 100% Gratis, tanpa API berbayar | ✅ |

---

## 🚀 Cara Install

### Prasyarat
- Python 3.9+
- FFmpeg ([download](https://ffmpeg.org/download.html))

### Install Otomatis (Linux/Mac)
```bash
git clone https://github.com/USERNAME/yt-autoclip.git
cd yt-autoclip
chmod +x install.sh
./install.sh
```

### Install Manual (Windows/semua OS)
```bash
# 1. Clone repo
git clone https://github.com/USERNAME/yt-autoclip.git
cd yt-autoclip

# 2. Buat virtual environment
python -m venv venv

# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Jalankan
python app.py
```

Buka browser: **http://localhost:5000**

---

## 🎯 Cara Pakai

1. **Paste URL YouTube** di kolom input
2. **Klik Analisis**, lalu atur:
   - Jumlah clip yang diinginkan (1–10)
   - Durasi per clip (15–180 detik)
   - Aktifkan/matikan format vertikal 9:16
   - Aktifkan/matikan subtitle otomatis
3. **Klik Mulai Proses** — AI akan bekerja otomatis
4. **Download clip** satu per satu atau semuanya sekaligus

---

## 🧠 Cara Kerja AI Deteksi Momen

Tools ini menggunakan **Whisper** (model AI speech-to-text lokal dari OpenAI, gratis) untuk transkripsi, kemudian algoritma NLP lokal untuk menilai setiap segmen berdasarkan:

- 🔑 **Keyword scoring** — kata kunci penting, emosional, informatif
- ⚡ **Energy scoring** — tanda baca (!, ?) yang menandakan intensitas
- 📊 **Density scoring** — kalimat padat = informatif
- 🔢 **Statistik** — angka/data cenderung lebih engaging
- 🔄 **Non-overlap** — memilih momen yang tidak tumpang-tindih

Semua berjalan **lokal di komputer kamu** — tidak ada data yang dikirim ke server manapun.

---

## 📁 Struktur Project

```
yt-autoclip/
├── app.py                  # Server Flask utama
├── requirements.txt        # Dependencies Python
├── install.sh              # Script install otomatis
├── core/
│   ├── processor.py        # Pipeline utama (download→transkripsi→potong)
│   ├── moment_detector.py  # AI deteksi momen penting
│   ├── subtitle_generator.py # Generate file SRT
│   └── job_manager.py      # Manajemen job/status
├── static/
│   ├── css/style.css       # UI styling
│   └── js/app.js           # Frontend JavaScript
├── templates/
│   └── index.html          # Halaman utama
├── uploads/                # Temporary files
└── outputs/                # Hasil clip (per job ID)
```

---

## ⚙️ Tech Stack (Semua Gratis)

| Komponen | Tools | Keterangan |
|---|---|---|
| Backend | Flask | Web server Python |
| Download | yt-dlp | Download dari YouTube |
| Transkripsi | OpenAI Whisper (lokal) | Speech-to-text gratis |
| Video processing | FFmpeg | Potong, crop, subtitle |
| AI scoring | NLP lokal | Tanpa API berbayar |
| Frontend | HTML/CSS/JS | Tidak ada framework berat |

---

## 🛠️ Konfigurasi

Edit variabel di `core/moment_detector.py` untuk menyesuaikan kata kunci deteksi:

```python
HIGH_VALUE_KEYWORDS = {
    "rahasia": 3,   # bobot tinggi
    "tips": 2,
    "penting": 2,
    # tambahkan kata kunci sesuai konten kamu
}
```

---

## 📋 Troubleshooting

**FFmpeg tidak ditemukan:**
- Windows: [download FFmpeg](https://ffmpeg.org/download.html) → tambahkan ke PATH
- Mac: `brew install ffmpeg`
- Linux: `sudo apt install ffmpeg`

**Whisper terlalu lambat:**
- Gunakan model lebih kecil: edit `processor.py` → ganti `"base"` ke `"tiny"`
- Jika punya GPU NVIDIA: `pip install torch --index-url https://download.pytorch.org/whl/cu118`

**Error yt-dlp:**
- Update yt-dlp: `pip install -U yt-dlp`

---

## 🤝 Kontribusi

Pull request sangat diterima! Beberapa ide pengembangan:
- [ ] Upload otomatis ke TikTok/YouTube Shorts via API
- [ ] Model deteksi lebih canggih (transformers lokal)
- [ ] Batch processing multiple URL
- [ ] Docker support
- [ ] Background music otomatis

---

## 📄 Lisensi

MIT License — bebas digunakan, dimodifikasi, dan didistribusikan.

---

**Dibuat dengan ❤️ — 100% open source, 0% biaya**
