"""OBS WebSocket client (obs-websocket 5.x protocol used by OBS 28+).

The client is intentionally small and dependency-light (uses the `websockets`
package). It never logs the password. All operations are local.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import secrets
import struct
from typing import Any

import websockets

from app.core.config import get_settings

log = logging.getLogger("app.obs")


class ObsConnectionError(Exception):
    pass


def _auth_secret(password: str, salt: str) -> str:
    secret = base64.b64encode(
        hashlib.sha256((password + salt).encode()).digest()
    ).decode()
    return secret


def _auth_response(secret: str, challenge: str) -> str:
    resp = base64.b64encode(
        hashlib.sha256((secret + challenge).encode()).digest()
    ).decode()
    return resp


class ObsClient:
    def __init__(self, host: str | None = None, port: int | None = None, password: str | None = None):
        s = get_settings()
        self.host = host or s.obs_ws_host
        self.port = port or s.obs_ws_port
        self.password = password if password is not None else s.obs_ws_password
        self._ws: Any = None
        self._req_id = 0

    @property
    def url(self) -> str:
        return f"ws://{self.host}:{self.port}"

    async def connect(self) -> None:
        try:
            self._ws = await websockets.connect(self.url, max_size=None)
        except Exception as e:
            raise ObsConnectionError(f"Cannot connect to OBS at {self.url}: {e}") from e
        hello = await self._recv()
        if hello.get("op") != 0:  # Hello
            raise ObsConnectionError("Unexpected first message from OBS.")
        d = hello.get("d", {})
        auth = d.get("authentication")
        if auth:
            if not self.password:
                raise ObsConnectionError("OBS requires a password but none is configured.")
            secret = _auth_secret(self.password, auth["salt"])
            resp = _auth_response(secret, auth["challenge"])
            await self._send({"op": 1, "d": {"rpcVersion": 1, "authentication": resp}})
        else:
            await self._send({"op": 1, "d": {"rpcVersion": 1}})
        identified = await self._recv()
        if identified.get("op") != 2:  # Identified
            raise ObsConnectionError(f"OBS identification failed: {identified}")
        log.info("Connected to OBS WebSocket.")

    async def _send(self, obj: dict) -> None:
        await self._ws.send(__import__("json").dumps(obj))

    async def _recv(self) -> dict:
        import json
        return json.loads(await self._ws.recv())

    async def call(self, request_type: str, request_data: dict | None = None) -> dict:
        if self._ws is None:
            raise ObsConnectionError("Not connected to OBS.")
        self._req_id += 1
        rid = self._req_id
        await self._send(
            {"op": 6, "d": {"requestType": request_type, "requestId": str(rid), "requestData": request_data or {}}}
        )
        while True:
            msg = await self._recv()
            if msg.get("op") == 7:  # RequestResponse
                d = msg.get("d", {})
                if str(d.get("requestId")) == str(rid):
                    if not d.get("requestStatus", {}).get("result", False):
                        raise ObsConnectionError(
                            f"OBS request {request_type} failed: {d.get('requestStatus')}"
                        )
                    return d.get("responseData", {})
            # ignore events (op 5) and other messages

    async def close(self) -> None:
        if self._ws is not None:
            await self._ws.close()
            self._ws = None

    # --- Convenience wrappers ---
    async def get_version(self) -> dict:
        return await self.call("GetVersion")

    async def get_scene_list(self) -> dict:
        return await self.call("GetSceneList")

    async def set_current_scene(self, scene_name: str) -> None:
        await self.call("SetCurrentProgramScene", {"sceneName": scene_name})

    async def get_stream_status(self) -> dict:
        return await self.call("GetStreamStatus")

    async def get_record_status(self) -> dict:
        return await self.call("GetRecordStatus")

    async def start_recording(self) -> None:
        await self.call("StartRecord")

    async def stop_recording(self) -> dict:
        return await self.call("StopRecord")

    async def start_streaming(self) -> None:
        await self.call("StartStream")

    async def stop_streaming(self) -> None:
        await self.call("StopStream")


async def _smoke_test() -> None:
    """Best-effort connectivity probe used by diagnostics."""
    c = ObsClient()
    try:
        await c.connect()
        v = await c.get_version()
        log.info("OBS version: %s", v.get("obsVersion"))
        await c.close()
        return True
    except ObsConnectionError as e:
        log.warning("OBS smoke test failed: %s", e)
        return False