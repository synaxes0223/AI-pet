# AI Pet — Desktop Python App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Python desktop app that handles pet profile management, AI-driven asset generation (video analysis → clip generation → frame extraction), and the real-time voice interaction runtime (STT → LLM → TTS → WebSocket → ESP32).

**Architecture:** Two modes share the same codebase. Setup mode: user provides pet videos/photo → Gemini analyses behaviour → profile.json accumulated → fal.ai generates animation clips → OpenCV extracts JPEG frames. Runtime mode: asyncio WebSocket server receives mic audio from ESP32 → Whisper STT → DeepSeek LLM (with pet personality) → Edge TTS → sends animation state + audio back to ESP32.

**Tech Stack:** Python 3.11+, websockets, openai-whisper, openai (DeepSeek-compatible), edge-tts, fal-client, google-generativeai, opencv-python, pytest, pytest-asyncio

> **ESP32 firmware is Plan 2** — it can be developed independently once this plan is complete.

---

## File Map

```
ai-pet/
├── main.py                         # CLI entry point (run / setup commands)
├── config.py                       # .env loader, all settings
├── server.py                       # asyncio WebSocket server + pipeline orchestration
├── stt.py                          # AudioBuffer + Whisper transcription
├── llm.py                          # DeepSeek client + response parsing
├── tts.py                          # Edge TTS synthesis
├── pet_state.py                    # PetState enum + PetStateMachine
├── requirements.txt
├── pytest.ini
├── .env.example
├── generation/
│   ├── __init__.py
│   ├── generator.py                # orchestrates analyse + generate pipeline
│   ├── video_analyser.py           # Gemini 2.0 Flash: video → behaviour JSON
│   ├── profile_manager.py          # load/merge/save profile.json per pet
│   ├── fal_client.py               # fal.ai Kling: photo + prompt → MP4 URL
│   ├── frame_extractor.py          # OpenCV: MP4 URL → JPEG frames
│   ├── prompt_templates.py         # base motion prompts + profile enrichment
│   └── uploader.py                 # HTTP server to serve frames to ESP32
├── pets/
│   └── .gitkeep
└── tests/
    ├── __init__.py
    ├── test_config.py
    ├── test_pet_state.py
    ├── test_stt.py
    ├── test_llm.py
    ├── test_tts.py
    ├── test_server.py
    └── generation/
        ├── __init__.py
        ├── test_profile_manager.py
        ├── test_prompt_templates.py
        ├── test_video_analyser.py
        ├── test_fal_client.py
        └── test_frame_extractor.py
```

---

### Task 1: Project Scaffolding

**Files:**
- Create: `ai-pet/requirements.txt`
- Create: `ai-pet/pytest.ini`
- Create: `ai-pet/.env.example`
- Create: `ai-pet/generation/__init__.py`
- Create: `ai-pet/tests/__init__.py`
- Create: `ai-pet/tests/generation/__init__.py`
- Create: `ai-pet/pets/.gitkeep`

- [ ] **Step 1: Create directory structure**

```bash
cd C:/Users/Asus/Desktop/source/AI-pet
mkdir -p ai-pet/generation ai-pet/tests/generation ai-pet/pets
touch ai-pet/generation/__init__.py ai-pet/tests/__init__.py ai-pet/tests/generation/__init__.py ai-pet/pets/.gitkeep
```

- [ ] **Step 2: Write requirements.txt**

Create `ai-pet/requirements.txt`:

```
websockets>=12.0
openai-whisper>=20231117
openai>=1.12
edge-tts>=6.1.9
python-dotenv>=1.0
numpy>=1.24
fal-client>=0.8
google-generativeai>=0.7
opencv-python>=4.8
pytest>=7.4
pytest-asyncio>=0.23
```

- [ ] **Step 3: Write pytest.ini**

Create `ai-pet/pytest.ini`:

```ini
[pytest]
asyncio_mode = auto
testpaths = tests
```

- [ ] **Step 4: Write .env.example**

Create `ai-pet/.env.example`:

```
DEEPSEEK_API_KEY=your_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
FAL_KEY=your_key_here
GEMINI_API_KEY=your_key_here
WS_PORT=8765
WHISPER_MODEL=base
ACTIVE_PET=buddy
PETS_DIR=pets
TFT_WIDTH=240
TFT_HEIGHT=240
ANIMATION_FPS=12
SLEEP_TIMEOUT=300
```

- [ ] **Step 5: Install dependencies**

```bash
cd ai-pet
pip install -r requirements.txt
```

Expected: all packages install without error.

