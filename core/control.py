class PipelineController:
    def __init__(self, pipeline):
        self.pipe = pipeline

    def execute_command(self, action: str, stage: str | None = None) -> dict:
        st = self.pipe.state
        action = action.lower()
        if action == "interrupt":
            st.interrupt_event.set()
            self.pipe.audio.clear_playback()
            if self.pipe.external_queue is not None:
                while not self.pipe.external_queue.empty():
                    try:
                        self.pipe.external_queue.get_nowait()
                    except Exception:
                        break
            st.current_stage = "idle"
            for key in ("asr_status", "llm_status", "tts_status"):
                st.update_stage(key, state="interrupted")
            mode = st.cfg["active"].get("input_mode", "voice")
            if not st.paused:
                st.update_stage("audio_in", state="listening" if mode == "voice" else f"text:{mode}", level=0, approved=False)
            st.log_system("Command: INTERRUPT PIPELINE")
            return {"status": "ok", "action": "interrupt"}

        if action == "pause":
            st.paused = True
            st.interrupt_event.set()
            self.pipe.audio.clear_playback()
            st.update_stage("audio_in", state="paused")
            st.log_system("Command: PAUSE")
            return {"status": "ok", "action": "pause"}

        if action == "resume":
            st.paused = False
            st.interrupt_event.clear()
            mode = st.cfg["active"].get("input_mode", "voice")
            st.update_stage("audio_in", state="listening" if mode == "voice" else f"text:{mode}", level=0, approved=False)
            st.log_system("Command: RESUME")
            return {"status": "ok", "action": "resume"}

        raise ValueError(f"Unknown command: {action}")

    def _sync_stage_provider(self, stage: str, act: dict, provs: dict):
        prov_key = f"{stage}_provider"
        model_key = f"{stage}_model"
        pid = act.get(prov_key)
        if not pid or pid not in provs:
            return
        p = provs[pid]
        driver = p.get("driver", "")
        models = [m["id"] for m in p.get("models_meta", []) if stage in m.get("roles", [])]

        if stage == "asr":
            act["asr"] = "whisper" if driver == "faster_whisper" else "lfm3"
            if models and act.get(model_key) not in models:
                act[model_key] = models[0]
            if driver == "faster_whisper" and act.get(model_key):
                self.pipe.state.cfg["asr_tts"]["whisper"]["model"] = act[model_key]
            elif driver == "lfm_realtime" and p.get("ws_uri"):
                self.pipe.state.cfg["asr_tts"]["lfm_uri"] = p["ws_uri"]
        elif stage == "tts":
            act["tts"] = "piper" if driver == "piper_local" else "lfm3"
            if models and act.get(model_key) not in models:
                act[model_key] = models[0]
            if driver == "piper_local":
                for m in p.get("models_meta", []):
                    if m["id"] == act.get(model_key) and m.get("path"):
                        self.pipe.state.cfg["asr_tts"]["piper"]["model"] = m["path"]
            elif driver == "lfm_realtime" and p.get("ws_uri"):
                self.pipe.state.cfg["asr_tts"]["lfm_uri"] = p["ws_uri"]

    def update_settings(self, patch: dict) -> dict:
        st = self.pipe.state
        for section in ("active", "audio", "search", "monitoring", "ui_layout", "dictionary"):
            if section in patch and isinstance(patch[section], dict):
                st.cfg[section].update(patch[section])

        act = st.cfg["active"]
        provs = st.cfg.get("providers", {})

        if "active" in patch:
            if patch["active"].get("omni_passthrough") is True:
                act["asr_provider"] = "lfm3_omni"
                act["tts_provider"] = "lfm3_omni"
                act["asr"] = "lfm3"
                act["tts"] = "lfm3"
            if "brain_id" in patch["active"] and "llm" not in patch["active"]:
                b_id = act["brain_id"]
                b_info = st.cfg["brains_cfg"].get("brains", {}).get(b_id, {})
                if b_info.get("models"):
                    act["llm"] = b_info["models"][0]
            self._sync_stage_provider("asr", act, provs)
            self._sync_stage_provider("tts", act, provs)

        in_mode = act.get("input_mode", "voice")
        st.telemetry["audio_in"]["threshold"] = st.cfg["audio"].get("voice_threshold", 220)
        if not st.paused:
            st.update_stage("audio_in", state="listening" if in_mode == "voice" else f"text:{in_mode}", level=0, approved=False)

        asr_label = act.get("asr_model") or act.get("asr", "whisper")
        tts_label = act.get("tts_model") or act.get("tts", "piper")
        st.telemetry["asr_status"]["model"] = "omni (S2S)" if act.get("omni_passthrough") else f"{act['asr']}:{asr_label}"
        st.telemetry["llm_status"]["model"] = "omni (bypass)" if act.get("omni_passthrough") else act.get("llm", "qwen")
        st.telemetry["tts_status"]["model"] = "omni (S2S)" if act.get("omni_passthrough") else f"{act['tts']}:{tts_label}"
        if act.get("lang") not in (None, "auto"):
            st.detected_lang = act["lang"]

        st.emit("settings_update", st.get_settings())
        st.log_system(f"Settings updated: {list(patch.keys())}")
        return st.get_settings()
