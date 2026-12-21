#!/usr/bin/env bash
# One-time setup for a fresh session (about 5-10 minutes on CPU).
set -e
pip install -q --break-system-packages kokoro-onnx soundfile faster-whisper librosa cairocffi numpy pillow
pip install -q --break-system-packages torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install -q --break-system-packages chatterbox-tts
python3 "$(dirname "$0")/voices/voice.py" setup
which ffmpeg >/dev/null || echo "WARNING: ffmpeg not found"
echo "page-engine ready"
