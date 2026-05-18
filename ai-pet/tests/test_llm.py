import json
import pytest
from unittest.mock import patch, MagicMock
from llm import get_response, _build_system_prompt

_PROFILE = {
    "pet_name": "Buddy", "pet_type": "dog",
    "summary": "Playful energetic Labrador.",
    "traits": ["playful", "energetic"],
    "mannerisms": ["tilts head when confused"],
}


def _mock_client(response_json: str):
    mock_response = MagicMock()
    mock_response.choices[0].message.content = response_json
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response
    return mock_client


def test_get_response_returns_emotion_and_reply():
    payload = json.dumps({"emotion": "happy", "reply": "Woof! Great to see you!"})
    with patch("llm._get_client", return_value=_mock_client(payload)):
        result = get_response("Hello!", _PROFILE)
    assert result["emotion"] == "happy"
    assert "Woof" in result["reply"]


def test_get_response_accepts_all_valid_emotions():
    for emotion in ("neutral", "happy", "sad", "surprised"):
        payload = json.dumps({"emotion": emotion, "reply": "response"})
        with patch("llm._get_client", return_value=_mock_client(payload)):
            result = get_response("hi", _PROFILE)
        assert result["emotion"] == emotion


def test_build_system_prompt_includes_pet_name():
    prompt = _build_system_prompt(_PROFILE)
    assert "Buddy" in prompt


def test_build_system_prompt_includes_traits():
    prompt = _build_system_prompt(_PROFILE)
    assert "playful" in prompt
    assert "energetic" in prompt


def test_build_system_prompt_includes_mannerisms():
    prompt = _build_system_prompt(_PROFILE)
    assert "tilts head" in prompt
