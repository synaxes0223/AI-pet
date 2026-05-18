import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from generation.video_analyser import analyse_video

def _mock_gemini(response_text: str):
    mock_file = MagicMock()
    mock_response = MagicMock()
    mock_response.text = response_text
    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response
    return mock_model, mock_file

def test_analyse_video_returns_structured_dict(tmp_path):
    valid_json = json.dumps({
        "pet_type": "dog", "breed": "Labrador",
        "traits": ["playful", "energetic"],
        "mannerisms": ["tilts head when confused"],
        "triggers": ["gets excited at 'walk'"],
        "summary": "Playful Labrador, very energetic.",
    })
    mock_model, mock_file = _mock_gemini(valid_json)
    video_path = tmp_path / "test.mp4"
    video_path.write_bytes(b"fake")

    with patch("generation.video_analyser.genai.GenerativeModel", return_value=mock_model), \
         patch("generation.video_analyser.genai.upload_file", return_value=mock_file):
        result = analyse_video(video_path)

    assert result["pet_type"] == "dog"
    assert "playful" in result["traits"]
    assert result["summary"] == "Playful Labrador, very energetic."

def test_analyse_video_strips_markdown_code_fences(tmp_path):
    wrapped = '```json\n{"pet_type":"cat","breed":"Tabby","traits":[],"mannerisms":[],"triggers":[],"summary":"quiet cat"}\n```'
    mock_model, mock_file = _mock_gemini(wrapped)
    video_path = tmp_path / "test.mp4"
    video_path.write_bytes(b"fake")

    with patch("generation.video_analyser.genai.GenerativeModel", return_value=mock_model), \
         patch("generation.video_analyser.genai.upload_file", return_value=mock_file):
        result = analyse_video(video_path)

    assert result["pet_type"] == "cat"

def test_analyse_video_raises_on_invalid_json(tmp_path):
    mock_model, mock_file = _mock_gemini("not json at all")
    video_path = tmp_path / "test.mp4"
    video_path.write_bytes(b"fake")

    with patch("generation.video_analyser.genai.GenerativeModel", return_value=mock_model), \
         patch("generation.video_analyser.genai.upload_file", return_value=mock_file):
        with pytest.raises(Exception):
            analyse_video(video_path)
