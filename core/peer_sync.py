from typing import Any
from urllib.parse import urlparse
import requests
from core.state import load_json

class PeerNetworkSync:
    def __init__(self, state, provider_sync, peers_path: str = "configs/peers.json"):
        self.state = state
        self.sync = provider_sync
        self.peers_path = peers_path
        self.state.cfg["peers"] = load_json(
            peers_path, {"sync_on_startup": True, "auto_persist": False, "timeout_sec": 3.0, "urls": []}
        )

    def pull_from_peer(self, peer_url: str, persist: bool | None = None) -> dict[str, Any]:
        clean_url = peer_url.strip().rstrip("/")
        if not clean_url.startswith(("http://", "https://")):
            clean_url = f"http://{clean_url}"

        pcfg = self.state.cfg.get("peers", {})
        timeout = float(pcfg.get("timeout_sec", 3.0))
        do_persist = bool(pcfg.get("auto_persist", False)) if persist is None else persist

        resp = requests.get(f"{clean_url}/api/v1/providers", timeout=timeout)
        resp.raise_for_status()
        data = resp.json()

        source_ip = urlparse(clean_url).hostname or ""
        res = self.sync.import_catalog(data, source_ip=source_ip, persist=do_persist)
        res["peer_url"] = clean_url
        return res

    def sync_all(self, peer_url: str | None = None, persist: bool | None = None) -> dict[str, Any]:
        targets = [peer_url] if peer_url else list(self.state.cfg.get("peers", {}).get("urls", []))
        results = []
        for url in targets:
            if not url:
                continue
            try:
                results.append(self.pull_from_peer(url, persist=persist))
            except Exception as e:
                self.state.log_system(f"Peer sync failed for {url}: {e}")
                results.append({"status": "error", "peer_url": url, "detail": str(e)})
        return {"status": "ok", "synced": len(results), "results": results}
