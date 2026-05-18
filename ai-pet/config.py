from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
FAL_KEY: str = os.getenv("FAL_KEY", "")
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
WS_PORT: int = int(os.getenv("WS_PORT", "8765"))
WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "base")
ACTIVE_PET: str = os.getenv("ACTIVE_PET", "")
PETS_DIR: Path = Path(os.getenv("PETS_DIR", str(Path(__file__).parent / "pets")))
TFT_WIDTH: int = int(os.getenv("TFT_WIDTH", "240"))
TFT_HEIGHT: int = int(os.getenv("TFT_HEIGHT", "240"))
ANIMATION_FPS: int = int(os.getenv("ANIMATION_FPS", "12"))
SLEEP_TIMEOUT: int = int(os.getenv("SLEEP_TIMEOUT", "300"))
UPLOADER_PORT: int = int(os.getenv("UPLOADER_PORT", "8766"))
