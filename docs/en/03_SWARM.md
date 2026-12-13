# 03. Docker Swarm Deployment (`docker stack`)

## Swarm Requirements
1. All `volumes` paths must be **absolute** (`./` and `~/` are not supported).
2. Disable the built-in `HEALTHCHECK` on `llama.cpp:server` when changing its port via `LLAMA_ARG_PORT`.

## Example `voice-stack.yml`
```yaml
version: "3.8"

services:
  assistant:
    image: voice-assistant:1.2
    networks:
      - hostnet
    environment:
      - PULSE_SERVER=unix:/run/user/1000/pulse/native
      - VA_HOST=0.0.0.0
      - VA_PORT=8003
      - VA_LFM_URI=ws://127.0.0.1:8088/v1/realtime
      - VA_LLM_URL=http://127.0.0
      - VA_PEERS=http://192.168.1.42:8003
    volumes:
      - /run/user/1000/pulse/native:/run/user/1000/pulse/native
      - /ABS/PATH/TO/PROJECT/configs:/app/configs
      - /ABS/PATH/TO/PROJECT/logs:/app/logs
    deploy:
      replicas: 1
      restart_policy:
        condition: on-failure
      placement:
        constraints:
          - node.role == manager

networks:
  hostnet:
    external: true
    name: host
```

## Stack Commands
```bash
docker swarm init
docker stack deploy -c voice-stack.yml va
docker service ls
docker service logs -f va_assistant
```
