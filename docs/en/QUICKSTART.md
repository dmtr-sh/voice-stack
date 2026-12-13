# Voice Assistant — Quick Start

## 1. Local Launch
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

python api_server.py
```
* **Web UI**: `http://127.0.0.1:8003`
* **TUI Client**: `python tui_client.py --url http://127.0.0.1:8003`
* **Diagnostics**: `python cli.py check all`

## 2. Documentation Index
* [00. Overview & Architecture](00_OVERVIEW.md)
* [01. Host Setup (Debian / venv)](01_HOST.md)
* [02. Docker Build & Run](02_DOCKER.md)
* [03. Docker Swarm Deployment](03_SWARM.md)
* [04. CLI & Diagnostics Guide](04_CLI.md)
* [05. REST API & WebSocket Reference](05_REST_API.md)
* [06. Environment Variables (`VA_*`)](06_ENV_VARS.md)

