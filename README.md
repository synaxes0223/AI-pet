# AI Pet

A voice assistant with the personality of your real pet. It learns traits from your pet's videos, then listens, replies in character, and tells a small display which animation to play.

**Python · asyncio WebSockets · Whisper · DeepSeek · Gemini · fal.ai · Edge TTS · OpenCV · pytest**

> **Status:** this repo contains the desktop app, which does all the AI work. The ESP32 firmware is designed in the [spec](docs/superpowers/specs/2026-05-18-ai-pet-design.md) but is not included here.

## How it works

**Talking to the pet**

```mermaid
flowchart LR
    A[Device mic] -->|audio over WebSocket| B[Whisper<br/>speech to text]
    B --> C[DeepSeek<br/>reply + emotion as JSON]
    C --> D[Edge TTS<br/>text to speech]
    D -->|audio| E[Device speaker]
    C -->|emotion| F[State machine<br/>picks the animation]
    F --> G[Device display]
```

**Setting up a pet, once**

```mermaid
flowchart LR
    V[Pet videos] --> W[Gemini<br/>traits + mannerisms]
    W --> P[(Personality profile)]
    P --> X[fal.ai<br/>8 animation clips]
    Y[Pet photo] --> X
    X --> Z[OpenCV<br/>JPEG frames for the device]
```

## Design decisions

- **The desktop does the heavy work:** the device only records, plays audio and shows frames, so a cheap microcontroller is enough.
- **One LLM call returns both reply and emotion:** the JSON response drives the voice and the animation together.
- **The personality comes from evidence:** traits are extracted from real videos, and new videos add to the profile without overwriting it.
- **Animations are generated in advance:** a conversation never waits for video generation.
- **Speech recognition runs locally:** Whisper runs on the desktop. The transcribed text is sent to DeepSeek.

## Quick start

```bash
cd ai-pet
pip install -r requirements.txt
cp .env.example .env                  # add your API keys
python main.py setup buddy            # analyse videos, generate animations
python main.py run                    # start the voice server
```

See the [setup guide](docs/SETUP.md) for pet folders, options and costs.

## Tests

49 tests, with external AI services mocked.

```bash
cd ai-pet
pytest -q
```

## Limitations

- A compatible WebSocket client is needed to hold a conversation, because the firmware is not in this repo.
- The server has no authentication and should only run on a trusted home network.
- It keeps no conversation memory: each reply uses the profile and the latest message.
