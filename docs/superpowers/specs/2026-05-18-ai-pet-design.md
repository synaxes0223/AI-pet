# AI Pet Loader — Design Spec
_Date: 2026-05-18_

## Overview

A two-part system that brings a digital twin of a real pet to life on an ESP32 with a small TFT display. The **desktop Python app** is the brain: it listens for voice, understands commands via DeepSeek, and generates speech. The **ESP32** is the body: it displays pre-made pet animations, records audio from a microphone, and plays back TTS audio through a speaker. The two communicate over WiFi via WebSocket.

This app is a **loader** — it plays pre-made animation assets. Model/asset creation from real pet photos is a separate, out-of-scope process.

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

| File | Responsibility |
|---|---|
| `main.py` | Entry point; starts WebSocket server |
| `server.py` | WebSocket server; routes incoming messages, orchestrates pipeline |
| `stt.py` | Whisper (local): assembles audio chunks → text |
| `llm.py` | DeepSeek API (OpenAI-compatible): text → response text + emotion tag |
| `tts.py` | Edge TTS: response text → audio bytes (WAV/MP3) |
| `pet_state.py` | Tracks current animation state; prevents conflicting state transitions |
| `config.py` | Loads `.env` (API key, server port, Whisper model size) |

### Dependencies

```
websockets        — async WebSocket server
openai-whisper    — local speech-to-text (runs on desktop CPU/GPU)
openai            — DeepSeek API client (OpenAI-compatible base URL)
edge-tts          — Microsoft neural TTS, free, no API key
python-dotenv     — .env loading
numpy             — audio buffer assembly
```

### Configuration (`.env`)

```
DEEPSEEK_API_KEY=...
DEEPSEEK_BASE_URL=https://api.deepseek.com
WS_PORT=8765
WHISPER_MODEL=base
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

- Training or generating pet animation assets (separate pipeline)
- Multiple simultaneous ESP32 devices
- Mobile app or remote access
- Custom wake word (voice is always active when connected)
