# ============================================================
# client/websocket_client.py  —  Async WebSocket client
# ============================================================

import asyncio
import json
import threading
from typing import Callable, Optional

import websockets


class WebSocketClient:
    """
    Non-blocking WebSocket client for use with a Tkinter GUI.
    Runs the asyncio event loop in a background daemon thread so
    GUI responsiveness is never blocked.
    """

    def __init__(
        self,
        uri: str,
        username: str,
        on_message: Callable[[dict], None],
    ) -> None:
        self.uri = uri
        self.username = username
        self.on_message = on_message
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self._loop: asyncio.AbstractEventLoop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._connect())

    async def _connect(self) -> None:
        try:
            async with websockets.connect(self.uri) as ws:
                self._ws = ws
                # Authenticate
                await ws.send(json.dumps({
                    "action":   "auth",
                    "username": self.username,
                }))
                async for raw in ws:
                    try:
                        payload = json.loads(raw)
                        self.on_message(payload)
                    except json.JSONDecodeError:
                        pass
        except Exception as exc:
            self.on_message({"error": str(exc)})

    def send(self, to: str, body: str) -> None:
        """Queue a message to be sent over the WebSocket."""
        if self._ws and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(
                self._ws.send(json.dumps({
                    "action": "msg",
                    "to":     to,
                    "body":   body,
                })),
                self._loop,
            )

    def close(self) -> None:
        if self._ws:
            asyncio.run_coroutine_threadsafe(self._ws.close(), self._loop)
