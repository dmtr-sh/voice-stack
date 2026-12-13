# Project Context: Voice Assistant Server + Web / TUI / CLI

## 1. Architecture
Modular Python 3.12 voice assistant server for Linux (Debian / Docker / Swarm) supporting a 3-stage pipeline (`ASR -> LLM -> TTS`) and Speech-to-Speech passthrough (`LFM3-Omni`).

### Directory Structure
* `api_server.py` — FastAPI REST + WebSocket (`/api/v1/events`) + static serving for `web/`.
* `cli.py` — CLI management and diagnostics utility via REST API.
* `tui_client.py` + `tui/` — Textual console UI (`app.py`, `network.py`, `panels.py`, `sync.py`, `widgets/`).
* `core/` — server runtime core:
  * `state.py` — centralized in-memory state, config loader (`*.example.json` fallback + `VA_*` ENV overrides), WebSocket pub/sub.
  * `pipeline.py` — pipeline orchestrator and external input worker.
  * `stage_runners.py` — stage execution (`run_asr`, `run_llm`, `run_tts`, `run_omni`) with profiling hooks.
  * `control.py` — runtime commands (`interrupt`, `pause`, `resume`) and live settings patches.
  * `replay.py` — stage replay manager (`asr`, `dict`, `llm`, `tts`, `omni`) using cached `last_inputs`.
  * `stage_abort.py` — safe per-stage abort manager closing active WebSocket/HTTP transports cleanly.
  * `audio_io.py` & `audio_dsp.py` — PortAudio capture/playback, 16 kHz ASR preset downsampling, trailing silence trimming.
  * `model_manager.py` — lazy model loader (Whisper/Piper) and OpenAI-compatible `/v1/models` discovery.
  * `provider_registry.py`, `provider_sync.py`, `peer_sync.py`, `quality_metrics.py` — unified capability-tagged provider registry (`asr`, `llm`, `tts`) and federated peer sync with hop tracking and latency metrics.
  * `profiler.py`, `prof_table.py`, `sys_monitor.py` — stage wall/CPU profiler and host resource monitor.
* `engines/` — inference & search drivers (`asr_engine.py`, `llm_engine.py`, `tts_engine.py`, `search_engine.py`, `text_utils.py`).
* `checks/` — modular diagnostics (`host_hw.py`, `host_audio.py`, `provider_check.py`, `config_check.py`, `rest_check.py`, `runner.py`).
* `web/` — zero-dependency browser UI (`index.html`, `js/api.js`, `js/layout.js`, `js/render.js`, `js/ws.js`).
* `configs/` — JSON configurations (`providers.example.json`, `peers.example.json`, `layout.json`, `dictionary.json`, `monitoring.json`).
* `docs/` — modular documentation (`QUICKSTART.md`, `00_OVERVIEW.md` .. `06_ENV_VARS.md`).

## 2. Coding & Collaboration Rules
* **No partial diffs on large files**: output complete, self-contained modules or clearly split blocks to avoid indentation breakage.
* **Module size limit**: keep individual modules compact (~80–120 lines); split larger files into functional submodules inside `core/`, `engines/`, `checks/`, `tui/`, or `web/js/`.
* **Line endings & whitespace**: strictly LF (`\n`), UTF-8, no trailing whitespace.
* **Git hygiene**: never commit private IPs, API keys, or local paths; use `*.example.json` templates and `VA_*` environment variables.