- [ ] **Step 6: Commit**

```bash
git add ai-pet/
git commit -m "feat: scaffold ai-pet Python project structure"
```

---

### Task 2: Config Module

**Files:**
- Create: `ai-pet/config.py`
- Create: `ai-pet/tests/test_config.py`
- Create: `ai-pet/.env` (from example, not committed)

- [ ] **Step 1: Write the failing test**

Create `ai-pet/tests/test_config.py`:

```python
import os
import pytest

def test_config_loads_ws_port():
    os.environ.setdefault("WS_PORT", "8765")
    import importlib
    import config
    importlib.reload(config)
    assert config.WS_PORT == int(os.environ["WS_PORT"])

def test_config_pets_dir_is_path():
    from pathlib import Path
    import config
    assert isinstance(config.PETS_DIR, Path)

def test_config_active_pet_missing_raises_on_runtime():
    import config
    # ACTIVE_PET may be empty string — server.py checks it at startup, not import time
    assert isinstance(config.ACTIVE_PET, str)
```

- [ ] **Step 2: Run test to confirm it fails**

```bash
cd ai-pet
pytest tests/test_config.py -v
```

Expected: `ImportError` or `ModuleNotFoundError` — `config` doesn't exist yet.

- [ ] **Step 3: Write config.py**

Create `ai-pet/config.py`:

```python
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
PETS_DIR: Path = Path(os.getenv("PETS_DIR", "pets"))
TFT_WIDTH: int = int(os.getenv("TFT_WIDTH", "240"))
TFT_HEIGHT: int = int(os.getenv("TFT_HEIGHT", "240"))
ANIMATION_FPS: int = int(os.getenv("ANIMATION_FPS", "12"))
SLEEP_TIMEOUT: int = int(os.getenv("SLEEP_TIMEOUT", "300"))
UPLOADER_PORT: int = int(os.getenv("UPLOADER_PORT", "8766"))
```

- [ ] **Step 4: Run test to confirm it passes**

```bash
pytest tests/test_config.py -v
```

Expected: 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/config.py ai-pet/tests/test_config.py ai-pet/pytest.ini ai-pet/requirements.txt ai-pet/.env.example ai-pet/generation/__init__.py ai-pet/tests/__init__.py ai-pet/tests/generation/__init__.py ai-pet/pets/.gitkeep
git commit -m "feat: add config loader and project scaffolding"
```

---

### Task 3: Pet State Machine

**Files:**
- Create: `ai-pet/pet_state.py`
- Create: `ai-pet/tests/test_pet_state.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/test_pet_state.py`:

```python
import pytest
from pet_state import PetState, PetStateMachine

def test_initial_state_is_idle():
    sm = PetStateMachine()
    assert sm.state == PetState.IDLE

def test_valid_transition_idle_to_listening():
    sm = PetStateMachine()
    assert sm.transition(PetState.LISTENING) is True
    assert sm.state == PetState.LISTENING

def test_valid_transition_listening_to_thinking():
    sm = PetStateMachine()
    sm.force(PetState.LISTENING)
    assert sm.transition(PetState.THINKING) is True
    assert sm.state == PetState.THINKING

def test_invalid_transition_returns_false_and_keeps_state():
    sm = PetStateMachine()
    assert sm.transition(PetState.TALKING) is False
    assert sm.state == PetState.IDLE

def test_force_sets_any_state_regardless_of_transitions():
    sm = PetStateMachine()
    sm.force(PetState.TALKING)
    assert sm.state == PetState.TALKING

def test_all_states_exist():
    for name in ("idle", "listening", "thinking", "talking", "happy", "surprised", "sleeping", "sad"):
        assert PetState(name) is not None
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/test_pet_state.py -v
```

Expected: `ImportError` — `pet_state` doesn't exist yet.

- [ ] **Step 3: Write pet_state.py**

Create `ai-pet/pet_state.py`:

```python
from enum import Enum

class PetState(str, Enum):
    IDLE      = "idle"
    LISTENING = "listening"
    THINKING  = "thinking"
    TALKING   = "talking"
    HAPPY     = "happy"
    SURPRISED = "surprised"
    SLEEPING  = "sleeping"
    SAD       = "sad"

