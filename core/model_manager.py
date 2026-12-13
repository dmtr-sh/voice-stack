import threading
from core.state import CoreState
from engines import apply_dictionary, fetch_brain_models

class ModelManager:
    def __init__(self, state: CoreState):
        self.state = state
        self._whisper = None
        self._whisper_name = None
        self._piper = None
        self._piper_path = None
        self._lock = threading.Lock()

    def get_whisper(self):
        w_cfg = self.state.cfg["asr_tts"].get("whisper", {})
        w_name = w_cfg.get("model", "small")
        with self._lock:
            if self._whisper is None or self._whisper_name != w_name:
                from faster_whisper import WhisperModel
                self.state.log_system(f"Loading Whisper ({w_name})...")
                self._whisper = WhisperModel(
                    w_name, device="cpu", compute_type="int8", download_root=w_cfg.get("dir")
                )
                self._whisper_name = w_name
            return self._whisper

    def get_piper(self):
        p_path = self.state.cfg["asr_tts"].get("piper", {}).get("model", "")
        with self._lock:
            if self._piper is None or self._piper_path != p_path:
                from piper import PiperVoice
                self.state.log_system(f"Loading Piper ({p_path})...")
                self._piper = PiperVoice.load(p_path)
                self._piper_path = p_path
            return self._piper

    def postprocess_asr(self, raw_text: str) -> str:
        return apply_dictionary(raw_text, self.state.cfg.get("dictionary", {}))

    def discover_models(self, brain_id: str | None = None) -> dict:
        brains = self.state.cfg["brains_cfg"].get("brains", {})
        provs = self.state.cfg.get("providers", {})
        targets = [brain_id] if brain_id and brain_id in brains else list(brains.keys())

        for bid in targets:
            found = fetch_brain_models(brains[bid])
            brains[bid]["models"] = found

            if bid in provs:
                p = provs[bid]
                caps = p.get("capabilities", ["llm"])
                existing_meta = {m["id"]: m for m in p.get("models_meta", []) if isinstance(m, dict) and "id" in m}
                new_meta = []
                for mid in found:
                    if mid in existing_meta:
                        new_meta.append(existing_meta[mid])
                    else:
                        new_meta.append({"id": mid, "roles": list(caps), "quality": None})
                p["models_meta"] = new_meta
                p["models"] = [
                    {"id": m["id"], "roles": m.get("roles", list(caps)), "quality": m.get("quality")}
                    for m in new_meta
                ]

            act = self.state.cfg.get("active", {})
            if act.get("brain_id") == bid and found and act.get("llm") not in found:
                act["llm"] = found[0]
                self.state.telemetry["llm_status"]["model"] = found[0]

            self.state.log_system(f"Models [{bid}]: {', '.join(found)}")

        self.state.emit("settings_update", self.state.get_settings())
        return self.state.get_settings()
