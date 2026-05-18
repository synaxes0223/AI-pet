import os
from pathlib import Path
import fal_client
from config import FAL_KEY

os.environ["FAL_KEY"] = FAL_KEY

_MODEL = "fal-ai/kling-video/v1.6/standard/image-to-video"


def generate_clip(image_path: Path, prompt: str, duration: int = 3) -> str:
    """Uploads image, submits generation job, returns MP4 URL."""
    with open(image_path, "rb") as f:
        image_url = fal_client.upload(f, content_type="image/jpeg")

    result = fal_client.run(
        _MODEL,
        arguments={
            "image_url": image_url,
            "prompt": prompt,
            "duration": str(duration),
        },
    )
    return result["video"]["url"]
