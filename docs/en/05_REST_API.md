# 05. REST API & WebSocket Reference

## State & Control
* `GET /api/v1/status` — current stage, pause state, telemetry, frames, and active settings.
* `POST /api/v1/command` — pipeline control: `{"action": "interrupt" | "pause" | "resume"}`.
* `GET /api/v1/setting` — fetch in-memory settings and role-filtered provider maps.
* `PATCH /api/v1/setting` — update configuration sections (`active`, `audio`, `search`, `monitoring`, `dictionary`).

## Frames, Replay & Abort
* `GET /api/v1/frames/{tag}` — read frame content (`messages`, `asr_raw`, `asr_text`, `system_log`).
* `POST /api/v1/frames/{tag}` — update frame or inject input (`in_asr`, `in_llm`, `in_tts`): `{"text": "...", "mode": "replace" | "append"}`.
* `POST /api/v1/replay/{stage}` — replay stage (`asr`, `dict`, `llm`, `tts`, `omni`) using cached inputs.
* `POST /api/v1/abort/{stage}` — abort active stage (`asr`, `llm`, `tts`, `all`) and close its active transport.

## Providers & Profiler
* `GET /api/v1/providers?include_inactive=true` — export provider catalog (`hops`, `active`, `quality`). Returns `403` when `share_providers=false`.
* `POST /api/v1/providers/import` — import remote catalog with local address rewriting, health check, hop increment, and deduplication.
* `POST /api/v1/providers/sync` — pull from `peers.json` or a specific `{"peer_url": "...", "persist": true}`.
* `POST /api/v1/providers/save` — persist in-memory providers to `configs/providers.json`.
* `POST /api/v1/brains/discover?brain_id=...` — query `/v1/models` on OpenAI-compatible providers.
* `POST /api/v1/profiler/reset` — reset profiling counters and history.

## WebSocket Events
* `WS /api/v1/events` — real-time JSON stream (`init`, `telemetry`, `frame_update`, `settings_update`).
