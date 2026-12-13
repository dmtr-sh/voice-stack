# Voice Assistant — Быстрый старт

Модульный голосовой ассистент на Python 3.12 с конвейером `ASR -> LLM -> TTS`, сквозным режимом `Speech-to-Speech` (LFM3-Omni), Web UI, TUI и федеративным обменом моделями.

## Быстрый запуск на хосте
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

python api_server.py
```
* **Web UI**: `http://127.0.0.1:8003`
* **TUI-клиент**: `python tui_client.py --url http://127.0.0.1:8003`
* **Диагностика**: `python cli.py check all`

## Навигация по документации
* [00. Общий функционал и архитектура](00_OVERVIEW.md)
* [01. Запуск на хосте (Debian / venv)](01_HOST.md)
* [02. Сборка и работа в Docker](02_DOCKER.md)
* [03. Развёртывание в Docker Swarm](03_SWARM.md)
* [04. Работа с CLI и диагностика](04_CLI.md)
* [05. Справочник REST API и WebSocket](05_REST_API.md)
* [06. Переменные окружения (`VA_*`)](06_ENV_VARS.md)
