"""Optional offline speech. Audio input is decoded from a bounded in-memory upload."""
from functools import lru_cache
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from fastapi import HTTPException


def available():
    model = os.getenv("AXIOM_VOSK_MODEL")
    return bool(model and Path(model).is_dir() and shutil.which("ffmpeg"))


@lru_cache(maxsize=1)
def model(path):
    from vosk import Model, SetLogLevel
    SetLogLevel(-1)
    return Model(path)


def transcribe(raw, content_type):
    if not available():
        raise HTTPException(503, "Offline speech recognition is not configured")
    content_type = (content_type or "").partition(";")[0]
    formats = {"audio/webm": "matroska", "video/webm": "matroska", "audio/ogg": "ogg",
               "audio/mp4": "mov", "audio/wav": "wav", "audio/x-wav": "wav"}
    if content_type not in formats or not raw or len(raw) > 2_000_000:
        raise HTTPException(422, "Provide a supported audio clip under 2 MB")
    try:
        from vosk import KaldiRecognizer
        wav = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "pipe",
             "-threads", "1", "-f", formats[content_type], "-i", "pipe:0", "-t", "20",
             "-map", "0:a:0", "-ar", "16000", "-ac", "1", "-f", "s16le", "pipe:1"],
            input=raw, capture_output=True, timeout=12, check=True,
        ).stdout
        recogniser = KaldiRecognizer(model(os.environ["AXIOM_VOSK_MODEL"]), 16000)
        parts = []
        for index in range(0, len(wav), 8000):
            if recogniser.AcceptWaveform(wav[index:index + 8000]):
                parts.append(json.loads(recogniser.Result()).get("text", ""))
        parts.append(json.loads(recogniser.FinalResult()).get("text", ""))
        return " ".join(part for part in parts if part).strip()[:600]
    except ImportError as exc:
        raise HTTPException(503, "The optional Vosk dependency is not installed") from exc
    except (subprocess.SubprocessError, OSError, ValueError) as exc:
        raise HTTPException(422, "The audio clip could not be processed") from exc


def synthesise(text):
    if not shutil.which("ffmpeg"):
        return None
    try:
        with tempfile.TemporaryDirectory(prefix="axiom-voice-") as scratch:
            filename = Path(scratch) / "line.txt"
            filename.write_text(text[:1000], encoding="utf-8")
            return subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                 "-i", f"flite=textfile={filename}:voice=slt", "-f", "wav", "pipe:1"],
                capture_output=True, timeout=8, check=True,
            ).stdout
    except (subprocess.SubprocessError, OSError):
        return None
