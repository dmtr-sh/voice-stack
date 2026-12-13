import asyncio
import json
from typing import Callable
import httpx
import websockets

class AssistantClientNet:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.ws_url = (
            self.base_url.replace("http://", "ws://").replace("https://", "wss://")
            + "/api/v1/events"
        )

    async def request(self, method: str, path: str, payload: dict | None = None):
        async with httpx.AsyncClient() as client:
            await client.request(method, f"{self.base_url}{path}", json=payload, timeout=8.0)

    async def send_command(self, action: str):
        await self.request("POST", "/api/v1/command", {"action": action})

    async def patch_active(self, key: str, value):
        await self.request("PATCH", "/api/v1/setting", {"active": {key: value}})

    async def patch_section(self, section: str, data: dict):
        await self.request("PATCH", "/api/v1/setting", {section: data})

    async def discover_models(self, brain_id: str):
        await self.request("POST", f"/api/v1/brains/discover?brain_id={brain_id}")

    async def replay_stage(self, stage: str):
        await self.request("POST", f"/api/v1/replay/{stage}")

    async def abort_stage(self, stage: str):
        await self.request("POST", f"/api/v1/abort/{stage}")

    async def reset_profiler(self):
        await self.request("POST", "/api/v1/profiler/reset")

    async def send_frame(self, tag: str, text: str, mode: str):
        await self.request("POST", f"/api/v1/frames/{tag}", {"text": text, "mode": mode})

    async def listen_events(self, on_message: Callable):
        while True:
            try:
                async with websockets.connect(self.ws_url) as ws:
                    async for raw in ws:
                        try:
                            await on_message(json.loads(raw))
                        except Exception:
                            pass
            except Exception:
                await asyncio.sleep(2.0)
