import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from pet_state import PetState
from server import _process_audio

_PROFILE = {
    "pet_name": "Buddy", "pet_type": "dog", "summary": "",
    "traits": [], "mannerisms": [],
}


@pytest.mark.asyncio
async def test_process_audio_returns_idle_on_empty_transcription():
    from stt import AudioBuffer
    buf = AudioBuffer()
    with patch("server.transcribe_buffer", return_value=""):
        state, audio = await _process_audio(buf, _PROFILE)
    assert state == PetState.IDLE
    assert audio == b""


@pytest.mark.asyncio
async def test_process_audio_returns_happy_state():
    from stt import AudioBuffer
    buf = AudioBuffer()
    buf.append(b"\x00" * 100)
    with patch("server.transcribe_buffer", return_value="hello"), \
         patch("server.get_response", return_value={"emotion": "happy", "reply": "woof"}), \
         patch("server.synthesize_async", new=AsyncMock(return_value=b"audio_data")):
        state, audio = await _process_audio(buf, _PROFILE)
    assert state == PetState.HAPPY
    assert audio == b"audio_data"


@pytest.mark.asyncio
async def test_process_audio_maps_neutral_to_idle():
    from stt import AudioBuffer
    buf = AudioBuffer()
    buf.append(b"\x00" * 100)
    with patch("server.transcribe_buffer", return_value="hi"), \
         patch("server.get_response", return_value={"emotion": "neutral", "reply": "hello"}), \
         patch("server.synthesize_async", new=AsyncMock(return_value=b"audio")):
        state, audio = await _process_audio(buf, _PROFILE)
    assert state == PetState.IDLE


@pytest.mark.asyncio
async def test_process_audio_maps_sad_to_sad():
    from stt import AudioBuffer
    buf = AudioBuffer()
    buf.append(b"\x00" * 100)
    with patch("server.transcribe_buffer", return_value="bad news"), \
         patch("server.get_response", return_value={"emotion": "sad", "reply": "whimper"}), \
         patch("server.synthesize_async", new=AsyncMock(return_value=b"audio")):
        state, audio = await _process_audio(buf, _PROFILE)
    assert state == PetState.SAD
