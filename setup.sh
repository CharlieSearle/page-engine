#!/usr/bin/env bash
# One-time setup for a fresh session (about 5-10 minutes on CPU).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
# system libraries for Manim (Pango); skip quietly if apt isn't available
if command -v apt-get >/dev/null; then
  (apt-get install -y -q libpango1.0-dev pkg-config >/dev/null 2>&1 || (apt-get update -q >/dev/null 2>&1 && apt-get install -y -q libpango1.0-dev pkg-config >/dev/null 2>&1)) || echo "WARNING: could not install Pango dev libs (Manim may fail)"
fi
pip install -q --break-system-packages kokoro-onnx soundfile faster-whisper librosa cairocffi numpy pillow
pip install -q --break-system-packages torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install -q --break-system-packages chatterbox-tts
pip install -q --break-system-packages manim || echo "WARNING: Manim failed to install; use explainer/engine.py instead"
(cd "$HERE/explainer/remotion" && npm ci --no-audit --no-fund >/dev/null 2>&1) || echo "WARNING: Remotion failed to install; explainers will fall back to Manim"
python3 "$HERE/voices/voice.py" setup
python3 -c "import sys; sys.path.insert(0, '$HERE/voices'); import lipsync; print('rhubarb:', lipsync.ensure_rhubarb())"
which ffmpeg >/dev/null || echo "WARNING: ffmpeg not found"
echo "page-engine ready"
