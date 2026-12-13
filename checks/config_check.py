import json
import os
import httpx
from checks.provider_check import check_ws_port

def check_providers_config(path: str = "configs/providers.json") -> list[dict]:
    if not os.path.exists(path):
        return [{"name": f"Config {path}", "ok": False, "detail": "File not found"}]
    try:
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
    except Exception as e:
        return [{"name": f"Parse {path}", "ok": False, "detail": str(e)}]

    results = []
    for pid, p in doc.get("providers", {}).items():
        driver = p.get("driver", "")
        cfg_models = [m["id"] if isinstance(m, dict) else str(m) for m in p.get("models", [])]

        if driver == "faster_whisper":
            results.append({"name": f"[{pid}] Whisper", "ok": True, "detail": f"models: {', '.join(cfg_models)}"})
            continue
        if driver == "piper_local":
            paths = [m.get("path", "") for m in p.get("models", []) if isinstance(m, dict)]
            ok = all(os.path.exists(pth) for pth in paths if pth)
            results.append({"name": f"[{pid}] Piper ONNX", "ok": ok, "detail": ", ".join(paths) or "path not set"})
            continue

        ws_uri = p.get("ws_uri")
        if ws_uri:
            ws_ok = check_ws_port(ws_uri)
            results.append({"name": f"[{pid}] WS {ws_uri}", "ok": ws_ok, "detail": "port reachable" if ws_ok else "port unreachable"})

        base_url = p.get("base_url", "").rstrip("/")
        if base_url:
            headers = {"Authorization": f"Bearer {p.get('api_key')}"} if p.get("api_key") not in (None, "", "none") else {}
            try:
                with httpx.Client(timeout=4.0) as client:
                    r = client.get(f"{base_url}/models", headers=headers)
                    r.raise_for_status()
                    data = r.json()
                    items = data.get("data") or data.get("models") or []
                    remote = {x.get("id") or x.get("name") for x in items if isinstance(x, dict)}
                    missing = [m for m in cfg_models if remote and m not in remote]
                    ok = len(missing) == 0
                    det = "all configured models found" if ok else f"missing on server: {', '.join(missing)}"
                    results.append({"name": f"[{pid}] API {base_url}", "ok": ok, "detail": det})
            except Exception as e:
                results.append({"name": f"[{pid}] API {base_url}", "ok": False, "detail": str(e)})
    return results
