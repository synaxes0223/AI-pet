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


async def synthesize_async(text: str, voice: str = DEFAULT_VOICE) -> bytes:
    """Async version for use inside an already-running event loop."""
    return await _synthesize(text, voice)
