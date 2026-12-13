# 02. Docker Build & Run

## 1. Build Image
```bash
docker build -t voice-assistant:1.2 .
```

## 2. Run Container with Host Audio (PulseAudio / PipeWire)
```bash
docker run -d --name voice-assistant --restart unless-stopped \
  --network host \
  -e PULSE_SERVER=unix:/run/user/\$(id -u)/pulse/native \
  -e VA_PORT=8003 \
  -e VA_LFM_URI=ws://127.0.0.1:8082/v1/realtime \
  -e VA_LLM_URL=http://127.0.0 \
  -v /run/user/(id -u)/pulse/native:/run/user/(id -u)/pulse/native \
  -v "\$(pwd)/configs:/app/configs" \
  -v "\$(pwd)/logs:/app/logs" \
  voice-assistant:1.2
```

## 3. Container Management
```bash
docker exec -it voice-assistant python tui_client.py
docker exec voice-assistant python cli.py check all
docker logs -f voice-assistant
```
