#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
target="${1:-$root/data/models}"
command -v ffmpeg >/dev/null || { echo 'Install FFmpeg to enable offline speech encoding.' >&2; exit 1; }
mkdir -p "$target"
python -m pip install -r "$root/requirements-voice.txt"
AXIOM_SPEECH_INSTALL_DIR="$(cd "$target" && pwd)" HF_HUB_DISABLE_XET=1 python - <<'PY'
import os
from pathlib import Path

from huggingface_hub import snapshot_download

path = Path(os.environ["AXIOM_SPEECH_INSTALL_DIR"]) / "faster-whisper-base.en"
snapshot_download("Systran/faster-whisper-base.en", revision="3d3d5dee26484f91867d81cb899cfcf72b96be6c",
                  local_dir=str(path), allow_patterns=["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"])
print(f"Set AXIOM_WHISPER_MODEL={path} in .env and restart the server.")
PY
