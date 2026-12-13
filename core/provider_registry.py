from typing import Any
from urllib.parse import urlparse

LOCAL_HOSTS = {"127.0.0.1", "localhost", "0.0.0.0", "::1", ""}

def is_local_endpoint(url: str) -> bool:
    if not url:
        return True
    host = (urlparse(url).hostname or "").lower()
    return host in LOCAL_HOSTS

def infer_initial_hops(p: dict[str, Any]) -> int:
    if "hops" in p and isinstance(p["hops"], int):
        return p["hops"]
    ep = p.get("base_url") or p.get("ws_uri") or ""
    return 0 if is_local_endpoint(ep) else 1

def _normalize_models(raw_models: list, default_roles: list[str]) -> list[dict]:
    out = []
    for m in raw_models:
        if isinstance(m, str):
            out.append({"id": m, "roles": list(default_roles), "quality": None})
        elif isinstance(m, dict) and "id" in m:
            item = dict(m)
            item.setdefault("roles", list(default_roles))
            item.setdefault("quality", None)
            out.append(item)
    return out

def build_provider_views(raw: dict[str, Any]) -> dict[str, Any]:
    providers = raw.get("providers", {})
    prompts = raw.get("prompts", {})

    brains: dict[str, Any] = {}
    lfm_uri = "ws://localhost:8082/v1/realtime"
    whisper_cfg = {"model": "small", "dir": "path1/whisper"}
    piper_cfg = {"model": ""}

    for pid, p in providers.items():
        caps = p.get("capabilities", [])
        models_meta = _normalize_models(p.get("models", []), caps)
        p["models_meta"] = models_meta
        p["hops"] = infer_initial_hops(p)
        p.setdefault("active", True)
        p.setdefault("quality", None)

        if p.get("driver") == "lfm_realtime" and p.get("ws_uri"):
            lfm_uri = p["ws_uri"]

        if p.get("driver") == "faster_whisper":
            w_ids = [m["id"] for m in models_meta if "asr" in m["roles"]]
            whisper_cfg = {"model": w_ids[0] if w_ids else "small", "dir": p.get("dir", "path1/whisper")}

        if p.get("driver") == "piper_local":
            p_models = [m for m in models_meta if "tts" in m["roles"]]
            if p_models:
                piper_cfg = {"model": p_models[0].get("path", p_models[0]["id"])}

        if "llm" in caps:
            llm_ids = [m["id"] for m in models_meta if "llm" in m["roles"]]
            brains[pid] = {
                "name": p.get("name", pid),
                "base_url": p.get("base_url", ""),
                "api_key": p.get("api_key", "none"),
                "auto_discover": p.get("auto_discover", True),
                "capabilities": caps,
                "hops": p["hops"],
                "active": p["active"],
                "models": llm_ids or [m["id"] for m in models_meta],
            }

    return {
        "providers": providers,
        "brains_cfg": {"brains": brains, "prompts": prompts},
        "asr_tts": {"lfm_uri": lfm_uri, "whisper": whisper_cfg, "piper": piper_cfg, "prompts": prompts},
    }

def providers_by_role(providers: dict[str, Any], role: str) -> dict[str, Any]:
    return {pid: p for pid, p in providers.items() if role in p.get("capabilities", [])}
