import copy
import json
import os
import socket
from typing import Any
from urllib.parse import urlparse, urlunparse
import requests
from core.provider_registry import build_provider_views, is_local_endpoint
from core.quality_metrics import build_quality_index, resolve_model_quality

def _rewrite_local_url(url: str, remote_ip: str) -> str:
    if not url or not remote_ip or is_local_endpoint(remote_ip):
        return url
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host not in ("127.0.0.1", "localhost", "0.0.0.0"):
        return url
    netloc = f"{remote_ip}:{parsed.port}" if parsed.port else remote_ip
    return urlunparse(parsed._replace(netloc=netloc))

def _probe_provider_active(p: dict[str, Any]) -> bool:
    base_url = p.get("base_url", "").rstrip("/")
    ws_uri = p.get("ws_uri", "")
    if base_url:
        try:
            api_key = p.get("api_key", "none")
            headers = {"Authorization": f"Bearer {api_key}"} if api_key and api_key != "none" else {}
            r = requests.get(f"{base_url}/models", headers=headers, timeout=2.0)
            if r.status_code < 500:
                return True
        except Exception:
            pass
    target = ws_uri or base_url
    if target:
        parsed = urlparse(target)
        if parsed.hostname and parsed.port:
            try:
                with socket.create_connection((parsed.hostname, parsed.port), timeout=1.5):
                    return True
            except Exception:
                return False
    return False

class ProviderSyncManager:
    def __init__(self, state, profiler=None, config_path: str = "configs/providers.json"):
        self.state = state
        self.profiler = profiler
        self.config_path = config_path

    def is_sharing_enabled(self) -> bool:
        return bool(self.state.cfg.get("active", {}).get("share_providers", True))

    def export_catalog(self, include_inactive: bool = True) -> dict[str, Any]:
        if not self.is_sharing_enabled():
            raise PermissionError("Provider catalog sharing is disabled (share_providers=false)")

        q_idx = build_quality_index(self.profiler)
        exported: dict[str, Any] = {}
        for pid, p in self.state.cfg.get("providers", {}).items():
            if not include_inactive and not p.get("active", True):
                continue
            item = copy.deepcopy(p)
            item.setdefault("hops", 0)
            item.setdefault("active", True)

            models = []
            latencies = []
            for m in item.get("models_meta", []):
                m_q = resolve_model_quality(m["id"], q_idx) or m.get("quality")
                if isinstance(m_q, dict) and m_q.get("avg_ms") is not None:
                    latencies.append(m_q["avg_ms"])
                models.append({"id": m["id"], "roles": m.get("roles", []), "quality": m_q})

            item["models"] = models
            item["quality"] = {"avg_ms": round(sum(latencies) / len(latencies), 1)} if latencies else item.get("quality", None)
            item.pop("models_meta", None)
            exported[pid] = item

        return {
            "sharing_enabled": True,
            "count": len(exported),
            "providers": exported,
            "prompts": self.state.cfg.get("brains_cfg", {}).get("prompts", {}),
        }

    def import_catalog(self, payload: dict[str, Any], source_ip: str, persist: bool = False) -> dict[str, Any]:
        incoming = payload.get("providers", payload) if isinstance(payload, dict) else {}
        if not isinstance(incoming, dict):
            raise ValueError("Expected 'providers' dictionary")

        max_hops = int(self.state.cfg.get("peers", {}).get("max_hops", 2))
        current = self.state.cfg.setdefault("providers", {})
        ep_index = {
            (p.get("base_url") or p.get("ws_uri") or f"local:{pid}").rstrip("/"): pid
            for pid, p in current.items()
        }

        added, updated, skipped_hops = [], [], []
        for raw_pid, raw_p in incoming.items():
            if not isinstance(raw_p, dict):
                continue
            new_hops = int(raw_p.get("hops", 0)) + 1
            if new_hops > max_hops:
                skipped_hops.append(raw_pid)
                continue

            p = copy.deepcopy(raw_p)
            if p.get("base_url"):
                p["base_url"] = _rewrite_local_url(p["base_url"], source_ip)
            if p.get("ws_uri"):
                p["ws_uri"] = _rewrite_local_url(p["ws_uri"], source_ip)

            p["hops"] = new_hops
            p["active"] = _probe_provider_active(p)
            p.setdefault("quality", None)

            ep_key = (p.get("base_url") or p.get("ws_uri") or "").rstrip("/")
            if ep_key and ep_key in ep_index:
                existing_id = ep_index[ep_key]
                existing = current[existing_id]
                existing["active"] = p["active"]
                existing["hops"] = min(int(existing.get("hops", 99)), new_hops)
                if p.get("quality") is not None:
                    existing["quality"] = p["quality"]
                ex_models = {m["id"]: m for m in existing.get("models_meta", [])}
                for m in p.get("models", []):
                    mid = m["id"] if isinstance(m, dict) else str(m)
                    if mid not in ex_models:
                        ex_models[mid] = m if isinstance(m, dict) else {"id": mid, "roles": p.get("capabilities", []), "quality": None}
                    elif isinstance(m, dict) and m.get("quality") is not None:
                        ex_models[mid]["quality"] = m["quality"]
                existing["models"] = list(ex_models.values())
                updated.append(existing_id)
            else:
                new_id = raw_pid if raw_pid not in current else f"{raw_pid}_{source_ip.replace('.', '_')}"
                p["name"] = f"{p.get('name', raw_pid)} [via {source_ip}]"
                current[new_id] = p
                if ep_key:
                    ep_index[ep_key] = new_id
                added.append(new_id)

        self._rebuild_views()
        if persist:
            self.save_to_disk()

        self.state.log_system(
            f"Imported from {source_ip}: +{len(added)}, updated: {len(updated)}, skipped (hops>{max_hops}): {len(skipped_hops)}"
        )
        return {
            "status": "ok",
            "source_ip": source_ip,
            "max_hops": max_hops,
            "added": added,
            "deduplicated": updated,
            "skipped_hops": skipped_hops,
            "total": len(current),
        }

    def _rebuild_views(self):
        raw = {
            "providers": self.state.cfg.get("providers", {}),
            "prompts": self.state.cfg.get("brains_cfg", {}).get("prompts", {}),
        }
        views = build_provider_views(raw)
        self.state.cfg["providers"] = views["providers"]
        self.state.cfg["brains_cfg"] = views["brains_cfg"]
        self.state.cfg["asr_tts"] = views["asr_tts"]
        self.state.emit("settings_update", self.state.get_settings())

    def save_to_disk(self) -> dict[str, Any]:
        os.makedirs(os.path.dirname(self.config_path) or ".", exist_ok=True)
        clean_providers: dict[str, Any] = {}
        for pid, p in self.state.cfg.get("providers", {}).items():
            item = copy.deepcopy(p)
            models = []
            for m in item.get("models_meta", []):
                m_clean = {"id": m["id"], "roles": m.get("roles", [])}
                if m.get("path"):
                    m_clean["path"] = m["path"]
                if m.get("quality") is not None:
                    m_clean["quality"] = m["quality"]
                models.append(m_clean)
            item["models"] = models
            item.pop("models_meta", None)
            clean_providers[pid] = item

        doc = {
            "providers": clean_providers,
            "prompts": self.state.cfg.get("brains_cfg", {}).get("prompts", {}),
        }
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)

        self.state.log_system(f"Providers saved to {self.config_path}")
        return {"status": "ok", "path": self.config_path, "providers_count": len(clean_providers)}
