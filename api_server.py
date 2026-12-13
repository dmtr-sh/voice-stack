import asyncio
from contextlib import asynccontextmanager
import os
import time
from typing import Any, Literal
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn
from core.peer_sync import PeerNetworkSync
from core.pipeline import AssistantPipeline
from core.provider_sync import ProviderSyncManager

pipe = AssistantPipeline("configs/server.json")
provider_sync = ProviderSyncManager(pipe.state, pipe.profiler, "configs/providers.json")
peer_sync = PeerNetworkSync(pipe.state, provider_sync, "configs/peers.json")

@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(pipe.models.discover_models)
    if pipe.state.cfg.get("peers", {}).get("sync_on_startup", True):
        await asyncio.to_thread(peer_sync.sync_all)
    task = asyncio.create_task(pipe.run_forever())
    yield
    task.cancel()

app = FastAPI(title="Voice Assistant API", version="1.2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.middleware("http")
async def track_api_stats(request: Request, call_next):
    t0 = time.monotonic()
    stats = pipe.state.telemetry["api_stats"]
    stats["total_requests"] += 1
    stats["last_endpoint"] = f"{request.method} {request.url.path}"
    try:
        response = await call_next(request)
        if response.status_code >= 400:
            stats["errors"] += 1
        return response
    except Exception:
        stats["errors"] += 1
        raise
    finally:
        stats["last_latency_ms"] = round((time.monotonic() - t0) * 1000, 1)
        pipe.state.emit("telemetry", {"api_stats": stats})

class CommandRequest(BaseModel):
    action: Literal["interrupt", "pause", "resume"]
    stage: str | None = None

class FrameMessageRequest(BaseModel):
    text: str
    mode: Literal["replace", "append"] = "replace"

class ProvidersImportRequest(BaseModel):
    providers: dict[str, Any]
    source_host: str | None = None
    persist: bool = False

class PeerSyncRequest(BaseModel):
    peer_url: str | None = None
    persist: bool | None = None

@app.get("/api/v1/status")
async def get_status():
    return {
        "paused": pipe.state.paused,
        "stage": pipe.state.current_stage,
        "telemetry": pipe.state.telemetry,
        "frames": pipe.state.frames,
        "settings": pipe.state.get_settings(),
    }

@app.post("/api/v1/command")
async def post_command(req: CommandRequest):
    try:
        return pipe.execute_command(req.action, req.stage)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/v1/frames/{tag}")
async def get_frame(tag: str):
    return {"tag": tag, "content": pipe.state.frames.get(tag, "")}

@app.post("/api/v1/frames/{tag}")
async def post_frame(tag: str, req: FrameMessageRequest):
    return await pipe.handle_frame_input(tag, req.text, req.mode)

@app.get("/api/v1/setting")
async def get_setting():
    return pipe.state.get_settings()

@app.patch("/api/v1/setting")
async def patch_setting(patch: dict):
    return pipe.update_settings(patch)

@app.get("/api/v1/providers")
async def get_providers(include_inactive: bool = True):
    try:
        return provider_sync.export_catalog(include_inactive=include_inactive)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

@app.post("/api/v1/providers/import")
async def import_providers(req: ProvidersImportRequest, request: Request):
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    client_ip = req.source_host or forwarded or (request.client.host if request.client else "")
    try:
        return await asyncio.to_thread(
            provider_sync.import_catalog, {"providers": req.providers}, client_ip, req.persist
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/providers/sync")
async def sync_providers(req: PeerSyncRequest | None = None):
    body = req or PeerSyncRequest()
    return await asyncio.to_thread(peer_sync.sync_all, body.peer_url, body.persist)

@app.post("/api/v1/providers/save")
async def save_providers():
    return await asyncio.to_thread(provider_sync.save_to_disk)

@app.post("/api/v1/brains/discover")
async def discover_brain_models(brain_id: str | None = None):
    return await asyncio.to_thread(pipe.models.discover_models, brain_id)

@app.post("/api/v1/replay/{stage}")
async def replay_stage(stage: str):
    try:
        return await pipe.replayer.replay(stage)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/abort/{stage}")
async def abort_stage(stage: str):
    return await pipe.abort_mgr.abort_stage(stage)

@app.post("/api/v1/profiler/reset")
async def reset_profiler():
    return pipe.profiler.reset()

@app.websocket("/api/v1/events")
async def ws_events(websocket: WebSocket):
    await websocket.accept()
    q = pipe.state.subscribe()
    try:
        await websocket.send_json({
            "type": "init",
            "data": {
                "paused": pipe.state.paused,
                "stage": pipe.state.current_stage,
                "telemetry": pipe.state.telemetry,
                "frames": pipe.state.frames,
                "settings": pipe.state.get_settings(),
            },
        })
        while True:
            await websocket.send_json(await q.get())
    except WebSocketDisconnect:
        pass
    finally:
        pipe.state.unsubscribe(q)

if os.path.isdir("web"):
    app.mount("/static", StaticFiles(directory="web"), name="static")

    @app.get("/")
    async def index():
        return FileResponse("web/index.html")

if __name__ == "__main__":
    scfg = pipe.state.cfg.get("server", {})
    uvicorn.run("api_server:app", host=scfg.get("host", "0.0.0.0"), port=scfg.get("port", 8003), reload=False)