_TRANSITIONS: dict[PetState, list[PetState]] = {
    PetState.IDLE:      [PetState.LISTENING, PetState.SLEEPING],
    PetState.LISTENING: [PetState.THINKING, PetState.IDLE],
    PetState.THINKING:  [PetState.TALKING, PetState.IDLE],
    PetState.TALKING:   [PetState.IDLE, PetState.HAPPY, PetState.SAD, PetState.SURPRISED],
    PetState.HAPPY:     [PetState.IDLE],
    PetState.SURPRISED: [PetState.IDLE],
    PetState.SLEEPING:  [PetState.IDLE],
    PetState.SAD:       [PetState.IDLE],
}

class PetStateMachine:
    def __init__(self) -> None:
        self._state = PetState.IDLE

    @property
    def state(self) -> PetState:
        return self._state

    def transition(self, new_state: PetState) -> bool:
        if new_state in _TRANSITIONS.get(self._state, []):
            self._state = new_state
            return True
        return False

    def force(self, new_state: PetState) -> None:
        self._state = new_state
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/test_pet_state.py -v
```

Expected: 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/pet_state.py ai-pet/tests/test_pet_state.py
git commit -m "feat: add PetStateMachine with transition validation"
```

---

### Task 4: Prompt Templates

**Files:**
- Create: `ai-pet/generation/prompt_templates.py`
- Create: `ai-pet/tests/generation/test_prompt_templates.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/generation/test_prompt_templates.py`:

```python
from generation.prompt_templates import build_prompt, PROMPTS, STYLE_PREFIX

def test_all_eight_states_have_prompts():
    for state in ("idle", "listening", "thinking", "talking", "happy", "surprised", "sleeping", "sad"):
        assert state in PROMPTS, f"Missing prompt for state: {state}"

def test_build_prompt_includes_style_prefix():
    profile = {"traits": [], "mannerisms": []}
    assert build_prompt("idle", profile).startswith(STYLE_PREFIX)

def test_build_prompt_includes_state_text():
    profile = {"traits": [], "mannerisms": []}
    prompt = build_prompt("happy", profile)
    assert "wagging" in prompt

def test_build_prompt_appends_profile_traits():
    profile = {"traits": ["energetic", "curious"], "mannerisms": ["tilts head"]}
    prompt = build_prompt("idle", profile)
    assert "energetic" in prompt
    assert "curious" in prompt
    assert "tilts head" in prompt

def test_build_prompt_with_empty_profile():
    profile = {"traits": [], "mannerisms": []}
    prompt = build_prompt("sleeping", profile)
    assert "sleeping" in prompt or "eyes closed" in prompt
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/generation/test_prompt_templates.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Write prompt_templates.py**

Create `ai-pet/generation/prompt_templates.py`:

```python
STYLE_PREFIX = "cute animated pet, consistent character, loopable, soft lighting, "

PROMPTS: dict[str, str] = {
    "idle":      "resting calmly, slow breathing, gentle eye blink, subtle movement",
    "listening": "ears perked up, alert and attentive, head slightly tilted",
    "thinking":  "head tilted to side, thoughtful expression, eyes shifting",
    "talking":   "mouth moving as if speaking, engaged expression",
    "happy":     "tail wagging excitedly, bouncing, joyful expression, tongue out",
    "surprised": "eyes wide open, ears back, startled expression",
    "sleeping":  "eyes closed, slow breathing, fully relaxed, peaceful",
    "sad":       "drooping ears, downward gaze, slow movement, dejected",
}

def build_prompt(state: str, profile: dict) -> str:
    extras = profile.get("traits", []) + profile.get("mannerisms", [])
    suffix = (", " + ", ".join(extras)) if extras else ""
    return STYLE_PREFIX + PROMPTS[state] + suffix
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/generation/test_prompt_templates.py -v
```

Expected: 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/generation/prompt_templates.py ai-pet/tests/generation/test_prompt_templates.py
git commit -m "feat: add prompt templates with profile enrichment"
```

---

### Task 5: Profile Manager

**Files:**
- Create: `ai-pet/generation/profile_manager.py`
- Create: `ai-pet/tests/generation/test_profile_manager.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/generation/test_profile_manager.py`:

