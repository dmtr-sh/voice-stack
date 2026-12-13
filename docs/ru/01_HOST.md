# 01. Запуск на хосте (Debian)

## 1. Установка зависимостей
```bash
sudo apt update && sudo apt install -y \
  build-essential cmake git curl \
  libportaudio2 portaudio19-dev alsa-utils vulkan-tools \
  python3 python3-venv python3-pip

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 2. Подготовка конфигураций
Скопируйте шаблоны и при необходимости отредактируйте адреса провайдеров:
* configs/providers.json
* configs/peers.json


## 3. Проверка окружения и запуск
```bash
# Проверка CPU (AVX2/Vulkan) и звуковых устройств
python cli.py check host

# Запуск сервера (порт по умолчанию 8003)
python api_server.py

# Запуск консольного интерфейса (в соседнем терминале)
python tui_client.py --url http://127.0.0.1:8003
```

