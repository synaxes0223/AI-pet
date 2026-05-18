from pathlib import Path
from unittest.mock import patch, mock_open
from generation.fal_client import generate_clip

def test_generate_clip_returns_mp4_url(tmp_path):
    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"fake image data")
    mock_result = {"video": {"url": "https://fal.ai/output/clip.mp4"}}

    with patch("generation.fal_client.fal_client.upload", return_value="https://fal.ai/uploaded/photo.jpg"), \
         patch("generation.fal_client.fal_client.run", return_value=mock_result):
        url = generate_clip(photo, "happy dog wagging tail")

    assert url == "https://fal.ai/output/clip.mp4"

def test_generate_clip_passes_prompt_to_api(tmp_path):
    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"x")
    mock_result = {"video": {"url": "https://fal.ai/out.mp4"}}
    captured = {}

    def fake_run(model, arguments):
        captured["arguments"] = arguments
        return mock_result

    with patch("generation.fal_client.fal_client.upload", return_value="https://up.url"), \
         patch("generation.fal_client.fal_client.run", side_effect=fake_run):
        generate_clip(photo, "tail wagging excitedly")

    assert "tail wagging excitedly" in captured["arguments"]["prompt"]

def test_generate_clip_uses_kling_model(tmp_path):
    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"x")
    mock_result = {"video": {"url": "https://fal.ai/out.mp4"}}
    captured = {}

    def fake_run(model, arguments):
        captured["model"] = model
        return mock_result

    with patch("generation.fal_client.fal_client.upload", return_value="https://up.url"), \
         patch("generation.fal_client.fal_client.run", side_effect=fake_run):
        generate_clip(photo, "test prompt")

    assert "kling" in captured["model"]