```python
import json
import pytest
from pathlib import Path
from generation.profile_manager import load_profile, merge_analysis, save_profile

def test_load_returns_default_when_no_file(tmp_path):
    profile = load_profile(tmp_path, "buddy")
    assert profile["pet_name"] == "buddy"
    assert profile["traits"] == []
    assert profile["videos_analysed"] == 0

def test_load_creates_pet_directory(tmp_path):
    load_profile(tmp_path, "buddy")
    assert (tmp_path / "buddy").is_dir()

def test_merge_adds_new_traits():
    profile = {"traits": ["calm"], "mannerisms": [], "triggers": [],
                "pet_type": "", "breed": "", "summary": "", "videos_analysed": 0}
    analysis = {"traits": ["playful", "calm"], "mannerisms": ["tilts head"],
                 "triggers": ["walk"], "pet_type": "dog", "breed": "Labrador",
                 "summary": "playful dog"}
    result = merge_analysis(profile, analysis)
    assert set(result["traits"]) == {"calm", "playful"}
    assert "tilts head" in result["mannerisms"]
    assert result["pet_type"] == "dog"
    assert result["videos_analysed"] == 1

def test_merge_deduplicates_traits():
    profile = {"traits": ["calm", "playful"], "mannerisms": [], "triggers": [],
                "pet_type": "", "breed": "", "summary": "", "videos_analysed": 1}
    analysis = {"traits": ["calm"], "mannerisms": [], "triggers": [],
                 "pet_type": "", "breed": "", "summary": ""}
    result = merge_analysis(profile, analysis)
    assert result["traits"].count("calm") == 1

def test_save_and_reload_roundtrip(tmp_path):
    profile = load_profile(tmp_path, "buddy")
    profile["traits"] = ["happy"]
    profile["summary"] = "test summary"
    save_profile(tmp_path, "buddy", profile)
    loaded = load_profile(tmp_path, "buddy")
    assert loaded["traits"] == ["happy"]
    assert loaded["summary"] == "test summary"

def test_save_writes_valid_json(tmp_path):
    profile = load_profile(tmp_path, "buddy")
    save_profile(tmp_path, "buddy", profile)
    raw = (tmp_path / "buddy" / "profile.json").read_text()
    parsed = json.loads(raw)
    assert parsed["pet_name"] == "buddy"
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/generation/test_profile_manager.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Write profile_manager.py**

Create `ai-pet/generation/profile_manager.py`:

```python
import json
from datetime import date
from pathlib import Path
from typing import Any


def _default_profile(pet_name: str) -> dict[str, Any]:
    return {
        "pet_name": pet_name,
        "pet_type": "",
        "breed": "",
        "traits": [],
        "mannerisms": [],
        "triggers": [],
        "summary": "",
        "videos_analysed": 0,
        "last_updated": "",
    }


def load_profile(pets_dir: Path, pet_name: str) -> dict[str, Any]:
    pet_dir = pets_dir / pet_name
    pet_dir.mkdir(parents=True, exist_ok=True)
    path = pet_dir / "profile.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return _default_profile(pet_name)


