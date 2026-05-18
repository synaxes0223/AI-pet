import shutil
import cv2
import numpy as np
from pathlib import Path
from unittest.mock import patch
from generation.frame_extractor import extract_frames


def _make_video(path: Path, frame_count: int = 36, fps: float = 12.0, size=(320, 240)) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(str(path), fourcc, fps, size)
    for i in range(frame_count):
        frame = np.full((size[1], size[0], 3), i * 5, dtype=np.uint8)
        out.write(frame)
    out.release()


def _fake_download(video_path: Path):
    def side_effect(url, dest):
        shutil.copy(str(video_path), dest)
    return side_effect


def test_extract_frames_produces_jpeg_files(tmp_path):
    video = tmp_path / "src.mp4"
    _make_video(video, frame_count=36, fps=12.0)
    out_dir = tmp_path / "frames"

    with patch("generation.frame_extractor.urllib.request.urlretrieve",
               side_effect=_fake_download(video)):
        count = extract_frames("http://fake/v.mp4", out_dir, width=240, height=240, fps=12)

    assert count > 0
    assert (out_dir / "frame_001.jpg").exists()
    assert len(list(out_dir.glob("*.jpg"))) == count


def test_extract_frames_resizes_to_target_dimensions(tmp_path):
    video = tmp_path / "src.mp4"
    _make_video(video, frame_count=12, fps=12.0, size=(640, 480))
    out_dir = tmp_path / "frames"

    with patch("generation.frame_extractor.urllib.request.urlretrieve",
               side_effect=_fake_download(video)):
        extract_frames("http://fake/v.mp4", out_dir, width=100, height=100, fps=12)

    img = cv2.imread(str(out_dir / "frame_001.jpg"))
    h, w = img.shape[:2]
    assert w == 100
    assert h == 100


def test_extract_frames_cleans_up_temp_file(tmp_path):
    video = tmp_path / "src.mp4"
    _make_video(video)
    out_dir = tmp_path / "frames"
    temp_files_before = list(Path("/tmp").glob("*.mp4")) if Path("/tmp").exists() else []

    with patch("generation.frame_extractor.urllib.request.urlretrieve",
               side_effect=_fake_download(video)):
        extract_frames("http://fake/v.mp4", out_dir, width=240, height=240, fps=12)

    temp_files_after = list(Path("/tmp").glob("*.mp4")) if Path("/tmp").exists() else []
    assert len(temp_files_after) <= len(temp_files_before)
