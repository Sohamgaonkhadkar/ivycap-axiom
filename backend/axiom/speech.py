"""Optional offline speech. Audio input is decoded from a bounded in-memory upload."""
from functools import lru_cache
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import BoundedSemaphore

from fastapi import HTTPException


TRANSCRIPTION_SLOTS = BoundedSemaphore(2)


def available():
    path = os.getenv("AXIOM_WHISPER_MODEL")
    return bool(path and (Path(path) / "model.bin").is_file() and shutil.which("ffmpeg"))


@lru_cache(maxsize=1)
def model(path):
    from faster_whisper import WhisperModel

    return WhisperModel(path, device="cpu", compute_type="int8", cpu_threads=2, num_workers=2,
                        local_files_only=True)


def transcribe(raw, content_type):
    if not available():
        raise HTTPException(503, "Offline speech recognition is not configured")
    content_type = (content_type or "").partition(";")[0]
    formats = {"audio/webm": "matroska", "video/webm": "matroska", "audio/ogg": "ogg",
               "audio/mp4": "mov", "audio/wav": "wav", "audio/x-wav": "wav"}
    if content_type not in formats or not raw or len(raw) > 2_000_000:
        raise HTTPException(422, "Provide a supported audio clip under 2 MB")
    try:
        import numpy as np

        if not TRANSCRIPTION_SLOTS.acquire(blocking=False):
            raise HTTPException(429, "Two practice turns are being transcribed. Try this turn again.")
        try:
            pcm = subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "pipe",
                 "-threads", "1", "-f", formats[content_type], "-i", "pipe:0", "-t", "20",
                 "-map", "0:a:0", "-ar", "16000", "-ac", "1", "-f", "s16le", "pipe:1"],
                input=raw, capture_output=True, timeout=12, check=True,
            ).stdout
            audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
            if len(audio) < 2400 or float(np.max(np.abs(audio))) < 0.004:
                return ""
            segments, _ = model(os.environ["AXIOM_WHISPER_MODEL"]).transcribe(
                audio, language="en", beam_size=3, condition_on_previous_text=False,
                without_timestamps=True, vad_filter=True,
            )
            return " ".join(segment.text.strip() for segment in segments).strip()[:600]
        finally:
            TRANSCRIPTION_SLOTS.release()
    except ImportError as exc:
        raise HTTPException(503, "The optional Faster Whisper dependency is not installed") from exc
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