def merge_analysis(profile: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
    for key in ("traits", "mannerisms", "triggers"):
        merged = sorted(set(profile.get(key, [])) | set(analysis.get(key, [])))
        profile[key] = merged
    for key in ("pet_type", "breed", "summary"):
        if analysis.get(key):
            profile[key] = analysis[key]
    profile["videos_analysed"] = profile.get("videos_analysed", 0) + 1
    profile["last_updated"] = str(date.today())
    return profile


def save_profile(pets_dir: Path, pet_name: str, profile: dict[str, Any]) -> None:
    path = pets_dir / pet_name / "profile.json"
    path.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/generation/test_profile_manager.py -v
```

Expected: 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/generation/profile_manager.py ai-pet/tests/generation/test_profile_manager.py
git commit -m "feat: add profile manager with cumulative merge"
```

---

### Task 6: Video Analyser (Gemini)

**Files:**
- Create: `ai-pet/generation/video_analyser.py`
- Create: `ai-pet/tests/generation/test_video_analyser.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/generation/test_video_analyser.py`:

```python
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
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/generation/test_video_analyser.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Write video_analyser.py**

Create `ai-pet/generation/video_analyser.py`:

```python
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
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/generation/test_video_analyser.py -v
```

Expected: 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/generation/video_analyser.py ai-pet/tests/generation/test_video_analyser.py
git commit -m "feat: add Gemini video analyser for pet behaviour extraction"
```

---

### Task 7: fal.ai Client

**Files:**
- Create: `ai-pet/generation/fal_client.py`
- Create: `ai-pet/tests/generation/test_fal_client.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/generation/test_fal_client.py`:

```python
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
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/generation/test_fal_client.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Write fal_client.py**

Create `ai-pet/generation/fal_client.py`:

```python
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
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/generation/test_fal_client.py -v
```

Expected: 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/generation/fal_client.py ai-pet/tests/generation/test_fal_client.py
git commit -m "feat: add fal.ai Kling client for clip generation"
```

---

### Task 8: Frame Extractor

**Files:**
- Create: `ai-pet/generation/frame_extractor.py`
- Create: `ai-pet/tests/generation/test_frame_extractor.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/generation/test_frame_extractor.py`:

```python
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
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/generation/test_frame_extractor.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Write frame_extractor.py**

Create `ai-pet/generation/frame_extractor.py`:

```python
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
        cap.release()
    finally:
        tmp_path.unlink(missing_ok=True)

    return count
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/generation/test_frame_extractor.py -v
```

Expected: 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/generation/frame_extractor.py ai-pet/tests/generation/test_frame_extractor.py
git commit -m "feat: add OpenCV frame extractor for animation clips"
```

---

### Task 9: Asset Generator + Frame Uploader

**Files:**
- Create: `ai-pet/generation/generator.py`
- Create: `ai-pet/generation/uploader.py`

- [ ] **Step 1: Write generator.py**

No unit test for `generator.py` — it is pure orchestration of already-tested units. Write the module directly.

Create `ai-pet/generation/generator.py`:

```python
import json
from pathlib import Path
from config import PETS_DIR
from generation.video_analyser import analyse_video
from generation.profile_manager import load_profile, merge_analysis, save_profile
from generation.fal_client import generate_clip
from generation.frame_extractor import extract_frames
from generation.prompt_templates import build_prompt, PROMPTS


def run_analysis(pet_name: str) -> dict:
    """Analyse any new videos in pets/<pet>/videos/ and update profile.json."""
    pet_dir = PETS_DIR / pet_name
    videos_dir = pet_dir / "videos"
    analysis_dir = pet_dir / "analysis"
    analysis_dir.mkdir(parents=True, exist_ok=True)

    profile = load_profile(PETS_DIR, pet_name)
    already_analysed = profile["videos_analysed"]
    new_videos = sorted(videos_dir.glob("*.mp4"))[already_analysed:]

    for i, video_path in enumerate(new_videos):
        print(f"  Analysing {video_path.name}...")
        analysis = analyse_video(video_path)
        idx = already_analysed + i + 1
        (analysis_dir / f"analysis_{idx:03d}.json").write_text(
            json.dumps(analysis, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        profile = merge_analysis(profile, analysis)

    save_profile(PETS_DIR, pet_name, profile)
    return profile


def run_generation(pet_name: str) -> None:
    """Generate animation clips for all 8 states and extract frames."""
    pet_dir = PETS_DIR / pet_name
    photo_path = pet_dir / "photo.jpg"
    if not photo_path.exists():
        raise FileNotFoundError(f"Reference photo not found: {photo_path}")

    profile = load_profile(PETS_DIR, pet_name)
    from config import TFT_WIDTH, TFT_HEIGHT, ANIMATION_FPS

    for state in PROMPTS:
        prompt = build_prompt(state, profile)
        print(f"  Generating '{state}' clip...")
        video_url = generate_clip(photo_path, prompt)
        output_dir = pet_dir / "animations" / state
        count = extract_frames(video_url, output_dir, TFT_WIDTH, TFT_HEIGHT, ANIMATION_FPS)
        print(f"    → {count} frames saved to {output_dir}")
```

- [ ] **Step 2: Write uploader.py**

Create `ai-pet/generation/uploader.py`:

```python
import functools
import http.server
import threading
from pathlib import Path
from config import UPLOADER_PORT


class FrameUploader:
    """Serves the animations/ directory over HTTP so ESP32 can download frames."""

    def __init__(self, animations_dir: Path, port: int = UPLOADER_PORT) -> None:
        self._dir = animations_dir
        self.port = port
        self._server: http.server.HTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> str:
        handler = functools.partial(
            http.server.SimpleHTTPRequestHandler,
            directory=str(self._dir),
        )
        self._server = http.server.HTTPServer(("", self.port), handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return f"http://localhost:{self.port}"

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server = None
```

- [ ] **Step 3: Smoke-test uploader manually**

```bash
cd ai-pet
python -c "
from pathlib import Path
from generation.uploader import FrameUploader
import time
u = FrameUploader(Path('pets'), port=8766)
url = u.start()
print('Serving at', url)
time.sleep(2)
u.stop()
print('Stopped OK')
"
```

Expected: prints `Serving at http://localhost:8766` then `Stopped OK`.

- [ ] **Step 4: Commit**

```bash
git add ai-pet/generation/generator.py ai-pet/generation/uploader.py
git commit -m "feat: add asset generator orchestrator and frame uploader"
```

---

### Task 10: STT — Whisper

**Files:**
- Create: `ai-pet/stt.py`
- Create: `ai-pet/tests/test_stt.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/test_stt.py`:

```python
import struct
from unittest.mock import patch, MagicMock
from stt import AudioBuffer


def _pcm(duration_s: float = 0.1, rate: int = 16000) -> bytes:
    n = int(duration_s * rate)
    return struct.pack(f"<{n}h", *([0] * n))


def test_buffer_starts_empty():
    buf = AudioBuffer()
    assert buf._chunks == []


def test_append_adds_chunks():
    buf = AudioBuffer()
    buf.append(b"\x00\x01")
    buf.append(b"\x02\x03")
    assert len(buf._chunks) == 2


def test_clear_empties_buffer():
    buf = AudioBuffer()
    buf.append(b"\x00")
    buf.clear()
    assert buf._chunks == []


def test_transcribe_returns_empty_string_when_no_chunks():
    buf = AudioBuffer()
    result = buf.transcribe()
    assert result == ""


def test_transcribe_calls_whisper_and_strips_whitespace():
    buf = AudioBuffer()
    buf.append(_pcm(0.1))

    with patch("stt._get_model") as mock_fn:
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {"text": "  hello world  "}
        mock_fn.return_value = mock_model
        result = buf.transcribe()

    assert result == "hello world"


def test_transcribe_clears_temp_wav_file():
    from pathlib import Path
    buf = AudioBuffer()
    buf.append(_pcm(0.1))
    tmp_files_before = set(Path(".").glob("*.wav"))

    with patch("stt._get_model") as mock_fn:
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {"text": "test"}
        mock_fn.return_value = mock_model
        buf.transcribe()

    tmp_files_after = set(Path(".").glob("*.wav"))
    assert tmp_files_after == tmp_files_before
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/test_stt.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Write stt.py**

Create `ai-pet/stt.py`:

```python
import tempfile
import wave
from pathlib import Path
from typing import Optional

import whisper

from config import WHISPER_MODEL

_model: Optional[whisper.Whisper] = None


def _get_model() -> whisper.Whisper:
    global _model
    if _model is None:
        _model = whisper.load_model(WHISPER_MODEL)
    return _model


class AudioBuffer:
    """Accumulates raw 16-bit PCM chunks from the ESP32 microphone."""

    def __init__(self, sample_rate: int = 16000, channels: int = 1) -> None:
        self.sample_rate = sample_rate
        self.channels = channels
        self._chunks: list[bytes] = []

    def append(self, chunk: bytes) -> None:
        self._chunks.append(chunk)

    def clear(self) -> None:
        self._chunks.clear()

    def transcribe(self) -> str:
        if not self._chunks:
            return ""
        raw_pcm = b"".join(self._chunks)
        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                tmp_path = Path(f.name)
            with wave.open(str(tmp_path), "wb") as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)       # 16-bit PCM
                wf.setframerate(self.sample_rate)
                wf.writeframes(raw_pcm)
            result = _get_model().transcribe(str(tmp_path))
            return result["text"].strip()
        finally:
            if tmp_path:
                tmp_path.unlink(missing_ok=True)
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/test_stt.py -v
```

Expected: 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/stt.py ai-pet/tests/test_stt.py
git commit -m "feat: add Whisper AudioBuffer for speech-to-text"
```

