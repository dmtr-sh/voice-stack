# 06. Переменные окружения (`VA_*`)

Переменные окружения имеют наивысший приоритет и переопределяют значения из `configs/*.json` при запуске сервера.

## Сервер и сеть

| Переменная | По умолчанию | Описание |
| :--- | :--- | :--- |
| `VA_HOST` | `0.0.0.0` | Адрес прослушивания FastAPI сервера |
| `VA_PORT` | `8003` | Порт API, Web UI и CLI |
| `VA_SHARE_PROVIDERS` | `true` | Разрешить выдачу списка провайдеров (`GET /api/v1/providers`) |
| `VA_PEERS` | — | Список URL соседних узлов через запятую для синхронизации при старте |

## Модели и провайдеры

| Переменная | По умолчанию | Описание |
| :--- | :--- | :--- |
| `VA_ASR_PROVIDER` | `lfm3_omni` | ID активного провайдера распознавания речи |
| `VA_ASR_MODEL` | `lfm3` | Движок ASR (`lfm3` или `whisper`) |
| `VA_WHISPER_MODEL` | `small` | Размер локальной модели Whisper (`tiny`, `base`, `small`, `medium`) |
| `VA_WHISPER_DIR` | `./models/whisper` | Каталог кэша моделей Whisper |
| `VA_BRAIN_ID` | `lfm3_omni` | ID активного провайдера LLM |
| `VA_LLM_MODEL` | `lfm3-omni` | Имя модели LLM |
| `VA_LLM_URL` | — | Переопределить `base_url` активного LLM-провайдера |
| `VA_LLM_API_KEY` | `none` | API-ключ для активного LLM-провайдера |
| `VA_TTS_PROVIDER` | `lfm3_omni` | ID активного провайдера синтеза речи |
| `VA_TTS_MODEL` | `lfm3` | Движок TTS (`lfm3` или `piper`) |
| `VA_PIPER_MODEL` | — | Путь к `.onnx` файлу голосовой модели Piper |
| `VA_LFM_URI` | `ws://127.0.0.1:8082/v1/realtime` | WebSocket URI сервера LFM3-Omni |

## Режимы работы и аудио

| Переменная | По умолчанию | Описание |
| :--- | :--- | :--- |
| `VA_LANG` | `auto` | Язык распознавания и ответа (`auto`, `ru`, `en`) |
| `VA_TTS_LANG` | `auto` | Язык озвучивания (`auto`, `ru`, `en`) |
| `VA_SEARCH` | `false` | Включить веб-поиск перед ответом LLM (`true` / `false`) |
| `VA_OMNI` | `false` | Включить сквозной режим Speech-to-Speech (`true` / `false`) |
| `VA_INPUT_DEVICE` | `default` | Индекс или подстрока имени микрофона |
| `VA_OUTPUT_DEVICE` | `default` | Индекс или подстрока имени устройства вывода |
| `VA_ASR_16K` | `true` | Пресет `16 кГц` и обрезка хвоста тишины на входе ASR |
| `VA_VOICE_THRESHOLD` | `220` | Порог амплитуды VAD для начала записи |
| `VA_SILENCE_SEC` | `1.2` | Длительность тишины для завершения фразы (сек) |
| `VA_MIC_GAIN` | `2.5` | Программное усиление микрофона |

