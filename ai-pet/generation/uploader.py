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
        if self._server is not None:
            raise RuntimeError("FrameUploader is already running")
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
            self._thread = None
