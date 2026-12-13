import asyncio
import json
import os
import threading
import time
from typing import Any
from core.provider_registry import build_provider_views, providers_by_role

def load_json(path: str, default: dict) -> dict:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    base, ext = os.path.splitext(path)
    ex_path = f"{base}.example{ext}"
    if os.path.exists(ex_path):
        with open(ex_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def _parse_bool(val: str) -> bool:
    return val.strip().lower() in ("1", "true", "yes", "on")

class CoreState:
    def __init__(self, config_path: str = "configs/server.json"):
        self.start_time = time.monotonic()
        base_cfg = load_json(config_path, {}) or load_json("config.json", {})
        self.cfg: dict[str, Any] = base_cfg

        self.cfg["audio"] = load_json("configs/audio.json", base_cfg.get("audio", {}))
        self.cfg["ui_layout"] = load_json("configs/layout.json", {})
        self.cfg["dictionary"] = load_json("configs/dictionary.json", {})
        self.cfg["monitoring"] = load_json(
            "configs/monitoring.json", {"enabled": True, "interval_sec": 2.0, "mount_points": ["/"]}
        )

        raw_providers = load_json("configs/providers.json", {})
        views = build_provider_views(raw_providers)
        self.cfg["providers"] = views["providers"]
        self.cfg["brains_cfg"] = views["brains_cfg"]
        self.cfg["asr_tts"] = views["asr_tts"]

        self.cfg.setdefault("active", {})
        self.cfg["active"].setdefault("input_mode", "voice")
        self.cfg["active"].setdefault("auto_return_voice", False)
        self.cfg["active"].setdefault("omni_passthrough", False)
        self.cfg["active"].setdefault("tts_lang", "auto")
        self.cfg["active"].setdefault("share_providers", True)
        self._apply_env_overrides()

        self.loop: asyncio.AbstractEventLoop | None = None
        self.subscribers: set[asyncio.Queue] = set()
        self.paused = False
        self.interrupt_event = threading.Event()
        self.current_stage = "idle"
        self.detected_lang = "ru"
        self.turns_count = 0
        self.history: list[dict[str, str]] = []
        self.last_inputs: dict[str, Any] = {"audio_pcm": b"", "asr_raw": "", "asr_text": "", "llm_text": ""}

        self.frames: dict[str, str] = {
            "messages": "", "asr_raw": "", "asr_text": "",
            "profiling": "Waiting for first turn...",
            "summary": "Waiting for dialog...", "system_log": "",
        }
        for col in ("left_column", "right_column"):
            for item in self.cfg["ui_layout"].get(col, []):
                if item.get("type") == "frame" and "tag" in item:
                    self.frames.setdefault(item["tag"], "")

        act = self.cfg["active"]
        self.telemetry: dict[str, Any] = {
            "api_stats": {"total_requests": 0, "errors": 0, "last_endpoint": "-", "last_latency_ms": 0.0, "ws_clients": 0},
            "audio_in": {"state": "idle", "level": 0, "threshold": self.cfg["audio"].get("voice_threshold", 220), "approved": False, "chunk_bytes": 0, "rate": self.cfg["audio"].get("api_rate", 16000)},
            "asr_status": {"state": "idle", "model": act.get("asr", "whisper"), "speed": "0.0x RT", "elapsed_ms": 0},
            "llm_status": {"state": "idle", "model": act.get("llm", "qwen"), "speed": "0.0 tok/s", "elapsed_ms": 0},
            "tts_status": {"state": "idle", "model": act.get("tts", "piper"), "speed": "0.0 ch/s", "elapsed_ms": 0},
            "session_metrics": {"uptime_sec": 0, "turns": 0, "in_dev": "default", "out_dev": "default"},
            "sys_resources": {"enabled": True, "summary": "Collecting metrics..."},
        }

    def _apply_env_overrides(self):
        self.cfg.setdefault("server", {})
        if os.getenv("VA_HOST"):
            self.cfg["server"]["host"] = os.getenv("VA_HOST")
        if os.getenv("VA_PORT"):
            self.cfg["server"]["port"] = int(os.getenv("VA_PORT"))

        asr_tts = self.cfg.setdefault("asr_tts", {})
        asr_tts.setdefault("whisper", {})
        asr_tts.setdefault("piper", {})

        env_map = {
            "VA_ASR_PROVIDER": ("active", "asr_provider", str),
            "VA_ASR_MODEL": ("active", "asr", str),
            "VA_BRAIN_ID": ("active", "brain_id", str),
            "VA_LLM_MODEL": ("active", "llm", str),
            "VA_TTS_PROVIDER": ("active", "tts_provider", str),
            "VA_TTS_MODEL": ("active", "tts", str),
            "VA_LANG": ("active", "lang", str),
            "VA_TTS_LANG": ("active", "tts_lang", str),
            "VA_SEARCH": ("active", "search", _parse_bool),
            "VA_OMNI": ("active", "omni_passthrough", _parse_bool),
            "VA_SHARE_PROVIDERS": ("active", "share_providers", _parse_bool),
            "VA_INPUT_DEVICE": ("audio", "input_device", str),
            "VA_OUTPUT_DEVICE": ("audio", "output_device", str),
            "VA_VOICE_THRESHOLD": ("audio", "voice_threshold", int),
            "VA_SILENCE_SEC": ("audio", "silence_sec", float),
            "VA_MIC_GAIN": ("audio", "mic_gain", float),
            "VA_ASR_16K": ("audio", "asr_preset_16k", _parse_bool),
        }
        for env_key, (sec, key, cast) in env_map.items():
            val = os.getenv(env_key)
            if val is not None and val != "":
                self.cfg[sec][key] = cast(val)

        if os.getenv("VA_LFM_URI"):
            asr_tts["lfm_uri"] = os.getenv("VA_LFM_URI")
        if os.getenv("VA_WHISPER_MODEL"):
            asr_tts["whisper"]["model"] = os.getenv("VA_WHISPER_MODEL")
        if os.getenv("VA_WHISPER_DIR"):
            asr_tts["whisper"]["dir"] = os.getenv("VA_WHISPER_DIR")
        if os.getenv("VA_PIPER_MODEL"):
            asr_tts["piper"]["model"] = os.getenv("VA_PIPER_MODEL")

        if os.getenv("VA_LLM_URL"):
            bid = self.cfg["active"].get("brain_id", "local_llm")
            brains = self.cfg["brains_cfg"].setdefault("brains", {})
            brains.setdefault(bid, {"name": "Env LLM", "models": [self.cfg["active"].get("llm", "default")]})
            brains[bid]["base_url"] = os.getenv("VA_LLM_URL")
            if os.getenv("VA_LLM_API_KEY"):
                brains[bid]["api_key"] = os.getenv("VA_LLM_API_KEY")

        if os.getenv("VA_PEERS"):
            urls = [u.strip() for u in os.getenv("VA_PEERS", "").split(",") if u.strip()]
            self.cfg.setdefault("peers", {})["urls"] = urls
            self.cfg["peers"]["sync_on_startup"] = True

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=200)
        self.subscribers.add(q)
        self.telemetry["api_stats"]["ws_clients"] = len(self.subscribers)
        return q

    def unsubscribe(self, q: asyncio.Queue):
        self.subscribers.discard(q)
        self.telemetry["api_stats"]["ws_clients"] = len(self.subscribers)

    def emit(self, event_type: str, payload: Any):
        if not self.loop or self.loop.is_closed():
            return
        msg = {"type": event_type, "ts": time.time(), "data": payload}

        def _push():
            for q in list(self.subscribers):
                if q.full():
                    try:
                        q.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                try:
                    q.put_nowait(msg)
                except asyncio.QueueFull:
                    pass

        self.loop.call_soon_threadsafe(_push)

    def update_frame(self, tag: str, text: str, mode: str = "replace") -> str:
        self.frames[tag] = (self.frames.get(tag, "") + text) if mode == "append" else text
        self.emit("frame_update", {"tag": tag, "mode": mode, "content": self.frames[tag]})
        return self.frames[tag]

    def log_system(self, text: str):
        self.update_frame("system_log", f"[{time.strftime('%H:%M:%S')}] {text}\n", mode="append")

    def update_stage(self, key: str, **kwargs):
        self.telemetry[key].update(kwargs)
        self.emit("telemetry", {key: self.telemetry[key]})

    def get_settings(self) -> dict:
        provs = self.cfg.get("providers", {})
        return {
            "active": self.cfg["active"],
            "audio": self.cfg["audio"],
            "search": self.cfg["search"],
            "monitoring": self.cfg["monitoring"],
            "providers": provs,
            "asr_providers": providers_by_role(provs, "asr"),
            "llm_providers": providers_by_role(provs, "llm"),
            "tts_providers": providers_by_role(provs, "tts"),
            "brains": self.cfg["brains_cfg"].get("brains", {}),
            "asr_tts": self.cfg["asr_tts"],
            "ui_layout": self.cfg["ui_layout"],
        }
