import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from tts import synthesize


def _mock_communicate(audio_data: bytes):
    async def fake_stream():
        yield {"type": "audio", "data": audio_data[:50]}
        yield {"type": "audio", "data": audio_data[50:]}
        yield {"type": "WordBoundary", "data": b""}  # non-audio chunk, should be ignored
    mock = MagicMock()
    mock.stream = fake_stream
    return mock


def test_synthesize_returns_bytes():
    fake_audio = b"\x00\xFF" * 500
    with patch("tts.edge_tts.Communicate", return_value=_mock_communicate(fake_audio)):
        result = synthesize("Hello!")
    assert isinstance(result, bytes)
    assert len(result) == 1000  # 50 + 950


def test_synthesize_concatenates_audio_chunks():
    chunk_a = b"\x01" * 100
    chunk_b = b"\x02" * 100
    async def fake_stream():
        yield {"type": "audio", "data": chunk_a}
        yield {"type": "audio", "data": chunk_b}
    mock = MagicMock()
    mock.stream = fake_stream
    with patch("tts.edge_tts.Communicate", return_value=mock):
        result = synthesize("test")
    assert result == chunk_a + chunk_b


def test_synthesize_ignores_non_audio_chunks():
    async def fake_stream():
        yield {"type": "WordBoundary", "data": b"boundary"}
        yield {"type": "audio", "data": b"\xAB" * 10}
    mock = MagicMock()
    mock.stream = fake_stream
    with patch("tts.edge_tts.Communicate", return_value=mock):
        result = synthesize("test")
    assert result == b"\xAB" * 10
