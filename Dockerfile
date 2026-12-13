FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app
RUN uv venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt ./
RUN uv pip install --no-cache -r requirements.txt

FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libportaudio2 libasound2 libasound2-data libasound2-plugins \
    alsa-utils pulseaudio-utils libgomp1 vulkan-tools \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VA_HOST="0.0.0.0" \
    VA_PORT="8003" \
    VA_SHARE_PROVIDERS="true" \
    VA_ASR_16K="true" \
    VA_PIPER_MODEL="/app/models/piper/ru_RU-irina-medium.onnx"

WORKDIR /app
COPY api_server.py cli.py tui_client.py ./
COPY core/ ./core/
COPY engines/ ./engines/
COPY checks/ ./checks/
COPY tui/ ./tui/
COPY web/ ./web/
COPY configs/*.json ./configs/
COPY models/piper/ ./models/piper/

EXPOSE 8003
CMD ["python", "api_server.py"]
