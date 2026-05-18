import asyncio
import json
from typing import Optional

import websockets
from websockets.server import WebSocketServerProtocol

from config import WS_PORT, PETS_DIR, ACTIVE_PET, SLEEP_TIMEOUT
from stt import AudioBuffer
from llm import get_response
from tts import synthesize, synthesize_async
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
    audio_bytes = await synthesize_async(reply)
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
