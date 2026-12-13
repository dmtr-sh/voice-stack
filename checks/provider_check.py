import socket
import time
from urllib.parse import urlparse
import httpx

def check_provider_api(base_url: str, api_key: str = "none") -> list[dict]:
    url = base_url.rstrip("/")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key and api_key != "none" else {}
    models_url = url if url.endswith("/models") else f"{url}/models"
    t0 = time.monotonic()
    try:
        with httpx.Client(timeout=5.0) as client:
            r = client.get(models_url, headers=headers)
            r.raise_for_status()
            ms = round((time.monotonic() - t0) * 1000, 1)
            data = r.json()
            items = data.get("data") or data.get("models") or (data if isinstance(data, list) else [])
            ids = [x.get("id") or x.get("name") if isinstance(x, dict) else str(x) for x in items]
            return [{"name": f"API {url}", "ok": True, "detail": f"{ms} ms | models: {len(ids)} ({', '.join(ids[:4])})"}]
    except Exception as e:
        return [{"name": f"API {url}", "ok": False, "detail": str(e)}]

def benchmark_provider_model(base_url: str, model: str, api_key: str = "none") -> list[dict]:
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}"} if api_key and api_key != "none" else {}
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Reply with one word: ok"}],
        "max_tokens": 16,
        "temperature": 0.0,
    }
    t0 = time.monotonic()
    try:
        with httpx.Client(timeout=30.0) as client:
            r = client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            elapsed = max(0.001, time.monotonic() - t0)
            data = r.json()
            reply = data["choices"][0]["message"]["content"].strip()
            tokens = data.get("usage", {}).get("completion_tokens") or max(1, len(reply) // 3)
            tps = round(tokens / elapsed, 1)
            return [{"name": f"LLM Benchmark [{model}]", "ok": True, "detail": f"{round(elapsed * 1000)} ms (~{tps} tok/s) -> '{reply[:30]}'"}]
    except Exception as e:
        return [{"name": f"LLM Benchmark [{model}]", "ok": False, "detail": str(e)}]

def check_ws_port(ws_uri: str) -> bool:
    p = urlparse(ws_uri)
    if not p.hostname or not p.port:
        return False
    try:
        with socket.create_connection((p.hostname, p.port), timeout=2.0):
            return True
    except Exception:
        return False
