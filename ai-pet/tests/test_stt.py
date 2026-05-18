import struct
from unittest.mock import patch, MagicMock
from stt import AudioBuffer


def _pcm(duration_s: float = 0.1, rate: int = 16000) -> bytes:
    n = int(duration_s * rate)
    return struct.pack(f"<{n}h", *([0] * n))


def test_buffer_starts_empty():
    buf = AudioBuffer()
    assert buf._chunks == []


def test_append_adds_chunks():
    buf = AudioBuffer()
    buf.append(b"\x00\x01")
    buf.append(b"\x02\x03")
    assert len(buf._chunks) == 2


def test_clear_empties_buffer():
    buf = AudioBuffer()
    buf.append(b"\x00")
    buf.clear()
    assert buf._chunks == []


def test_transcribe_returns_empty_string_when_no_chunks():
    buf = AudioBuffer()
    result = buf.transcribe()
    assert result == ""


def test_transcribe_calls_whisper_and_strips_whitespace():
    buf = AudioBuffer()
    buf.append(_pcm(0.1))

    with patch("stt._get_model") as mock_fn:
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {"text": "  hello world  "}
        mock_fn.return_value = mock_model
        result = buf.transcribe()

    assert result == "hello world"


def test_transcribe_clears_temp_wav_file():
    from pathlib import Path
    buf = AudioBuffer()
    buf.append(_pcm(0.1))
    tmp_files_before = set(Path(".").glob("*.wav"))

    with patch("stt._get_model") as mock_fn:
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {"text": "test"}
        mock_fn.return_value = mock_model
        buf.transcribe()

    tmp_files_after = set(Path(".").glob("*.wav"))
    assert tmp_files_after == tmp_files_before
