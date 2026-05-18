import json
from pathlib import Path
import google.generativeai as genai
from config import GEMINI_API_KEY

genai.configure(api_key=GEMINI_API_KEY)

_ANALYSIS_PROMPT = """Analyse this pet video and return a JSON object with exactly these fields:
- pet_type: string (e.g. "dog" or "cat")
- breed: string (best guess, empty string if unknown)
- traits: list of personality trait strings (e.g. ["playful", "energetic"])
- mannerisms: list of specific physical behaviour strings (e.g. ["tilts head when confused"])
- triggers: list of reaction trigger strings (e.g. ["gets excited at word 'walk'"])
- summary: one or two sentence personality description

Return only valid JSON with no markdown formatting."""


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        parts = text.split("```")
        text = parts[1]
        if text.startswith("json"):
            text = text[4:]
    return text.strip()


def analyse_video(video_path: Path) -> dict:
    model = genai.GenerativeModel("gemini-2.0-flash")
    video_file = genai.upload_file(str(video_path))
    response = model.generate_content([_ANALYSIS_PROMPT, video_file])
    return json.loads(_strip_fences(response.text))
