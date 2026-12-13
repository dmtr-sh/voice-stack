# 01. Host Setup (Debian)

## 1. System Packages & Python venv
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

## 2. Prepare Configuration Files
* configs/providers.json
* configs/peers.json

## 3. Verify Hardware & Run
```bash
python cli.py check host
python api_server.py
python tui_client.py --url http://127.0.0.1:8003
```
