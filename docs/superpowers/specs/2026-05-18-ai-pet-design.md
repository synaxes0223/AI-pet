# AI Pet Loader — Design Spec
_Date: 2026-05-18_

## Overview

A system that brings a digital twin of a real pet to life on an ESP32 with a small TFT display. It has two modes:

**Setup mode** — user provides pet photos/videos. The app analyses the videos with Gemini to build a personality profile, then generates animation clips via fal.ai (Kling), extracts JPEG frames, and uploads them to the ESP32.

**Runtime mode** — the desktop Python app listens for voice, understands commands via DeepSeek (using the pet's personality profile as context), and generates speech via Edge TTS. The ESP32 displays the matching animation and plays the audio. They communicate over WiFi via WebSocket.

---

## Hardware

| Component | Detail |
|---|---|
| MCU | ESP32 (any variant with PSRAM preferred) |
| Display | Small TFT (e.g. ILI9341, 240×320) via SPI |
| Microphone | I2S MEMS mic (e.g. INMP441) |
| Speaker | I2S DAC + amplifier (e.g. MAX98357A) |
| Storage | Internal SPIFFS / LittleFS for animation frames |
| Connectivity | WiFi (connects to local network) |

---

## Architecture

```
User voice
  → ESP32 I2S mic
  → WebSocket stream (WiFi)
  → Desktop Python server
      → Whisper STT → text
      → DeepSeek API → response text + emotion tag
      → Edge TTS → audio bytes
  → WebSocket: set_state + play_audio → ESP32
  → ESP32: TFT animation + I2S speaker playback
  → returns to idle
```

The desktop is the WebSocket **server**. The ESP32 is the **client** — it connects on boot and stays connected.

---

## Desktop Python App

### Modules

**Runtime (root)**

| File | Responsibility |
|---|---|
| `main.py` | Entry point; starts WebSocket server |
| `server.py` | WebSocket server; routes incoming messages, orchestrates pipeline |
| `stt.py` | Whisper (local): assembles audio chunks → text |
| `llm.py` | DeepSeek API (OpenAI-compatible): text → response text + emotion tag; injects pet personality from profile |
| `tts.py` | Edge TTS: response text → audio bytes (WAV) |
| `pet_state.py` | Tracks current animation state; prevents conflicting state transitions |
| `config.py` | Loads `.env` (API keys, server port, Whisper model size, active pet name) |

**Setup / Generation (`generation/`)**

| File | Responsibility |
|---|---|
| `generator.py` | Orchestrates full setup pipeline: analyse → generate clips → extract frames |
| `video_analyser.py` | Sends video to Gemini 2.0 Flash; extracts behaviour/personality JSON |
| `profile_manager.py` | Loads, merges, and saves `profile.json` per pet; accumulates across sessions |
| `fal_client.py` | fal.ai API: sends pet photo + enriched prompt → gets MP4 clip URL |
| `frame_extractor.py` | OpenCV: downloads MP4, extracts frames at 12 fps, resizes to TFT resolution, saves as JPEG |
| `prompt_templates.py` | Editable base motion prompts per animation state; merged with pet profile traits at generation time |
| `uploader.py` | Serves generated frames over HTTP so ESP32 can download them on first boot |

### Dependencies

```
websockets          — async WebSocket server
openai-whisper      — local speech-to-text (runs on desktop CPU/GPU)
openai              — DeepSeek API client (OpenAI-compatible base URL)
edge-tts            — Microsoft neural TTS, free, no API key
python-dotenv       — .env config loading
numpy               — audio buffer assembly
fal-client          — fal.ai API (Kling image-to-video generation)
google-generativeai — Gemini 2.0 Flash (video behaviour analysis)
opencv-python       — frame extraction from generated MP4 clips
```

### Configuration (`.env`)

```
DEEPSEEK_API_KEY=...
DEEPSEEK_BASE_URL=https://api.deepseek.com
FAL_KEY=...
GEMINI_API_KEY=...
WS_PORT=8765
WHISPER_MODEL=base
ACTIVE_PET=buddy
```

### LLM Prompt Contract

DeepSeek is prompted to return a JSON response with two fields:

```json
{
  "emotion": "happy",
  "reply": "Of course! I'll fetch the ball right away!"
}
```

Valid emotion values (mood only): `neutral`, `happy`, `sad`, `surprised`. The desktop maps `neutral` → `idle` animation. States `listening`, `thinking`, and `talking` are system-driven and never returned by DeepSeek. The `reply` field is passed to Edge TTS.

---

## Pet Profile System

Each pet has a dedicated folder under `pets/<pet_name>/`. The profile is cumulative — every new video analysed merges into `profile.json` without overwriting previous data.

### Folder Structure

```
pets/
  buddy/
    profile.json          ← merged personality profile (grows over time)
    photo.jpg             ← reference photo used for clip generation
    videos/               ← original videos submitted for analysis
      video_001.mp4
      video_002.mp4
    analysis/             ← raw Gemini output per video
      analysis_001.json
      analysis_002.json
    animations/           ← generated JPEG frames, ESP32-ready
      idle/               frame_001.jpg … frame_N.jpg
      listening/
      thinking/
      talking/
      happy/
      surprised/
      sleeping/
      sad/
```

### profile.json Schema

```json
{
  "pet_name": "Buddy",
  "pet_type": "dog",
  "breed": "Golden Retriever",
  "traits": ["playful", "energetic", "curious"],
  "mannerisms": [
    "tilts head when confused",
    "wags tail in wide circles when excited",
    "sits and stares when wanting attention"
  ],
  "triggers": ["gets excited at the word 'walk'"],
  "summary": "High-energy golden retriever, loves attention, very expressive...",
  "videos_analysed": 2,
  "last_updated": "2026-05-18"
}
```

New video analyses are merged into the existing profile by `profile_manager.py` — traits and mannerisms are deduplicated; the summary is regenerated from the combined data.

### How the Profile Gets Used

- **Clip generation**: `traits` and `mannerisms` are appended to each fal.ai prompt so the generated animation reflects the real pet's movement style.
- **AI personality**: The `summary` and `traits` are injected into the DeepSeek system prompt so the AI pet responds in character:
  > *"You are Buddy, a playful Golden Retriever. You are energetic and curious. You tilt your head when confused and get very excited about walks..."*

---

## Asset Generation Pipeline

Run once per pet during setup, or re-run after adding new videos. Produces the JPEG frame sets that get uploaded to ESP32.

### Steps

1. **Analyse video(s)** — `video_analyser.py` sends each new video in `pets/<pet>/videos/` to Gemini 2.0 Flash with a structured prompt asking for traits, mannerisms, and a personality summary. Raw JSON saved to `analysis/`.

2. **Merge profile** — `profile_manager.py` merges the new analysis into `profile.json`, deduplicating traits and regenerating the summary.

3. **Generate clips** — `fal_client.py` calls fal.ai (Kling image-to-video model) for each of the 8 animation states. Each call sends:
   - `image`: `pets/<pet>/photo.jpg`
   - `prompt`: `STYLE_PREFIX + PROMPTS[state] + " " + joined(profile.traits + profile.mannerisms)`
   - Returns: MP4 clip URL (~2–3 seconds)

4. **Extract frames** — `frame_extractor.py` downloads each MP4, extracts frames at 12 fps using OpenCV, resizes to TFT resolution (240×240), saves as JPEG to `pets/<pet>/animations/<state>/`.

5. **Upload to ESP32** — `uploader.py` serves the `animations/` folder over HTTP. ESP32 downloads all frames on first boot (or when it receives a `reload_assets` command).

### Prompt Template Example (`prompt_templates.py`)

```python
STYLE_PREFIX = "cute animated pet, consistent character, loopable, soft lighting, "

PROMPTS = {
    "idle":      "resting calmly, slow breathing, gentle eye blink, subtle movement",
    "listening": "ears perked up, alert and attentive, head slightly tilted",
    "thinking":  "head tilted to side, thoughtful expression, eyes shifting",
    "talking":   "mouth moving as if speaking, engaged expression",
    "happy":     "tail wagging excitedly, bouncing, joyful expression, tongue out",
    "surprised": "eyes wide open, ears back, startled expression",
    "sleeping":  "eyes closed, slow breathing, fully relaxed, peaceful",
    "sad":       "drooping ears, downward gaze, slow movement, dejected",
}
```

The profile's `traits` and `mannerisms` are appended at generation time. Users can edit `PROMPTS` to tune the output.

---

## ESP32 Firmware

### Source Files

| File | Responsibility |
|---|---|
| `main.ino` | Setup + main loop; state machine |
| `wifi_ws.h` | WiFi connection + WebSocket client (ArduinoWebSockets or similar) |
| `mic.h` | I2S mic init; records chunks; VAD (silence detection) to detect speech start/end |
| `display.h` | SPIFFS frame loader; cycles JPEG frames for current animation state |
| `speaker.h` | I2S audio playback; buffers received audio and plays via DAC |
| `config.h` | WiFi SSID/password, desktop server IP and port |

### SPIFFS File Layout

```
/animations/
  idle/        frame_001.jpg … frame_N.jpg
  listening/   frame_001.jpg … frame_N.jpg
  thinking/    frame_001.jpg … frame_N.jpg
  talking/     frame_001.jpg … frame_N.jpg
  happy/       frame_001.jpg … frame_N.jpg
  surprised/   frame_001.jpg … frame_N.jpg
  sleeping/    frame_001.jpg … frame_N.jpg
  sad/         frame_001.jpg … frame_N.jpg
/config.json   (WiFi + server IP, can override config.h at runtime)
```

Frames are JPEG images sized to match TFT resolution (e.g. 240×240 or 240×320). The display module loops through frames at a configurable FPS (default: 12 fps).

---

## Animation States

| State | Description | Trigger |
|---|---|---|
| `idle` | Calm, slow breathing, occasional blink | Default; no activity |
| `listening` | Ears up, alert, eyes wide | Voice activity detected on mic |
| `thinking` | Head tilt, eyes moving | DeepSeek request in flight |
| `talking` | Mouth moving | TTS audio playing on speaker |
| `happy` | Tail wag, bouncy, squinting eyes | Positive emotion from DeepSeek |
| `surprised` | Eyes wide, ears back | Surprise emotion from DeepSeek |
| `sleeping` | Eyes closed, slow breathing | No voice for 5+ minutes |
| `sad` | Droopy ears, slow movement | Sad/negative emotion from DeepSeek |

State transitions are managed by `pet_state.py` on the desktop. The ESP32 always obeys `set_state` commands from the desktop immediately.

---

## WebSocket Message Protocol

Two frame types are used:
- **Text frames** — always JSON command/event messages
- **Binary frames** — always raw audio data (PCM chunks from mic, or WAV from desktop)

### ESP32 → Desktop

```json
{ "type": "ready" }
{ "type": "audio_start" }
{ "type": "audio_end" }
```
Plus raw **binary frames** containing PCM audio chunks streamed from the I2S mic.

### Desktop → ESP32

```json
{ "type": "set_state", "state": "listening" }
{ "type": "set_state", "state": "thinking" }
{ "type": "set_state", "state": "talking" }
{ "type": "set_state", "state": "idle" }
```
Plus a raw **binary frame** containing WAV audio data sent after `set_state: talking`.

### Full Conversation Sequence

1. ESP32 sends `ready` on connect → desktop confirms, ESP32 starts `idle` loop
2. Mic detects voice → ESP32 sends `audio_start`
3. Desktop sends `set_state: listening`
4. ESP32 streams `audio_chunk` frames until silence → sends `audio_end`
5. Desktop assembles chunks → Whisper → text
6. Desktop sends `set_state: thinking`
7. Desktop calls DeepSeek → gets `{ emotion, reply }`
8. Desktop calls Edge TTS → gets audio bytes
9. Desktop sends `set_state: talking` + `play_audio` (binary)
10. ESP32 plays talking animation + audio; on finish → desktop sends `set_state: idle`

---

## Error Handling

- **WiFi disconnect**: ESP32 retries connection every 5s; displays `idle` animation offline
- **WebSocket disconnect**: ESP32 reconnects automatically; desktop logs warning
- **Whisper failure**: desktop sends `set_state: idle` and skips the cycle
- **DeepSeek API error**: desktop retries once; on second failure sends `set_state: idle`
- **SPIFFS missing frames**: display module falls back to `idle` state

---

## Out of Scope

- Multiple simultaneous ESP32 devices
- Mobile app or remote access
- Custom wake word (voice is always active when connected)
- Real-time on-device generation (all generation runs on desktop during setup)
