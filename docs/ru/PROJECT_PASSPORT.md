# Контекст проекта: Voice Assistant Server + Web / TUI / CLI

## 1. Архитектура
Модульный голосовой ассистент на Python 3.12 для Linux (Debian / Docker / Swarm) с поддержкой 3-стадийного конвейера (`ASR -> LLM -> TTS`) и сквозного режима Speech-to-Speech (`LFM3-Omni`).

### Структура директорий
* `api_server.py` — FastAPI REST + WebSocket (`/api/v1/events`) + раздача статики `web/`.
* `cli.py` — CLI-утилита управления и диагностики через REST API.
* `tui_client.py` + `tui/` — консольный интерфейс на Textual (`app.py`, `network.py`, `panels.py`, `sync.py`, `widgets/`).
* `core/` — ядро сервера:
  * `state.py` — централизованное состояние в памяти, загрузка конфигов (`*.example.json` fallback + `VA_*` ENV-переменные), WebSocket pub/sub.
  * `pipeline.py` — оркестратор конвейера и обработчик внешних входов.
  * `stage_runners.py` — выполнение стадий (`run_asr`, `run_llm`, `run_tts`, `run_omni`) с замерами профайлера.
  * `control.py` — команды управления (`interrupt`, `pause`, `resume`) и обновление настроек на лету.
  * `replay.py` — повторный запуск стадий (`asr`, `dict`, `llm`, `tts`, `omni`) на кэшированных данных `last_inputs`.
  * `stage_abort.py` — безопасный сброс зависших запросов с принудительным закрытием активных WebSocket/HTTP-соединений.
  * `audio_io.py` и `audio_dsp.py` — захват/воспроизведение PortAudio, пресет `16 кГц` и обрезка хвоста тишины.
  * `model_manager.py` — ленивая загрузка Whisper/Piper и автообнаружение моделей `/v1/models`.
  * `provider_registry.py`, `provider_sync.py`, `peer_sync.py`, `quality_metrics.py` — единый реестр провайдеров с маркировкой возможностей (`asr`, `llm`, `tts`) и федеративная синхронизация между узлами.
  * `profiler.py`, `prof_table.py`, `sys_monitor.py` — профайлер времени стадий и мониторинг ресурсов хоста.
* `engines/` — драйверы моделей и поиска (`asr_engine.py`, `llm_engine.py`, `tts_engine.py`, `omni_engine.py`, `search_engine.py`, `text_utils.py`).
* `checks/` — модульная диагностика (`host_hw.py`, `host_audio.py`, `provider_check.py`, `config_check.py`, `rest_check.py`, `runner.py`).
* `web/` — браузерный интерфейс без зависимостей (`index.html`, `js/api.js`, `js/layout.js`, `js/render.js`, `js/ws.js`).
* `configs/` — JSON-конфигурации (`server.json`, `audio.json`, `providers.json`, `peers.json`, `layout.json`, `dictionary.json`, `monitoring.json`).
* `docs/` — двуязычная документация (`docs/en/` и `docs/ru/`).

## 2. Правила работы с кодом
* Выдавать только целые небольшие модули (~80–120 строк) без точечных патчей по длинным файлам.
* Новые функции выносить в отдельные модули внутри `core/`, `engines/`, `checks/`, `tui/` или `web/js/`.
* Строго соблюдать окончания строк LF (`\n`), UTF-8 и отсутствие пробелов в конце строк.
