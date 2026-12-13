# 05. Справочник REST API и WebSocket

## Состояние и управление
* `GET /api/v1/status` — текущая стадия, пауза, телеметрия, содержимое фреймов и настройки.
* `POST /api/v1/command` — управление конвейером: `{"action": "interrupt" | "pause" | "resume"}`.
* `GET /api/v1/setting` — получить текущие настройки и списки провайдеров в памяти.
* `PATCH /api/v1/setting` — обновить секции настроек (`active`, `audio`, `search`, `monitoring`, `dictionary`).

## Фреймы, повтор и сброс стадий
* `GET /api/v1/frames/{tag}` — прочитать содержимое окна (`messages`, `asr_raw`, `asr_text`, `system_log`).
* `POST /api/v1/frames/{tag}` — записать текст во фрейм или отправить на вход стадии (`in_asr`, `in_llm`, `in_tts`): `{"text": "...", "mode": "replace" | "append"}`.
* `POST /api/v1/replay/{stage}` — перезапустить стадию (`asr`, `dict`, `llm`, `tts`, `omni`) с последними входными данными.
* `POST /api/v1/abort/{stage}` — принудительно сбросить зависший/ошибочный запрос стадии (`asr`, `llm`, `tts`, `all`) с закрытием активного соединения.

## Провайдеры и профайлер
* `GET /api/v1/providers?include_inactive=true` — выдача каталога провайдеров (`hops`, `active`, `quality`). Возвращает `403` при `share_providers=false`.
* `POST /api/v1/providers/import` — импорт каталога с подменой `127.0.0.1`/`localhost` на IP источника, проверкой доступности и дедупликацией.
* `POST /api/v1/providers/sync` — синхронизация со списком `peers.json` или с указанным `{"peer_url": "...", "persist": true}`.
* `POST /api/v1/providers/save` — сохранить реестр провайдеров из памяти в `configs/providers.json`.
* `POST /api/v1/brains/discover?brain_id=...` — опросить `/v1/models` у LLM-провайдера.
* `POST /api/v1/profiler/reset` — сбросить статистику замеров.

## WebSocket событий
* `WS /api/v1/events` — поток JSON-сообщений в реальном времени (`init`, `telemetry`, `frame_update`, `settings_update`).

