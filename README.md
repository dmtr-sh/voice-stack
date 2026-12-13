# Voice Assistant Server (Web / TUI / CLI)

Modular Python 3.12 voice assistant server for Linux, Docker, and Docker Swarm supporting both a classic 3-stage pipeline (`ASR -> LLM -> TTS`) and Speech-to-Speech passthrough (`LFM3-Omni`), real-time profiling, per-stage replay/abort, and federated peer model discovery.

**[English Documentation](docs/en/QUICKSTART.md)** | **[Документация на русском](docs/ru/QUICKSTART.md)**

## Key Features
* **Flexible Pipeline**: switch live between `3-Stage` (`Whisper / LFM3` -> `OpenAI-compat LLM + Web Search` -> `Piper / LFM3`) and `Omni S2S` (`LFM3-Omni`).
* **Multi-Client Control**: Web UI (`http://127.0.0.1:8003`), Textual TUI (`tui_client.py`), and REST CLI (`cli.py`).
* **Per-Stage Replay & Safe Abort**: re-run (`↻`) any stage using cached inputs or force-abort (`✕`) hung WebSocket/HTTP calls without breaking subsequent turns.
* **ASR Input Optimization**: `16kHz` capture preset with multiple-rate selection (`16/32/48 kHz`) and trailing silence trimming.
* **Federated Provider Registry**: capability-tagged providers (`asr`, `llm`, `tts`) with peer sync, hop limits, availability probes, and latency metrics.
* **Built-in Diagnostics**: `python cli.py check all` verifies CPU SIMD/Vulkan, audio devices, configs, and REST endpoints.

## Screenshots

| Web Monitor | Console TUI |
| :---: | :---: |
| ![Web UI](docs/assets/web_ui.png) | ![TUI Client](docs/assets/tui_ui.png) |


## Quick Start
Prepare Configuration Files:
* configs/providers.json
* configs/peers.json

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

python api_server.py
```

## License
Distributed under the [MIT License](LICENSE).

## Development & Credits
* **Concept, Architecture, Integration & Testing**: D.Shershakov
* **Code Generation**: Built with AI assistance (Google Gemini)
