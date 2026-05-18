import tempfile
import wave
from pathlib import Path
from typing import Optional

import whisper

from config import WHISPER_MODEL

_model: Optional[whisper.Whisper] = None


def _get_model() -> whisper.Whisper:
    global _model
    if _model is None:
        _model = whisper.load_model(WHISPER_MODEL)
    return _model


class AudioBuffer:
    """Accumulates raw 16-bit PCM chunks from the ESP32 microphone."""

    def __init__(self, sample_rate: int = 16000, channels: int = 1) -> None:
        self.sample_rate = sample_rate
        self.channels = channels
        self._chunks: list[bytes] = []

    def append(self, chunk: bytes) -> None:
        self._chunks.append(chunk)

    def clear(self) -> None:
        self._chunks.clear()

    def transcribe(self) -> str:
        if not self._chunks:
            return ""
        raw_pcm = b"".join(self._chunks)
        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                tmp_path = Path(f.name)
            with wave.open(str(tmp_path), "wb") as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)       # 16-bit PCM
                wf.setframerate(self.sample_rate)
                wf.writeframes(raw_pcm)
            result = _get_model().transcribe(str(tmp_path))
            return result["text"].strip()
        finally:
            if tmp_path:
                tmp_path.unlink(missing_ok=True)
