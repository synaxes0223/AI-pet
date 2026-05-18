import tempfile
import urllib.request
from pathlib import Path

import cv2


def extract_frames(
    video_url: str,
    output_dir: Path,
    width: int = 240,
    height: int = 240,
    fps: int = 12,
) -> int:
    """Downloads video_url, extracts frames at fps, saves as JPEG. Returns frame count."""
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    cap = None
    try:
        urllib.request.urlretrieve(video_url, str(tmp_path))
        cap = cv2.VideoCapture(str(tmp_path))
        video_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        interval = max(1, round(video_fps / fps))

        count = 0
        idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if idx % interval == 0:
                resized = cv2.resize(frame, (width, height))
                out_path = output_dir / f"frame_{count + 1:03d}.jpg"
                cv2.imwrite(str(out_path), resized, [cv2.IMWRITE_JPEG_QUALITY, 85])
                count += 1
            idx += 1
    finally:
        if cap is not None:
            cap.release()
        tmp_path.unlink(missing_ok=True)

    return count