---

### Task 11: TTS — Edge TTS

**Files:**
- Create: `ai-pet/tts.py`
- Create: `ai-pet/tests/test_tts.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/test_tts.py`:

```python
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
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/test_tts.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Write tts.py**

Create `ai-pet/tts.py`:

```python
import asyncio
import io
import edge_tts

DEFAULT_VOICE = "en-US-AriaNeural"


async def _synthesize(text: str, voice: str) -> bytes:
    communicate = edge_tts.Communicate(text, voice)
    buf = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.write(chunk["data"])
    return buf.getvalue()


def synthesize(text: str, voice: str = DEFAULT_VOICE) -> bytes:
    """Converts text to audio bytes using Edge TTS. Returns raw audio data."""
    return asyncio.run(_synthesize(text, voice))
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/test_tts.py -v
```

Expected: 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/tts.py ai-pet/tests/test_tts.py
git commit -m "feat: add Edge TTS synthesis"
```

---

### Task 12: LLM — DeepSeek Client

**Files:**
- Create: `ai-pet/llm.py`
- Create: `ai-pet/tests/test_llm.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/test_llm.py`:

```python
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
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/test_llm.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Write llm.py**

Create `ai-pet/llm.py`:

```python
import json
from typing import Optional
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

_client: Optional[OpenAI] = None

