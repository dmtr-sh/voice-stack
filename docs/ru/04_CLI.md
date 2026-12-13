# 04. Работа с CLI (`cli.py`)

Базовый URL задаётся через `--url` или переменную `VA_PORT` (по умолчанию `http://127.0.0.1:8003`).

## Управление конвейером
```bash
python cli.py status
python cli.py cmd interrupt       # Прервать текущий запрос и очистить звук
python cli.py cmd pause           # Поставить микрофон и очередь на паузу
python cli.py cmd resume          # Возобновить работу
```

## Отправка данных и повтор стадий
```bash
python cli.py send in_llm "Привет, какая погода?"
python cli.py send in_tts "Проверка синтеза речи"
python cli.py replay asr          # Повторить ASR / Omni с последнего аудио
python cli.py replay dict         # Повторить коррекцию словаря + LLM + TTS
python cli.py replay llm          # Повторить LLM + TTS
python cli.py replay tts          # Повторить озвучку последнего ответа
```

## Настройки и синхронизация провайдеров
```bash
python cli.py set llm=qwen search=false omni_passthrough=true
python cli.py set audio.asr_preset_16k=true
python cli.py discover --brain local_llamacpp
python cli.py providers
python cli.py sync-providers                              # Со всех узлов peers.json
python cli.py sync-providers http://192.168.1.42:8003 --save
python cli.py save-providers
```

## Диагностика (`check`)
```bash
python cli.py check host                                  # CPU (AVX/Vulkan) и аудио
python cli.py check config                                # Проверка providers.json
python cli.py check api --format json                     # Тест REST API в JSON
python cli.py check provider --provider-url http://127.0.0 --model qwen
python cli.py check all                                   # Полная проверка
```

