# ============================================================
# server/websocket_server.py  —  Real-time broadcast server
# ============================================================

import asyncio
import json
import os
import sys
import time

import websockets
from websockets.server import WebSocketServerProtocol

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import WS_PORT

# username -> websocket mapping for targeted delivery
_clients: dict[str, WebSocketServerProtocol] = {}


async def _handler(ws: WebSocketServerProtocol) -> None:
    """
    Protocol:
      connect  → client sends  {"action":"auth","token":"<jwt>","username":"<name>"}
      message  → client sends  {"action":"msg","to":"<name>","body":"<text>"}
      server   → sends         {"from":"<name>","body":"<text>","ts":<unix>}
    """
    username: str | None = None
    try:
        async for raw in ws:
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                await ws.send(json.dumps({"error": "invalid json"}))
                continue

            action = payload.get("action")

            if action == "auth":
                # Basic registration — production would verify JWT here
                username = payload.get("username", f"anon_{id(ws)}")
                _clients[username] = ws
                await ws.send(json.dumps({"status": "authenticated", "user": username}))

            elif action == "msg":
                if username is None:
                    await ws.send(json.dumps({"error": "not authenticated"}))
                    continue

                target = payload.get("to")
                body = payload.get("body", "")
                envelope = json.dumps({
                    "from": username,
                    "body": body,
                    "ts": time.time(),
                })

                if target and target in _clients:
                    # Direct message
                    try:
                        await _clients[target].send(envelope)
                    except websockets.exceptions.ConnectionClosed:
                        del _clients[target]
                else:
                    # Broadcast to all other connected clients
                    dead = []
                    for name, peer in _clients.items():
                        if name != username:
                            try:
                                await peer.send(envelope)
                            except websockets.exceptions.ConnectionClosed:
                                dead.append(name)
                    for d in dead:
                        _clients.pop(d, None)

            else:
                await ws.send(json.dumps({"error": f"unknown action: {action}"}))

    finally:
        if username and username in _clients:
            del _clients[username]


async def run() -> None:
    print(f"[WS] WebSocket server starting on port {WS_PORT} …")
    async with websockets.serve(_handler, "0.0.0.0", WS_PORT):
        await asyncio.Future()   # run forever


if __name__ == "__main__":
    asyncio.run(run())