_SYSTEM_TEMPLATE = (
    "You are {pet_name}, a {pet_type}. {summary}\n"
    "Traits: {traits}.\n"
    "Mannerisms: {mannerisms}.\n\n"
    "Respond naturally as this pet. Keep replies short (1-3 sentences).\n"
    'Always reply with valid JSON: {{"emotion": "<neutral|happy|sad|surprised>", "reply": "<your response>"}}'
)


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    return _client


def _build_system_prompt(profile: dict) -> str:
    return _SYSTEM_TEMPLATE.format(
        pet_name=profile.get("pet_name", "Pet"),
        pet_type=profile.get("pet_type", "pet"),
        summary=profile.get("summary", ""),
        traits=", ".join(profile.get("traits", [])),
        mannerisms=", ".join(profile.get("mannerisms", [])),
    )


def get_response(text: str, profile: dict) -> dict[str, str]:
    """Sends user text to DeepSeek, returns {"emotion": ..., "reply": ...}."""
    response = _get_client().chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": _build_system_prompt(profile)},
            {"role": "user", "content": text},
        ],
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/test_llm.py -v
```

Expected: 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/llm.py ai-pet/tests/test_llm.py
git commit -m "feat: add DeepSeek LLM client with pet personality injection"
```

---

### Task 13: WebSocket Server

**Files:**
- Create: `ai-pet/server.py`
- Create: `ai-pet/tests/test_server.py`

- [ ] **Step 1: Write the failing tests**

Create `ai-pet/tests/test_server.py`:

```python
import pytest
from unittest.mock import patch, MagicMock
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
         patch("server.synthesize", return_value=b"audio_data"):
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
         patch("server.synthesize", return_value=b"audio"):
        state, audio = await _process_audio(buf, _PROFILE)
    assert state == PetState.IDLE


@pytest.mark.asyncio
async def test_process_audio_maps_sad_to_sad():
    from stt import AudioBuffer
    buf = AudioBuffer()
    buf.append(b"\x00" * 100)
    with patch("server.transcribe_buffer", return_value="bad news"), \
         patch("server.get_response", return_value={"emotion": "sad", "reply": "whimper"}), \
         patch("server.synthesize", return_value=b"audio"):
        state, audio = await _process_audio(buf, _PROFILE)
    assert state == PetState.SAD
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd ai-pet && pytest tests/test_server.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Write server.py**

Create `ai-pet/server.py`:

```python
import asyncio
import json
from typing import Optional

import websockets
from websockets.server import WebSocketServerProtocol

from config import WS_PORT, PETS_DIR, ACTIVE_PET, SLEEP_TIMEOUT
from stt import AudioBuffer
from llm import get_response
from tts import synthesize
from pet_state import PetStateMachine, PetState
from generation.profile_manager import load_profile

_EMOTION_TO_STATE: dict[str, PetState] = {
    "neutral":   PetState.IDLE,
    "happy":     PetState.HAPPY,
    "sad":       PetState.SAD,
    "surprised": PetState.SURPRISED,
}


def transcribe_buffer(buf: AudioBuffer) -> str:
    return buf.transcribe()


async def _process_audio(
    buf: AudioBuffer, profile: dict
) -> tuple[PetState, bytes]:
    """Transcribes buffer, calls LLM, synthesises TTS. Returns (final_state, audio_bytes)."""
    text = transcribe_buffer(buf)
    if not text:
        return PetState.IDLE, b""
    result = get_response(text, profile)
    emotion = result.get("emotion", "neutral")
    reply = result.get("reply", "")
    audio_bytes = synthesize(reply)
    return _EMOTION_TO_STATE.get(emotion, PetState.IDLE), audio_bytes


async def _handle(ws: WebSocketServerProtocol) -> None:
    if not ACTIVE_PET:
        raise RuntimeError("ACTIVE_PET is not set in .env")

    profile = load_profile(PETS_DIR, ACTIVE_PET)
    sm = PetStateMachine()
    buf = AudioBuffer()
    sleep_task: Optional[asyncio.Task] = None

    async def send_state(state: PetState) -> None:
        sm.force(state)
        await ws.send(json.dumps({"type": "set_state", "state": state.value}))

    async def _sleep_timer() -> None:
        await asyncio.sleep(SLEEP_TIMEOUT)
        await send_state(PetState.SLEEPING)

    def reset_sleep() -> None:
        nonlocal sleep_task
        if sleep_task:
            sleep_task.cancel()
        sleep_task = asyncio.create_task(_sleep_timer())

    reset_sleep()

    async for message in ws:
        if isinstance(message, bytes):
            buf.append(message)
            continue

        data = json.loads(message)
        msg_type = data.get("type")

        if msg_type == "ready":
            await send_state(PetState.IDLE)

        elif msg_type == "audio_start":
            reset_sleep()
            buf.clear()
            await send_state(PetState.LISTENING)

        elif msg_type == "audio_end":
            await send_state(PetState.THINKING)
            final_state, audio_bytes = await _process_audio(buf, profile)
            if audio_bytes:
                await send_state(PetState.TALKING)
                await ws.send(audio_bytes)
                await send_state(final_state)
                await asyncio.sleep(1.5)
            await send_state(PetState.IDLE)
            reset_sleep()


