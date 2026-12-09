#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
target="${1:-$root/data/models}"
model=vosk-model-small-en-in-0.4
sha=20663dcac4d5cb783a579c54d98339344a688e4ec6e1b4a4b059fd1235454cc7
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
command -v ffmpeg >/dev/null || { echo 'Install FFmpeg to enable offline speech encoding.' >&2; exit 1; }
mkdir -p "$target"
python -m pip install -r "$root/requirements-voice.txt"
if [[ ! -d "$target/$model" ]]; then
  curl -fLSs --max-time 120 "https://alphacephei.com/vosk/models/$model.zip" -o "$scratch/model.zip"
  echo "$sha  $scratch/model.zip" | sha256sum -c -
  unzip -qo "$scratch/model.zip" -d "$target"
fi
printf 'Set AXIOM_VOSK_MODEL=%s/%s in .env and restart the server.\n' "$(cd "$target" && pwd)" "$model"
