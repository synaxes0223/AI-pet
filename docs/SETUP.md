# AI Pet — setup and usage guide

Bring your real pet to life as an interactive animated character on an ESP32 display. The desktop app handles all the AI — voice recognition, personality, speech synthesis, and clip generation. The ESP32 just plays what it's told.

---

## How it works

```
You speak
  → ESP32 mic records audio
  → Sends to desktop over WiFi (WebSocket)
  → Whisper transcribes speech to text
  → DeepSeek LLM responds in your pet's personality
  → Edge TTS converts reply to audio
  → ESP32 plays matching animation + audio
```

**Setup mode** (one-time per pet): you provide a photo and some videos of your pet. The app analyses the videos with Gemini to extract personality traits, then generates 8 animation clips with fal.ai, extracts JPEG frames, and uploads them to the ESP32.

---

## Requirements

- Python 3.11+
- An ESP32 with TFT display, I2S microphone, and I2S speaker (see the [design spec](superpowers/specs/2026-05-18-ai-pet-design.md); the firmware itself is not in this repo)
- API keys: DeepSeek, fal.ai, Google Gemini

---

## Installation

```bash
cd ai-pet
pip install -r requirements.txt
```

**Windows users:** If `openai-whisper` fails to install, install PyTorch first:
```bash
pip install torch torchvision torchaudio
pip install openai-whisper
```

---

## Configuration

Copy the example env file and fill in your API keys:

```bash
cp ai-pet/.env.example ai-pet/.env
```

Edit `ai-pet/.env`:

```env
DEEPSEEK_API_KEY=your_deepseek_key
DEEPSEEK_BASE_URL=https://api.deepseek.com

FAL_KEY=your_fal_key

GEMINI_API_KEY=your_gemini_key

# The pet folder name to use at runtime
ACTIVE_PET=buddy
```

Get API keys here:
- **DeepSeek** — https://platform.deepseek.com
- **fal.ai** — https://fal.ai (used for animation clip generation)
- **Google Gemini** — https://aistudio.google.com/app/apikey

---

## Pet Setup (one-time per pet)

### 1. Create the pet folder

```
ai-pet/pets/buddy/
  photo.jpg          ← clear front-facing photo of your pet
  videos/
    video_001.mp4    ← short clips of your pet behaving naturally
    video_002.mp4
```

The folder name (`buddy`) becomes the pet's ID. Use `ACTIVE_PET=buddy` in `.env`.

### 2. Analyse videos to build personality profile

```bash
cd ai-pet
python main.py setup buddy --analyse-only
```

This sends each video to Gemini, extracts personality traits and mannerisms, and saves them to `pets/buddy/profile.json`. You can run this again after adding more videos — the profile accumulates over time.

### 3. Generate animation clips

```bash
python main.py setup buddy
```

This generates 8 animation clips (idle, listening, thinking, talking, happy, surprised, sleeping, sad) using fal.ai Kling, then extracts JPEG frames into `pets/buddy/animations/`.

**Cost:** ~$0.40–0.80 total for all 8 clips.

**Time:** ~5–10 minutes depending on fal.ai queue.

### 4. Upload frames to ESP32

```bash
python main.py upload buddy
```

This starts an HTTP server on port 8766. Point your ESP32 firmware to `http://<your-desktop-ip>:8766` to download the frames on first boot.

Press `Ctrl+C` to stop the upload server once the ESP32 has finished downloading.

---

## Runtime

Make sure your ESP32 is on the same WiFi network and has the server IP configured in `config.h`.

```bash
cd ai-pet
python main.py run
```

The server starts listening on port 8765. When the ESP32 boots and connects, it will show the `idle` animation. Talk to it — it will listen, think, and respond in your pet's voice and personality.

---

## Adding more videos later

Drop new videos into `pets/buddy/videos/` and re-run analysis:

```bash
python main.py setup buddy --analyse-only
```

The personality profile accumulates — new traits are merged in without overwriting existing ones. Re-run without `--analyse-only` if you also want to regenerate the animation clips with the updated personality.

---

## Project structure

```
ai-pet/
├── main.py                  # CLI entry point
├── config.py                # Settings loader
├── server.py                # WebSocket server (runtime)
├── stt.py                   # Whisper speech-to-text
├── llm.py                   # DeepSeek LLM client
├── tts.py                   # Edge TTS synthesis
├── pet_state.py             # Animation state machine
├── .env.example             # Configuration template
├── requirements.txt
├── generation/
│   ├── generator.py         # Setup pipeline orchestrator
│   ├── video_analyser.py    # Gemini video analysis
│   ├── profile_manager.py   # Pet profile CRUD
│   ├── fal_client.py        # fal.ai Kling API
│   ├── frame_extractor.py   # OpenCV frame extraction
│   ├── prompt_templates.py  # Animation prompts
│   └── uploader.py          # HTTP frame server for ESP32
└── pets/
    └── buddy/               # One folder per pet
        ├── profile.json
        ├── photo.jpg
        ├── videos/
        ├── analysis/
        └── animations/
```

---

## Configuration reference

| Variable | Default | Description |
|---|---|---|
| `DEEPSEEK_API_KEY` | — | DeepSeek API key (required) |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | DeepSeek endpoint |
| `FAL_KEY` | — | fal.ai API key (required for setup) |
| `GEMINI_API_KEY` | — | Google Gemini key (required for setup) |
| `WS_PORT` | `8765` | WebSocket server port |
| `WHISPER_MODEL` | `base` | Whisper model size (`tiny`, `base`, `small`, `medium`) |
| `ACTIVE_PET` | — | Pet folder name to use at runtime |
| `PETS_DIR` | `pets/` | Root folder for all pet data |
| `TFT_WIDTH` | `240` | Display width in pixels |
| `TFT_HEIGHT` | `240` | Display height in pixels |
| `ANIMATION_FPS` | `12` | Frame rate for animations |
| `SLEEP_TIMEOUT` | `300` | Seconds of silence before sleeping (5 min) |
| `UPLOADER_PORT` | `8766` | HTTP port for frame upload server |

**Whisper model sizes** (tradeoff between speed and accuracy):
- `tiny` — fastest, less accurate
- `base` — good balance for most setups
- `small` — better accuracy, ~2x slower
- `medium` — best accuracy, requires more RAM/GPU

---

## Running tests

```bash
cd ai-pet
pytest -v
```

All 49 tests should pass.