async def _serve() -> None:
    async with websockets.serve(_handle, "0.0.0.0", WS_PORT):
        print(f"AI Pet server listening on ws://0.0.0.0:{WS_PORT}")
        await asyncio.Future()


def start() -> None:
    asyncio.run(_serve())
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
pytest tests/test_server.py -v
```

Expected: 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add ai-pet/server.py ai-pet/tests/test_server.py
git commit -m "feat: add WebSocket server with full voice interaction pipeline"
```

---

### Task 14: Main CLI Entry Point

**Files:**
- Create: `ai-pet/main.py`

- [ ] **Step 1: Write main.py**

Create `ai-pet/main.py`:

```python
import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(prog="ai-pet", description="AI Pet — desktop controller")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("run", help="Start the WebSocket server (runtime mode)")

    setup = sub.add_parser("setup", help="Run setup pipeline for a pet")
    setup.add_argument("pet_name", help="Folder name under pets/ (e.g. buddy)")
    setup.add_argument(
        "--analyse-only", action="store_true",
        help="Only analyse new videos, skip clip generation"
    )

    upload = sub.add_parser("upload", help="Serve animation frames for ESP32 download")
    upload.add_argument("pet_name", help="Folder name under pets/ (e.g. buddy)")

    args = parser.parse_args()

    if args.command == "run":
        from server import start
        start()

    elif args.command == "setup":
        from generation.generator import run_analysis, run_generation
        print(f"[setup] Analysing videos for '{args.pet_name}'...")
        profile = run_analysis(args.pet_name)
        print(f"[setup] Profile updated: {profile.get('summary', '(no summary yet)')}")
        if not args.analyse_only:
            print("[setup] Generating animation clips (this may take a few minutes)...")
            run_generation(args.pet_name)
            print("[setup] Done. Run 'python main.py upload <pet_name>' to serve frames to ESP32.")

    elif args.command == "upload":
        import time
        from pathlib import Path
        from config import PETS_DIR, UPLOADER_PORT
        from generation.uploader import FrameUploader
        animations_dir = PETS_DIR / args.pet_name / "animations"
        if not animations_dir.exists():
            print(f"Error: {animations_dir} does not exist. Run setup first.", file=sys.stderr)
            sys.exit(1)
        uploader = FrameUploader(animations_dir, port=UPLOADER_PORT)
        url = uploader.start()
        print(f"[upload] Serving frames at {url}")
        print("[upload] Point your ESP32 to this address. Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            uploader.stop()
            print("[upload] Stopped.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Smoke-test the CLI help**

```bash
cd ai-pet && python main.py --help
```

Expected output includes: `run`, `setup`, `upload` subcommands listed.

```bash
python main.py setup --help
```

Expected output includes `pet_name` and `--analyse-only` options.

- [ ] **Step 3: Run the full test suite**

```bash
pytest -v
```

Expected: all tests PASS. Note the count — it should be 35+.

- [ ] **Step 4: Commit**

```bash
git add ai-pet/main.py
git commit -m "feat: add main CLI with run/setup/upload subcommands"
```

---

## Usage Summary

```bash
# One-time setup: put pet photo at pets/buddy/photo.jpg
# Put videos at pets/buddy/videos/video_001.mp4 etc.

# Analyse videos and update personality profile
python main.py setup buddy --analyse-only

# Generate all 8 animation clips and extract frames (costs ~$0.40-0.80 total)
python main.py setup buddy

# Serve frames for ESP32 to download (keep running while ESP32 boots)
python main.py upload buddy

# Start the runtime voice server (ESP32 connects here)
python main.py run
```

> **Next: Plan 2 — ESP32 Firmware** covers the Arduino C++ firmware: WiFi/WebSocket client, I2S mic streaming, JPEG frame animation on TFT, and I2S audio playback.
