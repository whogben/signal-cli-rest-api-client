import base64
import json
from typing import AsyncIterator

import aiohttp


class SignalClient:
    """
    Client for interacting with the Signal CLI REST API.
    Each client is scoped to a single phone number.
    You an specify a user and password for basic http auth if required.
    """

    def __init__(
        self, url: str, phone: str, user: str | None = None, password: str | None = None
    ):
        self.url = url
        self.phone = phone
        self.user = user
        self.password = password

    def _ws_url(self) -> str:
        base = self.url.strip().rstrip("/")
        if base.startswith("https://"):
            base = "wss://" + base[8:]
        elif base.startswith("http://"):
            base = "ws://" + base[7:]
        elif not base.startswith(("ws://", "wss://")):
            base = "wss://" + base
        return f"{base}/v1/receive/{self.phone}"

    def _auth_headers(self) -> dict[str, str]:
        if self.user is None or self.password is None:
            return {}
        auth_string = f"{self.user}:{self.password}"
        encoded = base64.b64encode(auth_string.encode("utf-8")).decode("utf-8")
        return {"Authorization": f"Basic {encoded}"}

    async def stream_events(self) -> AsyncIterator[dict]:
        """
        Async iterator that maintains a WebSocket connection to the server
        and yields incoming event payloads (dicts) as they arrive.
        """
        ws_url = self._ws_url()
        headers = self._auth_headers()
        async with aiohttp.ClientSession() as session:
            async with session.ws_connect(
                ws_url,
                headers=headers or None,
                heartbeat=30.0,
            ) as ws:
                async for msg in ws:
                    if msg.type == aiohttp.WSMsgType.TEXT:
                        try:
                            payload = json.loads(msg.data)
                            yield payload
                        except json.JSONDecodeError:
                            continue
                    elif msg.type == aiohttp.WSMsgType.ERROR:
                        raise ConnectionError("WebSocket error") from ws.exception()
                    elif msg.type in (
                        aiohttp.WSMsgType.CLOSE,
                        aiohttp.WSMsgType.CLOSING,
                        aiohttp.WSMsgType.CLOSED,
                    ):
                        break
