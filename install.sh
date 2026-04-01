#!/bin/bash
set -e

echo ""
echo "╔══════════════════════════════════════╗"
echo "║     YT AutoClipper — Setup Tool     ║"
echo "╚══════════════════════════════════════╝"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
  echo "❌ Python3 tidak ditemukan. Install dulu: https://python.org"
  exit 1
fi
echo "✅ Python3 ditemukan: $(python3 --version)"

# Check FFmpeg
if ! command -v ffmpeg &> /dev/null; then
  echo ""
  echo "📦 FFmpeg tidak ditemukan. Mencoba install..."
  if [[ "$OSTYPE" == "darwin"* ]]; then
    brew install ffmpeg
  elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    sudo apt-get install -y ffmpeg
  else
    echo "⚠️  Install FFmpeg manual: https://ffmpeg.org/download.html"
  fi
fi
echo "✅ FFmpeg ditemukan: $(ffmpeg -version 2>&1 | head -1)"

# Create virtual environment
echo ""
echo "🐍 Membuat virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python deps
echo ""
echo "📦 Menginstall dependencies Python..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo ""
echo "╔══════════════════════════════════════╗"
echo "║         ✅  Setup Selesai!          ║"
echo "╚══════════════════════════════════════╝"
echo ""
echo "▶ Jalankan dengan:"
echo "   source venv/bin/activate"
echo "   python app.py"
echo ""
echo "🌐 Buka browser: http://localhost:5000"
echo ""
